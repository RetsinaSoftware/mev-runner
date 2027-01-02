# mev-runner v1.0.0

The standalone source of `mev-runner`, under a version of its own. The crates
`mev-runner` and `mev-api` have the version `1.0.0`.

| | |
| --- | --- |
| Source taken from | [rino-jito](https://github.com/RetsinaSoftware/rino-jito/tree/v4.5.2) `v4.5.2` |
| Control protocol | `1.6` |
| Module ABI | `1.2` |
| Rust toolchain | `1.99.1` |
| Target | 64-bit little-endian Linux with glibc |

## Protocol compatibility

The validator releases whose control protocol was compared with this runner's
when the release was made. Later validator releases are not covered.

| `rino-jito` release | Control protocol |
| --- | --- |
| [`v4.5.1`](https://github.com/RetsinaSoftware/rino-jito/tree/v4.5.1) | `1.6` |
| [`v4.5.2`](https://github.com/RetsinaSoftware/rino-jito/tree/v4.5.2) | `1.6` |

The runner and the validator need the same control protocol major. A session
runs at the lower of the two minors.

[`rino-agave` `v4.5.2`](https://github.com/RetsinaSoftware/rino-agave/tree/v4.5.2)
was released after this runner. It has control protocol `1.6` and names this
runner as compatible.

## Contents

- The crates `mev-runner` and `mev-api`, their source unchanged from
  `rino-jito` `v4.5.2`, with a workspace manifest and a `Cargo.lock`
  reduced to what the two crates use. Every locked dependency has the version
  and checksum that the validator's workspace pins.
- `docs/mev/`, the documentation of `rino-jito` `v4.5.2`.
- No development dependencies, and not the `tests/` directories of the two
  crates. Some test code remains inline in the source files, which are
  unchanged. The tests cannot be built or run here. They need the full
  validator workspace, `rino-jito` `v4.5.2`.

## Build

```bash
cargo build --release --locked -p mev-runner
```

The runner is released as source only. No `mev-runner` binary is published.

## Module

The source of this release includes no module and no binary. The tag
`v1.0.0` and the source archives that GitHub makes from it are unchanged.

Added to the release page after the tag, as its only assets, are two first-install archives, each with its `.sha256`.

- `mev-runner-v1.0.0-with-module-v1.0.1-x86_64-linux-gnu.tar.gz` holds the module `v1.0.1`. Use it for a new installation.
- `mev-runner-v1.0.0-with-module-v1.0.0-x86_64-linux-gnu.tar.gz` holds the module `v1.0.0` and is unchanged.

Each archive holds this source, unchanged, one version of the Retsina MEV module as a binary, a service unit, example settings and a full installation guide for that module. The guides on `main` are for the module `v1.0.1`. The short path is [INSTALL.md](https://github.com/RetsinaSoftware/mev-runner/blob/main/INSTALL.md), and all settings are in [OPTIONS.md](https://github.com/RetsinaSoftware/mev-runner/blob/main/OPTIONS.md). The [release page](https://github.com/RetsinaSoftware/mev-runner/releases/tag/v1.0.0) states the SHA-256 of both archives.

The archive and its unit start the module without a key and with sending
off. The guides on `main` call that stage 1, feed only. Their optional
stage 2 is
[active execution](https://github.com/RetsinaSoftware/mev-runner/blob/main/INSTALL.md#active-execution),
with a dedicated wallet and one drop-in, after stage 1 is verified. It
sends signed transactions and can spend real funds.

The module is proprietary and the Apache-2.0 license of this repository does
not cover it. The same module files are released as [retsina-mev-module](https://github.com/RetsinaSoftware/retsina-mev-module/releases) `v1.0.0` and `v1.0.1`.
See [README.md](README.md#module).

### Module v1.0.1

**Profit share.** The module pays 5% of the profit of each successful trade,
at most 0.05 SOL per transaction, to Retsina Software. This is built in and
cannot be turned off. This share applies to all versions of the Retsina MEV
module.

**Memory.** The module `v1.0.1` has no limit on its memory. Keep 24 GiB free
for it beside the validator and restart the runner every 3 days, as in
[Memory and planned restart](INSTALL.md#memory-and-planned-restart).
A later version will have a fixed limit.

Before leader slot injection, follow the
[First-time setup check](INSTALL.md#first-time-setup-check). It covers the
funding of the wallet and a first test of sending over the network.
