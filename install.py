#!/usr/bin/env python3
"""First installation of mev-runner v1.0.0 with the Retsina MEV module v1.0.1.

Run `python3 install.py` as a normal operator account, or add `--dry-run` to
check, download, build and render without sudo and without installing. The
installer never asks for a key or an address and never edits or restarts the
validator.
"""
import argparse
import ctypes
import grp
import hashlib
import json
import os
import platform
import pwd
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from types import SimpleNamespace

PKG = "mev-runner-v1.0.0-with-module-v1.0.1-x86_64-linux-gnu"
URL = "https://github.com/RetsinaSoftware/mev-runner/releases/download/v1.0.0/" + PKG + ".tar.gz"
ARCHIVE_SHA256 = "500476f9ddcf5dfaad88f4d04b8c4ef443bd6e9da9ffd44ddae183b4dbc750db"
MODULE = "libretsina_mev_module-v1.0.1-x86_64-linux-gnu.so"
MODULE_SHA256 = "4e7ee24056ae4bfdaf145e22fff878893ebfc54d15785566d262eb089952f85b"
TEMPLATE_SHA256 = {
    "config/arb.json": "3af6db08e23657ea0161d026d163b4f8cadcf367a1799aa0c4adbeb945821661",
    "config/mev-runner.env": "0c07a970df8619422d6b83871f7f9ec1458393c5c0ecfdec576b296df2a22ca6",
    "systemd/mev-runner.service": "27aa701ac211b1b7d06cb8d84caf2b3f9909c738b453c24f31705bd067176d61",
}

RUNNER, FEED_GROUP = "mev-runner", "mevfeed"
ETC = "/etc/mev-runner"
UNIT = "/etc/systemd/system/mev-runner.service"
TMPFILES = "/etc/tmpfiles.d/mev.conf"
SOCKET_DIR = "/run/mev"
NEW_DIRS = ("/opt/mev", "/opt/mev/bin", "/opt/mev/lib", ETC)
# The runner's unit, its drop-in directories and its enablement link, in every
# place systemd reads. present() also sees a dangling symbolic link.
UNIT_PATHS = tuple(f"{base}/systemd/system/{name}" for base in ("/etc", "/run", "/usr/lib", "/usr/local/lib")
                   for name in ("mev-runner.service", "mev-runner.service.d", "mev-.service.d",
                                "multi-user.target.wants/mev-runner.service"))
MUST_NOT_EXIST = ("/opt/mev", ETC, TMPFILES, SOCKET_DIR, "/run/mev-runner", "/var/lib/mev-runner") + UNIT_PATHS
START = ("systemctl", "enable", "--now", "mev-runner.service")
# The runner and the module pin a thread only to a logical CPU from 0 to this.
PIN_MAX = 1023
# The module v1.0.1 has no memory limit of its own. MemoryMax= in GiB, for a restart every 3 days
# and the lowest advised one, for a restart every day.
MEMORY_GIB, MEMORY_MIN_GIB = 24, 12
CPU_KEYS = ("engine_cpu_core", "scan_replica_cpu_core")
# Optional limits of the validator. They are printed apart from the two required options.
LIMITS = "--mev-max-account-bytes 1048576 --mev-max-record-bytes 2097152 --mev-max-commit-call-bytes 4194304"
LIMITS_CHECK = "agave-validator --help | grep -E -- '--mev-max-(account|record|commit-call)-bytes'"

BUILD_TOOLS = ("curl", "cargo", "rustup", "systemctl")
APPLY_TOOLS = ("sudo", "systemd-tmpfiles", "systemd-analyze", "groupadd", "useradd", "install", "mkdir", "ln",
               "rm", "realpath", "sha256sum", "stat", "test")
V2_FLAGS = {"cx16", "lahf_lm", "popcnt", "pni", "sse4_1", "sse4_2", "ssse3"}
BUILD_ENV_DROP = {"CARGO_TARGET_DIR", "CARGO_BUILD_TARGET_DIR", "CARGO_BUILD_TARGET", "RUSTFLAGS",
                  "CARGO_ENCODED_RUSTFLAGS", "CARGO_BUILD_RUSTFLAGS", "RUSTC_WRAPPER", "RUSTC_WORKSPACE_WRAPPER",
                  "RUSTC", "CARGO_BUILD_RUSTC", "RUSTUP_TOOLCHAIN"}
