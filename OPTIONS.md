# mev-runner v1.0.0 with the Retsina MEV module v1.0.0, full guide and options

This page is the advanced reference. The short path is [INSTALL.md](INSTALL.md).
Start there on a host that already runs a Rino `v4.5.2` validator.

From "The full guide" on, this page is the guide of the first-install archive
of the
[`v1.0.0` release](https://github.com/RetsinaSoftware/mev-runner/releases/tag/v1.0.0),
updated online with clarifications for both forks. The archive is unchanged,
byte for byte, and holds the original guide as `INSTALL.md`.
This page also covers the validator build and its replacement with a backup.
"This archive" below means that unchanged `v1.0.0` archive, and "this guide"
means this updated page.

On a host that already runs the Rino `v4.5.2` build of either fork, skip the
validator build of section 3 and the binary replacement of section 5. The
runner build, the options and the restart are still needed. A stock upstream
validator with the same version number is not that build, so skip nothing
there.

| Topic | Section |
| --- | --- |
| Host checks and build packages | [Requirements of the host](#requirements-of-the-host) |
| Download and digests | [1](#1-download-and-check) |
| Existing validator, build | [2](#2-look-at-the-existing-validator), [3](#3-build-the-validator-and-the-runner) |
| Recommended permission audit for the short path | [Security verification](#security-verification) |
| Optional limits for larger accounts, CPUs of the module | [Optional tuning](#optional-tuning) |
| Runner account, socket directory, separation checks | [4](#4-runner-account-and-socket-directory) |
| Validator binary with backup, XDP capabilities, options, restart, rollback | [5](#5-install-the-validator-and-restart-it) |
| Runner and module files, offline load check | [6](#6-install-the-runner-and-the-module), [Check that the module loads](#check-that-the-module-loads) |
| Settings file and `arb.json` | [7](#7-settings) |
| Service unit, sandbox, SELinux | [8](#8-service-unit) |
| Start, verify, monitoring, troubleshooting | [9](#9-start-and-verify), [10](#10-monitoring), [11](#11-troubleshooting) |
| Module update and rollback | [12](#12-update-the-module), [13](#13-roll-back-the-module) |
| Runner update and rollback, back out | [14](#14-update-or-roll-back-the-runner), [15](#15-back-out) |

| Setting | Where it is set | Reference |
| --- | --- | --- |
| `--mev-socket`, `--mev-runner-uid` | the validator's arguments | [section 5](#5-install-the-validator-and-restart-it), [Validator options](docs/mev/OPERATOR.md#validator-options) |
| `--mev-max-account-bytes`, `--mev-max-record-bytes`, `--mev-max-commit-call-bytes` | the validator's arguments, optional | [Larger accounts](#larger-accounts), [Validator options](docs/mev/OPERATOR.md#validator-options) |
| `engine_cpu_core`, `scan_replica_cpu_core` | `/etc/mev-runner/arb.json`, set by the installer, optional by hand | [Module CPUs](#module-cpus) |
| `--mev-inject`, `--mev-gate-*` | unused in this setup | [Validator options](docs/mev/OPERATOR.md#validator-options) |
| `--xdp-zero-copy`, `--no-xdp` and file capabilities | the validator's arguments and binary | [section 5](#5-install-the-validator-and-restart-it) |
| `MEV_SOCKET`, `MEV_MODULE`, `MEV_MODULE_SHA256`, `MEV_WALLET`, `MEV_CONFIG`, `MEV_RPC` | `/etc/mev-runner/mev-runner.env` | [section 7](#7-settings) |
| `MEV_RUNNER_ARGS`, for example `--cpu` | `/etc/mev-runner/mev-runner.env` | [Runner options](docs/mev/OPERATOR.md#runner-options) |
| Module configuration | `/etc/mev-runner/arb.json` | [section 7](#7-settings) |
| `After=`, `AllowedCPUs=`, `MemoryMax=`, `InaccessiblePaths=` | `/etc/systemd/system/mev-runner.service` | [section 8](#8-service-unit), [Run it as a service](docs/mev/OPERATOR.md#run-it-as-a-service) |
| Session status and detach | the validator | [Status and detach](docs/mev/OPERATOR.md#status-and-detach) |

## Security verification

This audit belongs to the short path of [INSTALL.md](INSTALL.md), not to the
archive's guide. It is recommended before the first start of the service. It
is required before a direct run of the runner outside systemd, such as
[Check that the module loads](#check-that-the-module-loads), which has no
sandbox. In both cases Unix permissions must still keep the ledger and the
keys private.

Use Bash, in any shell after step 2. Set the validator's unit and the value of
its `--ledger` argument.

```bash
VALIDATOR_UNIT=agave-validator.service LEDGER=/mnt/ledger
```

Each check must print `ok`. Anything else prints `FAIL` or an error, also for
a mistyped name or path or a failed `sudo`. The group check covers only the
validator's primary group.

```bash
VALIDATOR_USER="$(systemctl show "${VALIDATOR_UNIT:?}" -p User --value)" && RUNNER_UID="$(id -u mev-runner)" && VALIDATOR_UID="$(id -u "${VALIDATOR_USER:?the validator unit sets no User=}")" && [ "$RUNNER_UID" != 0 ] && [ "$RUNNER_UID" != "$VALIDATOR_UID" ] && echo "ok: runner uid $RUNNER_UID" || echo "FAIL: an account was not found, or the runner has no uid of its own"
VALIDATOR_GID="$(id -g "${VALIDATOR_USER:?}")" && RUNNER_GIDS="$(id -G mev-runner)" && [[ " $RUNNER_GIDS " != *" $VALIDATOR_GID "* ]] && echo "ok: groups" || echo "FAIL: mev-runner is in the validator's group, or an account was not found"
sudo test -d "${LEDGER:?}" && sudo -u mev-runner test ! -r "$LEDGER" && sudo -u mev-runner test ! -x "$LEDGER" && echo "ok: ledger" || echo "FAIL: the ledger is missing, or mev-runner can read or enter it"
```

Repeat the key check for every validator key file, with `KEY` set to its
path. It never reads the file's content.

```bash
KEY=/path/to/validator-keypair.json
sudo test -f "${KEY:?}" && sudo -u mev-runner test ! -r "$KEY" && echo "ok: key not readable" || echo "FAIL: $KEY is missing, or mev-runner can read it"
```

At a `FAIL`, do not start the runner. With a correct path and a working
`sudo`, a `FAIL` for the ledger or a key means that its permissions let other
accounts in. Give them and their directories to the validator's account with
no access for others, for example mode 0700 for a directory and 0600 for a key
file, then run the checks again. The `InaccessiblePaths=` lines of the service
unit are a second barrier and do not replace this one.

## Optional tuning

Both parts are optional, and the installation works without them. The
larger limits are recommended, and `install.py` sets the module CPUs itself.

### Larger accounts

The module logs `validator account limit appears to be 65536 bytes` when an
account holds more data than the validator copies into the feed, for example
131097 bytes. The validator has three optional limits for this, described in
[Validator options](docs/mev/OPERATOR.md#validator-options).

| Option | Value | Meaning |
| --- | --- | --- |
| `--mev-max-account-bytes` | `1048576` | data copied per account, up to 1 MiB |
| `--mev-max-record-bytes` | `2097152` | size of one record, up to 2 MiB. The default feed ring of 16 MiB holds it |
| `--mev-max-commit-call-bytes` | `4194304` | budget of one commit call, 4 MiB |

These are the recommended values. `install.py` prints them, apart from the
two required options and together with the check below. It prints them once
in the plan of a dry run, and once after an installation. It adds nothing to
the validator.

- The first limit applies to the data of each account. An account with more
  data than that is still truncated, and the
  record and call budgets can still limit several large writes together. The
  message can therefore still appear.
- Higher limits cost the validator and the runner more memory and more work.
  Watch `MemoryCurrent` of section 10 against `MemoryMax=`.

Check first that the installed validator has the three options, on
`rino-jito` and on `rino-agave` alike. Use the path of your binary. The
command prints all three names. A validator that does not know an option
does not start with it.

```bash
agave-validator --help | grep -E -- '--mev-max-(account|record|commit-call)-bytes'
```

Add them after the two required options, in the same file. Here 987 again
stands for the user id of `mev-runner`.

```text
--mev-socket /run/mev/validator.sock --mev-runner-uid 987 --mev-max-account-bytes 1048576 --mev-max-record-bytes 2097152 --mev-max-commit-call-bytes 4194304
```

Every rule of section 5 still applies. Keep all other arguments, add no
`--mev-inject` and no `--mev-gate-*` option, and on `rino-jito` leave
`--bam-url` and `--bam-direct` out.

On a first install, add the three options in the same edit as the two
required ones and continue in [INSTALL.md](INSTALL.md). The runner is
started there.

With a runner that is already installed, do the following in a restart
window.

1. Stop the runner with `sudo systemctl stop mev-runner`.
2. Edit the validator's arguments. Run `sudo systemctl daemon-reload` if a
   unit file changed.
3. Restart the validator by your own procedure.
4. Wait until the socket and RPC checks of **Verify** in section 5 pass. Its
   second command prints the two required options and the three limits.
5. Start the runner with `sudo systemctl start mev-runner`, then
   [check the current run](#check-the-current-run).

To undo this, follow the same five steps and remove the three options in
step 2. Keep the two required ones.

### Module CPUs

The runner's `--cpu` pins the feed thread. Two threads of the module take
their CPUs from `/etc/mev-runner/arb.json`, with `engine_cpu_core` 1 and
`scan_replica_cpu_core` 2 as defaults. All three values are logical CPU
numbers of the operating system from 0 to 1023. For a CPU outside
`AllowedCPUs=` the module logs `ignoring cpu core` with
`outside process allowed CPU affinity mask`. This is the same on `rino-jito`
and on `rino-agave`.

**With the installer.** `install.py` sets all three from the CPU list you
give it and needs no further step.

- The whole list becomes `AllowedCPUs=`.
- A CPU from 0 to 1023 is eligible for a pin. The first CPU of the list
  goes to `--cpu` and must be eligible, so the installer refuses a list
  that starts above 1023.
- The next two eligible CPUs go to `engine_cpu_core` and
  `scan_replica_cpu_core`. The list `14-15,30-31` gives 14, 15 and 30.
- A later CPU above 1023 stays in `AllowedCPUs=` and is only skipped for
  these pins.
- The order of the eligible CPUs in your list decides, and the installer
  reads no CPU topology. To keep two threads off the two hyperthreads of
  one core, order the list yourself.
- With two eligible CPUs the feed thread is pinned to the first, and both
  module threads share the second. With one, all three threads share it.
  Sharing works, but the threads then compete for the CPU, so give three
  eligible CPUs if you can.
- The plan shows every assignment before you approve it, in a dry run too.

**By hand.** The manual installation leaves `arb.json` as shipped, without
CPU fields. The shipped `--cpu 2` and the default `scan_replica_cpu_core` 2
then share one CPU. Separate pins need three logical CPUs in `AllowedCPUs=`,
one for the feed and one for each field. With fewer, let the threads share
CPUs or skip this tuning. To add CPUs, first reserve ones that the validator
and other services do not use, then add them to `AllowedCPUs=`, run
`sudo systemctl daemon-reload` and restart the runner. The rest of this part
is for the manual installation and for a later change.

With `AllowedCPUs=2-5` and `--cpu 2`, for example, the shipped file with
both fields added reads as below. The installer writes the same file for the
list `2-5`.

```json
{
  "humidifi_jupiter_metadata_refresh_enabled": false,
  "scorch_jupiter_metadata_refresh_enabled": false,
  "engine_cpu_core": 3,
  "scan_replica_cpu_core": 4
}
```

The file exists after step 4 of INSTALL.md or after the installer has run.
After the installer it already has both CPU fields. Read these rules before
you edit it.

- Keep every setting that is already in the file, the two metadata settings
  with `false` included.
- If a CPU field is already there, change its value in place. Add a field
  only if it is missing. A repeated key passes the syntax check below, so
  look for one yourself.
- The first command makes a backup and stops if a backup already exists.
  Keep that earlier backup under another name before you run it again.

```bash
sudo test ! -e /etc/mev-runner/arb.json.before-cpus && sudo test ! -L /etc/mev-runner/arb.json.before-cpus &&
    sudo cp -p -- /etc/mev-runner/arb.json /etc/mev-runner/arb.json.before-cpus &&
    sudoedit /etc/mev-runner/arb.json
```

Then check the JSON syntax, the owner and the mode. The last line prints
`ok` only for valid JSON with `root mev-runner 640`.

```bash
sudo cat /etc/mev-runner/arb.json | python3 -I -m json.tool > /dev/null &&
    [ "$(sudo stat -c '%U %G %a' /etc/mev-runner/arb.json)" = 'root mev-runner 640' ] &&
    echo ok
```

On a first install, continue in [INSTALL.md](INSTALL.md), and step 6 starts
the runner. If the runner is already running, restart only the runner. The
validator is not restarted.

```bash
sudo systemctl restart mev-runner
```

Then [check the current run](#check-the-current-run). If you also edit the
runner's unit, run `sudo systemctl daemon-reload` before the restart, and
again when you undo that edit.

To undo the change, restore the backup. Then restart the runner if it is
running.

```bash
sudo test -s /etc/mev-runner/arb.json.before-cpus &&
    sudo install -o root -g mev-runner -m 0640 -- /etc/mev-runner/arb.json.before-cpus /etc/mev-runner/arb.json
```

### Check the current run

This reads the journal of the runner's current start only, so lines from
before the last restart do not appear. Run it about a minute after the start.

```bash
RUN_ID="$(systemctl show mev-runner --value -p InvocationID)" && [ -n "$RUN_ID" ] &&
    sudo journalctl _SYSTEMD_INVOCATION_ID="$RUN_ID" --no-pager |
    grep -E 'engine thread pinned to core|scan replica thread pinned to core|ignoring cpu core|outside process allowed CPU affinity mask|validator account limit appears to be|mev-runner stats:'
```

- A `mev-runner stats:` line appears every 10 s.
- If the CPU fields are set, by the installer or by you,
  `engine thread pinned to core` and
  `scan replica thread pinned to core` each appear with the CPU of the field,
  and no line has `ignoring cpu core` or
  `outside process allowed CPU affinity mask`.
- If you added the three limits, a `validator account limit appears to be`
  line means that an account still held more data than a limit. After
  comparable writes, look for `truncated` in the validator's `mev-feed` log
  entries. This counts truncated records separately from the runner's
  `dropped` counter. See [METRICS.md](docs/mev/METRICS.md) for an overview
  of feed metrics.

Then go through the checklist of section 9.

## The full guide

This archive is everything a first installation needs besides the validator.
It holds the source of the runner, the module as a binary, a service unit and
example settings. You download one file and check one digest. No module file
is downloaded separately.

The setup of this guide gives the module no key. The service starts it with
sending switched off, and nothing in this guide asks for a key file.

| In this archive | What it is |
| --- | --- |
| `mev-runner/` | source of [mev-runner](https://github.com/RetsinaSoftware/mev-runner/releases/tag/v1.0.0) `v1.0.0`, unchanged, with its own [README](https://github.com/RetsinaSoftware/mev-runner/blob/v1.0.0/README.md), here `mev-runner/README.md` |
| `module/libretsina_mev_module-v1.0.0-x86_64-linux-gnu.so` | the Retsina MEV module `v1.0.0`, a binary |
| `module/SHA256SUMS` | the SHA-256 of that file |
| `systemd/mev-runner.service` | the service unit for the runner |
| `config/mev-runner.env` | the settings file of that unit |
| `config/arb.json` | the module's configuration file for a first start |

| | |
| --- | --- |
| Runner | `mev-runner` `v1.0.0`, module ABI `1.2`, Rust `1.99.1` |
| Module | `v1.0.0`, module ABI `1.1`, a version of its own that does not follow the runner's |
| Validator, Jito line | [rino-jito](https://github.com/RetsinaSoftware/rino-jito/tree/v4.5.2) `v4.5.2` |
| Validator, Agave line | [rino-agave](https://github.com/RetsinaSoftware/rino-agave/tree/v4.5.2) `v4.5.2` |
| Control protocol of both validators and the runner | `1.6` |

## Licenses

The directory `mev-runner/` is open source under the license in
`mev-runner/LICENSE`. The module in `module/` is proprietary and is
distributed as a binary only. That license does not cover it. Its terms of use
are provided separately by its publisher, and nothing in this archive grants a
license for it.

## Before you start

- **Load only a module you trust.** A module sees every record of the feed
  that it subscribes to. That can include transactions executed as leader
  before the block is public. It can also reach whatever the runner's account
  can reach. This is why the runner gets an account of its own that cannot
  read the ledger or any validator key.
- **Nothing here changes your validator's identity, vote account, cluster,
  ledger, account or service.** You add two options, and you replace the
  validator binary only if it is not the Rino `v4.5.2` build yet. Every other
  argument stays as it is, except the BAM flags of `rino-jito` below.
- **On `rino-jito` the feed and BAM exclude each other.** A validator
  started with `--mev-socket` refuses a nonempty `--bam-url`, and
  `--bam-direct` fails without one. Remove both if present. Do not set a BAM
  URL at runtime while the feed is on. `rino-agave` has neither flag.
- **The validator already has an RPC on the loopback interface.** The module
  reads programs from the validator's own RPC at `127.0.0.1`. Before you
  begin, the validator must already answer `getVersion` and `getAccountInfo`
  there. This guide assumes port 8899. Do not open the RPC to other hosts for
  this setup. With sending off, as here, the module submits no transactions
  through it.
- **The validator is restarted once**, in section 5, in a restart window and
  by your own procedure.
- **What was checked.** The module was started without keys, as in this
  guide, on an isolated host with a synthetic feed. Nothing about the
  resources of a production validator follows from that. The memory limit and
  the CPU list of the service unit are illustrations that you must tailor.
- **Never print a key.** No command here reads the content of a key file, and
  none should be added.

### Requirements of the host

The module needs x86-64-v2 Linux with glibc 2.34 or later and libgcc_s.so.1, for example Ubuntu 22.04 or later. The C++ runtime libstdc++ is linked statically into the module and is not needed on the host. The service unit needs systemd 247 or
later and cgroup v2. Check them before you build anything.

```bash
ldd --version | head -n 1
/lib64/ld-linux-x86-64.so.2 --help | grep x86-64-v2
ls /lib/x86_64-linux-gnu/libgcc_s.so.1
systemctl --version | head -n 1
stat -fc %T /sys/fs/cgroup
```

The first line shows glibc 2.34 or later. The second shows `x86-64-v2` as
supported. The third prints the path of the library. The last prints
`cgroup2fs`. On a distribution with other library paths, use its paths.

The build packages are those of the validator. On Ubuntu and Debian they are
installed like this.

```bash
sudo apt-get update
sudo apt-get install libssl-dev libudev-dev pkg-config zlib1g-dev llvm clang cmake make libprotobuf-dev protobuf-compiler libclang-dev
```

For other distributions and for all details see the `INSTALL.md` of your fork
at its tag, for
[rino-jito](https://github.com/RetsinaSoftware/rino-jito/blob/v4.5.2/INSTALL.md) or for
[rino-agave](https://github.com/RetsinaSoftware/rino-agave/blob/v4.5.2/INSTALL.md). Rust comes from
[rustup](https://rustup.rs). The toolchain `1.99.1` is pinned in each
tree and is installed on first use.

## 1. Download and check

The archive is an asset of the release `v1.0.0` of
[mev-runner](https://github.com/RetsinaSoftware/mev-runner/releases/tag/v1.0.0), and that page
states its SHA-256. Read the digest on the page and set `BUNDLE_SHA256` to
it. Do not take it from a file that came with the archive.

```bash
curl -fLO https://github.com/RetsinaSoftware/mev-runner/releases/download/v1.0.0/mev-runner-v1.0.0-with-module-v1.0.0-x86_64-linux-gnu.tar.gz
echo "${BUNDLE_SHA256:?set it to the published digest of the archive}  mev-runner-v1.0.0-with-module-v1.0.0-x86_64-linux-gnu.tar.gz" | sha256sum --check --strict &&
    tar -xzf mev-runner-v1.0.0-with-module-v1.0.0-x86_64-linux-gnu.tar.gz &&
    cd mev-runner-v1.0.0-with-module-v1.0.0-x86_64-linux-gnu &&
    (cd module && sha256sum --check --strict SHA256SUMS)
```

Both checks must print `OK`. The digest of the archive covers the module, so
the module needs no download and no digest of its own for this installation.

The links of this guide to the runner's pages go to the tag `v1.0.0`
on GitHub. The same files are in this archive under `mev-runner/`.

All later commands are run in the directory `mev-runner-v1.0.0-with-module-v1.0.0-x86_64-linux-gnu`, in one shell,
unless a step says otherwise.

## 2. Look at the existing validator

Set these four values for your host. The lines below are an example for
either fork. Use the real name of your unit.

```bash
export VALIDATOR_UNIT=agave-validator.service
systemctl show "${VALIDATOR_UNIT:?}" -p User -p Group -p FragmentPath -p ExecStart --no-pager
export VALIDATOR_USER=solana
export VALIDATOR_BIN=/usr/local/bin/agave-validator
export LEDGER=/mnt/ledger
```

- `VALIDATOR_USER` is the `User=` that `systemctl show` prints.
- `VALIDATOR_BIN` is the real path of the installed `agave-validator`, and
  `LEDGER` is the value of its `--ledger` argument. If `ExecStart` runs a
  start script, read them in that script.
- If `VALIDATOR_BIN` is a symbolic link into a release directory, keep your
  own release layout in section 5 and install the new binary the way that
  layout expects.

Check what you set, and note the file capabilities of the binary.

```bash
sudo test -x "${VALIDATOR_BIN:?}" && sudo test -d "${LEDGER:?}" && id -u "${VALIDATOR_USER:?}"
"$VALIDATOR_BIN" --version
getcap "$VALIDATOR_BIN"
```

## 3. Build the validator and the runner

If the Rino `v4.5.2` build of your fork is already installed and running, skip the
two validator builds and go on at the runner build below.

Build the fork you already run, at the tag of the table above, on the kind of
host that will run it. For the Jito line.

```bash
git clone --depth 1 --branch v4.5.2 https://github.com/RetsinaSoftware/rino-jito.git ../rino-jito
(cd ../rino-jito && ./cargo build --release --locked -p agave-validator)
export NEW_BIN="$PWD/../rino-jito/target/release/agave-validator"
```

For the Agave line.

```bash
git clone --depth 1 --branch v4.5.2 https://github.com/RetsinaSoftware/rino-agave.git ../rino-agave
(cd ../rino-agave && ./cargo build --release --locked -p agave-validator)
export NEW_BIN="$PWD/../rino-agave/target/release/agave-validator"
```

Then the runner, which is released as source only.

```bash
(cd mev-runner && cargo build --release --locked -p mev-runner)
mev-runner/target/release/mev-runner --help | head -n 3
```

If you built a validator above, check it as well.

```bash
"${NEW_BIN:?}" --version
```

The validator reports version `4.5.2`. Nothing is installed
yet.

## 4. Runner account and socket directory

Create an account that cannot log in, and a group that may enter the socket
directory.

```bash
sudo groupadd --system mevfeed
sudo useradd --system --user-group --no-create-home --shell /usr/sbin/nologin mev-runner
echo "d /run/mev 0750 ${VALIDATOR_USER:?} mevfeed -" | sudo tee /etc/tmpfiles.d/mev.conf
sudo systemd-tmpfiles --create /etc/tmpfiles.d/mev.conf
```

The directory `/run/mev` belongs to the validator's account, and only the
group `mevfeed` may enter it. The service unit gives the runner that group.
Do not add any account to it.

Now check the separation. Every line must print `ok`. A line prints `ok` only
if the path exists and the runner's account is in fact denied. Anything else,
a mistyped path included, prints `FAIL`. Stop at the first `FAIL` and correct
it before you go on.

```bash
RUNNER_UID="$(id -u mev-runner)" && VALIDATOR_UID="$(id -u "${VALIDATOR_USER:?}")"
[ -n "$RUNNER_UID" ] && [ -n "$VALIDATOR_UID" ] && [ "$RUNNER_UID" != 0 ] && [ "$RUNNER_UID" != "$VALIDATOR_UID" ] && echo "ok: runner uid $RUNNER_UID" || echo "FAIL: the runner needs a uid of its own"
RUNNER_GROUPS="$(id -nG mev-runner)" && VALIDATOR_GROUP="$(id -gn "$VALIDATOR_USER")" && [ -n "$RUNNER_GROUPS" ] && [ -n "$VALIDATOR_GROUP" ] && ! grep -qw -- "$VALIDATOR_GROUP" <<< "$RUNNER_GROUPS" && echo "ok: groups" || echo "FAIL: mev-runner is in the validator's group, or a name was not found"
sudo test -d "${LEDGER:?}" && sudo -u mev-runner test ! -r "$LEDGER" && sudo -u mev-runner test ! -x "$LEDGER" && echo "ok: ledger" || echo "FAIL: the ledger is missing, or mev-runner can read or enter it"
```

Repeat this for every validator key file, with `KEY` set to its path. The
command tests the file and never reads it.

```bash
sudo test -f "${KEY:?set it to the path of a key file}" && sudo -u mev-runner test ! -r "$KEY" && echo "ok: key not readable" || echo "FAIL: $KEY is missing, or mev-runner can read it"
```

A `FAIL` for the ledger or a key, with a correct path, means that its Unix
permissions let other accounts in. The ledger, every key file and their directories should belong
to the validator's account and give no access to others, for example mode
0700 for a directory and 0600 for a key file. Correct that by your own
procedure before the service is enabled. The service unit adds a second
barrier in section 8, and does not replace this one.

## 5. Install the validator and restart it

With the Rino `v4.5.2` build already installed, skip **Back up and install**
and **XDP** and go on at **Options**. XDP then stays as the validator has it.

**Back up and install.** The new binary is written beside the old one and then
renamed over it, so the installed path never holds half a file. Owner and
group stay what they are. The commands stop if the new binary is missing or
empty, or if a backup or a half-installed file is already there.

```bash
test -s "${NEW_BIN:?}" && sudo test -s "${VALIDATOR_BIN:?}" &&
    sudo test ! -e "$VALIDATOR_BIN.previous" && sudo test ! -e "$VALIDATOR_BIN.new" &&
    sudo cp -p -- "$VALIDATOR_BIN" "$VALIDATOR_BIN.previous" &&
    sudo install -o "$(stat -c %U "$VALIDATOR_BIN")" -g "$(stat -c %G "$VALIDATOR_BIN")" -m 0755 -- "$NEW_BIN" "$VALIDATOR_BIN.new"
```

An existing `.previous` is the backup of an earlier update. Keep it under
another name before you run this again, and do not overwrite it.

**XDP.** On Linux both forks send with XDP in copy mode by default, as
upstream `v4.5.2` does. That needs file capabilities, and they belong
to the file, so a new binary has none. Grant them to the new file before the
rename. Use the line that matches what `getcap` printed in section 2.

```bash
sudo setcap 'cap_net_admin,cap_net_raw+eip' "$VALIDATOR_BIN.new"
```

With `--xdp-zero-copy` in your arguments, grant these instead.

```bash
sudo setcap 'cap_net_admin,cap_net_raw,cap_bpf,cap_perfmon+eip' "$VALIDATOR_BIN.new"
```

A validator started with `--no-xdp` sends over UDP and needs neither. Then
put the binary in place. The running validator keeps the old file until it is
restarted.

```bash
getcap "$VALIDATOR_BIN.new"
sudo test -s "$VALIDATOR_BIN.new" && sudo mv -T -- "$VALIDATOR_BIN.new" "$VALIDATOR_BIN"
```

**Options.** Add these two options to the validator's existing arguments, in
the file where they are today, which is the unit or the start script that
section 2 showed. Here 987 stands for the runner uid that section 4 printed.
Write that number.

```text
--mev-socket /run/mev/validator.sock --mev-runner-uid 987
```

- Do not rewrite the command line. Keep the identity, the vote account, the
  entrypoints, the ledger and every other argument exactly as they are,
  apart from the BAM flags of `rino-jito` below.
- The validator accepts a runner of that numeric user id and of no other.
- Do not add `--mev-inject` or any `--mev-gate-*` option. This setup does not
  use them and they stay off.
- On `rino-jito`, remove `--bam-url` and `--bam-direct` if present, and note
  them for a later rollback. The validator refuses to start with the feed and
  a BAM URL, and `--bam-direct` fails without a URL. Do not set a BAM URL at
  runtime while the feed is on. `rino-agave` has neither flag.
- The validator's own RPC must listen on the loopback interface and answer
  `getVersion` and `getAccountInfo`, since the
  module reads programs from it. This guide assumes port 8899. It is the RPC
  that "Before you start" requires. Do not add a public RPC address for it.
- If the validator's unit restricts the file system, it must still be able to
  write `/run/mev`.
- Optional limits are in [Larger accounts](#larger-accounts).

If you changed a unit file, reload systemd before the unit is used again.
That does not restart anything.

```bash
sudo systemctl daemon-reload
```

**Restart.** Restart the validator in a restart window, by your own
maintenance procedure. On a node with a standby, follow your failover
procedure first.

The command below is an example for one setup only. Use it only if your
service manager is configured to start the validator again after a clean
exit, and only as a step of your maintenance procedure. It asks the running
validator to exit in a restart window. Without that configuration the
validator stays down.

```bash
sudo -u "$VALIDATOR_USER" "$VALIDATOR_BIN" --ledger "$LEDGER" exit
```

**Verify.** After startup replay, check the process, the log, the socket and
the RPC.

```bash
systemctl is-active "$VALIDATOR_UNIT"
tr '\0' '\n' < "/proc/$(systemctl show "$VALIDATOR_UNIT" -p MainPID --value)/cmdline" | grep -A1 -e '^--mev-'
sudo journalctl -u "$VALIDATOR_UNIT" --since -30min | grep -c 'mev: accepting runners'
sudo test -S /run/mev/validator.sock && sudo stat -c '%U %G %a %n' /run/mev /run/mev/validator.sock
curl -s -X POST -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"getVersion"}' http://127.0.0.1:8899
curl -s -X POST -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"getAccountInfo","params":["11111111111111111111111111111111",{"encoding":"base64"}]}' http://127.0.0.1:8899
```

- The second command prints the two required options with their values, and
  any optional limits you added. If the unit
  starts the validator through a script, look at the validator's own process
  instead.
- The count of the log line is at least 1. If your validator logs to a file,
  search that file for `mev: accepting runners`.
- `/run/mev` shows your validator's account, `mevfeed` and `750`.
- The RPC answers `getVersion` with `4.5.2`.
- `getAccountInfo` reads the system program and answers with a
  `result.value` that is not `null`.

**Roll back the validator.** Put the previous binary back the same way, with
the capabilities it had, remove the two options, the three limits from
[Larger accounts](#larger-accounts) if added and any other feed setting you
added, run `sudo systemctl daemon-reload` if a unit file changed, and
restart in a window.

```bash
sudo test -s "${VALIDATOR_BIN:?}.previous" && sudo test ! -e "$VALIDATOR_BIN.new" &&
    sudo cp -p -- "$VALIDATOR_BIN.previous" "$VALIDATOR_BIN.new" &&
    sudo setcap 'cap_net_admin,cap_net_raw+eip' "$VALIDATOR_BIN.new" &&
    sudo mv -T -- "$VALIDATOR_BIN.new" "$VALIDATOR_BIN"
```

Leave the `setcap` line out, or use the zero-copy line, as in the
installation above. If the binary was never replaced, skip these commands
and only change the arguments.

On `rino-jito`, to return to BAM, restore only the BAM settings that were
used before. That is the earlier `--bam-url`, and `--bam-direct` with it
only if it was used before. Do it in the same edit that removes the two
options. Run `sudo systemctl daemon-reload` if a unit file changed. The
restart of this rollback is then the only one.

## 6. Install the runner and the module

Everything is installed where only root can write. The module keeps its
version in its file name. The digest is read from the archive that you
checked in section 1, and the module is checked against it before anything is
installed and again afterwards.

```bash
export MODULE_SHA256="$(awk 'NR == 1 { print $1 }' module/SHA256SUMS)"
test -s module/libretsina_mev_module-v1.0.0-x86_64-linux-gnu.so && test -s mev-runner/target/release/mev-runner &&
    echo "${MODULE_SHA256:?no digest was read}  module/libretsina_mev_module-v1.0.0-x86_64-linux-gnu.so" | sha256sum --check --strict &&
    sudo test ! -e /opt/mev/bin/mev-runner && sudo test ! -e /opt/mev/lib/libretsina_mev_module-v1.0.0-x86_64-linux-gnu.so &&
    sudo install -d -o root -g root -m 0755 /opt/mev /opt/mev/bin /opt/mev/lib /etc/mev-runner &&
    sudo install -o root -g root -m 0755 -- mev-runner/target/release/mev-runner /opt/mev/bin/mev-runner &&
    sudo install -o root -g root -m 0644 -- module/libretsina_mev_module-v1.0.0-x86_64-linux-gnu.so /opt/mev/lib/libretsina_mev_module-v1.0.0-x86_64-linux-gnu.so &&
    echo "$MODULE_SHA256  /opt/mev/lib/libretsina_mev_module-v1.0.0-x86_64-linux-gnu.so" | sha256sum --check --strict &&
    echo "$MODULE_SHA256"
```

Both checks print `OK`, and the last line prints the digest for section 7.
The commands stop if a file to install is missing or empty, or if the runner
or this module file is already installed. In that case an earlier attempt got
that far. Do not overwrite anything. Check the installed module with the
second `sha256sum` line and go on. Never compute the digest from the
installed file, and never write to a module file in place.

### Check that the module loads

Run the installed runner once as its own account, with a socket path that
cannot exist. This contacts no validator and uses no key.

```bash
sudo -u mev-runner /opt/mev/bin/mev-runner --socket /dev/null/mev.sock --module /opt/mev/lib/libretsina_mev_module-v1.0.0-x86_64-linux-gnu.so --module-sha256 "${MODULE_SHA256:?no digest was read}" --set live_send=0 --set inject_enabled=0
echo "exit code $?"
```

- A line with `loaded module`, `module ABI 1.1, runner ABI 1.2`
  and `module_version="1.0.0"` shows that the file loads on this host.
- Then the runner reports that it cannot connect to `/dev/null/mev.sock` and
  ends with exit code 2. That is the expected result.
- Exit code 4 is a failure. The module was not loaded, and the line before it
  names the cause. Do not go on before it is corrected.

This check does not attach to a validator. The start in section 9 is still
needed.

## 7. Settings

```bash
sudo install -o root -g root -m 0600 -- config/mev-runner.env /etc/mev-runner/mev-runner.env
sudo install -o root -g mev-runner -m 0640 -- config/arb.json /etc/mev-runner/arb.json
sudoedit /etc/mev-runner/mev-runner.env
```

Set these two lines. Leave the others unless your paths or port differ.

| Line | Value |
| --- | --- |
| `MEV_MODULE_SHA256=` | the digest that section 6 printed |
| `MEV_WALLET=` | your public planning address in base58, the address the module plans for. Not a private key |

- `MEV_MODULE` and `MEV_MODULE_SHA256` are a pair. The runner loads the file
  only if it has that digest. With an empty digest nothing is loaded.
- `MEV_WALLET` is the operator's public planning address. It is an address
  only, never a private key. No key file is used anywhere in this setup. Do
  not copy one to this host for the runner, and do not put a path of one into
  the settings file.
- The settings file belongs to root with mode 0600. Only root can change what
  the runner loads.
- `config/arb.json` switches off the module's two metadata refreshers, with
  `humidifi_jupiter_metadata_refresh_enabled` and
  `scorch_jupiter_metadata_refresh_enabled` set to `false`. Everything else
  is the module's built-in default. These settings disable quote metadata
  requests to `127.0.0.1:8080`. Replacing the file with the empty JSON object
  `{}` would re-enable one refresher. The file is meant for
  this first start without keys, to confirm that the installation works.
  Other configurations come from the module's publisher.
- The unit always passes `live_send=0` and `inject_enabled=0` to the module,
  after everything else. These are the module's settings for a start without
  a key and without sending, and the settings file cannot override them.
- Optional CPU fields are in [Module CPUs](#module-cpus).

## 8. Service unit

```bash
sudo install -o root -g root -m 0644 -- systemd/mev-runner.service /etc/systemd/system/mev-runner.service
sudoedit /etc/systemd/system/mev-runner.service
sudo systemctl daemon-reload
systemd-analyze verify /etc/systemd/system/mev-runner.service
```

Edit every line marked `TAILOR`. Run `sudo systemctl daemon-reload` again
after every later edit of the unit, before it is started or restarted.

| Line | Set it to |
| --- | --- |
| `After=` | the name of your validator's unit |
| `AllowedCPUs=` | CPUs the validator does not use. `--cpu` in the settings file must name one of them. The shipped list is an illustration, not a sizing |
| `MemoryMax=` | what the module needs on your host. The shipped `8G` is an illustration, not a sizing. Measure it |
| `InaccessiblePaths=` | the real path of the ledger, and of every directory that holds a validator key. Add one line for each |

What the unit does to the runner's view of the host.

| Path | Inside the service |
| --- | --- |
| the ledger and the key directories of `InaccessiblePaths=` | cannot be opened at all, whatever their permissions are |
| `/home`, `/root` | inaccessible |
| `/tmp`, `/var/tmp` | private and empty, not the host's |
| everything else | read-only |
| `/var/lib/mev-runner`, `/run/mev-runner` | writable, created by systemd for the runner alone |

The unit also drops all capabilities and refuses new privileges. A path in
`InaccessiblePaths=` that does not exist stops the unit from starting. That
is intended, so that a wrong path cannot leave the ledger or a key directory
open by mistake.

On a host with SELinux in enforcing mode, give the installed files their
default labels.

```bash
sudo restorecon -Rv /opt/mev /etc/mev-runner /etc/systemd/system/mev-runner.service
```

## 9. Start and verify

Before the first start, check the installed files once more. They belong to
root, and the settings file has mode 600.

```bash
sudo stat -c '%U %G %a %n' /opt/mev/bin/mev-runner /opt/mev/lib/libretsina_mev_module-v1.0.0-x86_64-linux-gnu.so /etc/mev-runner/mev-runner.env /etc/mev-runner/arb.json
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now mev-runner
systemctl status mev-runner --no-pager
sudo journalctl -u mev-runner -n 50 --no-pager
```

Check each of these.

- [ ] The status is `active (running)` and stays so for a minute. While the
      validator replays, the runner exits with 2 and is started again every
      5 s. That is expected.
- [ ] The journal shows no error of the module, and then one stats line of
      the runner every 10 s.
- [ ] `mevStatus` on the validator shows `attached` as `true`. The command is
      in [Status and detach](https://github.com/RetsinaSoftware/mev-runner/blob/v1.0.0/docs/mev/OPERATOR.md#status-and-detach),
      here `mev-runner/docs/mev/OPERATOR.md`.
- [ ] The service runs as its own account and with sending off.

```bash
systemctl show mev-runner -p User
tr '\0' ' ' < "/proc/$(systemctl show mev-runner -p MainPID --value)/cmdline"
```

The first prints `User=mev-runner`. The second ends with
`--set live_send=0 --set inject_enabled=0` and names no key file.

- [ ] The checks of section 4 still print `ok` for the ledger and for every
      key file.

## 10. Monitoring

| What | Command |
| --- | --- |
| State and restarts | `systemctl show mev-runner -p ActiveState -p NRestarts -p MemoryCurrent` |
| Runner and module log | `sudo journalctl -u mev-runner -f` |
| Session as the validator sees it | `mevStatus`, as in section 9 |
| Module event log | `sudo ls -l /var/lib/mev-runner/` |

Watch for a restart count that grows, for `dropped` in the runner's stats line
and for the size of the event log. The metrics and log lines of the feed are
described in [METRICS.md](https://github.com/RetsinaSoftware/mev-runner/blob/v1.0.0/docs/mev/METRICS.md),
and all runner options, exit codes and detach reasons in
[OPERATOR.md](https://github.com/RetsinaSoftware/mev-runner/blob/v1.0.0/docs/mev/OPERATOR.md). Both
are in `mev-runner/docs/mev/` of this archive.

## 11. Troubleshooting

| Symptom | Likely cause and what to do |
| --- | --- |
| Runner exit 2, again every 5 s | The validator is down or replaying, or it refused the attach. Wait for `mev: accepting runners`. Then check that `--mev-runner-uid` is the number of `id -u mev-runner` and that `/run/mev` has mode 750 with the group `mevfeed` |
| Runner exit 3 | The validator's control protocol does not match the runner's, or the feed is larger than the runner accepts |
| Runner exit 4 | The module file does not have the digest of the settings file, a library of the requirements is missing, or the module refused its settings. The journal names the cause. An empty `MEV_WALLET` and an unreadable `arb.json` end this way |
| Runner exit 64 | `MEV_MODULE_SHA256` is empty, or `--cpu` names a CPU outside `AllowedCPUs=` |
| `status=226/NAMESPACE` | An `InaccessiblePaths=` line names a path that does not exist |
| `status=203/EXEC` | `/opt/mev/bin/mev-runner` is missing or not executable. With SELinux, run the `restorecon` command of section 8 and look at `sudo ausearch -m avc -ts recent` |
| `Result: oom-kill` | `MemoryMax=` is too low for the module on this host |
| Module logs `validator account limit appears to be 65536 bytes` | An account holds more data than the validator copies into the feed. See [Larger accounts](#larger-accounts) |
| Module logs `ignoring cpu core` with `outside process allowed CPU affinity mask` | A CPU field of `arb.json` names a CPU outside `AllowedCPUs=`. See [Module CPUs](#module-cpus) |
| Attached, then detached after a while | The validator's log names the reason. See "Detach reasons" in OPERATOR.md |

The unit does not restart the runner after 3, 4 or 64. Fix the cause, then run
`sudo systemctl restart mev-runner`.

## 12. Update the module

A later module version comes as one module file with its `SHA256SUMS`,
as a release of [retsina-mev-module](https://github.com/RetsinaSoftware/retsina-mev-module/releases). The release notes
name the runner the module needs. If that is the runner you have, nothing is rebuilt
and the validator is not restarted.

Put the new file into an empty directory and work there. Set `NEW` to its
file name and `NEW_SHA256` to the published digest. Both must be set by you.
The commands need bash. They stop if either value is missing, if `NEW` is not
a plain module file name of letters, digits, `_`, `.` and `-` that ends in
`.so`, if the file is missing or empty or does not have the digest, or if a
file of that name is already installed. Nothing is installed before the name
and the digest were checked.

```bash
MODULE_NAME='^[A-Za-z0-9_][A-Za-z0-9_.-]*\.so$'
[[ "${NEW:?set it to the file name of the new module}" =~ $MODULE_NAME ]] && test -s "./$NEW" &&
    echo "${NEW_SHA256:?set it to the published digest}  $NEW" | sha256sum --check --strict &&
    sudo test ! -e "/opt/mev/lib/$NEW" &&
    sudo install -o root -g root -m 0644 -- "./$NEW" "/opt/mev/lib/$NEW" &&
    echo "$NEW_SHA256  /opt/mev/lib/$NEW" | sha256sum --check --strict &&
    sudo test ! -e "/etc/mev-runner/mev-runner.env.before-$NEW" &&
    sudo cp -p -- /etc/mev-runner/mev-runner.env "/etc/mev-runner/mev-runner.env.before-$NEW"
```

If the commands stop because the file or the backup is already there, an
earlier attempt got that far. Do not delete anything. Check the installed
file with the second `sha256sum` line and go on from there.

```bash
sudoedit /etc/mev-runner/mev-runner.env
sudo systemctl restart mev-runner
```

In the editor change `MEV_MODULE` to `/opt/mev/lib/` with the new file name and
`MEV_MODULE_SHA256` to the new digest, both in one edit, and nothing else. The
restart leaves a short gap in the feed. Then run the checks of section 9
again.

Keep the previous module file in `/opt/mev/lib`. Each version has its own file
name, so an update never overwrites a file that a runner has loaded.

## 13. Roll back the module

The backup of the settings file still names the previous module file and its
digest. `NEW` is the file name of the update you take back. The name is
checked as in section 12 before it is used.

```bash
MODULE_NAME='^[A-Za-z0-9_][A-Za-z0-9_.-]*\.so$'
[[ "${NEW:?set it to the file name of the update}" =~ $MODULE_NAME ]] &&
    sudo test -s "/etc/mev-runner/mev-runner.env.before-$NEW" &&
    sudo install -o root -g root -m 0600 -- "/etc/mev-runner/mev-runner.env.before-$NEW" /etc/mev-runner/mev-runner.env &&
    sudo systemctl restart mev-runner
```

Run the checks of section 9 again. Remove an older module file only when no
settings file names it any more.

## 14. Update or roll back the runner

A later runner release is built from its own source, as in section 3. The
module and the settings stay. Set `NEW_RUNNER` to the path of the new
`mev-runner` binary.

```bash
test -s "${NEW_RUNNER:?set it to the new mev-runner binary}" && "$NEW_RUNNER" --help > /dev/null &&
    sudo test ! -e /opt/mev/bin/mev-runner.previous && sudo test ! -e /opt/mev/bin/mev-runner.new &&
    sudo cp -p -- /opt/mev/bin/mev-runner /opt/mev/bin/mev-runner.previous &&
    sudo install -o root -g root -m 0755 -- "$NEW_RUNNER" /opt/mev/bin/mev-runner.new &&
    sudo mv -T -- /opt/mev/bin/mev-runner.new /opt/mev/bin/mev-runner &&
    sudo systemctl restart mev-runner
```

An existing `.previous` is the backup of an earlier update. Keep it under
another name first. To take the update back, put the previous binary in place
the same way.

```bash
sudo test -s /opt/mev/bin/mev-runner.previous && sudo test ! -e /opt/mev/bin/mev-runner.new &&
    sudo install -o root -g root -m 0755 -- /opt/mev/bin/mev-runner.previous /opt/mev/bin/mev-runner.new &&
    sudo mv -T -- /opt/mev/bin/mev-runner.new /opt/mev/bin/mev-runner &&
    sudo systemctl restart mev-runner
```

Run the checks of section 9 after either.

## 15. Back out

```bash
sudo systemctl disable --now mev-runner
```

Then remove `--mev-socket` and `--mev-runner-uid` from the validator's
arguments, with the three limits from [Larger accounts](#larger-accounts)
if added and any other feed setting you added. On `rino-jito`, to return to
BAM, restore in that same edit only the BAM settings used before, the
earlier `--bam-url` and with it `--bam-direct` only if it was used. Run
`sudo systemctl daemon-reload` if a unit file changed. Then restart the
validator once in a restart window, by your own procedure. The feed is then
off. To leave this validator build as well, use the rollback of section 5.
