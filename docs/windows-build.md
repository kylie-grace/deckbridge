# Windows host build and qualification

Qualified source code: `305ba2a02b9ea5fd63f902580c9333514d004ed1`, based on
upstream `502c1fb42ba068d7bbfedee493c1f7928b53eaf2`. Documentation-only commits
after that source build do not change the tested executable.

## Tooling and storage

The development workspace is `F:\ESP32Platform`. Source, dependency downloads,
caches, temporary files, toolchains and build outputs remain on F:. Preserve
20 GiB free. Existing Node 24 and VS2019/Windows SDK installations on C: were read
as tools; no system-wide PATH, Visual Studio installation or Mac software was
changed. This build used process-scoped environment configuration.

| Input | Version / verified identity |
| --- | --- |
| Node / pnpm | 24.22.1 / 12.21.0 |
| Rust / Cargo | 1.100.0, MSVC x86_64 target; `cargo --locked` |
| Rustup installer | 1.29.3, SHA256 `38027d51d69a5d05493627a0634dbea52d6cd793c8f072d2373d3f4163eec7db` |
| Existing compiler / SDK | MSVC 19.29.30158 (VS 2019), Windows SDK 10.0.19041.0 |
| Portable CMake | 4.5.1 ZIP SHA256 `bfe6eadb245dc8213e0d3feea316b520cb2aae92f5667ffd76059ba6b05c430c` |
| txiki runtime |`slim-v26.11.0-1`, Windows x86_64 slim-ffi |
| txiki ZIP SHA256 |`de73dded94692aa5576e9db5cd59ed24c98a5d75304c366e25cfe40e52756c81` |
| Installed txiki EXE SHA256 |`a6d4e25aafcce619b8a48e424c4086cd3f363c8e792a6635691142baa35d2376` |
| HIDAPI source |tag `hidapi-0.15.0`, commit `d6b2a974608dec3b76fb1e36c189f22b9cf3650c` |