NOEXEC = ("The build runs in the temporary directory. If that is mounted noexec, set TMPDIR to a "
          "directory that allows execution and run this again.")
# A masked path may not be one of these, inside one, or a parent of one.
PROTECTED = ("/bin", "/boot", "/dev", "/lib", "/lib64", "/proc", "/run", "/sbin", "/sys", "/usr",
             "/etc/systemd", "/etc/tmpfiles.d", ETC, "/opt/mev", "/var/lib/mev-runner")
TOO_BROAD = ("/home", "/root", "/tmp", "/var/tmp", "/mnt", "/srv", "/media")


class Fail(Exception):
    """The installer must stop. The message is shown to the operator."""


# ---- the only places that touch the host -----------------------------------

def run(argv, **kw):
    return subprocess.run(argv, **kw)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def present(path):
    """True for anything at this path, a dangling symbolic link included."""
    try:
        os.lstat(path)
    except FileNotFoundError:
        return False
    except OSError as e:
        raise Fail(f"{path} cannot be inspected ({e.strerror}). Nothing was changed.")
    return True


def ok(argv, **kw):
    return run(argv, **kw).returncode == 0


def capture(argv):
    p = run(argv, stdout=subprocess.PIPE, text=True)
    return p.stdout if p.returncode == 0 else None


def sudo(*argv):
    return ["sudo", "--", *argv]


def say(text=""):
    print(text, flush=True)


def answer(prompt):
    try:
        return input(prompt + " ").strip()
    except EOFError:
        return ""


# ---- preflight ---------------------------------------------------------------

def check_pins():
    """Stop unless every pinned digest is a SHA-256. A draft has a placeholder in place of one."""
    pins = (ARCHIVE_SHA256, MODULE_SHA256, *TEMPLATE_SHA256.values())
    if not all(isinstance(pin, str) and re.fullmatch(r"[0-9a-f]{64}", pin) for pin in pins):
        raise Fail("This copy of install.py is a draft for a release that is not published yet. Its pinned "
                   "digests are not set, so it asks nothing, downloads nothing and installs nothing. "
                   "Nothing was changed.")


def preflight_host(dry):
    """Check the host and return the version of systemd. A dry run needs no sudo."""
    if sys.version_info < (3, 10):
        raise Fail("Python 3.10 or later is needed.")
    if not hasattr(tarfile, "data_filter"):
        raise Fail("This Python has no tarfile.data_filter and cannot extract the archive safely. "
                   "Use Python 3.10.12 or later.")
    if os.geteuid() == 0:
        raise Fail("Run this as your normal operator account, not as root. It calls sudo where it must.")
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise Fail("The module needs Linux on x86-64.")
    flags = next((set(line.partition(":")[2].split()) for line in read("/proc/cpuinfo").splitlines()
                  if line.startswith("flags")), set())
    if V2_FLAGS - flags:
        raise Fail("The module needs an x86-64-v2 CPU. Missing " + " ".join(sorted(V2_FLAGS - flags)) + ".")
    try:
        libc = os.confstr("CS_GNU_LIBC_VERSION") or ""
    except (ValueError, OSError):
        libc = ""
    m = re.match(r"glibc (\d+)\.(\d+)", libc)
    if not m or (int(m[1]), int(m[2])) < (2, 34):
        raise Fail("The module needs glibc 2.34 or later, for example Ubuntu 22.04 or later.")
    try:
        ctypes.CDLL("libgcc_s.so.1")
    except OSError:
        raise Fail("The module needs libgcc_s.so.1, which was not found.")
    path = os.environ.get("PATH", "") + ":/usr/sbin:/sbin"
    tools = BUILD_TOOLS + (() if dry else APPLY_TOOLS)
    missing = [t for t in tools if not shutil.which(t, path=path)]
    if not any(shutil.which(c, path=path) for c in ("cc", "gcc", "clang")):
        missing.append("a C compiler")
    if missing:
        raise Fail("These are missing. " + ", ".join(missing) + ". See the requirements of the host in OPTIONS.md.")
    m = re.match(r"systemd (\d+)", capture(["systemctl", "--version"]) or "")
    if not m or int(m[1]) < 247:
        raise Fail("The service unit needs systemd 247 or later.")
    if not present("/sys/fs/cgroup/cgroup.controllers"):
        raise Fail("The service unit needs cgroup v2.")
    return int(m[1])


