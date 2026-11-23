#!/usr/bin/env python3
"""Wrap verified private revision-2 payloads in a per-user Mac app installer.

No native binaries or JavaScript are rebuilt, patched or signed. Actual Mac
Gatekeeper, launchd and Elgato behavior require owner qualification.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import plistlib
import subprocess
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

INPUTS = {
    "arm64": ("c1adc007a3ef01df4c736f22c2f7ac4956b42ec50f48631fd9da50ef30a82384", 26),
    "x86_64": ("4c0924c4b44aea4e69940fc73ddcb793d3fedfa0b95c249a1bb70b210f2d7b00", 15),
}
LABEL = "xyz.katrax.deckbridge-freenove"
OWNER = "katrax.deckbridge-freenove.v1\n"
MANIFEST = "Contents/Resources/PAYLOAD-SHA256SUMS"
PACKAGE_REVISION = 4


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_revision2(path, architecture):
    checksum, _ = INPUTS[architecture]
    if digest(path.read_bytes()) != checksum:
        raise ValueError("Expected immutable private revision-2 input checksum")
    files = {}
    with ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise ValueError("Input archive CRC failed")
        for entry in archive.infolist():
            relative = PurePosixPath(entry.filename)
            if (len(relative.parts) < 2 or relative.parts[0] != "DeckBridge-Freenove"
                    or ".." in relative.parts or relative.is_absolute()
                    or ((entry.external_attr >> 16) & 0o170000) != 0o100000):
                raise ValueError("Unexpected input entry/path/type")
            name = PurePosixPath(*relative.parts[1:]).as_posix()
            if name in files:
                raise ValueError("Duplicate input file")
            files[name] = archive.read(entry)
    sums = {}
    for line in files["SHA256SUMS"].decode().splitlines():
        value, name = line.split("  ", 1)
        if name in sums or len(value) != 64:
            raise ValueError("Malformed input checksum manifest")
        sums[name] = value
    if set(sums) != set(files) - {"SHA256SUMS"}:
        raise ValueError("Incomplete input checksum manifest")
    for name, value in sums.items():
        if digest(files[name]) != value:
            raise ValueError("Input file checksum differs")
    info = json.loads(files["BUILD_INFO.json"])
    if info["architecture"] != architecture or info["package_revision"] != 2:
        raise ValueError("Input architecture/revision differs")
    if not any(name.endswith("IJG-FDCT-NOTICE.txt") for name in files):
        raise ValueError("Missing required retained JPEG notice")
    return files, info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-zip", type=Path, required=True)
    parser.add_argument("--architecture", choices=INPUTS, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mac-preflight", type=Path, required=True,
                        help="Recorded owner Mac read-only verification of the exact corrected ARM control")
    args = parser.parse_args()
    repo = Path(__file__).resolve().parent.parent
    if not args.output.resolve().is_relative_to(Path("F:/ESP32Platform").resolve()):
        raise ValueError("New artifacts must stay on approved F: project storage")
    checksum, minimum = INPUTS[args.architecture]
    source, old_info = read_revision2(args.base_zip, args.architecture)
    preflight_bytes = args.mac_preflight.read_bytes()
    preflight = json.loads(preflight_bytes)
    if (type(preflight.get("owner_mac_corrected_verification_exit")) is not int
            or preflight["owner_mac_corrected_verification_exit"] != 0
            or preflight.get("in_memory_recipe_exactly_matches_corrected_source") is not True):
        raise ValueError("Passing actual-Mac read-only verification is required")
    arm_control = (repo / "scripts/macos/control.sh").read_text(encoding="utf-8")
    arm_control = arm_control.replace("@@ARCH@@", "arm64").replace("@@MINOS@@", "26").encode()
    if digest(arm_control) != preflight["corrected_control_sha256_arm64"]:
        raise ValueError("Control source differs from the exact owner-verified correction")
    files = {"Contents/Resources/bridge/" + name: data for name, data in source.items()}
    # Keep the previous package's bytes/provenance, including its obsolete start
    # command, inside Resources. Only the new app entry/control is user-facing.
    for template, name in (("app-launcher.sh", "DeckBridge"), ("service.sh", "service"), ("control.sh", "control")):
        text = (repo / "scripts/macos" / template).read_text(encoding="utf-8")
        text = text.replace("@@ARCH@@", args.architecture).replace("@@MINOS@@", str(minimum))
        if "@@" in text:
            raise ValueError("Unresolved template placeholder")
        files["Contents/MacOS/" + name] = text.encode("utf-8")
    files["Contents/Info.plist"] = plistlib.dumps({
        "CFBundleIdentifier": LABEL, "CFBundleName": "DeckBridge",
        "CFBundleDisplayName": "DeckBridge", "CFBundleExecutable": "DeckBridge",
        "CFBundlePackageType": "APPL", "CFBundleShortVersionString": "0.24.2",
        "CFBundleVersion": str(PACKAGE_REVISION), "LSUIElement": True, "LSMinimumSystemVersion": f"{minimum}.0",
        "LSArchitecturePriority": [args.architecture], "LSRequiresNativeExecution": True,
        "NSHighResolutionCapable": True,
        "NSLocalNetworkUsageDescription": "Connect your Freenove screen and advertise its virtual Stream Deck on your local network.",
        "NSBonjourServices": ["_elg._tcp"],
    }, sort_keys=True)
    files["Contents/Resources/INSTALLATION-OWNER"] = OWNER.encode()
    files["Contents/Resources/CONTROL_PREFLIGHT.json"] = preflight_bytes
    info = {
        "package_revision": PACKAGE_REVISION, "architecture": args.architecture, "minimum_macos": f"{minimum}.0",
        "source_revision2_sha256": checksum,
        "code_commit": old_info["code_commit"], "native_rust_tree": old_info["native_rust_tree"],
        "packaging_commit": subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip(),
        "packaging_script_sha256": digest(Path(__file__).read_bytes()),
        "admin_url": "http://127.0.0.1:44661", "deck_port": 44660,
        "launch_agent_label": LABEL, "user_login_service": True,
        "developer_id_signed": False, "apple_notarized": False,
        "trust_action": "Explicit Install and Trust removes quarantine only from the verified installed app; no global Gatekeeper change",
        "mach_o_or_javascript_modified": False, "actual_mac_tested": False,
        "control_preflight": {"owner_mac_corrected_verify_exit": 0,
                              "corrected_arm_control_sha256": digest(arm_control),
                              "same_architecture_as_owner_check": args.architecture == "arm64",
                              "scope": "In-memory control and original R3 resource verification only; no install or bridge launch"},
        "public_distribution_audit_complete": False,
        "files": {name: {"bytes": len(data), "sha256": digest(data)} for name, data in sorted(files.items())},
    }
    files["Contents/Resources/APP_BUILD_INFO.json"] = (json.dumps(info, indent=2) + "\n").encode()
    files[MANIFEST] = "".join(f"{digest(data)}  {name}\n" for name, data in sorted(files.items())).encode()
    readme = (repo / "docs/macos-app-quickstart.txt").read_bytes()
    name = f"DeckBridge-Freenove-macOS{minimum}-{args.architecture}-app-r{PACKAGE_REVISION}.zip"
    args.output.mkdir(parents=True, exist_ok=True)
    archive_path = args.output / name
    if archive_path.exists():
        raise FileExistsError("Use a new output directory; existing release archives are immutable")
    with ZipFile(archive_path, "w", ZIP_DEFLATED, compresslevel=9) as archive:
        entries = {"DeckBridge.app/" + name: data for name, data in files.items()}
        entries["READ ME FIRST.txt"] = readme
        for name, data in sorted(entries.items()):
            entry = ZipInfo(name, (2026, 11, 23, 0, 0, 0))
            entry.create_system = 3
            executable = ("/Contents/MacOS/" in name or name.endswith("/runtime/tjs")
                          or name.endswith(".dylib") or name.endswith(".command"))
            entry.external_attr = (0o100755 if executable else 0o100644) << 16
            entry.compress_type = ZIP_DEFLATED
            archive.writestr(entry, data)
    value = digest(archive_path.read_bytes())
    (args.output / (archive_path.name + ".sha256")).write_text(f"{value}  {archive_path.name}\n", encoding="utf-8")
    print(json.dumps({"archive": str(archive_path), "bytes": archive_path.stat().st_size,
                      "sha256": value, "app_files": len(files), "mac_tested": False}, indent=2))


if __name__ == "__main__":
    main()
