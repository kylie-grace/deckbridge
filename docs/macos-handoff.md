# Apple Silicon handoff — source build required

Status: **no runnable patched Mac bundle assembled or tested**. The M1 Max Mac
Studio and M2 Max MacBook Pro both target arm64, but actual macOS/Elgato
qualification remains owner-run/manual pending after the screen work is ready.
No Mac access, install, signing change, service or Elgato modification occurred.

## Why the official Mac components cannot be reused

The latest observed official Mac release is `deckbridge-v0.24.2` at
`10c279268d8e95d9306400f6aac85a207777fabf`. Our qualified code is
`305ba2a02b9ea5fd63f902580c9333514d004ed1`, based on upstream
`502c1fb42ba068d7bbfedee493c1f7928b53eaf2`.
Both sources declare package version 0.24.2; the commit determines native ABI.

The Rust source trees differ:

| Source | Git tree for `rust/` |
| --- | --- |
| Official v0.24.2 | `5b011fba006b31ce52deda6d8473f8766888e9a8` |
| Qualified upstream baseline | `851706d44d2b76f07a92436a267e6211932d7ddb` |

Upstream `ba5ce15` added `badge: u32` to native `image_proc_transform`
immediately before the output-buffer arguments. The TypeScript FFI declaration
adds the corresponding argument. This is a changed calling interface, not just
a new optional UI feature. Our Mini change is TypeScript-only, but it inherits
this newer native ABI. Cargo.lock also changes `form_urlencoded` 1.2.2→1.2.3
and `url` 2.5.8→2.5.9.
[Native change](https://github.com/lukasMega/DeckBridge/compare/10c279268d8e95d9306400f6aac85a207777fabf...502c1fb42ba068d7bbfedee493c1f7928b53eaf2),
[current native signature](https://github.com/lukasMega/DeckBridge/blob/502c1fb42ba068d7bbfedee493c1f7928b53eaf2/rust/deckbridge-native/src/transform.rs),
[matching FFI](https://github.com/lukasMega/DeckBridge/blob/502c1fb42ba068d7bbfedee493c1f7928b53eaf2/ts/src/ffi/image-proc.ts).

Consequently, mixing the official release's native dylib with the newer JS
bundle is unsupported. A valid download digest or unchanged symbol name would
not make the calling interfaces match. No release dylib was substituted.

The exact-baseline CI run `45079420118` exposed only a gitleaks SARIF artifact,
not a matching Mac native build. Native platform packaging is tag-triggered in
the upstream release workflow. No matching official Mac component was found in
the inspected releases/CI metadata.
[Release](https://github.com/lukasMega/DeckBridge/releases/tag/deckbridge-v0.24.2),
[CI run](https://github.com/lukasMega/DeckBridge/actions/runs/45079420118).

Portable binary assembly on Windows stopped at this precondition. No Mac
binary was downloaded, no cross SDK/compiler or signing framework was installed,
and no Mach-O image/signature was modified. The qualified Windows ZIP is intact.
Evidence is retained at
`F:\ESP32Platform\audit\host-build\20261123-deckbridge-macos-handoff`.

## Manual exact-source route on one Apple Silicon Mac

This is a proposed, **Mac-untested** build route. First inventory existing tools
and approved project paths on that Mac. It requires an arm64 shell, existing
Apple command-line compiler/SDK, Node 24, pnpm 12, Rust/Cargo 1.100.0 and CMake.
Do not run a broad automatic tool installation, alter the official Elgato app,
or assume those prerequisites are already installed.

1. Obtain the private repository through approved existing authentication, and
   check out code commit `305ba2a02b9ea5fd63f902580c9333514d004ed1`.
   Retain licenses, history and lockfiles. Verify `uname -m` reports `arm64`
   and that Rust's host is `aarch64-apple-darwin`; avoid a Rosetta build.
2. Keep build/cache/temp outputs in the chosen Mac project area. Use Node 24 and
   pnpm 12 with `pnpm install --frozen-lockfile --ignore-scripts` from `ts/`,
   pointing its store/cache/state at the approved location. Use the pinned
   Rust toolchain, project Cargo target directory and `--locked`.
3. Build HIDAPI from source tag `hidapi-0.15.0`, commit
   `d6b2a974608dec3b76fb1e36c189f22b9cf3650c`, under the project area.
   Configure CMake with a project-local build/install prefix, explicit
   `CMAKE_OSX_ARCHITECTURES=arm64`,
   `HIDAPI_BUILD_HIDTEST=OFF` and `HIDAPI_WITH_TESTS=OFF`, then build/install
   Release with two jobs. Do not substitute a release's unknown native library.
4. From `rust/` run:

   ```sh
   cargo build --locked --release -p deckbridge-native -j 2
   cargo test --locked --release -p deckbridge-native -j 2
   ```

   The native library must come from this same source/lockfile. Inspect
   `rust/target/release/libdeckbridge_native.dylib` and the built HIDAPI dylib
   with `file`/`otool -L` before claiming a portable folder. Record the OS/SDK,
   tool versions, architecture, dependency paths and SHA256 hashes.
5. Obtain the unmodified official arm64 runtime from
   [txiki slim-v26.11.0-1](https://github.com/lukasMega/txiki.js-with-slim-builds/releases/tag/slim-v26.11.0-1):
   `txiki-slim-ffi-macos-arm64.zip`, 1,099,856 bytes, SHA256
   `d8526ba1b6423e5121d1bc360c82e0dddf46291420cec6055547064587352d21`.
   Verify the archive before use. Its separate runtime avoids appending a
   changed JS payload to a signed Mach-O executable.
6. Set `DECKBRIDGE_NATIVE_LIB` and `HIDAPI_LIB` to the newly built Mac dylibs.
   From `ts/` run
   `VERSION=0.24.2-freenove.305ba2a EMBED_NATIVE_LIBS=0 node build.mjs`.
   Return to the repository root for the example below. Run that readable JS
   bundle with the unmodified runtime instead of `tjs compile`:

   ```sh
   export DECKBRIDGE_NATIVE_LIB="$PWD/rust/target/release/libdeckbridge_native.dylib"
   export HIDAPI_LIB="$PWD/vendor/hidapi-install/lib/libhidapi.dylib"
   export DECKBRIDGE_CACHE_DIR="$PWD/.state"
   export DECKBRIDGE_NO_MDNS=1
   export DECKBRIDGE_NO_DAILY_PING=1
   export DECKBRIDGE_NO_EXTENSIONS=1
   ./runtime/tjs run ./ts/dist/bundle.js run --headless --bind 127.0.0.1 \
     --cache-dir "$DECKBRIDGE_CACHE_DIR" --no-daily-ping --no-extensions
   ```

   These example paths assume HIDAPI was installed at `vendor/hidapi-install`
   and the verified runtime was extracted to `runtime/tjs`. Adapt only to the
   recorded project paths. The CLI supports the separate-runtime invocation;
   the complete sequence has not been run on either Mac.

After a successful native build and local checks, a portable owner handoff
folder can contain the unmodified arm64 runtime, the matching native/HIDAPI
dylibs, the no-embed JS bundle and a readable `start.command` setting these paths
relative to itself. Include source/build provenance and all applicable notices.
Do not describe that folder as assembled or compatible until it actually exists
and is tested. Test both Macs independently; sharing arm64 architecture is not
proof of matching OS/SDK requirements.

If launch is blocked by system or organization policy, retain the actual error;
do not automatically disable security settings, change signing or alter Elgato.

## Owner qualification remains separate

Source-building the bridge does not resolve or verify the reported
[Elgato 7.6.1 same-host pairing issue](https://github.com/lukasMega/DeckBridge/issues/257).
No software downgrade or extra relay/VM infrastructure has been introduced.

The already-qualified [Windows package](windows-build.md) remains an alternative
bridge host for the first official Mac Elgato tests, with later deliberate LAN
activation. It does not install or replace the Elgato application on either Mac.
Mac pairing, dynamic images/actions/plugins, both layouts and each Mac's profile
behavior remain manual pending, alongside real FM1 and physical screen checks.