def exists(db, name):
    try:
        db(name)
    except KeyError:
        return False
    return True


def preflight_state():
    found = ["the user " + RUNNER] if exists(pwd.getpwnam, RUNNER) else []
    found += ["the group " + g for g in (FEED_GROUP, RUNNER) if exists(grp.getgrnam, g)]
    found += [p for p in MUST_NOT_EXIST if present(p)]
    load = capture(["systemctl", "show", "mev-runner.service", "-p", "LoadState", "--value"])
    if load is None or load.strip() != "not-found":
        found.append("a systemd unit named mev-runner.service")
    if found:
        raise Fail("This is for a first install only, and these exist already. " + ", ".join(found) +
                   ". The installer never reuses or overwrites them. See OPTIONS.md.")


# ---- questions ---------------------------------------------------------------

def parse_unit(text):
    if not re.fullmatch(r"[A-Za-z0-9_.@][A-Za-z0-9_.@-]{0,200}\.service", text) or text == "mev-runner.service":
        raise ValueError("Give the name of the validator's systemd unit, such as agave-validator.service.")
    props = dict(line.split("=", 1) for line in
                 (capture(["systemctl", "show", text, "-p", "LoadState", "-p", "User"]) or "").splitlines()
                 if "=" in line)
    if props.get("LoadState") != "loaded":
        raise ValueError("systemd has no loaded unit of that name.")
    user = props.get("User", "")
    if not re.fullmatch(r"[a-z_][a-z0-9_-]{0,31}", user) or not exists(pwd.getpwnam, user):
        raise ValueError("That unit sets no usable User=. The validator needs an account of its own.")
    if pwd.getpwnam(user).pw_uid == 0:
        raise ValueError("That unit runs as root. The validator needs a normal account of its own.")
    return text, user


def cpu_list(text):
    if not re.fullmatch(r"[0-9]{1,4}(-[0-9]{1,4})?(,[0-9]{1,4}(-[0-9]{1,4})?)*", text):
        raise ValueError("Give CPU numbers and ranges, such as 2-5 or 2,3,8-11.")
    cpus = []
    for part in text.split(","):
        first, _, last = part.partition("-")
        if int(last or first) < int(first):
            raise ValueError("A range must go upwards.")
        cpus.extend(range(int(first), int(last or first) + 1))
    if len(set(cpus)) != len(cpus):
        raise ValueError("A CPU is named twice.")
    return cpus


def parse_cpus(text, online):
    cpus = cpu_list(text)
    if not set(cpus) <= online:
        raise ValueError("Not every CPU of that list is online on this host.")
    if set(cpus) == online:
        raise ValueError("That is every CPU of the host. Leave the validator's CPUs out.")
    if cpus[0] > PIN_MAX:
        raise ValueError(f"The first CPU of the list goes to --cpu, and the runner accepts 0 to {PIN_MAX} there.")
    return text, cpus[0]


def module_cpus(cpus):
    """Return the CPUs of the module's engine and scan threads and the notes for the plan.

    A CPU from 0 to PIN_MAX is eligible. The feed thread is pinned to the first
    CPU of the list, the engine to the second eligible one and the scan thread
    to the third, in input order. With two eligible CPUs the engine and the scan
    thread share the second, and with one all three share the first.
    """
    usable = [c for c in cpus if c <= PIN_MAX][:3]
    feed, engine, scan = usable[0], usable[min(1, len(usable) - 1)], usable[-1]
    notes = []
    if len(usable) == 2:
        notes.append(f"The list has two eligible CPUs, so the engine and scan threads share CPU {engine}.")
    if len(usable) == 1:
        notes.append(f"The list has one eligible CPU, so all three threads share CPU {feed}.")
    if any(c > PIN_MAX for c in cpus):
        notes.append(f"CPUs above {PIN_MAX} stay in AllowedCPUs and are only skipped for these three pins.")
    return engine, scan, notes


