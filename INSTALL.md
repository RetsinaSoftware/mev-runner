# Install mev-runner v1.0.0 with the Retsina MEV module v1.0.0

For a host that already runs a Rino `v4.5.2` validator as a systemd service.
Install the validator first, from
[rino-jito](https://github.com/RetsinaSoftware/rino-jito/blob/main/INSTALL.md)
or [rino-agave](https://github.com/RetsinaSoftware/rino-agave/blob/main/INSTALL.md).
Everything else is in [OPTIONS.md](OPTIONS.md).

- **Load only a module you trust.** It sees transactions before the block is
  public.
- **No key and no sending.** The unit always starts the module with
  `live_send=0` and `inject_enabled=0`. Never give the runner a key file.
- **Loopback RPC.** The validator answers RPC at `127.0.0.1:8899`. Keep it
  closed to other hosts.
- **Host.** Rust from [rustup](https://rustup.rs), a C linker, and the
  [requirements of the host](OPTIONS.md#requirements-of-the-host).

Work in a new, empty directory and in one interactive bash shell. Stop at any
error and correct it before you go on. The load check in step 4 is the one
exception and ends with exit code 2.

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
not exist yet. Set the validator's unit, ledger and identity key file. The key
is tested and never read.

```bash
VALIDATOR_UNIT=agave-validator.service LEDGER=/mnt/ledger KEY=/path/to/validator-keypair.json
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

The runner must have a user id of its own and no access to the ledger or a
key. This block prints the validator options only when that holds.

```bash
RUNNER_UID="$(id -u mev-runner)" && VALIDATOR_UID="$(id -u "${VALIDATOR_USER:?}")" &&
    [ "$RUNNER_UID" != 0 ] && [ "$RUNNER_UID" != "$VALIDATOR_UID" ] &&
    VALIDATOR_GID="$(id -g "$VALIDATOR_USER")" && RUNNER_GIDS="$(id -G mev-runner)" &&
    [[ " $RUNNER_GIDS " != *" $VALIDATOR_GID "* ]] &&
    sudo test -d "${LEDGER:?}" && sudo -u mev-runner test ! -r "$LEDGER" && sudo -u mev-runner test ! -x "$LEDGER" &&
    sudo test -f "${KEY:?}" && sudo -u mev-runner test ! -r "$KEY" &&
    printf -- '--mev-socket /run/mev/validator.sock --mev-runner-uid %s\n' "$RUNNER_UID"
```

With no output, correct the path or the permissions and run it again. Before
you go on, repeat this block with `KEY` set to every other validator key file.
Details are in [section 4 of OPTIONS.md](OPTIONS.md#4-runner-account-and-socket-directory).

## 3. Validator options and restart

Add only the two printed options to the validator's existing arguments.
Injection and the gate stay off. On `rino-jito` remove `--bam-url`, since the
validator refuses to start with both. If you changed a unit file, run
`sudo systemctl daemon-reload` before the restart. Restart the validator in a
restart window by your own procedure. After replay its log has
`mev: accepting runners`, and the socket exists.

```bash
sudo test -S /run/mev/validator.sock && sudo stat -c '%U %G %a' /run/mev
```

It prints the validator's account, `mevfeed` and `750`. The loopback RPC check
is in [section 5 of OPTIONS.md](OPTIONS.md#5-install-the-validator-and-restart-it).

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

This run contacts no validator and uses no key. Its socket path cannot exist.

```bash
sudo -u mev-runner /opt/mev/bin/mev-runner --socket /dev/null/mev.sock --module "/opt/mev/lib/${MODULE:?}" --module-sha256 "${MODULE_SHA256:?}" --set live_send=0 --set inject_enabled=0
echo "exit code $?"
```

Expect a line with `loaded module` and `module_version="1.0.0"`, then exit
code 2. Exit code 4 is a failure, and the line before it names the cause.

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

## 6. Start and verify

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
