# OpenRustyrian2000

A faithful, function-by-function Rust port of
[OpenTyrian2000](https://github.com/KScl/opentyrian2000), built on the
[rustyrian](https://github.com/Modusmundi/rustyrian) port of OpenTyrian and
verified against the original C the same way, at every step. The current
release is a release candidate, 1.0.0-rc.1.

Behaviour is meant to be identical to the C reference, frame for frame, sample
for sample, and file for file. The reference is OpenTyrian2000's Tyrian 2000
changes merged onto upstream OpenTyrian `26e40a2`, and was itself checked
against OpenTyrian2000 ([`porting/reference-validation/`](porting/reference-validation/)).
The only differences are recorded in
[`porting/divergences.md`](porting/divergences.md); per-function status is in
[`porting/STATUS.md`](porting/STATUS.md).

## Installing

Release archives are on the
[releases page](https://github.com/Modusmundi/openrustyrian2000/releases):
`openrustyrian2000-<version>-linux-<arch>.tar.gz`,
`openrustyrian2000-<version>-windows-<arch>.zip` and
`openrustyrian2000-<version>-macos-universal.zip` (check them against
`SHA256SUMS`). They do not include the game data: the
[Tyrian 2000 data](https://www.camanis.net/tyrian/tyrian2000.zip) is freeware,
downloaded from camanis.net, never redistributed.

1. Unpack the archive. Linux and Windows: an `openrustyrian2000/` directory;
   macOS: `OpenRustyrian2000.app` with `get-data.sh` and `README.txt` beside
   it.
2. Install the data with the archive's script, which downloads
   `tyrian2000.zip`, checks its SHA-256 and extracts the game files into the
   user data directory:
   - Linux, macOS: `sh get-data.sh` (needs curl and unzip);
   - Windows: `powershell -ExecutionPolicy Bypass -File get-data.ps1`.

   Or by hand: download the zip and extract every file of its `tyrian2000`
   folder, flat and with lowercase names, into the user data directory.
3. Run `openrustyrian2000` (Linux), `openrustyrian2000.exe` (Windows) or the
   app (macOS). The macOS builds are not notarized: the first time,
   right-click the app and choose Open (or allow it under System Settings →
   Privacy & Security).

The user data directory is `data` inside the user directory, which also holds
the configuration and saves: `$XDG_CONFIG_HOME/openrustyrian2000/data`, else
`~/.config/openrustyrian2000/data` (Linux, macOS), and
`%APPDATA%\openrustyrian2000\data` (Windows). The game looks for the data
where upstream does first (`--data=DIR`, a `data` directory next to the
executable, the current directory) and then in the user data directory
(divergence `D-PRODUCT-3`); if it finds none, it says where to download it
and where to put it.

## Layout

|Path|Contents|
|---|---|
|`crates/core`|All ported game logic, one module per upstream C file; no `unsafe`, no SDL. Owns the `Platform` trait.|
|`crates/harness`|Fake platform, `.ots` input scripts, virtual clock, call recording and `.jsonl` traces.|
|`crates/sdl`|`SdlPlatform`: the `Platform` trait on real SDL2 (bundled, statically linked).|
|`crates/oracle`|Upstream C built unmodified on the fake platform (`ot-ref-run`), bindings, mirrors and differential tests.|
|`xtask`|Repository automation (`cargo xtask --help`).|
|`porting/`|Inventory, per-function status, rules, divergences, upstream findings.|
|`tests/scenarios`|Input scripts and run parameters for trace comparisons (`demo-cycle`, `demo-menu`, the `journey-*` scenarios, `netplay-crossplay`).|
|`fuzz`|`cargo-fuzz` targets over the file parsers and the netplay state machine.|
|`vendor/opentyrian`|C reference (git submodule, pinned): OpenTyrian2000's Tyrian 2000 changes merged onto upstream OpenTyrian `26e40a2`, branch `t2k-26e40a2` of [Modusmundi/opentyrian2000](https://github.com/Modusmundi/opentyrian2000).|

## Building

Prerequisites: Rust (the toolchain in `rust-toolchain.toml` installs
automatically through rustup), and for the oracle: clang, pkg-config and the
SDL2 development headers (`brew install sdl2-compat pkg-config` on macOS;
`apt install clang-18 libclang-18-dev libsdl2-dev` on Debian/Ubuntu).

```sh
git clone --recurse-submodules https://github.com/Modusmundi/openrustyrian2000
cd openrustyrian2000
cargo xtask fetch-data        # freeware Tyrian 2000 data into data/, verified by SHA-256
cargo nextest run --workspace
```

Run the C reference on a scenario and inspect it:

```sh
cargo xtask ref-trace demo-cycle --release
cargo run --release -p rustyrian-oracle --bin ot-ref-run -- \
  --data data --userdir target/u --input tests/scenarios/demo-cycle.ots \
  --trace-out target/t.jsonl --until-ms 60000 --dump-frames target/frames --dump-every 100
```

Compare engines and check the gates:

```sh
cargo xtask parity journey-save-load          # C vs Rust: traces, user dirs, first differing frame
cargo xtask bench-ratio                       # Rust/C headless throughput, fails below 0.90
cargo xtask crossplay                         # a C and a Rust peer play netplay over 127.0.0.1
cargo xtask coverage && cargo xtask check-trace
cargo xtask shipped-trace demo-menu --binary target/release/openrustyrian2000  # shipped binary, headless, as the runners run
cargo xtask trace-cmp target/parity/demo-menu/c.jsonl target/shipped/demo-menu/rust.jsonl
cargo run -p rustyrian-oracle --example contact_sheet -- target/contact   # C|Rust image pairs
cargo xtask fuzz-seed && (cd fuzz && cargo +nightly fuzz run net_session)
```

`parity`, `bench-ratio` and `crossplay` take `--rust-runner PATH`; pointing it
at `ot-ref-run` checks the tooling C against C.

## Releasing

Pushing a tag `v<version>` (the workspace version in `Cargo.toml`) runs
`.github/workflows/release.yml`: five archives (Linux x86_64 and aarch64,
a universal macOS app, Windows x86_64 and aarch64), each smoke-tested on its
own OS, plus `SHA256SUMS`, a CycloneDX SBOM and build-provenance attestations,
in a draft GitHub release. The archives carry the binary, `README.txt`,
`get-data.sh` or `get-data.ps1` (from `packaging/`), `COPYING` and
`licenses/SDL2.txt`, and no data; the smoke tests fetch the data, run the
get-data script against the real zip and play once from the user data
directory.

The title screen shows `openrustyrian2000-<version>` (both engines), so the version
bump commit also re-blesses the packaged-smoke golden:
`cargo xtask parity demo-menu --bless`. Locally:

```sh
cargo xtask package --target x86_64-unknown-linux-gnu        # cargo auditable build + archive in target/package
cargo xtask package --target universal-apple-darwin \
  --binary arm64/openrustyrian2000 --binary x86_64/openrustyrian2000         # lipo + OpenRustyrian2000.app
cargo xtask trace-cmp tests/golden/demo-menu.jsonl t.jsonl  # packaged-smoke comparison
cargo xtask changelog                                        # CHANGELOG.md via git-cliff (cliff.toml)
```

Before publishing, run [`docs/manual-test-checklist.md`](docs/manual-test-checklist.md)
and record the results in the release issue.

## Process

See [`porting/RULES.md`](porting/RULES.md) for the porting rules, the
per-function recipe and the definition of "verified". `cargo xtask check-trace`
is the traceability gate run in CI.

## Licenses

OpenRustyrian2000 is GPL-2.0-or-later, like OpenTyrian; individual modules keep the
licenses of the files they port (see `porting/RULES.md`, R13). SDL2 is
zlib-licensed (`licenses/SDL2.txt`). The Tyrian 2000 data is not part of this
repository or the release archives: it is downloaded from camanis.net, which
lists it as freeware; the zip itself carries no license text.