def parse_memory(text, total_gib):
    if not re.fullmatch(r"[1-9][0-9]{0,4}", text) or int(text) >= total_gib:
        raise ValueError(f"Give a whole number of GiB from 1 to {total_gib - 1}.")
    return int(text)


def memory_warning(gib, total_gib):
    """Return what to tell an operator whose limit is too low for the module, or an empty string."""
    if gib >= MEMORY_GIB:
        return ""
    small = f"This host has only {total_gib} GiB, too little for it beside a validator. " if total_gib <= MEMORY_GIB else ""
    advice = (f"Do not run it with less than {MEMORY_MIN_GIB} GiB." if gib < MEMORY_MIN_GIB else
              "Restart it more often than every 3 days.")
    return (f"Warning. {gib} GiB is less than the recommended {MEMORY_GIB} GiB. {small}The module v1.0.1 has no\n"
            "memory limit of its own. On mainnet it used 8.3 GiB after 23.5 hours and then 2.0 to 2.5 GiB\n"
            "more a day. At the limit the kernel kills the runner, also in your own leader slots.\n"
            f"{advice} See Memory and planned restart in OPTIONS.md.")


def parse_path(text):
    parts = text.split("/")[1:]
    if not re.fullmatch(r"/[A-Za-z0-9._/-]{1,255}", text) or {"", ".", ".."} & set(parts):
        raise ValueError("Give an absolute path of letters, digits, dot, dash and underscore, "
                         "with no . or .. part and no double or trailing slash.")
    if text in TOO_BROAD or any(text == t or text.startswith(t + "/") or t.startswith(text + "/")
                                for t in PROTECTED):
        raise ValueError("That is a system path or one the runner itself needs. Give the directory itself.")
    return text


def ask(prompt, parse, default=""):
    for _ in range(3):
        try:
            return parse(answer(prompt) or default)
        except ValueError as e:
            say(f"Not accepted. {e}")
    raise Fail("Three answers were not accepted. Nothing was changed.")


def questions():
    unit, user = ask("Name of the validator's systemd unit, or Enter for agave-validator.service?",
                     parse_unit, "agave-validator.service")
    online = set(cpu_list(read("/sys/devices/system/cpu/online").strip()))
    cpus, cpu = ask("CPUs for the runner that the validator does not use, as a list such as 2-5?",
                    lambda t: parse_cpus(t, online))
    total = int(re.search(r"^MemTotal:\s+(\d+) kB", read("/proc/meminfo"), re.M)[1]) >> 20
    default = str(MEMORY_GIB) if total > MEMORY_GIB else ""
    gib = ask(f"Memory limit of the runner in whole GiB, below the {total} GiB of this host" +
              (f", or Enter for {default}?" if default else "?"), lambda t: parse_memory(t, total), default)
    if memory_warning(gib, total):
        say(memory_warning(gib, total))
    say("The next paths are only hidden from the runner. No key file is named or read.")
    paths = [ask("Real absolute path of the validator's ledger directory?", parse_path),
             ask("Real absolute path of a directory that holds validator keys?", parse_path)]
    while True:
        more = ask("Another directory with validator keys, or Enter when there is none?",
                   lambda t: t and parse_path(t))
        if not more:
            break
        paths.append(more)
    engine, scan, notes = module_cpus(cpu_list(cpus))
    return SimpleNamespace(unit=unit, user=user, cpus=cpus, cpu=cpu, engine=engine, scan=scan,
                           notes=notes, gib=gib, paths=list(dict.fromkeys(paths)))


def limits(a):
    return f"""Recommended for larger account writes (optional). First check that your validator
supports the three limits, with the path of your binary. This prints all three names.

    {LIMITS_CHECK}

Only if all three appear, add them after the required options. An option that the
validator does not know stops it from starting.

    {LIMITS}

They raise the data copied per account to 1 MiB. A larger account is still truncated, and
higher limits cost the validator and the runner more memory and work. The runner's share
counts against its MemoryMax of {a.gib}G. See Larger accounts in OPTIONS.md."""


