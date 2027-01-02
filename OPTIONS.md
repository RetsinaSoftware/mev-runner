# mev-runner v1.0.0 with the Retsina MEV module v1.0.1, full guide and options

This page is the advanced reference. The short path is [INSTALL.md](INSTALL.md).
Start there on a host that already runs a Rino `v4.5.2` validator.
For module `v1.0.0`, use `INSTALL.md` from its original archive.

From "The full guide" on, this page is the guide of the first-install archive
with the module `v1.0.1`, an asset of the
[`v1.0.0` release](https://github.com/RetsinaSoftware/mev-runner/releases/tag/v1.0.0)
of the runner, with additions for the short path and for stage 2. The runner
source in that archive is the tag `v1.0.0`, unchanged, and the archive holds
its own guide as `INSTALL.md`.
This page also covers the validator build and its replacement with a backup.
"This archive" below means that archive, and "this guide" means this page.

The archive, `install.py` and the shipped unit start the module without a
key and with sending off. That is stage 1, feed only, and the sections
below install it. Stage 2 is optional and comes after stage 1 is verified.
[Active execution](#stage-2-active-execution) then adds a dedicated
wallet and one drop-in and restarts only the runner. The validator is
prepared for both stages in the one restart of section 5.

On a host that already runs the Rino `v4.5.2` build of either fork, skip the
validator build of section 3 and the binary replacement of section 5. If it
already runs with the options of section 5, skip the options and the
restart too. If the installer already ran, skip the sections that install
the runner. A prepared host only needs the check of
[step 3 of INSTALL.md](INSTALL.md#3-verify-validator) and the start. The
manual path below is for a new installation. A stock upstream
validator with the same version number is not that build, so skip nothing
there.

| Topic | Section |
| --- | --- |
| Host checks and build packages | [Requirements of the host](#requirements-of-the-host) |
| Download and digests | [1](#1-download-and-check) |
| Existing validator, build | [2](#2-look-at-the-existing-validator), [3](#3-build-the-validator-and-the-runner) |
| Recommended permission audit for the short path | [Security verification](#security-verification) |
| Stage 2 with wallet and drop-in, return to feed-only | [Active execution](#stage-2-active-execution) |
| Limits of the module before sending | [Module limits](#module-limits) |
| Status of a transaction of the module | [Confirm a transaction](#confirm-a-transaction) |
| Handing voting over to a prepared backup | [Voting handoff](INSTALL.md#voting-handoff) |
| Optional limits for larger accounts, CPUs of the module | [Optional tuning](#optional-tuning) |
| Runner account, socket directory, separation checks | [4](#4-runner-account-and-socket-directory) |
| Validator binary with backup, XDP capabilities, options, restart, rollback | [5](#5-install-the-validator-and-restart-it) |
| Runner and module files, offline load check | [6](#6-install-the-runner-and-the-module), [Check that the module loads](#check-that-the-module-loads) |
| Settings file and `arb.json` | [7](#7-settings) |
| Service unit, sandbox, SELinux | [8](#8-service-unit) |
| Start, verify, monitoring, troubleshooting | [9](#9-start-and-verify), [10](#10-monitoring), [11](#11-troubleshooting) |
| Memory limit, automatic restart, restart by hand | [Memory limit and automatic restart](#memory-limit-and-automatic-restart) |
| Module update and rollback | [12](#12-update-the-module), [13](#13-roll-back-the-module) |
| Runner update and rollback, back out | [14](#14-update-or-roll-back-the-runner), [15](#15-back-out) |

| Setting | Where it is set | Reference |
| --- | --- | --- |
| `--mev-socket`, `--mev-runner-uid` | the validator's arguments | [section 5](#5-install-the-validator-and-restart-it), [Validator options](docs/mev/OPERATOR.md#validator-options) |
| `--mev-max-account-bytes`, `--mev-max-record-bytes`, `--mev-max-commit-call-bytes` | the validator's arguments, optional | [Larger accounts](#larger-accounts), [Validator options](docs/mev/OPERATOR.md#validator-options) |
| `engine_cpu_core`, `scan_replica_cpu_core` | `/etc/mev-runner/arb.json`, set by the installer, optional by hand | [Module CPUs](#module-cpus) |
| `--mev-inject` | the validator's arguments, added in section 5 for both stages | [section 5](#5-install-the-validator-and-restart-it), [Validator options](docs/mev/OPERATOR.md#validator-options) |
| `--full-rpc-api`, `--private-rpc`, `--rpc-bind-address`, `--rpc-port` | the validator's arguments, loopback only | [section 5](#5-install-the-validator-and-restart-it) |
| `--mev-gate-*` | unused in this setup | [Validator options](docs/mev/OPERATOR.md#validator-options) |
| `wallet_keypair`, `live_send`, `inject_enabled` | `/etc/systemd/system/mev-runner.service.d/active.conf`, for active execution | [Active execution](#stage-2-active-execution) |
| `max_tip_lamports`, `max_send_per_slot`, `max_cumulative_loss_lamports` | `/etc/mev-runner/arb.json` | [Module limits](#module-limits) |
| `send_offwindow_via_jito_bundle`, `jito_auth_uuid`, `harmonic_bundle_enabled`, `harmonic_auth_keypair_path` | `/etc/mev-runner/arb.json`, optional for active execution | [Off-window bundles](#off-window-bundles) |
| `--xdp-zero-copy`, `--no-xdp` and file capabilities | the validator's arguments and binary | [section 5](#5-install-the-validator-and-restart-it) |
| `MEV_SOCKET`, `MEV_MODULE`, `MEV_MODULE_SHA256`, `MEV_CONFIG`, `MEV_RPC` | `/etc/mev-runner/mev-runner.env` | [section 7](#7-settings) |
| `MEV_RUNNER_ARGS`, for example `--cpu` | `/etc/mev-runner/mev-runner.env` | [Runner options](docs/mev/OPERATOR.md#runner-options) |
| Module configuration | `/etc/mev-runner/arb.json` | [section 7](#7-settings) |
| Trading, fee and CPU fields of the module, with examples | `/etc/mev-runner/arb.json` | [Module configuration](https://github.com/RetsinaSoftware/retsina-mev-module/blob/main/CONFIGURATION.md) |
| `After=`, `AllowedCPUs=`, `MemoryMax=`, `InaccessiblePaths=` | `/etc/systemd/system/mev-runner.service` | [section 8](#8-service-unit), [Run it as a service](docs/mev/OPERATOR.md#run-it-as-a-service) |
| Session status and detach | the validator | [Status and detach](docs/mev/OPERATOR.md#status-and-detach) |

## Security verification

This audit belongs to the short path of [INSTALL.md](INSTALL.md), not to the
archive's guide. It is recommended before the first start of a feed-only
service and required before
[Active execution](#stage-2-active-execution). It
is also required before a direct run of the runner outside systemd, such as
[Check that the module loads](#check-that-the-module-loads), which has no
sandbox. In every case Unix permissions must still keep the ledger and the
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

The wallet file of [Active execution](#stage-2-active-execution) is no
validator key. It is the one key file the runner's account reads, and it
stays apart from the paths checked here. Never list its directory in
`InaccessiblePaths=`.

## Stage 2, active execution

Stage 2 is optional. Do it only after stage 1 passed
[step 6 of INSTALL.md](INSTALL.md#6-start-and-verify). It changes only the
runner. Never run the installer again for it, and the validator is not
restarted.

- **Real funds.** The module signs with a wallet and sends transactions
  over the network to other leaders, so real trades can happen before this
  validator votes. Once `inject_enabled=1` is set, it can also submit them
  directly in the validator's own leader slots, which the validator allows
  with `--mev-inject`. Each can cost
  [fees](https://solana.com/docs/core/fees), a trade can lose funds, and
  inclusion and a profit are not guaranteed.
- **Profit share.** The module pays 5% of the profit of each successful
  trade to Retsina Software. There is no upper limit. This is built in and
  cannot be turned off. This applies to the replacement build of the module
  `v1.0.1`. The module `v1.0.0` and the first build of `v1.0.1` also pay 5%
  by default, with a cap on the amount. The setting
  `profit_tip_max_lamports` has no effect in the replacement and logs one
  warning at the start.

  5% is the default and the minimum rate. `profit_tip_bps` in `arb.json` can
  raise it, from `500` (5%) to `5000` (50%). The amount has no upper limit.

  The on-chain program measures net profit after fees and tips. For a trade
  that starts and ends in the same token, it uses the balance gain. For
  different tokens, it deducts the input value in the final token. It counts
  USDC, USDT and USD1 as $1 each and uses the module's SOL/USD price for SOL
  conversions, including SOL costs. Routes between SOL and dollar coins are
  off by default, with `cross_base_sol_usd_enabled` as `false`.

  The startup log shows the rate once. With the default settings it reads

  ```text
  arb profit share to Retsina Software: 5% of the profit of each successful trade, no upper limit
  ```

  This startup message identifies the replacement. If it is missing, check the
  file's SHA-256. Always verify downloads by SHA-256. Reloading `arb.json` can
  change the rate without repeating this message. The next start shows the new
  rate.

  A deposit can also count as profit. See
  [Before every deposit](#before-every-deposit).
- **You supply** a dedicated wallet that you fund yourself with normal SOL
  for fees, tips and account rent and with wrapped SOL (WSOL) or USDC for
  trades, as a keypair file apart from every validator key, your decision on
  the [Module limits](#module-limits), and a host that can reach the TPU
  ports of other leaders over QUIC. No address is set anywhere. The module
  also contacts Jito over HTTPS, see [Off-window bundles](#off-window-bundles).
- **One drop-in sets** `wallet_keypair`, `live_send=1` and
  `inject_enabled=0` for the first start. Sending outside your own leader
  slots is the module's default, with `leader_slot_only` as `false` and
  `executed_transaction_offwindow_sends_enabled` as `true`. The shipped
  `arb.json` changes neither. The gate stays off.
- **A local socket opens** at `/tmp/jupiter-arb-submit.sock`, and a file
  already at that path is deleted. While live sending is allowed, the module
  forwards signed transactions that it gets there. It does not sign them with
  your wallet. With the shipped unit `/tmp` is private, so only the service
  itself and root can reach the socket. Without that unit it is in the host's
  `/tmp`, where the runner's account and root can send to it, and other
  accounts too if the umask gives them write access. It cannot be switched
  off in stage 2. With the shipped unit, leave it where it is. Without that
  unit, set the environment variable `JUPITER_ARB_SUBMIT_SOCKET_PATH` of the
  runner to a new file name in an existing directory that belongs to the
  runner's account and has mode 0700. If the module cannot create the socket,
  it does not trade, and the journal has `the engine did not start`. Feed only
  does not open it.

### Simulation without sending

Feed only stays the default. These three modes are different.

- The installer's `--dry-run` only checks the installation. It starts no
  runner and tests no trade.
- Feed only, with `live_send=0`, opens no wallet, signs nothing and sends
  nothing. It verifies that the feed arrives, not a trade simulation.
- A simulation with the wallet needs the full stage 2 setup with
  `live_send=1`. It sends real transactions unless `arb.json` stops them.

For a simulation that sends nothing, set both of these fields in
`/etc/mev-runner/arb.json` before the first start with the drop-in.

- `"dry_run": true`
- `"arbn_live_enabled": false`, or `"arbn_dry_run_bundles": true` in its place

**`"dry_run": true` alone is not enough.** It does not stop the separate
graph-scan sender if that one is enabled. The two `arbn_` fields concern
only the graph scan, so neither stops the other senders. Both `dry_run` and
`arbn_live_enabled` are `false` by default, and the shipped file sets
neither. Stage 2 therefore sends unless you change this.

1. Stop and disable the runner as below before you edit.
2. Merge the fields into the existing `arb.json`. Never replace the file.
   Use the backup and the syntax check of [Module CPUs](#module-cpus), and
   leave the CPU fields as they are.
3. Before any start, read the file. Each field must appear once at the top
   level with the value above. The syntax check does not find a repeated key.

The startup line shows `live_send=true` in a simulation too and does not
show these fields, so it cannot prove that nothing is sent. With the drop-in
in place, a `dry_run` that is `false` or missing allows real sending. To end
a simulation safely, [return to feed-only](#stop-and-return-to-feed-only).
A changed wallet keypair needs a restart of the runner. Do not rely on a
reload of `arb.json` for it.

### Set up stage 2

The setup ends with [Verify stage 2](#verify-stage-2). The last part,
[Stop and return to feed-only](#stop-and-return-to-feed-only), is for later
and for an emergency.

**Before you begin.** Every check of stage 1 passed, with
`host_inject_enabled=true` and the two discovery checks of
[section 5](#5-install-the-validator-and-restart-it). Every blocker the
installer listed is corrected, and
[Security verification](#security-verification) passes. Check
that no other live runner uses this wallet, the one on the primary
included. Stop and
disable the runner of stage 1, so that nothing starts it during the edits.
Do the same before every later change of this section.

```bash
sudo systemctl disable --now mev-runner
```

**Limits.** Review [Module limits](#module-limits) now, before
the wallet and the drop-in. To help limit fees on failed trades, also see
[Off-window bundles](#off-window-bundles).

<a id="before-every-deposit"></a>

**Stop a live runner before every deposit.** This applies to every token, such
as WSOL, USDC, USDT and USD1, to normal SOL and to wrapping SOL. Run
`sudo systemctl stop mev-runner`. Stopping cannot recall submitted
transactions. They can still land for up to 150 blocks, so note the block
height after the stop.

```bash
curl -fsS -X POST -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"getBlockHeight","params":[{"commitment":"processed"}]}' http://127.0.0.1:8899; echo
```

Repeat this command until its number is at least 200 higher than that.

```bash
curl -fsS -X POST -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"getBlockHeight","params":[{"commitment":"finalized"}]}' http://127.0.0.1:8899; echo
```

Only then make the deposit. When the deposit and any wrap or `sync-native` are
confirmed, run `sudo systemctl start mev-runner`, but only if the runner was
live before. Every start sets the loss counter back to zero, and the module
sends no trade for about 15 minutes.

- **A deposit can be sold.** A trade split over several transactions sells all
  of an intermediate token above the balance recorded when the trade was
  built. It can swap your entire deposit at a bad price, and you can lose much
  of its value.
- **A deposit can count as profit.** What a sold deposit brings in counts as
  profit of that trade. In rare cases a deposit of the starting token counts
  too, if it lands in the same slot, between the transactions of a split trade
  that returns to that token. The profit share, 5% by default, then applies to
  the deposit too. In the replacement build it has no upper limit.
- **A deposit can hide a loss.** By default a split trade is checked against
  the balance of its starting token when the trade was built. A deposit of that
  token can let a losing trade pass.

Normal SOL is not sold or counted as token profit, but a deposit can lower the
measured SOL costs and raise the share.

**Wallet.** Use a new Solana keypair that serves only this module, in the
JSON file format of `solana-keygen`. Never use the validator's identity, its
vote key or an authority of its accounts. Fund it only with what you accept
to lose. The module trades with the wrapped SOL (WSOL) or USDC in the
wallet's own associated token accounts and does not wrap SOL for you. With
neither token it cannot trade. To trade from SOL, keep more than 0.022 WSOL
there. Keep normal SOL as well for fees, tips and account rent. The module
takes its address from this file. No address is set in the settings file, the
unit or the drop-in. Keep a safe copy of the keypair away from this host.
Without it, all funds in the wallet are lost.

Bring the keypair file to the host by your own secure procedure and never
print it. Set `WALLET_FILE` to the absolute path where that procedure put
it. The path below is a placeholder.

```bash
WALLET_FILE=/path/to/trading-keypair.json
```

If you want to trade from SOL and the wallet has no WSOL yet,
[wrap SOL](#wrap-sol) now, while you still have this copy of the file.

```bash
[[ "${WALLET_FILE:?}" = /* ]] && sudo test -f "$WALLET_FILE" && sudo test ! -L "$WALLET_FILE" &&
    sudo test ! -L /etc/mev-runner/keys &&
    sudo install -d -o root -g mev-runner -m 0750 /etc/mev-runner/keys &&
    sudo test ! -e /etc/mev-runner/keys/wallet.json && sudo test ! -L /etc/mev-runner/keys/wallet.json &&
    sudo install -T -o mev-runner -g mev-runner -m 0400 -- "$WALLET_FILE" /etc/mev-runner/keys/wallet.json &&
    sudo stat -c '%U %G %a %F' /etc/mev-runner/keys /etc/mev-runner/keys/wallet.json
```

It prints `root mev-runner 750 directory` and
`mev-runner mev-runner 400 regular file`. The block stops at a source that
is a symbolic link and writes over nothing that exists. The module accepts
mode 0400 or 0600 and refuses a symbolic link or a file of another owner.
This guide uses 0400. Set no extended ACL on the file or its directory.
Keep the directory out of `InaccessiblePaths=` and apart from every
directory with a validator key. Then remove the other copy on this host by
your procedure.

**Drop-in.** One file replaces the command of the shipped unit. Its three
settings go only here. The unit and the settings file stay as they are, and
`arb.json` keeps your reviewed limits and any simulation fields.

```bash
sudo install -d -o root -g root -m 0755 /etc/systemd/system/mev-runner.service.d &&
    sudoedit /etc/systemd/system/mev-runner.service.d/active.conf
```

```ini
[Service]
ExecStart=
ExecStart=/opt/mev/bin/mev-runner --socket ${MEV_SOCKET} --module ${MEV_MODULE} --module-sha256 ${MEV_MODULE_SHA256} --set config=${MEV_CONFIG} --set rpc=${MEV_RPC} $MEV_RUNNER_ARGS --set wallet_keypair=/etc/mev-runner/keys/wallet.json --set live_send=1 --set inject_enabled=0
```

Set `inject_enabled=1` only after the first confirmed successful landing on
chain, in step 4 of the
[First-time setup check](INSTALL.md#first-time-setup-check).

The empty `ExecStart=` clears the shipped command. The second line is that
command on one line, with its last two settings replaced by these three.
The digest, the CPU and the sandbox of the unit stay in force.

```bash
sudo systemctl daemon-reload && systemctl show mev-runner -p ExecStart --no-pager
```

The `argv[]` it prints ends with the three settings, for the first start with
`inject_enabled=0`. At the first live start the module creates one small
account for the wallet, as "Trading account" in the
[First-time setup check](INSTALL.md#first-time-setup-check) explains. On a
first setup, set the `arb.json` fields of step 1 of that check before this
start. Then enable and start the runner alone.

```bash
sudo systemctl enable --now mev-runner && systemctl status mev-runner --no-pager
```

### Verify stage 2

Check the running process and the journal of its current start.

```bash
tr '\0' ' ' < "/proc/$(systemctl show mev-runner -p MainPID --value)/cmdline"; echo
RUN_ID="$(systemctl show mev-runner --value -p InvocationID)" && [ -n "$RUN_ID" ] &&
    sudo journalctl _SYSTEMD_INVOCATION_ID="$RUN_ID" --no-pager | grep -E 'SENDING_BUILT|max_tip_lamports'
```

These checks show three different things.

- **Ready.** The command line ends with the three settings of the drop-in,
  with `inject_enabled=0` until step 4 of the
  [First-time setup check](INSTALL.md#first-time-setup-check).
  The startup line has `SENDING_BUILT=true`, `live_send=true` and
  `host_inject_enabled=true`, and the journal shows `max_tip_lamports`,
  `max_send_per_slot` and `max_cumulative_loss_lamports` as you chose them.
  `host_inject_enabled=true` means that the validator allows injection. It
  is `true` with `inject_enabled=0` as well.
- **Built.** A line with `arb_tx_constructed` in
  `/var/lib/mev-runner/module-events.log` names a transaction of the module
  as `arb_signature=`. It shows a candidate and no result.
- **Confirmed.** Only the status of that signature on the cluster shows
  what happened. See [Confirm a transaction](#confirm-a-transaction).

Without a confirmed transaction, off-leader execution remains unverified. A
quiet market may produce no eligible trade. `injectReceived` and
`injectExecuted` of `mevStatus` count local injection only. No increase is
expected with `inject_enabled=0`. With `inject_enabled=1` they do not rise
outside the validator's own leader slots, so no increase is expected on a
standby without stake.

### Wrap SOL

Wrap SOL only if you want to trade from SOL. This needs the standard
[`spl-token`](https://www.solana-program.com/docs/token#setup) command line
tool and a user who can read the keypair file. Set `WALLET_FILE` as under
"Wallet" above, in the same shell. Set `AMOUNT` to the SOL you want to wrap.
The wallet must hold more normal SOL than that, for fees, tips and account
rent. The value below is an example.

If the runner is live, first follow
[Before every deposit](#before-every-deposit).

```bash
AMOUNT=0.1
```

```bash
spl-token wrap --url mainnet-beta --fee-payer "${WALLET_FILE:?}" "${AMOUNT:?}" "$WALLET_FILE"
```

It moves real SOL into the trading wallet's own associated token account and
prints the address of that account. The WSOL balance is a little lower than
the amount, because the account keeps a small part as rent.

Before you add more later, stop a live runner as in
[Before every deposit](#before-every-deposit). Keep it stopped until both the
transfer and the sync are confirmed.

The command creates the account and stops with `Account already exists` if
there is one. To add more later, send normal SOL to the address of that
account and sync it. Any wallet can pay the fee of the sync, so this does not
need the trading key.

```bash
WSOL_ACCOUNT=address-of-that-account
FEE_PAYER=/path/to/another-keypair.json
```

```bash
spl-token sync-native --url mainnet-beta --fee-payer "${FEE_PAYER:?}" --address "${WSOL_ACCOUNT:?}"
```

To turn all of it back into normal SOL, stop the runner. Set `WALLET_FILE` to
a copy of the keypair you can read and `WSOL_ACCOUNT` as above. The command
closes the account.

```bash
spl-token unwrap --url mainnet-beta --fee-payer "${WALLET_FILE:?}" --owner "$WALLET_FILE" "${WSOL_ACCOUNT:?}"
```

### Stop and return to feed-only

This stops the module, so that it submits nothing further, and keeps it off
after a reboot. A transaction that was already submitted cannot be
recalled. Removing `--mev-inject` from the validator does not stop the
module's network sends.

```bash
sudo systemctl disable --now mev-runner
```

To run feed-only again, keep the runner disabled while you change it.

```bash
sudo rm /etc/systemd/system/mev-runner.service.d/active.conf &&
    sudo systemctl daemon-reload && systemctl show mev-runner -p ExecStart --no-pager
```

The `argv[]` now ends with `--set live_send=0 --set inject_enabled=0`.
Remove the wallet file from this host by your own procedure, or secure it
elsewhere. Only then start the runner with
`sudo systemctl enable --now mev-runner` and check it as in
[step 6 of INSTALL.md](INSTALL.md#6-start-and-verify). Leave
the validator's options as they are, so that it stays ready for stage 2.
The handoff of voting is in [Voting handoff](INSTALL.md#voting-handoff).

## Module limits

Review these before stage 2, when the module sends for the first time, and again before
the start of every other module version. The module has three limits for
its sending, each a positive integer field at the top level of
`/etc/mev-runner/arb.json`.

| Field | Built into module `v1.0.1` | Limits |
| --- | --- | --- |
| `max_tip_lamports` | `1000000` | the tip of one transaction, in lamports |
| `max_send_per_slot` | `4` | the sends in one slot |
| `max_cumulative_loss_lamports` | `10000000` | the cumulative loss that the module reports, in lamports |

- A field that is missing has the built-in value. These are the defaults of
  module `v1.0.1` and no recommendation. A `--set` on the runner's command
  line takes precedence over the file.
- The loss guard counts the losses that the module reports, in memory. The
  count starts again at zero with every start of the runner. It is no cap
  on what the wallet can lose.
- The module logs the values in force at its start. After the start, read
  them in the journal of the current start with the second command of
  [step 6 of INSTALL.md](INSTALL.md#6-start-and-verify), and compare them
  with what you chose.
- The values are your decision. Fees are described in the
  [Solana documentation](https://solana.com/docs/core/fees).

Set the fields before stage 2, while the runner is stopped and disabled as
[Active execution](#stage-2-active-execution) asks. In stage 1 the module
sends nothing, so they have no effect there. For a later change in stage 2,
stop the runner with `sudo systemctl stop mev-runner` before the edit. Edit
`arb.json` with the backup and the syntax check of
[Module CPUs](#module-cpus), keep every setting already in the file, and
only then start the runner with `sudo systemctl start mev-runner`.

### Off-window bundles

Off-window means outside your validator's own leader slots. Before live
off-window sending, we recommend a
[Jito Block Engine auth UUID](https://docs.jito.wtf/lowlatencytxnsend/) and
[Harmonic searcher access](https://docs.harmonic.gg/searchers/harmonic-bundles).
When a block engine drops a bundle before it reaches the chain, you avoid
paying fees on that attempt. Both services are optional. Feed-only mode needs
neither.

With the runner stopped, edit `arb.json` as described above.

| Field | Set it to |
| --- | --- |
| `send_offwindow_via_jito_bundle` | `true` to send eligible trades as bundles |
| `jito_auth_uuid` | your own Jito UUID. Keep it private |
| `harmonic_bundle_enabled` | `true` to add Harmonic |
| `harmonic_auth_keypair_path` | the path of a separate keypair that Harmonic approved, never the trading wallet or a validator key. A regular file owned by `mev-runner` with mode 0400, no symbolic link |

- Both routing switches default to `false`. Adding credentials alone leaves
  routing unchanged. With both switches on, each engine can receive its own
  version of the trade.
- In stage 2, also in a simulation, the module asks the public Jito block
  engine for its tip accounts about every 30 seconds, even with both switches
  `false`. It connects to `mainnet.block-engine.jito.wtf` over HTTPS, port
  443. The request holds no data of yours, except `jito_auth_uuid` if you set
  it, but Jito sees your host's address. Feed only makes no such connection.
- Jito tips and Harmonic priority fees still apply. For single-transaction
  and non-atomic flow, Harmonic's revert protection requires a high success
  rate. A failed transaction that lands can still pay its priority fee.
- Trades sent directly to a leader's TPU can still pay fees when they fail.
  No saving is guaranteed.

## Confirm a transaction

In stage 2, being ready to send, building a transaction and having it
confirmed are three separate facts.

The module's event log names each transaction it builds. Watch for new
entries of the current run, and end the command with Ctrl-C.

```bash
sudo tail -n 0 -F /var/lib/mev-runner/module-events.log | grep --line-buffered arb_tx_constructed
```

Such a line has `arb_signature=`, `send_path=` and `signer=`.

- `signer=` must be the public address of your dedicated wallet.
- `send_path=` names the path the module chose. `send_path=tpu` is the
  network path to a leader.
- `arb_signature=` is the signature of the module's own transaction. The
  transaction that triggered it has another signature.

The line shows a candidate. It is no confirmation that the transaction
reached a leader or landed.

Ask an RPC of the same cluster that you trust for the status of that
signature. The loopback RPC of this validator answers for recent
signatures. Set `SIG` to the value of `arb_signature=`.

```bash
curl -s -X POST -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"getSignatureStatuses","params":[["'"${SIG:?}"'"]]}' http://127.0.0.1:8899
```

- A `confirmationStatus` of `confirmed` or `finalized` with `err` as `null`
  means that the transaction landed and succeeded.
- An `err` that is not `null` means that it landed and failed. A fee can
  still be charged.
- A `null` in place of the status, or a status of `processed`, is
  inconclusive for a recent signature. Ask again a little later.

The request is described in the
[Solana documentation](https://solana.com/docs/rpc/http/getsignaturestatuses).
Without a confirmed transaction, off-leader execution remains unverified. A
quiet market may produce no eligible trade, so an empty event log is
inconclusive as well. Nothing here guarantees a transaction or a profit.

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
required options and together with the check below. It prints them once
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
stands for the user id of `mev-runner`. The line shows the feed options
alone. Keep `--mev-inject` and the RPC options of section 5 in the
arguments as well.

```text
--mev-socket /run/mev/validator.sock --mev-runner-uid 987 --mev-max-account-bytes 1048576 --mev-max-record-bytes 2097152 --mev-max-commit-call-bytes 4194304
```

Every rule of section 5 still applies. Keep all other arguments,
`--mev-inject` included if you set it, add no `--mev-gate-*` option, and on
`rino-jito` leave `--bam-url` and `--bam-direct` out.

On a first install, add the three options in the same edit as the other
validator options, before the one restart of your fork's guide. Then
continue in [INSTALL.md](INSTALL.md). The runner is started there.

With a runner that is already installed, do the following in a restart
window.

1. Stop the runner with `sudo systemctl stop mev-runner`.
2. Edit the validator's arguments. Run `sudo systemctl daemon-reload` if a
   unit file changed.
3. Restart the validator by your own procedure.
4. Wait until the socket and RPC checks of **Verify** in section 5 pass. Its
   second command prints every `--mev-*` option you set, the three limits
   included.
5. Start the runner with `sudo systemctl start mev-runner`, then
   [check the current run](#check-the-current-run).

To undo this, follow the same five steps and remove the three options in
step 2. Keep the two required ones and the other options of section 5.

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

The archive gives the module no key and no address, and its service unit
starts the module with sending switched off. Sections 1 to 9 install, start and verify that
state, which is stage 1. Stage 2 is optional. Do
[Active execution](#stage-2-active-execution) only after the checks of
section 9 pass. That part adds a dedicated wallet and a drop-in, and it is
the only one that asks for a key file.

| In this archive | What it is |
| --- | --- |
| `mev-runner/` | source of [mev-runner](https://github.com/RetsinaSoftware/mev-runner/releases/tag/v1.0.0) `v1.0.0`, unchanged, with its own [README](https://github.com/RetsinaSoftware/mev-runner/blob/v1.0.0/README.md), here `mev-runner/README.md` |
| `module/libretsina_mev_module-v1.0.1-x86_64-linux-gnu.so` | the Retsina MEV module `v1.0.1`, a binary |
| `module/SHA256SUMS` | the SHA-256 of that file |
| `systemd/mev-runner.service` | the service unit for the runner |
| `config/mev-runner.env` | the settings file of that unit |
| `config/arb.json` | the module's configuration file for a first start |

| | |
| --- | --- |
| Runner | `mev-runner` `v1.0.0`, module ABI `1.2`, Rust `1.99.1` |
| Module | `v1.0.1`, a version of its own that does not follow the runner's. Its release notes state its module ABI, which must have major `1` and a minor of `2` or lower |
| Validator, Jito line | [rino-jito](https://github.com/RetsinaSoftware/rino-jito/tree/v4.5.2) `v4.5.2` |
| Validator, Agave line | [rino-agave](https://github.com/RetsinaSoftware/rino-agave/tree/v4.5.2) `v4.5.2` |
| Control protocol of both validators and the runner | `1.6` |

## Licenses

The directory `mev-runner/` is open source under the license in
`mev-runner/LICENSE`. The module in `module/` is proprietary and is
distributed as a binary only. That license does not cover it. You may download,
run and redistribute the module free of charge, as long as you do not change
it. These terms apply to every released version, also where an older file says
that the terms are provided separately.

## Before you start

- **Load only a module you trust.** A module sees every record of the feed
  that it subscribes to. That can include transactions executed as leader
  before the block is public. It can also reach whatever the runner's account
  can reach. This is why the runner gets an account of its own that cannot
  read the ledger or any validator key. With active execution the module
  also signs with its dedicated wallet and can spend what that wallet holds.
- **Nothing here changes your validator's identity, vote account, cluster,
  ledger, account or service.** You add the options of section 5, and you
  replace the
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
  this setup. With sending off, as shipped, the module submits no
  transactions. Section 5 adds the full RPC API on loopback, which stage 2
  uses to find other leaders.
- **The validator is restarted at most once**, in section 5 or in your
  fork's install guide, in a restart window and by your own procedure. A
  validator that already runs with the options of section 5 is not
  restarted again.
- **Size it for your host.** The CPU list of the service unit is an
  illustration, not a sizing. Tailor it to your host and measure it under
  your own load. The runner needs 24 GiB of memory free beside the
  validator, as in
  [Memory limit and automatic restart](#memory-limit-and-automatic-restart).
- **Never print a key.** No command here prints the content of a key file,
  and none should be added. With active execution the module itself reads
  the wallet file to sign.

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
curl -fLO https://github.com/RetsinaSoftware/mev-runner/releases/download/v1.0.0/mev-runner-v1.0.0-with-module-v1.0.1-x86_64-linux-gnu.tar.gz
echo "${BUNDLE_SHA256:?set it to the published digest of the archive}  mev-runner-v1.0.0-with-module-v1.0.1-x86_64-linux-gnu.tar.gz" | sha256sum --check --strict &&
    tar -xzf mev-runner-v1.0.0-with-module-v1.0.1-x86_64-linux-gnu.tar.gz &&
    cd mev-runner-v1.0.0-with-module-v1.0.1-x86_64-linux-gnu &&
    (cd module && sha256sum --check --strict SHA256SUMS)
```

Both checks must print `OK`. The digest of the archive covers the module, so
the module needs no download and no digest of its own for this installation.

The links of this guide to the runner's pages go to the tag `v1.0.0`
on GitHub. The same files are in this archive under `mev-runner/`.

All later commands are run in the directory `mev-runner-v1.0.0-with-module-v1.0.1-x86_64-linux-gnu`, in one shell,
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

**Options.** Add these options to the validator's existing arguments, in
the file where they are today, which is the unit or the start script that
section 2 showed. Here 987 stands for the runner uid that section 4 printed.
Write that number.

```text
--mev-socket /run/mev/validator.sock --mev-runner-uid 987 --mev-inject
```

- The first two are required and turn on the feed. `--mev-inject` lets the
  validator accept signed transactions from the runner's user id in its own
  leader slots. Adding it now prepares stage 2 without another validator
  restart. The shipped runner of stage 1 sends nothing.
- Stage 2 also needs `--full-rpc-api`, `--private-rpc`,
  `--rpc-bind-address 127.0.0.1` and `--rpc-port 8899` among the arguments.
  Add only what is missing and repeat no option. `--private-rpc` conflicts
  with `--public-rpc-address`. If the RPC is published or bound for other
  hosts today, settle that first, since the full API must never be
  reachable from another host. Check the capacity of the host for it too.
- With a new binary from **Back up and install**, the binary and all these
  options take effect in the one restart below. A stock validator needs no
  restart of its own between stock and Rino.
- A strict feed-only setup can leave out `--mev-inject` and
  `--full-rpc-api`. It then needs another validator restart before stage 2.
- Do not rewrite the command line. Keep the identity, the vote account, the
  entrypoints, the ledger and every other argument exactly as they are,
  apart from the BAM flags of `rino-jito` below.
- The validator accepts a runner of that numeric user id and of no other.
- Do not add any `--mev-gate-*` option. This setup does not use the gate,
  and it stays off.
- On `rino-jito`, remove `--bam-url` and `--bam-direct` if present, and note
  them for a later rollback. The validator refuses to start with the feed or
  `--mev-inject` and a BAM URL, and `--bam-direct` fails without a URL. Do not set a BAM URL at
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

**Restart.** This is the only validator restart of the setup. Skip it if
your fork's install guide already restarted the validator with these
options. Restart the validator in a restart window, by your own
maintenance procedure. When this host is the backup, leave the primary
serving and voting while the backup restarts. When it is a voting node with
a standby, follow your failover procedure first.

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

- The second command prints the two required options with their values,
  `--mev-inject` if you set it, and any optional limits you added. If the unit
  starts the validator through a script, look at the validator's own process
  instead. The check of
  [step 3 of INSTALL.md](INSTALL.md#3-verify-validator) compares all seven
  options with their expected values and prints no other argument.
- The count of the log line is at least 1. If your validator logs to a file,
  search that file for `mev: accepting runners`.
- `/run/mev` shows your validator's account, `mevfeed` and `750`.
- The RPC answers `getVersion` with `4.5.2`.
- `getAccountInfo` reads the system program and answers with a
  `result.value` that is not `null`.

With the RPC options, also check the two requests that the module uses in
stage 2 to find other leaders. Run them when the validator is caught up.
They need `jq`, which is used for these two checks alone.

```bash
curl -fsS -X POST -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"getLeaderSchedule"}' http://127.0.0.1:8899 | jq -e '(has("error") | not) and (.result | type == "object" and length > 0)'
curl -fsS -X POST -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"getClusterNodes"}' http://127.0.0.1:8899 | jq -e '(has("error") | not) and (.result | type == "array") and any(.result[]; ((.tpuQuic // "") != "") or ((.tpu // "") != ""))'
```

Each must print `true`. The first then has a schedule that is not empty.
The second has at least one node with a `tpuQuic` or `tpu` address. At
`false`, an error or no output, stop before stage 2 and find the cause.
Never open the RPC to other hosts to make a check pass.

**Roll back the validator.** With active execution, first stop and disable
the runner as in section 15. Put the previous binary back the same way, with
the capabilities it had, remove the two options, `--mev-inject` if set, the
RPC options that you added, so that the RPC has its earlier options again
and stays private, the three limits from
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
options and `--mev-inject`. Run `sudo systemctl daemon-reload` if a unit file changed. The
restart of this rollback is then the only one.

## 6. Install the runner and the module

Everything is installed where only root can write. The module keeps its
version in its file name. The digest is read from the archive that you
checked in section 1, and the module is checked against it before anything is
installed and again afterwards.

```bash
export MODULE_SHA256="$(awk 'NR == 1 { print $1 }' module/SHA256SUMS)"
test -s module/libretsina_mev_module-v1.0.1-x86_64-linux-gnu.so && test -s mev-runner/target/release/mev-runner &&
    echo "${MODULE_SHA256:?no digest was read}  module/libretsina_mev_module-v1.0.1-x86_64-linux-gnu.so" | sha256sum --check --strict &&
    sudo test ! -e /opt/mev/bin/mev-runner && sudo test ! -e /opt/mev/lib/libretsina_mev_module-v1.0.1-x86_64-linux-gnu.so &&
    sudo install -d -o root -g root -m 0755 /opt/mev /opt/mev/bin /opt/mev/lib /etc/mev-runner &&
    sudo install -o root -g root -m 0755 -- mev-runner/target/release/mev-runner /opt/mev/bin/mev-runner &&
    sudo install -o root -g root -m 0644 -- module/libretsina_mev_module-v1.0.1-x86_64-linux-gnu.so /opt/mev/lib/libretsina_mev_module-v1.0.1-x86_64-linux-gnu.so &&
    echo "$MODULE_SHA256  /opt/mev/lib/libretsina_mev_module-v1.0.1-x86_64-linux-gnu.so" | sha256sum --check --strict &&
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
sudo -u mev-runner /opt/mev/bin/mev-runner --socket /dev/null/mev.sock --module /opt/mev/lib/libretsina_mev_module-v1.0.1-x86_64-linux-gnu.so --module-sha256 "${MODULE_SHA256:?no digest was read}" --set live_send=0 --set inject_enabled=0
echo "exit code $?"
```

- A line with `loaded module`, `runner ABI 1.2` and
  `module_version="1.0.1"` shows that the file loads on this host.
- The same line states the module ABI of the module. This runner loads a
  module ABI of major 1 with a minor of 2 or lower. Compare the value with
  the release notes of the module `v1.0.1` at
  [retsina-mev-module](https://github.com/RetsinaSoftware/retsina-mev-module/releases).
- Then the runner reports that it cannot connect to `/dev/null/mev.sock` and
  ends with exit code 2. That is the expected result.
- Exit code 4 is a failure. The module was not loaded, and the line before it
  names the cause. Do not go on before it is corrected.

This check does not attach to a validator. The start in section 9 is still
needed. Run it with exactly these two settings on a host with active
execution too, and never start the runner by hand with a key.

## 7. Settings

```bash
sudo install -o root -g root -m 0600 -- config/mev-runner.env /etc/mev-runner/mev-runner.env
sudo install -o root -g mev-runner -m 0640 -- config/arb.json /etc/mev-runner/arb.json
sudoedit /etc/mev-runner/mev-runner.env
```

Set this line. Leave the others unless your paths or port differ.

| Line | Value |
| --- | --- |
| `MEV_MODULE_SHA256=` | the digest that section 6 printed |

- `MEV_MODULE` and `MEV_MODULE_SHA256` are a pair. The runner loads the file
  only if it has that digest. With an empty digest nothing is loaded.
- `MEV_RPC` does not change `pool_refresh_rpc_url` in `arb.json`, which is
  `http://127.0.0.1:8899` by default. If your RPC has another port, set both
  before stage 2. The module's pool refresher uses that field. It is off by
  default, and feed only never uses the field.
- The settings file holds no address and no key. The shipped setup uses no
  key file. With active execution the module takes its address from the
  wallet file, and the path of that key file goes into the drop-in alone,
  never into the settings file.
- The settings file belongs to root with mode 0600. Only root can change what
  the runner loads.
- `config/arb.json` switches off the module's two metadata refreshers, with
  `humidifi_jupiter_metadata_refresh_enabled` and
  `scorch_jupiter_metadata_refresh_enabled` set to `false`. Everything else
  is the module's built-in default. These settings disable quote metadata
  requests to `127.0.0.1:8080`. Replacing the file with the empty JSON object
  `{}` would re-enable one refresher. The two settings concern those two
  venues only. For active execution, add the limits you choose and, on a
  first setup, the fields of the
  [First-time setup check](INSTALL.md#first-time-setup-check). This guide
  promises no market and no transaction.
  Other configurations come from the module's publisher.
- The shipped unit passes `live_send=0` and `inject_enabled=0` to the module,
  after everything else. These are the module's settings for a start without
  a key and without sending, and the settings file cannot override them.
  Only the drop-in of [Active execution](#stage-2-active-execution)
  replaces them.
- Optional CPU fields are in [Module CPUs](#module-cpus), and the limits of
  sending in [Module limits](#module-limits).

## 8. Service unit

```bash
sudo install -o root -g root -m 0644 -- systemd/mev-runner.service /etc/systemd/system/mev-runner.service
sudoedit /etc/systemd/system/mev-runner.service
sudo systemctl daemon-reload
systemd-analyze verify /etc/systemd/system/mev-runner.service
```

Edit every line marked `TAILOR`. Run `sudo systemctl daemon-reload` again
after every later edit of the unit, before it is started or restarted.
The only drop-in of this guide is `active.conf` of
[Active execution](#stage-2-active-execution). It replaces the command of
the unit and stays in force until it is removed, across updates of the
runner and the module.

| Line | Set it to |
| --- | --- |
| `After=` | the name of your validator's unit |
| `AllowedCPUs=` | CPUs the validator does not use. `--cpu` in the settings file must name one of them. The shipped list is an illustration, not a sizing |
| `MemoryMax=` | `24G` for the module `v1.0.1`, as shipped. The host needs that much memory free beside the validator. See [Memory limit and automatic restart](#memory-limit-and-automatic-restart) |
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

This starts the shipped runner, which is stage 1. Stage 2 comes only after
the checks of this section pass, in
[Active execution](#stage-2-active-execution).

Before the first start, check the installed files once more. They belong to
root, and the settings file has mode 600.

```bash
sudo stat -c '%U %G %a %n' /opt/mev/bin/mev-runner /opt/mev/lib/libretsina_mev_module-v1.0.1-x86_64-linux-gnu.so /etc/mev-runner/mev-runner.env /etc/mev-runner/arb.json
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
- [ ] The service runs as its own account and with the settings you chose.

```bash
systemctl show mev-runner -p User
tr '\0' ' ' < "/proc/$(systemctl show mev-runner -p MainPID --value)/cmdline"
```

The first prints `User=mev-runner`. As shipped, the second ends with
`--set live_send=0 --set inject_enabled=0` and names no key file. The
module's startup line then has `live_send=false`, and
`host_inject_enabled=true` when the validator runs with `--mev-inject`, as
in [step 6 of INSTALL.md](INSTALL.md#6-start-and-verify). In stage 2 the
command line ends with the three settings of the drop-in, and the further
checks are in [Verify stage 2](#verify-stage-2).

- [ ] The checks of section 4 still print `ok` for the ledger and for every
      validator key file. The trading wallet is not one of them.

## 10. Monitoring

| What | Command |
| --- | --- |
| State and restarts | `systemctl show mev-runner -p ActiveState -p NRestarts -p MemoryCurrent` |
| Runner and module log | `sudo journalctl -u mev-runner -f` |
| Session as the validator sees it | `mevStatus`, as in section 9 |
| Module event log | `sudo ls -l /var/lib/mev-runner/` |
| Injections, once `inject_enabled=1` is set | `injectEnabled`, `injectReceived` and `injectExecuted` of `mevStatus` |
| Stop further sending | `sudo systemctl stop mev-runner`. It cannot recall a submitted transaction |

With active execution, also watch the balance of the dedicated wallet.
Watch for a restart count that grows, for `dropped` in the runner's stats line
and for the size of the event log. The metrics and log lines of the feed are
described in [METRICS.md](https://github.com/RetsinaSoftware/mev-runner/blob/v1.0.0/docs/mev/METRICS.md),
and all runner options, exit codes and detach reasons in
[OPERATOR.md](https://github.com/RetsinaSoftware/mev-runner/blob/v1.0.0/docs/mev/OPERATOR.md). Both
are in `mev-runner/docs/mev/` of this archive.

<a id="memory-and-planned-restart"></a>

### Memory limit and automatic restart

The shipped unit sets `MemoryMax=24G`. Keep that much memory free beside the
validator. Memory use can grow over days until it reaches this limit.
If the kernel stops the runner at that limit, systemd starts it
again after 5 seconds. This does not restart the validator. No scheduled
restart is needed.

The kernel can stop the runner at any moment, also in your own leader slots.
With a lower limit this can happen more often. Do not run the module `v1.0.1`
with less than `12G`.

This shows the last start and the memory in use, in bytes. It also counts file
cache, such as that of the event log, which the kernel can free before it
stops the runner.

```bash
systemctl show mev-runner -p ActiveEnterTimestamp -p MemoryCurrent
```

What every start of the runner does, automatic or by hand.

- The module learns the pools again from the feed as they trade. The settings
  and the event log stay.
- The module can take about 15 minutes before it trades again. Until it is
  ready it sends no trades. The command below shows whether it is ready.
- With active execution the drop-in stays in force, so sending resumes by
  itself. The loss count of [Module limits](#module-limits) starts again at
  zero. A transaction that was already submitted can still land.

```bash
RUN_ID="$(systemctl show mev-runner --value -p InvocationID)" && [ -n "$RUN_ID" ] &&
    sudo journalctl _SYSTEMD_INVOCATION_ID="$RUN_ID" --since '-2min' --no-pager |
    grep -o 'arb_execution_ready=[a-z]*' | tail -n 1
```

`false` means wait. `true` means ready, which can also come sooner. If nothing
is printed, the module did not run in the last two minutes or started less
than a minute ago. Two warnings about a timeout after 15 minutes are normal.

**Restart by hand.** This is optional, for example for maintenance. The
command restarts the runner only if it is running. A stopped runner stays
stopped, and the validator is not restarted.

```bash
sudo systemctl try-restart mev-runner
```

**Pick the time of a restart by hand.** In stage 1 any time is fine. In stage
2 restart outside your own leader slots, with at least 20 minutes until the
next one. This command only reads from the validator's own RPC and shows when
such a gap starts and how long it is. It takes half a minute, to measure the
slot time.

```bash
python3 - <<'EOF'
import json, time, urllib.request

def rpc(method, *params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    request = urllib.request.Request("http://127.0.0.1:8899", body, {"Content-Type": "application/json"})
    reply = json.load(urllib.request.urlopen(request, timeout=30))
    if "error" in reply:
        if "not in the leader schedule" in reply["error"]["message"]:
            return {}  # no own leader slots in that epoch
        raise SystemExit(f"{method} failed: {reply['error']}")
    return reply["result"]

me = rpc("getIdentity")["identity"]
first, started = rpc("getSlot", {"commitment": "processed"}), time.monotonic()
time.sleep(30)  # to measure the slot time
epoch = rpc("getEpochInfo", {"commitment": "processed"})
now = epoch["absoluteSlot"]
if now <= first:
    raise SystemExit("The validator makes no progress. Try again when it is caught up.")
minutes = (time.monotonic() - started) / (now - first) / 60
end = now - epoch["slotIndex"]
slots = []
for _ in range(2):  # this epoch, and the next one once its schedule is known
    schedule = rpc("getLeaderSchedule", end, {"identity": me})
    if schedule is None:
        break
    slots += [end + i for i in schedule.get(me, []) if end + i >= now]
    end += epoch["slotsInEpoch"]
if end <= now:
    raise SystemExit("The validator has no leader schedule yet. Try again later.")
marks = [now, *slots, end]
gaps = [((a - now) * minutes, (b - a) * minutes) for a, b in zip(marks, marks[1:])]
print(f"{me} has {len(slots)} leader slots in the next {(end - now) * minutes / 60:.0f} hours")
good = [g for g in gaps if g[1] >= 20][:5]
for start, length in good or [max(gaps, key=lambda g: g[1])]:
    when = f"in {int(start) + 1} minutes" if start else "now"
    print(f"gap {when}, {int(length)} minutes long")
if not good:
    print("No gap has 20 minutes. This is the longest one.")
EOF
```

- Restart when the command prints `gap now` with 20 minutes or more. For a
  later gap, run it again at that time, because the times are estimates.
- The first line must name the identity your validator votes with. A backup
  without stake has no leader slots, so its whole time is one gap.
- With no gap of 20 minutes, take the longest one and restart when it starts.
  The module then misses your own leader slots until it is ready.
- Do not restart from a timer. It does not know your leader slots.

## 11. Troubleshooting

| Symptom | Likely cause and what to do |
| --- | --- |
| Runner exit 2, again every 5 s | The validator is down or replaying, or it refused the attach. Wait for `mev: accepting runners`. Then check that `--mev-runner-uid` is the number of `id -u mev-runner` and that `/run/mev` has mode 750 with the group `mevfeed` |
| Runner exit 3 | The validator's control protocol does not match the runner's, or the feed is larger than the runner accepts |
| Runner exit 4 | The module file does not have the digest of the settings file, a library of the requirements is missing, or the module refused its settings. The journal names the cause. An unreadable `arb.json` ends this way. With active execution, check the wallet file against [Active execution](#stage-2-active-execution) as well |
| The module's startup line has `host_inject_enabled=false` | The validator runs without `--mev-inject`. In stage 2 the module can still send over the network. Stop the runner if that is not intended. The option needs a validator restart |
| Runner exit 64 | `MEV_MODULE_SHA256` is empty, or `--cpu` names a CPU outside `AllowedCPUs=` |
| `status=226/NAMESPACE` | An `InaccessiblePaths=` line names a path that does not exist |
| `status=203/EXEC` | `/opt/mev/bin/mev-runner` is missing or not executable. With SELinux, run the `restorecon` command of section 8 and look at `sudo ausearch -m avc -ts recent` |
| `Result: oom-kill` | The kernel stopped the runner at `MemoryMax=`, or the host ran out of memory. Check that the limit is `24G` and that the host has that much free beside the validator. See [Memory limit and automatic restart](#memory-limit-and-automatic-restart) |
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

Before an update from the module `v1.0.0` to `v1.0.1`, raise the memory limit.
The unit keeps the limit it was installed with, `8G` as shipped with `v1.0.0`.
Set `MemoryMax=24G` with `sudoedit /etc/systemd/system/mev-runner.service` and
run `sudo systemctl daemon-reload`. The restart below puts it in force. See
[Memory limit and automatic restart](#memory-limit-and-automatic-restart).

The unit of `v1.0.0` also passes `--set wallet=${MEV_WALLET}`. Leave it as it is, because a return to `v1.0.0` needs it. The module `v1.0.1` warns at its start that this setting is deprecated, and feed only ignores it. With active execution the address must be that of your wallet file, or the module does not start.

**Replacement of `v1.0.1`.** The module `v1.0.1` was replaced under the same
file name. An installed copy does not update by itself. Check the SHA-256 of a
file to identify it. The
[notice](https://github.com/RetsinaSoftware/retsina-mev-module#replacement-of-module-v101)
has the digests of both builds. If the first build is installed, give the new
file a name of its own.

1. Download the new module and its `SHA256SUMS` into an empty directory. Run
   `sha256sum --check --strict SHA256SUMS` there while the file still has its
   original name.
2. Rename the checked file to a name that is not in `/opt/mev/lib` yet, such as
   `libretsina_mev_module-v1.0.1-replacement-x86_64-linux-gnu.so`.
3. Below, set `NEW` to that name and `NEW_SHA256` to the digest of the
   replacement in the notice. The first build stays in `/opt/mev/lib` for a
   rollback.

After the restart, a profit share line with `no upper limit` in the journal
shows that the replacement is running. See
[Stage 2](#stage-2-active-execution).

For any other version, put the new file into an empty directory. Set `NEW` to
its file name and `NEW_SHA256` to the published digest.

Run the commands in the directory of the new file. You must set both values.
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

If the commands stop because the file or the backup is already there, do not
delete anything. Check two things.

- The second `sha256sum` line prints `OK` for the installed file.
- The settings backup exists and names the previous module file with its
  digest, not the new file. This shows both lines.
  `sudo grep '^MEV_MODULE' "/etc/mev-runner/mev-runner.env.before-$NEW"`

Go on below only if both are true. Otherwise start over. Rename the checked
download to another unused name, set `NEW` to it and run the commands again.
They copy the settings file as the new backup, so it must still name the
previous module file.

With active execution the drop-in stays in force, so signing and sending
resume with the new module at its start. Before the edit below, stop the
runner with `sudo systemctl stop mev-runner`. Go on only when you trust the
replacement and have reviewed [Module limits](#module-limits) for it. The
`restart` below then starts the stopped runner. A runner that you disabled
stays disabled after it, so use `sudo systemctl enable --now mev-runner`
there.

```bash
sudoedit /etc/mev-runner/mev-runner.env
sudo systemctl restart mev-runner
```

In the editor change `MEV_MODULE` to `/opt/mev/lib/` with the new file name and
`MEV_MODULE_SHA256` to the new digest, both in one edit, and nothing else. The
restart leaves a short gap in the feed. Then run the checks of section 9
again, and with active execution the checks of
[Verify stage 2](#verify-stage-2) on the current start.

Keep the previous module file in `/opt/mev/lib`. Each build needs a file name
of its own there, also a replacement of the same version, so that an update
never overwrites a file that a runner has loaded.

## 13. Roll back the module

The backup of the settings file still names the previous module file and its
digest. `NEW` is the file name of the update you take back. The name is
checked as in section 12 before it is used.

With active execution, first stop the runner with
`sudo systemctl stop mev-runner`. Signing and sending resume with the
previous module at the restart below, so review
[Module limits](#module-limits) for it before you run the block.

**Check `arb.json` before restarting, even in feed-only mode.** The backup
restores only `mev-runner.env`. Check the file named by `MEV_CONFIG` in the
backup, normally `/etc/mev-runner/arb.json`.

The replacement `v1.0.1` ignores `profit_tip_max_lamports`. Module `v1.0.0`
and the original `v1.0.1` refuse to start with a value below `50000000`
lamports, including zero. If the field is absent or already a valid integer
of at least `50000000`, leave it alone. Otherwise remove the field to use the
original default of `50000000` lamports. Keep the JSON valid.

```bash
MODULE_NAME='^[A-Za-z0-9_][A-Za-z0-9_.-]*\.so$'
[[ "${NEW:?set it to the file name of the update}" =~ $MODULE_NAME ]] &&
    sudo test -s "/etc/mev-runner/mev-runner.env.before-$NEW" &&
    sudo install -o root -g root -m 0600 -- "/etc/mev-runner/mev-runner.env.before-$NEW" /etc/mev-runner/mev-runner.env &&
    sudo systemctl restart mev-runner
```

Run the checks of section 9 again. Remove an older module file only when no
settings file names it any more. With active execution, repeat the checks
of stage 2 afterwards, as in section 12.

## 14. Update or roll back the runner

A later runner release is built from its own source, as in section 3. The
module and the settings stay. Set `NEW_RUNNER` to the path of the new
`mev-runner` binary.

With active execution the drop-in stays in force. Before either block
below, stop the runner with `sudo systemctl stop mev-runner`, and go on only
when you trust the replacement. Signing and sending resume at the restart
that ends the block.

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

Run the checks of section 9 after either. With active execution, repeat the
checks of stage 2 afterwards, as in section 12.

## 15. Back out

```bash
sudo systemctl disable --now mev-runner
```

The module then submits nothing further. A transaction that was already
submitted cannot be recalled. With active execution, then remove
the drop-in and the wallet file as in
[Stop and return to feed-only](#stop-and-return-to-feed-only),
and leave the runner disabled.

Then remove `--mev-socket`, `--mev-runner-uid` and `--mev-inject` from the
validator's arguments, with the three limits from [Larger accounts](#larger-accounts)
if added and any other feed setting you added. On `rino-jito`, to return to
BAM, restore in that same edit only the BAM settings used before, the
earlier `--bam-url` and with it `--bam-direct` only if it was used. Run
`sudo systemctl daemon-reload` if a unit file changed. Then restart the
validator once in a restart window, by your own procedure. The feed is then
off. To leave this validator build as well, use the rollback of section 5.
