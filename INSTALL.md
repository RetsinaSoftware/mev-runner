# Install mev-runner v1.0.0 with the Retsina MEV module v1.0.1

The installer includes the **Retsina arbitrage module v1.0.1**. No separate
download is needed. When you start `mev-runner.service`, the runner loads
the module automatically under the `mev-runner` account. Stage 1 is feed only.
It sends no transactions.

**First install.** You can install the runner while another validator is
running on this host. Keep the primary as the only voter.

- **Run the installer once.** Enter the name of the backup's unit. Protect the
  ledger and key directories of every validator on this host. The
  installer creates the `mev-runner` account and restarts no validator. If it
  offers to start the runner, press Enter to leave it off.
- **Add the `--mev-*` options only with the Rino binary.** Use the numeric
  user id that the installer printed. A stock validator does not start with
  these options.
- **Restart the backup once.** This loads the Rino binary and the options
  together. Make sure no other service will use `127.0.0.1:8899` when the
  backup starts. If the primary runs on this host and uses that port, do not
  stop or restart it. Give the backup another RPC port and set `MEV_RPC` to
  it, as in [Settings](OPTIONS.md#7-settings). The commands of this guide then
  need that port too.
- **Start the runner last.** Wait until the backup is caught up and
  [step 3](#3-verify-validator) passes.

## Before you start

Install and run `mev-runner` **on the same machine as the validator**.
It connects to the local feed socket as the separate `mev-runner` user.
Use the backup's unstaked identity and your existing `--vote-account`.
Keep the primary as the only voter.

Reuse the validator's build tools if installed here. The installer checks
[host compatibility](OPTIONS.md#requirements-of-the-host) before installation.

| Have ready | What you need |
| --- | --- |
| Validator | Loaded systemd unit with a non-root `User=`. The validator can still be stopped. |
| Protected directories | Real paths to the ledger and all validator key directories, including those used after promotion. The runner cannot access them. |
| Resources | CPUs reserved for the runner and 24 GiB of memory free beside the validator, for the [memory limit](#memory-limit-and-automatic-restart) |
| Feed only | No wallet, no address and no key. The installer asks for none. |
| Live trading only | A dedicated wallet with normal SOL for fees, tips and account rent and with wrapped SOL (WSOL) or USDC for trades, as a Solana JSON keypair file at `/etc/mev-runner/keys/wallet.json`. The module signs with it and takes its address from it. No address is set anywhere. |

Never use validator or vote keys. Never put a private key in the installer or the `.env` file.

**Before starting the runner**, verify the Rino `v4.5.2` backup is caught up
and ready for injection. [Step 3](#3-verify-validator) checks the feed socket,
runner UID, `--mev-inject` and private full RPC at `127.0.0.1:8899`.

**Only for [live trading](#active-execution)**, also review limits in
`/etc/mev-runner/arb.json` and check outbound QUIC access to leaders' TPU
ports. For sends outside your own leader slots, we recommend a Jito auth UUID
and Harmonic searcher access to help limit fees on failed trades. Both are
optional. The module also contacts Jito over HTTPS when both are off. See
[Off-window bundles](OPTIONS.md#off-window-bundles).

The supported module settings, with examples, are in
[Module configuration](https://github.com/RetsinaSoftware/retsina-mev-module/blob/main/CONFIGURATION.md).

- **First install** — Follow [rino-jito](https://github.com/RetsinaSoftware/rino-jito/blob/main/INSTALL.md) or [rino-agave](https://github.com/RetsinaSoftware/rino-agave/blob/main/INSTALL.md). Run [One command](#one-command) when prompted, then return to your fork's guide.
- **Already installed** — Go to [step 3](#3-verify-validator). Do not rerun the installer.
- **Module `v1.0.1` already installed** — It can be the first build, which was replaced under the same file name. The [notice](https://github.com/RetsinaSoftware/retsina-mev-module#replacement-of-module-v101) shows how to tell the two apart.

For module `v1.0.0`, use `INSTALL.md` from its original archive.
To update it to `v1.0.1`, follow
[Update the module](OPTIONS.md#12-update-the-module) of this branch, not of
that archive.

## One command

Have the [checklist items](#before-you-start) ready. The installer asks for
no wallet, no address and no key.

Review [install.py](install.py) first. Run it in a new, empty directory as
your regular operator account, never as root. The dry run is optional.
After a successful dry run, install with `python3 install.py` in that
directory to reuse the reviewed copy.

**Dry run**

```bash
curl -fsSLO https://raw.githubusercontent.com/RetsinaSoftware/mev-runner/main/install.py && python3 install.py --dry-run
```

**Install**

```bash
curl -fsSLO https://raw.githubusercontent.com/RetsinaSoftware/mev-runner/main/install.py && python3 install.py
```

- When it offers to start the runner, press Enter. Step 6 starts it.
- Then return to your fork's guide for the validator options and the one
  restart. Run the installer once only.
- If it lists a blocker, fix it and pass
  [Security verification](OPTIONS.md#security-verification) before any
  start.

<details>
<summary>Installer details and recovery</summary>

- It needs `curl`, `rustup` with `cargo`, a C linker, `sudo` and Python
  3.10 or later with `tarfile.data_filter`.
- Each command downloads the latest `install.py` from `main` and
  writes over one that is already there. After a successful dry run,
  `python3 install.py` in the same directory reuses that same copy.
- With `--dry-run` it downloads, builds and renders without `sudo` and
  installs nothing. It still writes to the caches of `cargo` and `rustup`
  and skips the privileged checks.
- After your approval of its plan it does steps 1, 2, 4 and 5. It never
  edits or restarts the validator.
- The start is offered only if `mev-runner` shares no group with root or
  the validator's account and is denied on every hidden directory. Your
  approval covers `systemctl daemon-reload` and the start of the runner
  alone.
- It prints the validator options with the runner's user id and three
  optional limits, as in [Larger accounts](OPTIONS.md#larger-accounts).
- The whole CPU list becomes `AllowedCPUs=`. A CPU from 0 to 1023 is
  eligible for a pin. In the order of your list the first goes to `--cpu`,
  the second eligible one to `engine_cpu_core` and the third to
  `scan_replica_cpu_core` in `arb.json`. With fewer eligible CPUs the
  threads share. See [Module CPUs](OPTIONS.md#module-cpus).
- It stops on a host where `/etc/mev-runner` or a drop-in of the unit
  already exists, and it writes over nothing.
- If it stops part way, it removes nothing and lists what it completed.
  Continue by hand with the matching manual step. An `arb.json` installed
  by hand in step 4 is the shipped file, so set the module CPUs afterwards.
- Load only a module you trust. It sees transactions before the block is
  public.

</details>

<details>
<summary>Manual install, steps 1 and 2, in place of the installer and before the validator restart</summary>

## Manual installation

Work in a new, empty directory and in one interactive bash shell. Stop at any
error and correct it before you go on.

## 1. Download, check and build

```bash
PKG=mev-runner-v1.0.0-with-module-v1.0.1-x86_64-linux-gnu &&
    curl -fLO "https://github.com/RetsinaSoftware/mev-runner/releases/download/v1.0.0/$PKG.tar.gz" &&
    echo "a9138fe0718bd7c823b5fcbbf4ceb5a23e8e4a46e7dad2010d079d911da0d15d  $PKG.tar.gz" | sha256sum --check --strict &&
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
validator's. This block prints the first two validator options for your
fork's guide only when that holds.

```bash
RUNNER_UID="$(id -u mev-runner)" && VALIDATOR_UID="$(id -u "${VALIDATOR_USER:?}")" &&
    [ "$RUNNER_UID" != 0 ] && [ "$RUNNER_UID" != "$VALIDATOR_UID" ] &&
    printf -- '--mev-socket /run/mev/validator.sock --mev-runner-uid %s\n' "$RUNNER_UID"
```

If no flags appear, check the two user IDs. The runner needs no validator key
or ledger access. For a recommended permission audit, see
[Security verification](OPTIONS.md#security-verification).

Then return to your fork's guide. Skip its installer item and go on there
with the runner's user id.

</details>

## 3. Verify validator

Your fork's guide set the validator options. This step configures and
restarts nothing. When the backup is caught up, its running validator has
all of these.

- `--mev-socket /run/mev/validator.sock`
- `--mev-runner-uid` with the output of `id -u mev-runner`
- `--mev-inject`
- `--full-rpc-api`, `--private-rpc`, `--rpc-bind-address 127.0.0.1` and
  `--rpc-port 8899`
- no `--bam-url`, `--bam-direct`, `--mev-gate-*` or `--public-rpc-address`

If one differs, stop and leave the runner off. Correct it with the guide of
your fork, `rino-jito` or `rino-agave`. Then check the socket and the RPC.

```bash
sudo test -S /run/mev/validator.sock && sudo stat -c '%U %G %a' /run/mev
curl -fsS -X POST -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"getVersion"}' http://127.0.0.1:8899; echo
```

It prints the validator's account, `mevfeed` and `750`, then `4.5.2`.

<details>
<summary>Check the arguments of the running process with one command</summary>

Set the name of the validator's unit.

```bash
VALIDATOR_UNIT=agave-validator.service
```

```bash
RUNNER_UID="$(id -u mev-runner)" &&
    PID="$(systemctl show "${VALIDATOR_UNIT:?}" -p MainPID --value)" &&
    tr '\0' '\n' < "/proc/${PID:?}/cmdline" | awk -v uid="$RUNNER_UID" '
        function put(f, x) { has[f] = 1; val[f] = x }
        k { put(k, $0); k = ""; next }
        /^--(mev-socket|mev-runner-uid|rpc-bind-address|rpc-port)$/ { k = $0; next }
        { i = index($0, "="); if (i) put(substr($0, 1, i - 1), substr($0, i + 1)); else put($0, "") }
        END {
            want["--mev-socket"] = "/run/mev/validator.sock"; want["--mev-runner-uid"] = uid
            want["--rpc-bind-address"] = "127.0.0.1"; want["--rpc-port"] = "8899"
            want["--mev-inject"] = want["--full-rpc-api"] = want["--private-rpc"] = ""
            for (f in want) printf "%s %s %s\n", (has[f] && val[f] == want[f] ? "ok  " : "FAIL"), f, want[f]
            for (f in has) if (f ~ /^--(bam-url|bam-direct|public-rpc-address|mev-gate-)/) print "FAIL remove", f
        }'
```

It must print seven lines of `ok` and no `FAIL`. The line of
`--mev-runner-uid` shows the output of `id -u mev-runner`. Both
`--option value` and `--option=value` pass. The check shows only these
expected values and never the validator's command line.

- If the unit runs a start script that stays the main process, every line
  fails. Set `PID` to the validator's own process, run the block again
  from its third line and compare by hand if in doubt.
- If your account cannot read that file in `/proc`, read it with
  `sudo cat` in place of the redirection.

</details>

<details>
<summary>Why these options</summary>

- The first two options are required and turn on the feed. `--mev-inject`
  lets the validator accept signed transactions from the runner's user id
  in its own leader slots. The shipped runner of stage 1 sends none.
- Stage 2 asks the loopback RPC for `getLeaderSchedule` and
  `getClusterNodes` to find other leaders. Here only the second needs
  `--full-rpc-api`. Check that the host has the capacity for the full API.
- After replay the validator's log has `mev: accepting runners`.
- More checks such as `getAccountInfo`, a binary backup and the rollback
  are in
  [section 5 of OPTIONS.md](OPTIONS.md#5-install-the-validator-and-restart-it).

</details>

<details>
<summary>Manual install, steps 4 and 5, in place of the installer</summary>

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
| settings | `MEV_RUNNER_ARGS=--cpu 2` | one CPU of `AllowedCPUs=` |
| unit | `After=` | your validator's unit |
| unit | `AllowedCPUs=` | CPUs the validator does not use |
| unit | `MemoryMax=` | `24G`, as shipped. See [Memory limit and automatic restart](#memory-limit-and-automatic-restart) |
| unit | `InaccessiblePaths=` | the real path of the ledger and of every directory with a validator key, one line each |

The settings file takes no address and no key. A missing path in
`InaccessiblePaths=` stops the unit from starting. See the
[Minimal working example](#minimal-working-example).

The module's own threads take their CPUs from `arb.json`. The manual
installation leaves that file as shipped, without CPU fields. To set them,
see [Module CPUs](OPTIONS.md#module-cpus) before step 6. After the installer
they are already set.

</details>

## 6. Start and verify

```bash
sudo systemctl daemon-reload && sudo systemctl enable --now mev-runner &&
    systemctl status mev-runner --no-pager
sudo journalctl -u mev-runner -n 20 --no-pager
```

- The status stays `active (running)`. While the validator replays, the
  runner exits with 2 and starts again every 5 s.
- The journal has no module error and a stats line every 10 s. On a busy
  feed its `completed_records` is higher a minute later.
- A `dropped` count of zero does not rule out shortened account data. Look
  for `truncated` in the validator's `mev-feed` log entries and see
  [Larger accounts](OPTIONS.md#larger-accounts).
- [`mevStatus`](docs/mev/OPERATOR.md#status-and-detach) on the validator
  shows `attached` and `injectEnabled` as `true`.

```bash
tr '\0' ' ' < "/proc/$(systemctl show mev-runner -p MainPID --value)/cmdline"; echo
RUN_ID="$(systemctl show mev-runner --value -p InvocationID)" && [ -n "$RUN_ID" ] &&
    sudo journalctl _SYSTEMD_INVOCATION_ID="$RUN_ID" --no-pager | grep -E 'SENDING_BUILT|max_tip_lamports'
```

- The command line ends with `--set live_send=0 --set inject_enabled=0` and
  names no key file.
- The startup line has `live_send=false` and `host_inject_enabled=true`.

<a id="memory-and-planned-restart"></a>

### Memory limit and automatic restart

The default limit of the runner is `MemoryMax=24G`. Memory use can grow over
days until it reaches this limit. If the kernel stops the
runner at that limit, systemd starts it again after 5 seconds. This does not
restart the validator. The module can take about 15 minutes before it trades
again. For details see
[OPTIONS.md](OPTIONS.md#memory-limit-and-automatic-restart).

**Stage 1 is complete here, and you can stop.**

## Active execution

Stage 2 is optional and comes only after step 6 passed. The module then
signs with a dedicated funded wallet and sends real transactions, also to
other leaders before this validator votes. Fees and losses are possible,
and nothing is guaranteed. Only one live runner may use that wallet. It
changes only the runner, with no installer run and no validator restart.

**Warning.** The installer's `--dry-run` does not test trading, and
`"dry_run": true` alone in `arb.json` does not stop every sender. Read the
no-send settings before you set it up with
[Stage 2, active execution](OPTIONS.md#stage-2-active-execution).

### Disclaimer

mev-runner and the Retsina MEV module are free to download and use. The module
takes a share of trading profit, 5% by default.

**You trade at your own risk.** Live trading can lose money, up to everything
in the trading wallet. The software is provided "as is", without warranty of
any kind. To the extent the law allows, Retsina Software is not liable for any
loss or damage from its use, including trading losses, lost deposits, fees,
missed profit and validator downtime. Nothing here is financial advice.

### First-time setup check

On a first setup, test sending over the network before leader slot injection.
This is a check, not a source of income. In our experience these sends earn
very little, and they can also lose money.

**Profit share.** The module pays 5% of the profit of each successful trade to
Retsina Software. There is no upper limit. This is built in and cannot be
turned off. This applies to the replacement build of the module `v1.0.1`. The
module `v1.0.0` and the first build of `v1.0.1` also pay 5% by default, with a
cap on the amount.

A deposit can also count as profit. See
[Before every deposit](#before-every-deposit).

5% is the default and the minimum rate. `profit_tip_bps` in `arb.json` can
raise it, from `500` (5%) to `5000` (50%). The amount has no upper limit.

The on-chain program measures net profit after fees and tips. For a trade that
starts and ends in the same token, it uses the balance gain. For different
tokens, it deducts the input value in the final token. It counts USDC, USDT
and USD1 as $1 each and uses the module's SOL/USD price for SOL conversions,
including SOL costs. Trades between SOL and dollar coins are off by default.

The startup log shows the rate once. With the default settings it reads

```text
arb profit share to Retsina Software: 5% of the profit of each successful trade, no upper limit
```

This startup message identifies the replacement. If it is missing, check the
file's SHA-256. Always verify downloads by SHA-256. Reloading `arb.json` can
change the rate without repeating this message. The next start shows the new
rate. An old cap setting is ignored, with one warning at the start.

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

**Fund the wallet.** Keep normal SOL in it for fees, tips and account rent.
Trades need wrapped SOL (WSOL) or USDC in the wallet's own associated token
accounts, and the module does not wrap SOL for you. To trade from SOL, keep
more than 0.022 WSOL there, as in [Wrap SOL](OPTIONS.md#wrap-sol).

**Trading account.** At the first start with live sending on, the module
creates one small on-chain account for the wallet, by itself. It costs about
0.0007 SOL, once, and the wallet needs a little more than 0.001 normal SOL for
it. With `"dry_run": true` or in feed-only mode it is not created. `MEV_RPC`,
the module's `rpc` setting, must be the validator's own RPC. Behind an outside
RPC service the module can in rare cases send that small transaction more than
once. After that first start, check it with this command. Before it, the
command prints nothing.

```bash
sudo journalctl -u mev-runner --no-pager | grep 'trading account'
```

Look for `is missing and is being created`, then `created, signature` and
`is ready; trades can start`. If the wallet has the account, the line says
`is already there; nothing to do`. With `cannot be created`, send normal SOL
to the wallet as in [Before every deposit](#before-every-deposit). With `is waiting for the RPC`, check `MEV_RPC` and the
validator. With `FAILED`, fix the cause in the line and restart the runner.

1. **Start without injection.** Use the drop-in of
   [stage 2](OPTIONS.md#stage-2-active-execution) as it is shown there, with
   `live_send=1` and `inject_enabled=0`. The module can still send over the
   network during your own leader slots. Before you start the runner there,
   set these fields in `arb.json`. Use the backup and the syntax check of
   [Module CPUs](OPTIONS.md#module-cpus).

   | Field | Default | Set it to |
   | --- | --- | --- |
   | `send_offwindow_via_jito_bundle` | `false` | `true` |
   | `arbn_scan_enabled`, `arbn_sim_enabled`, `arbn_live_enabled` | `false` | `true`, all three, for the wide search over the whole market |
   | `arbn_live_split_enabled` | `true` | `false` |

   `"dry_run": true` alone does not stop the wide search, as
   [Simulation without sending](OPTIONS.md#simulation-without-sending)
   explains.

   The last field keeps each trade of the wide search in one transaction. If a
   trade is split and only its first part lands, you can be left with another
   token, with up to about 0.1 SOL at risk by default. The loss limit does
   not count that.
2. **See bundles accepted.** Follow the journal and the event log, each
   command in its own terminal.

   ```bash
   sudo journalctl -u mev-runner -f | grep --line-buffered -E 'jupiter_arb tx (sent|landed|failed)'
   sudo tail -n 0 -F /var/lib/mev-runner/module-events.log | grep --line-buffered -E 'arbn_bundle_(post|result)'
   ```

   For about 15 minutes after every start the module sends no trade, even if
   the journal already says `trades can start`. Until then it is normal that
   the two commands above print nothing. This shows whether the module is
   ready.

   ```bash
   RUN_ID="$(systemctl show mev-runner --value -p InvocationID)" && [ -n "$RUN_ID" ] &&
       sudo journalctl _SYSTEMD_INVOCATION_ID="$RUN_ID" --since '-2min' --no-pager |
       grep -o 'arb_execution_ready=[a-z]*' | tail -n 1
   ```

   `false` means wait. `true` means ready, which can also come sooner. If
   nothing is printed, the module did not run in the last two minutes or
   started less than a minute ago. Two warnings about a timeout after 15
   minutes are normal.

   Then look for `jupiter_arb tx sent` with `send_path=jito_bundle`, or
   `arbn_bundle_post` with `accepted=true`. This shows that the module sends,
   not yet that a trade works on chain.
3. **Wait for the first landed arb.** The first sign is `jupiter_arb tx landed`,
   or `arbn_bundle_result` with `outcome=landed`, not `outcome=landed_failed`.
   Take the signature from `sig=` or `closing_sig=` and check it as in
   [Confirm a transaction](OPTIONS.md#confirm-a-transaction). Only a confirmed
   status without an error proves that the wallet, the token accounts and the
   arb program work. In our experience the wide search usually lands first. A
   first landing can take hours, and it depends on the market.
4. **Then turn on injection.** It uses the validator's `mevInject` path, which
   steps 1 to 3 do not test. Stop the runner with
   `sudo systemctl disable --now mev-runner` and set `inject_enabled=1` in the
   drop-in. Then start it. The validator is not restarted.

   ```bash
   sudo systemctl daemon-reload && sudo systemctl enable --now mev-runner
   ```

   A backup without stake has no leader slots, so you can check injection only
   after the [voting handoff](#voting-handoff). Injection too starts only about
   15 minutes after the start of the runner. Watch your first own leader
   window after that closely with
   `sudo journalctl -u mev-runner -f | grep --line-buffered mevInject`.
   - `mevInject result` with `ok_txs=1` is a trade in your own block. With
     `failed_txs=1` it failed there. With both at 0 it was not included, and a
     trade that would have failed normally shows this way too.
   - `mevInject rejected` gives the reason as `status=`.
   - To turn injection off, repeat the step with `inject_enabled=0`. To stop
     all sending at once, run `sudo systemctl disable --now mev-runner`.

### Verify stage 2

Only a confirmed signature verifies off-leader execution, and a quiet
market may produce no eligible trade. Local injection shows only in the
validator's own leader slots, after step 4 of the
[First-time setup check](#first-time-setup-check). See
[Verify stage 2](OPTIONS.md#verify-stage-2).

### Stop and return to feed-only

`sudo systemctl disable --now mev-runner` stops further sending at once. A
submitted transaction cannot be recalled. Before a feed-only start, follow
[Stop and return to feed-only](OPTIONS.md#stop-and-return-to-feed-only).

## Voting handoff

The backup started under its own standby identity with `--vote-account`.
Without that option v4.5.2 needs a restart to vote. Your failover procedure
makes the authorized voter for the current epoch available at promotion.

1. Keep the primary the only voter while you check the backup's health,
   sync and feed. Confirm a trade first if you test off-leader execution.
2. Stop the backup's runner with `sudo systemctl disable --now mev-runner`.
3. Follow your tested failover procedure. Fence the former primary first,
   preserve the required vote history and allow one voter only. Verify
   actual votes and sync on the new primary.
4. Decide the runner's mode. The stage 2 drop-in survives a stop, and the
   loss counter resets at startup. With the drop-in present, review the
   wallet and limits and check that no other runner trades with that
   wallet. Keep `inject_enabled=0` until a trade is confirmed, as in the
   [First-time setup check](#first-time-setup-check). For feed only,
   [remove the drop-in](#stop-and-return-to-feed-only) first.
5. Start it with `sudo systemctl enable --now mev-runner`. The new session
   gets the current identity at attachment. Check
   [stage 1](#6-start-and-verify) or [stage 2](#verify-stage-2).
6. Once `inject_enabled=1` is set, compare changes in `injectReceived` and
   `injectExecuted` in the validator's own leader slots, from about 15 minutes
   after the start of the runner. With
   `inject_enabled=0` no increase is expected. An off-leader trade cannot
   verify local injection.

Stop the runner if its checks fail. If voting fails, follow your monitored
failback procedure and keep a single voter throughout.

## Minimal working example

The validator arguments are in your fork's guide, and
[step 3](#3-verify-validator) checks them. These lines of
`/etc/mev-runner/mev-runner.env` matter here. The file holds no address and
no key.

```text
MEV_SOCKET=/run/mev/validator.sock
MEV_RPC=http://127.0.0.1:8899
MEV_RUNNER_ARGS=--cpu 2
```

<details>
<summary>Full example of the unit and arb.json</summary>

Use this example to check what the installer wrote. For a manual install,
edit the corresponding lines in the shipped files. Keep all other settings.
The paths are those of the `rino-agave` new backup host.

In `/etc/systemd/system/mev-runner.service`, set your validator's unit, your
reserved CPUs, your memory limit, the ledger and every validator key
directory, never the directory of the trading wallet.

```ini
[Unit]
After=agave-validator.service

[Service]
User=mev-runner
AllowedCPUs=2-5
MemoryMax=24G
InaccessiblePaths=/mnt/ledger/rino
InaccessiblePaths=/home/sol/rino-keys
```

The installer writes the whole `/etc/mev-runner/arb.json` as below for the
CPUs `2-5`. A manual install has the first two settings, and the CPU fields
are optional there. See [Module CPUs](OPTIONS.md#module-cpus).

```json
{
  "humidifi_jupiter_metadata_refresh_enabled": false,
  "scorch_jupiter_metadata_refresh_enabled": false,
  "engine_cpu_core": 3,
  "scan_replica_cpu_core": 4
}
```

</details>