def summary(a, dry):
    notes = "".join(note + "\n" for note in a.notes)
    say(f"""
Plan
  validator unit       {a.unit}, account {a.user}
  AllowedCPUs          {a.cpus}
  feed thread          CPU {a.cpu}, set as --cpu
  engine thread        CPU {a.engine}, set as engine_cpu_core in arb.json
  scan thread          CPU {a.scan}, set as scan_replica_cpu_core in arb.json
  MemoryMax            {a.gib}G
  hidden from runner   {" ".join(a.paths)}

These three pins use the first eligible logical CPUs of your list, 0 to {PIN_MAX}, in input order.
{notes}
The next steps use the network. curl downloads the pinned release archive from
GitHub, and cargo and rustup fetch the pinned Rust toolchain and the locked crates.""")
    if dry:
        say("This is a dry run. It uses no sudo and installs nothing. It writes only to a temporary\n"
            "directory and to the caches of cargo and rustup. The checks that need sudo are skipped,\n"
            "so the hidden directories and the runner's access to them are not checked.\n\n"
            f"A real install prints the required validator options with the user id of {RUNNER},\n"
            "which does not exist yet. The validator is not checked and its binary is not run.\n\n" + limits(a))
    else:
        say(f"Then sudo creates the group {FEED_GROUP}, the user {RUNNER}, /opt/mev, {ETC},\n"
            f"{TMPFILES}, {SOCKET_DIR} and {UNIT}.\n"
            "Nothing that exists is overwritten. The validator is not edited or restarted.\n"
            f"Activation is offered at the end only if {RUNNER} shares no group with root or the\n"
            "validator's account and is denied read and enter on every hidden directory. It then needs\n"
            "your separate approval of systemctl daemon-reload and of the start of mev-runner alone.")


# ---- download, check, build, render ------------------------------------------

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def verify(path, digest, what):
    if os.path.islink(path) or not os.path.isfile(path) or sha256(path) != digest:
        raise Fail(f"{what} does not have the pinned SHA-256. Nothing was installed.")


def substitute(text, changes):
    """Replace whole lines. Every line to replace must occur exactly once."""
    lines = text.split("\n")
    for old in changes:
        if lines.count(old) != 1:
            raise Fail(f"A shipped template does not have the expected line {old}. Nothing was installed.")
    return "\n".join(new for line in lines for new in changes.get(line, [line]))


def render_unit(text, a):
    return substitute(text, {
        "After=agave-validator.service": ["After=" + a.unit],
        "AllowedCPUs=2-5": ["AllowedCPUs=" + a.cpus],
        "MemoryMax=24G": [f"MemoryMax={a.gib}G"],
        "InaccessiblePaths=/path/to/ledger": ["InaccessiblePaths=" + p for p in a.paths],
        "InaccessiblePaths=/path/to/keys": [],
    })


def render_arb(text, a):
    """Add the two CPU fields to the shipped module configuration and keep every other setting."""
    def unique(pairs):
        if len({key for key, _ in pairs}) != len(pairs):
            raise ValueError("a key is repeated")
        return dict(pairs)

    def constant(name):
        raise ValueError(name)

    pins = dict(zip(CPU_KEYS, (a.engine, a.scan)))
    if not all(type(cpu) is int and 0 <= cpu <= PIN_MAX for cpu in pins.values()):
        raise Fail(f"A CPU of the module is not a whole number from 0 to {PIN_MAX}. Nothing was installed.")
    try:
        conf = json.loads(text, object_pairs_hook=unique, parse_constant=constant)
        if not isinstance(conf, dict) or set(pins) & set(conf):
            raise ValueError("not one object without CPU fields")
        # allow_nan=False also refuses a number too large for a float, such as 1e400.
        return json.dumps({**conf, **pins}, indent=2, allow_nan=False) + "\n"
    except (ValueError, RecursionError):
        raise Fail("The shipped arb.json is not one JSON object without CPU fields. "
                   "Nothing was installed.") from None


