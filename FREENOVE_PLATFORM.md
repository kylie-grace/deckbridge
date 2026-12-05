# DeckBridge macOS package source — Freenove platform integration

This branch preserves the original project and adds a documented downstream
integration. Upstream README content remains below its entry-point link.
The guide does not change source/dependency license boundaries.

- Original source: https://github.com/lukasMega/DeckBridge
- Retained base: 10c279268d8e95d9306400f6aac85a207777fabf
- Reviewed development head: 7fc17eb0dba98ed36f956770f453da1b581bf868
- Qualified code checkpoint: d621189e6cb0170a7dc5872533e4b081732dcfdf
- Root source license: MIT; dependencies/assets remain separate.

## Downstream changes and date

Modified by ESP32 Platform contributors during 2026-11-22 through 2026-12-05;
this integration/publication note was prepared 2026-12-05. Original authorship,
source history and required notices are retained.

Reapplies Mini/model support to release v0.24.2 with its matching native ABI, Bonjour advertising, admin44661/Browser-deck44660, per-user app and login service packaging, and owner-diagnosed Apple-shell preflight fixes.

## Build and source

Read [Mac source/package build](docs/release-macos.md) and [app installation behavior](docs/macos-app.md). Preserve lockfiles and the exact native ABI. Intel/macOS15 and Apple-Silicon/macOS26 packages have separate native requirements. Do not promise that an unsigned package is signed or notarized.

The maintained workstation builds are recorded; a fresh external developer
machine has not been qualified. A documentation/notice-only publication commit
is not a new firmware build or physical result.

## Integration and data ownership

The corrected R3 path paired on the work Mac; this is not a complete R4 install/login or Intel pass. Preserve Independent JPEG Group and all Cargo/runtime/HID/font notices. Private test ZIPs are not cleared public release assets. Elgato7.6.1 had a documented same-host issue; record actual versions and do not silently downgrade a work computer.

On managed firmware install only a measured/checksummed ESP32-S3 raw app through
Launcher after verified current flash/SD backups and live ownership checks.
Never substitute a generated factory image, bootloader or partition table.
Use dynamic allocation rather than reserving all remaining flash for an app.

## Qualification

Work Mac corrected R3 paired; R4 package/login and Intel qualification incomplete.

Source inspection, host tests, successful compilation, ROM image verification
and actual hardware/owner use are distinct. Detailed pedal/update/store, second
Mac, outage/hold/profile and full-image restoration checks must not be inferred
from another result. Public binary/license clearance is separate from source
publication. No private backups, runtime pairing state or test ZIPs are included
as approved public artifacts.
