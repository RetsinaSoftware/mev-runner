# Install mev-runner v1.0.0 with the Retsina MEV module v1.0.0

For a host that already runs a Rino `v4.5.2` validator as a systemd service,
built by hand from source with the guide of
[rino-jito](https://github.com/RetsinaSoftware/rino-jito/blob/main/INSTALL.md)
or [rino-agave](https://github.com/RetsinaSoftware/rino-agave/blob/main/INSTALL.md).
Its unit must set a `User=` that is not root. The steps are the same for
either fork, and the one difference is BAM in step 3. The runner's installer
leaves every change and the restart of the validator to you.
Everything else is in [OPTIONS.md](OPTIONS.md).

For a new non-voting Rino Agave host, begin with the host check of
[New non-voting host](https://github.com/RetsinaSoftware/rino-agave/blob/main/INSTALL.md#new-non-voting-host)
in its guide, then
[step 1](https://github.com/RetsinaSoftware/rino-agave/blob/main/INSTALL.md#1-build),
then the rest of that section, until that service runs under its non-root `User=` and passes the RPC checks
below. Its fresh identity has no stake, so such a node serves to check that
the validator, the feed and the runner connect. It is no test of block
production.

- **Load only a module you trust.** It sees transactions before the block is
  public.
- **No key and no sending.** The unit always starts the module with
  `live_send=0` and `inject_enabled=0`. Never give the runner a key file.
- **Loopback RPC.** The validator answers `getVersion` and `getAccountInfo`
  at `127.0.0.1:8899`. Keep it closed to other hosts. Check both before you
  begin, with the two `curl` lines of
  [section 5 of OPTIONS.md](OPTIONS.md#5-install-the-validator-and-restart-it).
- **CPUs.** Reserve CPUs for the runner that the validator does not use.
- **Host.** Rust from [rustup](https://rustup.rs), a C linker, and the
  [requirements of the host](OPTIONS.md#requirements-of-the-host).

## One command

Review [install.py](install.py) on the `main` branch first. No clone is
needed. The script is not in the `v1.0.0` tag or its archive. Run either
command below in a new, empty directory as your regular operator account,
never as root. Each downloads the latest `install.py` from `main` and
writes over any `install.py` already in the directory. Besides the host
requirements above it needs `curl`, `rustup` with `cargo`, `sudo` and Python
3.10 or later with `tarfile.data_filter`, and no extra Python packages.

**Dry run**

```bash
curl -fsSLO https://raw.githubusercontent.com/RetsinaSoftware/mev-runner/main/install.py && python3 install.py --dry-run
```

**Install**

```bash
curl -fsSLO https://raw.githubusercontent.com/RetsinaSoftware/mev-runner/main/install.py && python3 install.py
```

After a successful dry run you can run `python3 install.py` in the same
directory instead, which reuses that same copy.

The install command is the whole first installation of the runner. It asks for
the validator's unit, your public wallet address, the CPUs and the memory
limit of the runner, and the directories of the ledger and of the validator
keys to hide from it. It never asks for a key. After your approval it does
steps 1, 2, 4 and 5 with the digest of step 1 and writes over nothing that
exists. With `--dry-run` it downloads, builds and renders without `sudo` and
installs nothing. It then still writes to the caches of `cargo` and `rustup`
and skips the privileged checks of directories and permissions.

Two things stay separate from the installation.

- **Validator configuration.** The installer never edits or restarts the
  validator. It prints the two required options of step 3 with the runner's
  user id. Apart from them it prints three optional, recommended limits for
  larger accounts and the check that your validator has them, as in
  [Larger accounts](OPTIONS.md#larger-accounts). A dry run prints the limits
  without a user id. Adding options and the restart in a restart window
  remain yours.
- **Activation.** It is offered only if `mev-runner` shares no group with
  root or the validator's account and is denied read and enter on every
  hidden directory. Your approval then covers `systemctl daemon-reload` and
  the start of `mev-runner` alone. Otherwise the runner stays off. Leaving
  it off until step 3 is done avoids its retries against a missing socket.

Only after a successful installation, do step 3 and then step 6. If
activation was not offered, first correct what the installer listed and pass
[Security verification](OPTIONS.md#security-verification). Do not start the
runner before that.

The installer also sets the CPUs of the three pinned threads from your CPU
list, on either fork. The whole list becomes `AllowedCPUs=`. A CPU from 0 to
1023 is eligible for a pin. The feed thread takes the first CPU as `--cpu`,
and the installed `arb.json` gets `engine_cpu_core` with the second eligible
CPU and `scan_replica_cpu_core` with the third, in the order of your list.
With two eligible CPUs both module threads share the second, and with one
all three threads share it. The plan shows every assignment before you
approve. For details and later changes, see
[Module CPUs](OPTIONS.md#module-cpus).

If the installer stops part way, it removes nothing and lists what it
completed. Continue by hand with the matching step below. If you still
install `arb.json` by hand in step 4, it is the shipped file, so set the
module CPUs afterwards with [Module CPUs](OPTIONS.md#module-cpus).

## Manual installation

Work in a new, empty directory and in one interactive bash shell. Stop at any
error and correct it before you go on.

## 1. Download, check and build

```bash
PKG=mev-runner-v1.0.0-with-module-v1.0.0-x86_64-linux-gnu &&
    curl -fLO "https://github.com/RetsinaSoftware/mev-runner/releases/download/v1.0.0/$PKG.tar.gz" &&
    echo "a05b6a4e76cf1ef4c9e2af16bbe37f123683d80de414f73ef4bf11553edece81  $PKG.tar.gz" | sha256sum --check --strict &&
    tar -xzf "$PKG.tar.gz" &&
    (cd "$PKG/module" && sha256sum --check --strict SHA256SUMS) &&
    read -r MODULE_SHA256 MODULE < "$PKG/module/SHA256SUMS" &&
    (cd "$PKG/mev-runner" && cargo build --release --locked -p mev-runner) &&
    cd "$PKG"
```

The [release page](https://github.com/RetsinaSoftware/mev-runner/releases/tag/v1.0.0)
states the same digest, and it covers the module.

## 2. Runner account

This is a first install, so the group `mevfeed` and the user `mev-runner` must
not exist yet. Set the name of the validator's unit. It is the only value this
step needs. The line below is an example for either fork. Use the real name
of your unit.

```bash
VALIDATOR_UNIT=agave-validator.service
```

```bash
VALIDATOR_USER="$(systemctl show "${VALIDATOR_UNIT:?}" -p User --value)" &&
    id -u "${VALIDATOR_USER:?the validator unit sets no User=}" > /dev/null &&
    sudo groupadd --system mevfeed &&
    sudo useradd --system --user-group --no-create-home --shell /usr/sbin/nologin mev-runner &&
    echo "d /run/mev 0750 $VALIDATOR_USER mevfeed -" | sudo tee /etc/tmpfiles.d/mev.conf &&
    sudo systemd-tmpfiles --create /etc/tmpfiles.d/mev.conf
```

If a creation command fails, check what exists and resume at the failed
command. Never reuse a group or an account you did not create here.

The runner must have a user id of its own, neither root's nor the
validator's. This block prints the two validator options for step 3 only when
that holds.

```bash
RUNNER_UID="$(id -u mev-runner)" && VALIDATOR_UID="$(id -u "${VALIDATOR_USER:?}")" &&
    [ "$RUNNER_UID" != 0 ] && [ "$RUNNER_UID" != "$VALIDATOR_UID" ] &&
    printf -- '--mev-socket /run/mev/validator.sock --mev-runner-uid %s\n' "$RUNNER_UID"
```

If no flags appear, check the two user IDs. The runner needs no validator key
or ledger access. For a recommended permission audit, see
[Security verification](OPTIONS.md#security-verification).

## 3. Validator options and restart

Add these two required options to the validator's existing arguments, on
either fork. Here 987 stands for the user id of `mev-runner` that step 2 or the
installer printed. Write that number.

```text
--mev-socket /run/mev/validator.sock --mev-runner-uid 987
```

- **`rino-jito`.** Remove `--bam-url` and `--bam-direct` if present. Save
  these BAM settings first, for a later rollback. The
  validator refuses to start with the feed and a BAM URL, and `--bam-direct`
  fails without a URL. Do not set a BAM URL at runtime while the feed is on.
- **`rino-agave`.** It has neither flag, so nothing is removed.
- **Both.** Keep every other argument, XDP and `--no-voting` included if
  present. Injection and the gate
  stay off, so add no `--mev-inject` and no `--mev-gate-*` option.

The validator has three optional, recommended limits for larger accounts.
The installer prints them apart from the two required options. To add them
in this same edit, see [Larger accounts](OPTIONS.md#larger-accounts) before
the restart, and check there that your validator has them.

If you changed a unit file, run `sudo systemctl daemon-reload` before the
restart. Restart the validator in a restart window by your own procedure.
After replay its log has `mev: accepting runners`, and the socket exists.

```bash
sudo test -S /run/mev/validator.sock && sudo stat -c '%U %G %a' /run/mev
```

It prints the validator's account, `mevfeed` and `750`. The loopback checks
of `getVersion` and `getAccountInfo` are in
[section 5 of OPTIONS.md](OPTIONS.md#5-install-the-validator-and-restart-it).

## 4. Install

This is for a first install only, and nothing is written over an existing
file. Go on only after the last line prints `MEV_MODULE_SHA256=` with the
digest.

If the block fails part way, inspect what it left. Move aside only the files
or the directory that this step created, then run it again. See
[section 6 of OPTIONS.md](OPTIONS.md#6-install-the-runner-and-the-module).

```bash
test -s "module/${MODULE:?}" && test -s mev-runner/target/release/mev-runner &&
    sudo test ! -e /opt/mev/bin/mev-runner && sudo test ! -e "/opt/mev/lib/$MODULE" &&
    sudo test ! -e /etc/mev-runner && sudo test ! -e /etc/systemd/system/mev-runner.service &&
    sudo install -d -o root -g root -m 0755 /opt/mev /opt/mev/bin /opt/mev/lib /etc/mev-runner &&
    sudo install -o root -g root -m 0755 -- mev-runner/target/release/mev-runner /opt/mev/bin/mev-runner &&
    sudo install -o root -g root -m 0644 -- "module/$MODULE" "/opt/mev/lib/$MODULE" &&
    echo "${MODULE_SHA256:?}  /opt/mev/lib/$MODULE" | sha256sum --check --strict &&
    sudo install -o root -g root -m 0600 -- config/mev-runner.env /etc/mev-runner/mev-runner.env &&
    sudo install -o root -g mev-runner -m 0640 -- config/arb.json /etc/mev-runner/arb.json &&
    sudo install -o root -g root -m 0644 -- systemd/mev-runner.service /etc/systemd/system/mev-runner.service &&
    sudo sed -i "s/^MEV_MODULE_SHA256=\$/MEV_MODULE_SHA256=$MODULE_SHA256/" /etc/mev-runner/mev-runner.env &&
    sudo grep -x "MEV_MODULE_SHA256=$MODULE_SHA256" /etc/mev-runner/mev-runner.env
```

### Check that the module loads

Step 6 loads the module under systemd. For an optional
[manual load test](OPTIONS.md#check-that-the-module-loads) outside its
sandbox, first pass [Security verification](OPTIONS.md#security-verification).
Use the same shell for `MODULE_SHA256`.

## 5. Settings and service unit

```bash
sudoedit /etc/mev-runner/mev-runner.env
sudoedit /etc/systemd/system/mev-runner.service
```

| File | Line | Set it to |
| --- | --- | --- |
| settings | `MEV_WALLET=` | your public planning address in base58, never a private key |
| settings | `MEV_RUNNER_ARGS=--cpu 2` | one CPU of `AllowedCPUs=` |
| unit | `After=` | your validator's unit |
| unit | `AllowedCPUs=` | CPUs the validator does not use |
| unit | `MemoryMax=` | what the module needs on your host. `8G` is an illustration |
| unit | `InaccessiblePaths=` | the real path of the ledger and of every directory with a validator key, one line each |

A missing path in `InaccessiblePaths=` stops the unit from starting.

The module's own threads take their CPUs from `arb.json`. The manual
installation leaves that file as shipped, without CPU fields. To set them,
see [Module CPUs](OPTIONS.md#module-cpus) before step 6. After the installer
they are already set.

## 6. Start and verify

Start the runner after step 3. Started earlier, it exits with 2 and tries
again every 5 s until the validator has the two options and was restarted.
If the installer already started the runner, skip the first command. Run
only `systemctl status mev-runner --no-pager` and the `journalctl` line to
check its status and journal.

```bash
sudo systemctl daemon-reload && sudo systemctl enable --now mev-runner &&
    systemctl status mev-runner --no-pager
sudo journalctl -u mev-runner -n 20 --no-pager
```

- The status is `active (running)` and stays so.
- The journal has no module error and one stats line of the runner every 10 s.
- `mevStatus` on the validator shows `attached` as `true`. See
  [Status and detach](docs/mev/OPERATOR.md#status-and-detach).

While the validator replays, the runner exits with 2 and starts again every
5 s. Troubleshooting, monitoring, updates, rollback and backing out are in
[OPTIONS.md](OPTIONS.md).