def render_env(text, a):
    return substitute(text, {
        "MEV_MODULE_SHA256=": ["MEV_MODULE_SHA256=" + MODULE_SHA256],
        "MEV_RUNNER_ARGS=--cpu 2": [f"MEV_RUNNER_ARGS=--cpu {a.cpu}"],
    })


def build(tmp, a):
    """Return the files to install as (source, target, group, mode, digest)."""
    check_pins()
    archive = os.path.join(tmp, PKG + ".tar.gz")
    say("Downloading the release archive.")
    if not ok(["curl", "--fail", "--location", "--proto", "=https", "--proto-redir", "=https",
               "--silent", "--show-error", "--output", archive, URL]):
        raise Fail("The download failed. Nothing was installed.")
    verify(archive, ARCHIVE_SHA256, "The downloaded archive")
    if not hasattr(tarfile, "data_filter"):
        raise Fail("This Python has no tarfile.data_filter and cannot extract the archive safely.")
    try:
        with tarfile.open(archive, "r:gz") as tar:
            tar.extractall(os.path.join(tmp, "src"), filter="data")
    except (tarfile.TarError, OSError) as e:
        raise Fail(f"The archive could not be extracted ({e}). Nothing was installed.")
    root = os.path.join(tmp, "src", PKG)
    module = os.path.join(root, "module", MODULE)
    verify(module, MODULE_SHA256, "The module")
    for rel, digest in TEMPLATE_SHA256.items():
        verify(os.path.join(root, rel), digest, "The template " + rel)

    say("Building the runner. This takes a few minutes.")
    target = os.path.join(tmp, "target")
    env = {k: v for k, v in os.environ.items() if k not in BUILD_ENV_DROP}
    if not ok(["cargo", "build", "--release", "--locked", "-p", "mev-runner", "--target-dir", target],
              cwd=os.path.join(root, "mev-runner"), env=env):
        raise Fail("The build failed. Nothing was installed. See the build packages in OPTIONS.md. " + NOEXEC)
    binary = os.path.join(target, "release", "mev-runner")
    if not (os.path.isfile(binary) and os.path.getsize(binary)
            and ok([binary, "--help"], stdout=subprocess.DEVNULL)):
        raise Fail("The built runner does not run. Nothing was installed. " + NOEXEC)

    stage = os.path.join(tmp, "stage")
    os.mkdir(stage)

    def staged(name, text):
        path = os.path.join(stage, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    unit = staged("mev-runner.service", render_unit(read(os.path.join(root, "systemd/mev-runner.service")), a))
    env_file = staged("mev-runner.env", render_env(read(os.path.join(root, "config/mev-runner.env")), a))
    arb = staged("arb.json", render_arb(read(os.path.join(root, "config/arb.json")), a))
    conf = staged("mev.conf", f"d {SOCKET_DIR} 0750 {a.user} {FEED_GROUP} -\n")
    files = [(binary, "/opt/mev/bin/mev-runner", "root", "755"),
             (module, "/opt/mev/lib/" + MODULE, "root", "644"),
             (env_file, ETC + "/mev-runner.env", "root", "600"),
             (arb, ETC + "/arb.json", RUNNER, "640"),
             (conf, TMPFILES, "root", "644"),
             (unit, UNIT, "root", "644")]
    return [(*f, sha256(f[0])) for f in files]


# ---- changes to the system ---------------------------------------------------

def check_masked(paths):
    for p in paths:
        real = capture(sudo("realpath", "-e", "--", p))
        if real is None or real.rstrip("\n") != p or not ok(sudo("test", "-d", p)):
            raise Fail(f"{p} is not an existing directory given as its real path without symbolic links.")


def gids(user):
    return {pwd.getpwnam(user).pw_gid} | {g.gr_gid for g in grp.getgrall() if user in g.gr_mem}


def apply(a, files, done):
    """Install everything. Return the runner's uid and what forbids a start."""
    def step(what, *argv):
        if not ok(sudo(*argv)):
            raise Fail(f"This step failed. {what}.")
        done.append(what)

    check_masked(a.paths)
    preflight_state()
    step("Create the group " + FEED_GROUP, "groupadd", "--system", FEED_GROUP)
    step("Create the user " + RUNNER, "useradd", "--system", "--user-group", "--no-create-home",
         "--shell", "/usr/sbin/nologin", RUNNER)
    if not exists(pwd.getpwnam, RUNNER) or not exists(pwd.getpwnam, a.user):
        raise Fail("An account was not found after its creation.")
    uid = pwd.getpwnam(RUNNER).pw_uid
    if uid in (0, pwd.getpwnam(a.user).pw_uid):
        raise Fail("The runner has no user id of its own.")

    step("Create the directories " + " ".join(NEW_DIRS), "mkdir", "-m", "0755", "--", *NEW_DIRS)
    # The two fixed files outside the new directories are staged in the new,
    # root-owned directory and then hard-linked, which never replaces a file.
    staging = {UNIT: ETC + "/.new-mev-runner.service", TMPFILES: ETC + "/.new-mev.conf"}
    for src, dst, group, mode, _ in files:
        to = staging.get(dst, dst)
        step("Install " + to, "install", "-o", "root", "-g", group, "-m", "0" + mode, "-T", "--", src, to)
    for dst, staged in staging.items():
        step("Link " + dst, "ln", "-T", "--", staged, dst)
    step("Remove the two staging files in " + ETC, "rm", "--", *staging.values())
    step("Create " + SOCKET_DIR, "systemd-tmpfiles", "--create", TMPFILES)

    targets = [f[1] for f in files]
    sums = capture(sudo("sha256sum", "--", *targets))
    if sums is None or set(sums.splitlines()) != {f"{f[4]}  {f[1]}" for f in files}:
        raise Fail("An installed file does not have the digest of its source.")
    want = {f"root {group} {mode} {dst}" for _, dst, group, mode, _ in files}
    want |= {f"root root 755 {d}" for d in NEW_DIRS} | {f"{a.user} {FEED_GROUP} 750 {SOCKET_DIR}"}
    stat = capture(sudo("stat", "-c", "%U %G %a %n", "--", *targets, *NEW_DIRS, SOCKET_DIR))
    if stat is None or set(stat.splitlines()) != want:
        raise Fail("An installed file or directory does not have the expected owner, group or mode.")
    done.append("Check digests, owners and modes")

    blockers = []
    if 0 in gids(RUNNER) or gids(RUNNER) & gids(a.user):
        blockers.append(f"{RUNNER} shares a group with root or with the validator's account")
    for p in a.paths:
        # Both tests must succeed. A failing sudo counts as a failure.
        if not all(ok(["sudo", "-u", RUNNER, "--", "test", "!", flag, p]) for flag in ("-r", "-x")):
            blockers.append(f"{RUNNER} was not shown to be denied on {p}")
    # --recursive-errors= exists from systemd 250 on. Other units do not count.
    scope = ["--recursive-errors=no"] if a.systemd >= 250 else []
    if not ok(["systemd-analyze", "verify", "--man=no", *scope, UNIT]):
        blockers.append("systemd-analyze verify reported a problem with the unit")
    blockers += [p + " exists and would change or enable the unit" for p in UNIT_PATHS if p != UNIT and present(p)]
    return uid, blockers


def partial(done):
    if not done:
        return " Nothing was changed."
    return ("\n\nThe installation stopped part way. Nothing was removed and the validator was not touched.\n"
            "These steps were completed.\n" + "".join(f"  - {d}\n" for d in done) +
            "Inspect what exists before you go on. Do not run this installer again over it. Continue by\n"
            "hand at the matching step of INSTALL.md, or move aside only what this run created. Never\n"
            "reuse an account or a group that you did not check. See section 6 of OPTIONS.md.\n"
            "If you still need to install arb.json by hand, step 4 installs it as shipped. Then set the\n"
            "module CPUs of the plan as in Module CPUs of OPTIONS.md.")


def report(uid, a):
    say(f"""
The runner is installed and is not running.

Validator configuration is your own step, and this installer never does it.
Return now to the install guide of your fork. Both rino-agave and rino-jito require
these validator options. Add what is missing to the validator's existing arguments.
If it already runs with all of them, change nothing.

    --mev-socket /run/mev/validator.sock --mev-runner-uid {uid}
    --mev-inject --full-rpc-api --private-rpc --rpc-bind-address 127.0.0.1 --rpc-port 8899

The first line turns on the feed. --mev-inject lets the validator accept signed
transactions from this user id in its own leader slots. The installed runner has no
key and sends none. The other options keep the RPC on loopback for the module. Never
open it to other hosts, and remove --public-rpc-address if present.

On rino-jito also remove --bam-url and --bam-direct if present. Save these BAM
settings first, for a later rollback. The validator refuses to start with the
feed and a BAM URL, and --bam-direct fails without one.
Do not set a BAM URL at runtime while the feed is on. rino-agave has neither flag.

{limits(a)}

Do not enable any --mev-gate-* option. Keep every other argument.
Apply new settings at the first start or at the planned restart of your validator
setup, in a restart window and by your own procedure. If the validator already runs
with them, skip the restart. Step 3 of INSTALL.md then verifies the running validator,
and step 6 starts the runner.
""")


def activate(blockers):
    later = "    sudo systemctl daemon-reload && sudo " + " ".join(START)
    if blockers:
        say("Activation is not offered, because a check before the first start did not pass.\n" +
            "".join(f"  - {b}\n" for b in blockers) +
            "The runner stays off. Do not start it until the cause is corrected and every check of\n"
            "Security verification in OPTIONS.md prints ok. Step 6 of INSTALL.md then starts it.")
        return
    say("Activation is a separate choice and is off unless you approve it now. Your approval covers\n"
        "systemctl daemon-reload, which also loads pending edits of any other unit file, and the\n"
        "enabling and start of mev-runner alone. Nothing changes or restarts the validator. While\n"
        "the validator's feed socket is missing, the runner exits with 2 and tries again every 5 s.\n"
        "Press Enter unless step 3 of INSTALL.md already passed. Step 6 then starts the runner.")
    if answer("Type yes to approve daemon-reload and the start of mev-runner, or press Enter to leave it off?") != "yes":
        say("The runner was not enabled or started. To do that later, run\n\n" + later)
        return
    if not ok(sudo("systemctl", "daemon-reload")) or not ok(sudo(*START)):
        raise Fail("The start failed. The installation itself is complete. See step 6 of INSTALL.md.")
    say("mev-runner is enabled and started. Verify it with step 6 of INSTALL.md.")


def install(dry):
    check_pins()
    systemd = preflight_host(dry)
    preflight_state()
    say("This one command installs mev-runner v1.0.0 with the Retsina MEV module v1.0.1 for the first\n"
        "time. Installation, activation and validator configuration are three separate things. It\n"
        "installs, it activates only if you approve that at the end, and it leaves the validator alone.\n"
        "It asks for no key and no address.\n")
    a = questions()
    a.systemd = systemd
    summary(a, dry)
    if answer("Type yes to continue?") != "yes":
        raise Fail("Not approved. Nothing was changed.")
    if not dry:
        check_masked(a.paths)
    with tempfile.TemporaryDirectory(prefix="mev-runner-install-") as tmp:
        files = build(tmp, a)
        if dry:
            say("\nThe dry run passed. The archive, the module and the templates have the pinned digests,\n"
                "the runner builds and the files render. Nothing was installed and sudo was not used.")
            return
        done = []
        try:
            uid, blockers = apply(a, files, done)
        except BaseException as e:
            raise Fail((str(e) or "Interrupted.") + partial(done))
    report(uid, a)
    activate(blockers)


def main(argv=None):
    parser = argparse.ArgumentParser(description="First installation of mev-runner with the Retsina MEV module.")
    parser.add_argument("--dry-run", action="store_true",
                        help="check, download, build and render without sudo and without installing")
    args = parser.parse_args(argv)
    try:
        install(args.dry_run)
    except (Fail, OSError) as e:
        print(f"\ninstall.py stopped. {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\ninstall.py stopped. Interrupted.", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
