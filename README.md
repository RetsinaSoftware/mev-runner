# mev-runner v1.0.0

`mev-runner` attaches to the MEV feed of a [rino-jito](https://github.com/RetsinaSoftware/rino-jito)
or [rino-agave](https://github.com/RetsinaSoftware/rino-agave) validator and
passes its records to one module, a shared library.

> **Install with the Retsina MEV module.** On a host that runs a Rino `v4.5.2`
> validator, follow [INSTALL.md](INSTALL.md). Everything else is in
> [OPTIONS.md](OPTIONS.md).

| | |
| --- | --- |
| Runner release | `v1.0.0`, a version of its own |
| Source taken from | [rino-jito](https://github.com/RetsinaSoftware/rino-jito/tree/v4.5.2) `v4.5.2`, unchanged |
| Control protocol (validator and runner) | `1.6` |
| Module ABI (runner and module) | `1.2` |
| Rust toolchain | `1.99.1`, pinned in `rust-toolchain.toml` |
| Supported target | 64-bit little-endian Linux with glibc |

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
Apache-2.0 license of this repository does not cover it. Its terms of use are
provided separately by its publisher, and nothing here grants a license for
it.

- **Where it is.** It is released as
  [retsina-mev-module `v1.0.0`](https://github.com/RetsinaSoftware/retsina-mev-module/releases/tag/v1.0.0).
  The same file, byte for byte, is inside the first-install archive of the
  [`v1.0.0` release](https://github.com/RetsinaSoftware/mev-runner/releases/tag/v1.0.0)
  of this repository, and that page states the archive's SHA-256. The tag and
  its source archives hold source only.
- **How it is set up.** [INSTALL.md](INSTALL.md) gives the runner an account
  of its own that cannot log in, and starts the module without a key and with
  sending switched off.
- **What it does.** It looks for arbitrage after swaps while the validator
  leads a slot. For a single triggering transaction it selects at most one
  route to build. Inclusion, the position in the block and a profit are not
  guaranteed.

## Documentation

| Document | For |
| --- | --- |
| [INSTALL.md](INSTALL.md) | the short installation with the Retsina MEV module |
| [OPTIONS.md](OPTIONS.md) | the full guide, with all settings, updates and rollback |
| [docs/mev/OPERATOR.md](docs/mev/OPERATOR.md) | running the runner, with all options |
| [docs/mev/METRICS.md](docs/mev/METRICS.md) | metrics, log lines and budgets |
| [docs/mev/module-abi.md](docs/mev/module-abi.md) | the C ABI of a module (normative) |
| [docs/mev/feed-format.md](docs/mev/feed-format.md) | the wire format of the feed (normative) |
| [docs/mev/examples/](docs/mev/examples/README.md) | a minimal module in C |
| [docs/mev/DESIGN.md](docs/mev/DESIGN.md) | overview of the design |

`INSTALL.md` and `OPTIONS.md` are on the branch `main` and were added after
the tag `v1.0.0`. The first-install archive is unchanged and holds the
original full guide under the name `INSTALL.md`. `OPTIONS.md` is that guide
as updated online, with clarifications for both forks. The pages in `docs/mev/` are those of
[rino-jito](https://github.com/RetsinaSoftware/rino-jito) `v4.5.2`, and the
validator paths and tags they name are in that repository.

## Security

Load only a module you trust. It sees the whole subscribed feed, including
transactions executed as leader before the block is public, and can reach
whatever the runner's user can. The runner refuses to run as root.

## License

The source in this repository is Apache-2.0. See [LICENSE](LICENSE).
