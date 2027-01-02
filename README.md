# mev-runner v1.0.0

`mev-runner` attaches to the MEV feed of a [rino-jito](https://github.com/RetsinaSoftware/rino-jito)
or [rino-agave](https://github.com/RetsinaSoftware/rino-agave) validator and
passes its records to one module, a shared library. It is optional, has a
version of its own and works with both forks. See the
[Rino overview](https://github.com/RetsinaSoftware).

> **The module `v1.0.1` was replaced.** The module and its first-install
> archive, first published on 1 January 2027, 21:01 MST (2 January 2027,
> 04:01 UTC), were replaced under the same names. The replacement has no upper
> limit on the profit share. Installed copies do not update by themselves. The
> [notice](https://github.com/RetsinaSoftware/retsina-mev-module#replacement-of-module-v101)
> lists the SHA-256 of both builds.

> **Install with the Retsina MEV module.** Start in the install guide of
> your fork. On a host whose validator runs as a systemd service under a
> non-root `User=`, one
> command in [INSTALL.md](INSTALL.md) builds the runner and installs the module
> bundled in the first-install archive. The installer never edits or restarts
> the validator. It starts the runner only if its isolation checks pass and
> you approve that separately. You enable the feed yourself in your fork's
> guide, and [step 3](INSTALL.md#3-verify-validator) checks it.
> Stage 1 is feed only,
> with the shipped runner that has no key and sends nothing. Stage 2 is
> optional. [Active execution](INSTALL.md#active-execution) then gives the
> module a dedicated funded wallet and turns on sending, which can spend
> real funds. Prepare a backup first and hand voting over only after the
> checks, as in [Voting handoff](INSTALL.md#voting-handoff).
> Everything else is in [OPTIONS.md](OPTIONS.md).

| | |
| --- | --- |
| Runner release | `v1.0.0`, a version of its own |
| Source taken from | [rino-jito](https://github.com/RetsinaSoftware/rino-jito/tree/v4.5.2) `v4.5.2`, unchanged |
| Control protocol (validator and runner) | `1.6` |
| Module ABI supported by `mev-runner` | `1.2` |
| ABI of Retsina MEV module `v1.0.1` | `1.1` |
| Rust toolchain | `1.99.1`, pinned in `rust-toolchain.toml` |
| Supported target | 64-bit little-endian Linux with glibc |

## Disclaimer

mev-runner and the Retsina MEV module are free to download and use. The module
takes a share of trading profit, 5% by default.

**You trade at your own risk.** Live trading can lose money, up to everything
in the trading wallet. The software is provided "as is", without warranty of
any kind. To the extent the law allows, Retsina Software is not liable for any
loss or damage from its use, including trading losses, lost deposits, fees,
missed profit and validator downtime. Nothing here is financial advice.

## Compatibility

- `rino-jito` [`v4.5.1`](https://github.com/RetsinaSoftware/rino-jito/tree/v4.5.1)
  and [`v4.5.2`](https://github.com/RetsinaSoftware/rino-jito/tree/v4.5.2) and
  `rino-agave` [`v4.5.2`](https://github.com/RetsinaSoftware/rino-agave/tree/v4.5.2)
  speak control protocol `1.6`.
- The runner and the validator need the same control protocol major. A session
  runs at the lower of the two minors.
- The runner loads a module whose ABI major equals its own and whose ABI minor
  is not higher. It exits with code 4 otherwise.
- A `rino-jito` validator with the feed on does not run BAM. `rino-agave` has
  no BAM.

## Build

Install Rust with [rustup](https://rustup.rs) and a C linker (`gcc` or
`clang`). Then run this in this directory.

```bash
cargo build --release --locked -p mev-runner
```

The runner is released as source only. No `mev-runner` binary is published.
Building it does not need the validator's source. The tests of both crates
need the validator's workspace and are run there.

## Module

The source in this repository includes no module and no binary. The runner
loads any module that implements the ABI in
[docs/mev/module-abi.md](docs/mev/module-abi.md).

The Retsina MEV module is a proprietary binary with a version of its own. The
Apache-2.0 license of this repository does not cover it. You may download, run
and redistribute the module free of charge, as long as you do not change it.
These terms apply to every released version, also where an older file says
that the terms are provided separately.

- **Where it is.** It is released as
  [retsina-mev-module `v1.0.1`](https://github.com/RetsinaSoftware/retsina-mev-module/releases/tag/v1.0.1).
  The same file, byte for byte, is inside the first-install archive of the
  [`v1.0.0` release](https://github.com/RetsinaSoftware/mev-runner/releases/tag/v1.0.0)
  of this repository, and that page states the archive's SHA-256. The tag and
  its source archives hold source only.
- **How it is set up.** [INSTALL.md](INSTALL.md) gives the runner an account
  of its own that cannot log in. The shipped unit starts the module without
  a key and with sending and injection switched off. That is stage 1.
  In the optional stage 2,
  [Active execution](INSTALL.md#active-execution) adds a dedicated
  wallet and one drop-in that turn on sending. The module can then send
  over the network outside your own leader slots. Injection stays off until
  a first trade is confirmed on chain, as in the
  [First-time setup check](INSTALL.md#first-time-setup-check).
- **How it is updated.** For a later compatible module, verify its SHA-256,
  install it under a new versioned filename, change `MEV_MODULE` and
  `MEV_MODULE_SHA256` together and restart only the runner. A replacement of
  the same version comes under the same name, so rename it after the check.
  Never overwrite a module file in place. See
  [Update the module](OPTIONS.md#12-update-the-module).
- **What it does.** It looks for arbitrage after swaps while the validator
  leads a slot. For a single triggering transaction it selects at most one
  route to build. Inclusion, the position in the block and a profit are not
  guaranteed.
- **Profit share.** The module pays 5% of the profit of each successful
  trade to Retsina Software. There is no upper limit. This is built in and
  cannot be turned off. This applies to the replacement build of the module
  `v1.0.1`. The module `v1.0.0` and the first build of `v1.0.1` also pay 5%
  by default, with a cap on the amount. For the rate and the
  calculation, see [Stage 2](OPTIONS.md#stage-2-active-execution).

  [Stop live sending before every deposit](INSTALL.md#before-every-deposit)
  because a split trade can swap the deposit or count it as profit.

## Documentation

| Document | For |
| --- | --- |
| [INSTALL.md](INSTALL.md) | the short installation with the Retsina MEV module |
| [OPTIONS.md](OPTIONS.md) | the full guide, with all settings, updates and rollback |
| [Module configuration](https://github.com/RetsinaSoftware/retsina-mev-module/blob/main/CONFIGURATION.md) | the settings of the Retsina MEV module, with examples |
| [docs/mev/OPERATOR.md](docs/mev/OPERATOR.md) | running the runner, with all options |
| [docs/mev/METRICS.md](docs/mev/METRICS.md) | metrics, log lines and budgets |
| [docs/mev/module-abi.md](docs/mev/module-abi.md) | the C ABI of a module (normative) |
| [docs/mev/feed-format.md](docs/mev/feed-format.md) | the wire format of the feed (normative) |
| [docs/mev/examples/](docs/mev/examples/README.md) | a minimal module in C |
| [docs/mev/DESIGN.md](docs/mev/DESIGN.md) | overview of the design |

`INSTALL.md` and `OPTIONS.md` are on the branch `main`, were added after the tag `v1.0.0` and are for the module `v1.0.1`. The release page has two first-install archives, one with the module `v1.0.1` and the original one with the module `v1.0.0`, which is unchanged. Each holds a full guide for its module under the name `INSTALL.md`. `OPTIONS.md` is the guide of the `v1.0.1` archive with additions for both forks, for the short path and for stage 2. The pages in `docs/mev/` are those of
[rino-jito](https://github.com/RetsinaSoftware/rino-jito) `v4.5.2`, and the
validator paths and tags they name are in that repository.

## Security

Load only a module you trust. It sees the whole subscribed feed, including
transactions executed as leader before the block is public, and can reach
whatever the runner's user can. In stage 2 it signs with the
dedicated wallet and can spend what that wallet holds. Never give it a
validator or vote key. The runner refuses to run as root.

## License

The source in this repository is Apache-2.0. See [LICENSE](LICENSE).