Rustup came from the official [Rust installer distribution](https://rust-lang.github.io/rustup/installation/other.html)
and its published checksum; it was installed with `--no-modify-path --profile
minimal --default-toolchain 1.100.0` under the project's CARGO_HOME/RUSTUP_HOME.
CMake was the verified [Kitware portable ZIP](https://github.com/Kitware/CMake/releases/tag/v4.5.1).
The runtime ZIP was independently checked against the
[pinned upstream release](https://github.com/lukasMega/txiki.js-with-slim-builds/releases/tag/slim-v26.11.0-1)
before using `scripts/tjs-download.mjs`; its installed executable matched the
verified archive. No native DLL was borrowed from another DeckBridge release.

## Reproduce the build

Read the umbrella environment instructions and dot-source
`F:\ESP32Platform\src\esp32-platform\scripts\Enter-Project.ps1` in every shell.
Use existing tools where available. Pin the tools above, redirect Rust homes,
Cargo targets, Node compile cache, TEMP/TMP, pnpm store/cache/state and local
AppData to F:, and activate the existing x64 MSVC developer environment in the
current process only. No broad `mise install` is needed.

The exact session setup, bootstrap checksums, commands and logs are retained at
`F:\ESP32Platform\audit\host-build\20261123-deckbridge-windows`, including
`Enter-HostBuild.ps1`. Its compiler setup imports the installed VS2019 DevShell
module and calls `Enter-VsDevShell -SkipAutomaticLocation -DevCmdArguments
'-arch=x64 -host_arch=x64'`. Build jobs are limited to 2.

1. Provision the verified runtime at `vendor\txiki.js\build\tjs.exe`, setting
   `TJS` to that absolute F: path and `TXIKI_VERSION=slim-v26.11.0-1`.
2. Clone authoritative `https://github.com/libusb/hidapi.git` under F: and select
   `hidapi-0.15.0`. Configure with CMake generator `Visual Studio 16 2019`,
   architecture `x64`, an F: build directory, tests/hidtest off and an F: install
   prefix. Build Release with 2 jobs; copy its actual `hidapi.dll` into
   `vendor\hidapi\hidapi.dll` and set `HIDAPI_LIB` to that path.
3. From `rust/` run:

   ```powershell
   cargo build --locked --release -p deckbridge-native -p deckbridge-tray -j 2
   cargo test --locked --release -p deckbridge-native -j 2
   ```

   `CARGO_TARGET_DIR` must be the component's F: `rust\target` directory.
   Cargo.lock stayed unchanged. Set `DECKBRIDGE_NATIVE_LIB` to its release
   `deckbridge_native.dll` and `DECKBRIDGE_TRAY_BIN` to `deckbridge-tray.exe`.
4. Set `VERSION=0.24.2-freenove.305ba2a` for an identifiable private build.
   From `ts/` run `node build.mjs`, then from the repository root run
   `node scripts/compile.mjs` and
   `node scripts/package.mjs v0.24.2-freenove.305ba2a`. The standard package
   includes the tray/icons and embeds the source-built native/HIDAPI DLLs.
5. Preserve the executable, hashes, build metadata and license notices outside
   source Git. Upstream's Windows compiler may generate an untracked
   `deckbridge.exe` at repository root; preserve/check it in the F: artifact
   directory before cleaning that duplicate. Do not commit generated binaries.

The private staged ZIP additionally carries root DeckBridge and txiki MIT
licenses, BUILD_INFO.json and a qualification README alongside upstream's
HIDAPI/font notices. A complete transitive public-distribution license audit
remains separate. No public upload was performed.

## Observed checks

- Production TS, native/tray locked release build, standalone compilation and
  `--version` succeeded.
- 94 focused txiki tests passed: virtual driver 10, deck logic 17, client 23,
  hub 15, auth/persistence 12, HTTP/WS server 9 and VirtualDock lifecycle 8.
- 37 native Rust tests passed; earlier 65 Node-adapter tests and Chrome client
  regressions passed, including asymmetric Mini BMP pixels.
- The actual standalone EXE extracted its embedded DLLs into an F: fixture
  cache; their SHA256 values matched the source-built inputs.
- Isolated production-runtime HTTP/WS checks passed: pairing without physical
  deck hardware, Mini welcome, held-key model restart, unchanged MK.2 welcome,
  retained token, revoke and absent admin routes on the deck listener.
- Get-NetTCPConnection verified every live listener as 127.0.0.1 while the Mini
  dock was active. mDNS, daily ping and extensions were disabled. The owned
  process was stopped; no test listener or background bridge remains.

The first socket-binding probe delayed the Node test client long enough to
reuse an idle HTTP connection, producing ECONNRESET. The fixture now uses fresh
HTTP connections around that slow OS query; the complete check then passed.
No production source change was needed. Upstream startup logs display the
detected LAN address even in this loopback test; actual socket addresses above
were independently checked.

Official Elgato pairing/actions/profiles on both Macs and real FM1/physical
ESP32 tests remain owner-run/manual pending. These checks do not establish
Mac compatibility or the reported Elgato 7.6.1 behavior. LAN operation/firewall
configuration was not activated. Bit-for-bit repeat compilation was not tested;
the executable embeds a build timestamp.

## Staged private artifact

Directory: `F:\ESP32Platform\builds\host\deckbridge-305ba2a-windows`.

- EXE: 3,349,410 bytes; SHA256
  `059228da05b2f02f505092a2eeb915d3299d170e10aaae91840d198f2a8bad17`.
- ZIP: 2,617,636 bytes; SHA256
  `5d56ea52717eecec94bb92ed447e24322d0ce286b6b40ae58a471f129561bdcb`.
- `BUILD_INFO.json`, `SHA256SUMS.txt` and the private audit retain tool/input
  hashes and source provenance. F: retained over 42 GB free after qualification.
