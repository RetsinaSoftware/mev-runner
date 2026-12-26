# mev-runner v1.0.0

`mev-runner` attaches to the MEV feed of a [rino-jito](https://github.com/RetsinaSoftware/rino-jito)
or [rino-agave](https://github.com/RetsinaSoftware/rino-agave) validator and
passes its records to one module, a shared library.

> **First install with the Retsina MEV module.** Follow the
> [installation guide](https://github.com/RetsinaSoftware/mev-runner/blob/main/INSTALL.md).
> The archive it uses is an asset of the
> [`v1.0.0` release](https://github.com/RetsinaSoftware/mev-runner/releases/tag/v1.0.0),
> and that page states its SHA-256.

This repository is the runner on its own. It holds the crates `mev-runner` and
`mev-api`, with their source unchanged from `rino-jito` `v4.5.2`. Building
it does not need the validator's source.

The runner has a version of its own. A new runner release is made when the
source, the dependencies or the toolchain of the runner change. A validator
release that leaves them unchanged needs no new runner release.

| | |
| --- | --- |
| Runner release | `v1.0.0` |
| Version of the crates `mev-runner` and `mev-api` | `1.0.0` |
| Source taken from | [rino-jito](https://github.com/RetsinaSoftware/rino-jito/tree/v4.5.2) `v4.5.2` |
| Control protocol (validator and runner) | `1.6` |
| Module ABI (runner and module) | `1.2` |
| Rust toolchain | `1.99.1`, pinned in `rust-toolchain.toml` |
| Supported target | 64-bit little-endian Linux with glibc |

## Compatibility

This table is about protocol compatibility. It lists the validator releases
whose control protocol was compared with this runner's when the release was
made. It does not cover validator releases made later.

| `rino-jito` release | Control protocol |
| --- | --- |
| [`v4.5.1`](https://github.com/RetsinaSoftware/rino-jito/tree/v4.5.1) | `1.6` |
| [`v4.5.2`](https://github.com/RetsinaSoftware/rino-jito/tree/v4.5.2) | `1.6` |

- [`rino-agave` `v4.5.2`](https://github.com/RetsinaSoftware/rino-agave/tree/v4.5.2)
  was released after this runner. It has control protocol `1.6` and names
  this runner as compatible.
- The runner and the validator need the same control protocol major. A session
  runs at the lower of the two minors. For a validator release that is not in
  the table, compare its control protocol with the one above.
- The runner loads a module whose ABI major equals its own and whose ABI minor
  is not higher. It exits with code 4 otherwise.
- A `rino-jito` validator with the feed on does not run BAM. The two exclude
  each other. `rino-agave` has no BAM.

## Build

Install Rust with [rustup](https://rustup.rs) and a C linker (`gcc` or
`clang`). Then run these commands in this directory.

```bash
cargo build --release --locked -p mev-runner
sha256sum target/release/mev-runner
```

`--locked` uses exactly the dependency versions of `Cargo.lock`. They are the
versions that the workspace of `rino-jito` `v4.5.2` pins.

The tests of both crates need the validator's workspace and are run there. For
that reason a manifest here has no development dependencies.

## Source only

The runner is released as source only. No `mev-runner` binary is published,
here or elsewhere. Build it with the command above, on the kind of host that
will run it.

The first-install archive of the `v1.0.0` release holds this source,
unchanged, and no runner binary either.

## Module

The source in this repository includes no module and no binary. The runner
loads any module that implements the ABI in
[docs/mev/module-abi.md](docs/mev/module-abi.md). A minimal one in C is in
[docs/mev/examples/](docs/mev/examples/README.md).

The Retsina MEV module is a proprietary binary with a version of its own. It
is not built from this repository, and the Apache-2.0 license of this
repository does not cover it. Its terms of use are provided separately by its
publisher, and nothing here grants a license for it.

- **Where it is.** The module `v1.0.0` is released as
  [retsina-mev-module `v1.0.0`](https://github.com/RetsinaSoftware/retsina-mev-module/releases/tag/v1.0.0),
  with its `SHA256SUMS`. The same file, byte for byte, is inside the
  first-install archive of the
  [`v1.0.0` release](https://github.com/RetsinaSoftware/mev-runner/releases/tag/v1.0.0)
  of this repository. That archive and its `.sha256` are the only assets of
  the release. The tag and the source archives that GitHub makes from it hold
  source only.
- **How it is set up.** The
  [installation guide](https://github.com/RetsinaSoftware/mev-runner/blob/main/INSTALL.md)
  gives the runner an account of its own that cannot log in, and starts the
  module without a key and with sending switched off.
- **What it does.** It looks for arbitrage after swaps. While the validator
  leads a slot, for a single triggering transaction the module compares the
  eligible routes by estimated net profit and selects at most one to build.
  Separate triggers stay independent. Inclusion, the position in the block
  and a profit are not guaranteed.

## Run

For a first installation with the Retsina MEV module, use the
[installation guide](https://github.com/RetsinaSoftware/mev-runner/blob/main/INSTALL.md)
and its service unit. For any other module, the command is this.

```bash
target/release/mev-runner --socket /run/mev/validator.sock \
    --module /opt/mev/lib/module.so \
    --module-sha256 "${MODULE_SHA256:?set it to the digest of the module}"
```

- `--socket` is the path the validator was given as `--mev-socket`.
- `--module-sha256` makes the runner load the module only if the file has that
  digest. Take the digest from the publisher of the module, or from your own
  build of it. Do not compute it from the installed file.
- The runner refuses to run as root. In production give it a user of its own
  and tell the validator with `--mev-runner-uid`.

All options, the reference systemd unit and the installation of a module are
in [docs/mev/OPERATOR.md](docs/mev/OPERATOR.md).

## Documentation

`docs/mev/` is the documentation of `rino-jito` `v4.5.2`.

| Document | For |
| --- | --- |
| [INSTALL.md](https://github.com/RetsinaSoftware/mev-runner/blob/main/INSTALL.md) | a first installation with the Retsina MEV module, on either validator |
| [docs/mev/OPERATOR.md](docs/mev/OPERATOR.md) | running the runner, with all options |
| [docs/mev/METRICS.md](docs/mev/METRICS.md) | metrics, log lines and budgets |
| [docs/mev/module-abi.md](docs/mev/module-abi.md) | the C ABI of a module (normative) |
| [docs/mev/feed-format.md](docs/mev/feed-format.md) | the wire format of the feed (normative) |
| [docs/mev/examples/](docs/mev/examples/README.md) | a minimal module in C |
| [docs/mev/DESIGN.md](docs/mev/DESIGN.md) | overview of the design |

`INSTALL.md` is on the branch `main` and in the first-install archive. It was
added after the tag `v1.0.0` and is not in the tagged source.

The pages in `docs/mev/` were written for the validator's tree. Where they name
`agave-validator`, `mev-placeholder-module` or a path under `core/`,
`runtime/` or `mev-host/`, that is in [rino-jito](https://github.com/RetsinaSoftware/rino-jito) at the tag
`v4.5.2`. A tag in these pages is a tag of the validator. The build command
for this repository is the one above.

## Security

Load only a module you trust. It sees the whole subscribed feed, including
transactions executed as leader before the block is public, and can reach
whatever the runner's user can.

## License

The source in this repository is Apache-2.0. See [LICENSE](LICENSE).
