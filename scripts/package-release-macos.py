#!/usr/bin/env python3
"""Package unchanged official Mac binaries with release-matched Mini JavaScript."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

CODE = "d0dcbcfeab00440015f1d07862000b2fbe13d1b5"
RUST = "5b011fba006b31ce52deda6d8473f8766888e9a8"
RUNTIME = "d8526ba1b6423e5121d1bc360c82e0dddf46291420cec6055547064587352d21"
START = r"""#!/bin/sh
set -eu
BASE=$(CDPATH= cd -P "$(dirname "$0")" && pwd)
if [ "$(uname -s)" != Darwin ] || [ "$(uname -m)" != arm64 ]; then
  printf '%s\n' 'Requires a native Apple Silicon macOS Terminal.'
  exit 1
fi
MAC_MAJOR=$(sw_vers -productVersion | cut -d. -f1)
case "$MAC_MAJOR" in ''|*[!0-9]*) exit 1 ;; esac
if [ "$MAC_MAJOR" -lt 26 ]; then
  printf '%s\n' 'Requires macOS 26+. Use the Windows LAN bridge route; do not upgrade macOS for this test.'
  exit 1
fi
cd "$BASE"
export DECKBRIDGE_NATIVE_LIB="$BASE/native/libdeckbridge_native.dylib"
export HIDAPI_LIB="$BASE/native/libhidapi.dylib"
export DECKBRIDGE_CACHE_DIR="$BASE/.state"
export DECKBRIDGE_NO_MDNS=1
export DECKBRIDGE_NO_DAILY_PING=1
export DECKBRIDGE_NO_EXTENSIONS=1
unset DECKBRIDGE_BIND
printf '%s\n' 'Private Mac-untested DeckBridge: open http://127.0.0.1:3000'
printf '%s\n' 'Elgato 7.6.1 same-computer pairing has a known issue. See README.'
exec "$BASE/runtime/tjs" run "$BASE/bundle.js" run --headless --cache-dir "$BASE/.state" --no-daily-ping --no-extensions
"""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("runtime", "native", "notices", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    repo = Path(__file__).resolve().parent.parent
    tree = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD:rust"], text=True).strip()
    if tree != RUST:
        raise ValueError("native tree differs from official release")
    subprocess.run(["git", "-C", str(repo), "diff", "--exit-code", CODE, "--",
                    "rust", "ts/src", "ts/build.mjs", "ts/package.json", "ts/pnpm-lock.yaml"], check=True)
    if sha(args.runtime.read_bytes()) != RUNTIME:
        raise ValueError("runtime archive digest mismatch")
    files = {}
    with ZipFile(args.runtime) as source:
        names = [n for n in source.namelist() if n.rsplit("/", 1)[-1] == "tjs"]
        if len(names) != 1:
            raise ValueError("expected one runtime")
        files["runtime/tjs"] = source.read(names[0])
    report = json.loads((args.native / "extraction.json").read_text())
    for name, item in report["libraries"].items():
        data = (args.native / name).read_bytes()
        if sha(data) != item["sha256"]:
            raise ValueError("native payload changed")
        files["native/" + name] = data
    files["provenance/native-extraction.json"] = (args.native / "extraction.json").read_bytes()
    files["bundle.js"] = (repo / "ts/dist/bundle.js").read_bytes()
    files["Start DeckBridge.command"] = START.encode()
    files["README.md"] = (repo / "docs/release-macos.md").read_bytes()
    files["licenses/DeckBridge-MIT.txt"] = (repo / "LICENSE").read_bytes()
    files["licenses/Preact-MIT.txt"] = (repo / "ts/node_modules/preact/LICENSE").read_bytes()
    for path in (repo / "scripts").glob("LICENSE-*.txt"):
        files["licenses/upstream/" + path.name] = path.read_bytes()
    for path in args.notices.rglob("*"):
        if path.is_file():
            files["licenses/" + path.relative_to(args.notices).as_posix()] = path.read_bytes()
    if not any(n.endswith("/IJG-FDCT-NOTICE.txt") for n in files):
        raise ValueError("IJG notice missing")
    metadata = {
        "version": "0.24.2-freenove.macmini.d0dcbcf", "code_commit": CODE,
        "official_release": "10c279268d8e95d9306400f6aac85a207777fabf", "native_rust_tree": RUST,
        "minimum_macos": "26.0", "architecture": "arm64", "mac_tested": False,
        "official_elgato_paired": False, "mach_o_modified_or_resigned": False,
        "public_distribution_audit_complete": False,
        "source_host_tests": {"typecheck": True, "txiki_passed": 94, "chrome_client_passed": True},
        "runtime_archive_sha256": RUNTIME, "packaging_script_sha256": sha(Path(__file__).read_bytes()),
        "files": {n: {"bytes": len(b), "sha256": sha(b)} for n, b in sorted(files.items())},
    }
    files["BUILD_INFO.json"] = (json.dumps(metadata, indent=2) + "\n").encode()
    files["SHA256SUMS"] = "".join(f"{sha(b)}  {n}\n" for n, b in sorted(files.items())).encode()
    args.output.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        dest = args.output / "DeckBridge-Freenove" / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    archive = args.output / "DeckBridge-Freenove-macOS26-arm64.zip"
    with ZipFile(archive, "w", ZIP_DEFLATED, compresslevel=9) as output:
        for name, data in sorted(files.items()):
            item = ZipInfo("DeckBridge-Freenove/" + name, (2026, 11, 23, 0, 0, 0))
            item.create_system = 3
            exe = name == "Start DeckBridge.command" or name == "runtime/tjs" or name.endswith(".dylib")
            item.external_attr = (0o100755 if exe else 0o100644) << 16
            item.compress_type = ZIP_DEFLATED
            output.writestr(item, data)
    value = sha(archive.read_bytes())
    (args.output / (archive.name + ".sha256")).write_text(f"{value}  {archive.name}\n", encoding="utf-8")
    print(json.dumps({"archive": str(archive), "bytes": archive.stat().st_size,
                      "sha256": value, "file_count": len(files), "mac_tested": False}, indent=2))


if __name__ == "__main__":
    main()
