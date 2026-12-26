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

The source of this release includes no module and no binary. A module file is
attached to this release only if one was approved for it, and the release page
then lists it with its checksums. See [README.md](README.md#module).
