#!/usr/bin/env python3
"""Independently inspect shipped Mac app archives; never run Mac binaries."""
import argparse
import hashlib
import json
from pathlib import Path
import plistlib
import stat
import subprocess
from zipfile import ZipFile

ROOT = Path("F:/ESP32Platform").resolve()
BASH = Path("C:/Program Files/Git/bin/bash.exe")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def posix(path):
    value = str(path.resolve()).replace("\\", "/")
    return "/" + value[0].lower() + value[2:]


def inspect(archive, original, architecture, minimum, audit):
    with ZipFile(archive) as zipped, ZipFile(original) as prior:
        assert zipped.testzip() is None
        names = zipped.namelist()
        assert len(names) == len(set(names))
        assert all(name.startswith("DeckBridge.app/") or name == "READ ME FIRST.txt" for name in names)
        assert not any(".." in name.split("/") or "\\" in name for name in names)
        assert not any(".state" in name.split("/") for name in names)
        files = {name[len("DeckBridge.app/"):]: zipped.read(name)
                 for name in names if name.startswith("DeckBridge.app/")}
        manifest_name = "Contents/Resources/PAYLOAD-SHA256SUMS"
        manifest = {}
        for line in files[manifest_name].decode().splitlines():
            value, name = line.split("  ", 1)
            assert name not in manifest and len(value) == 64
            manifest[name] = value
        assert set(manifest) == set(files) - {manifest_name}
        assert all(sha(files[name]) == value for name, value in manifest.items())
        for entry in zipped.infolist():
            mode = entry.external_attr >> 16
            assert stat.S_ISREG(mode), entry.filename
            if "/Contents/MacOS/" in entry.filename or entry.filename.endswith(("/runtime/tjs", ".dylib")):
                assert mode & stat.S_IXUSR, entry.filename
        info = plistlib.loads(files["Contents/Info.plist"])
        assert info["CFBundlePackageType"] == "APPL" and info["CFBundleExecutable"] == "DeckBridge"
        assert info["CFBundleIdentifier"] == "xyz.katrax.deckbridge-freenove"
        assert info["LSUIElement"] is True and info["LSArchitecturePriority"] == [architecture]
        assert info["LSMinimumSystemVersion"] == f"{minimum}.0"
        assert files["Contents/Resources/INSTALLATION-OWNER"] == b"katrax.deckbridge-freenove.v1\n"
        for entry in prior.infolist():
            relative = entry.filename.removeprefix("DeckBridge-Freenove/")
            assert files["Contents/Resources/bridge/" + relative] == prior.read(entry), relative
        build = json.loads(files["Contents/Resources/APP_BUILD_INFO.json"])
        assert build["architecture"] == architecture and build["package_revision"] == 4
        assert info["CFBundleVersion"] == "4"
        preflight = json.loads(files["Contents/Resources/CONTROL_PREFLIGHT.json"])
        assert preflight["owner_mac_corrected_verification_exit"] == 0
        assert build["control_preflight"]["same_architecture_as_owner_check"] == (architecture == "arm64")
        assert build["source_revision2_sha256"] == sha(original.read_bytes())
        assert build["admin_url"] == "http://127.0.0.1:44661"
        assert build["deck_port"] == 44660
        assert not build["developer_id_signed"] and not build["apple_notarized"]
        assert not build["actual_mac_tested"] and not build["mach_o_or_javascript_modified"]
        r3_path = ROOT / "builds/host/deckbridge-macos-app-v3-final" / architecture / f"DeckBridge-Freenove-macOS{minimum}-{architecture}-app.zip"
        with ZipFile(r3_path) as r3:
            old_files = {name[len("DeckBridge.app/"):]: r3.read(name)
                         for name in r3.namelist() if name.startswith("DeckBridge.app/")}
        expected_plist = plistlib.loads(old_files["Contents/Info.plist"])
        expected_plist["CFBundleVersion"] = "4"
        assert info == expected_plist, "No unrelated bundle settings may change"
        assert set(files) == set(old_files) | {"Contents/Resources/CONTROL_PREFLIGHT.json"}
        old_control = old_files["Contents/MacOS/control"].decode()
        corrected = old_control.replace('case "$digest" in *[!0-9a-f]*)', 'case "$digest" in (*[!0-9a-f]*)')
        corrected = corrected.replace('case "$relative" in Contents/*) ;; *)', 'case "$relative" in (Contents/*) ;; (*)')
        corrected = corrected.replace('case "/$relative/" in */../*|*/./*|*//*|*\\\\*)', 'case "/$relative/" in (*/../*|*/./*|*//*|*\\\\*)')
        assert files["Contents/MacOS/control"] == corrected.encode(), "Only the owner-verified 3-line runtime correction is allowed"
        if architecture == "arm64":
            assert sha(files["Contents/MacOS/control"]) == preflight["corrected_control_sha256_arm64"]
        allowed_changes = {"Contents/MacOS/control", "Contents/Info.plist", "Contents/Resources/APP_BUILD_INFO.json", manifest_name}
        for name, data in old_files.items():
            if name not in allowed_changes:
                assert files[name] == data, f"Unrelated R3 payload changed: {name}"
        assert any(name.endswith("IJG-FDCT-NOTICE.txt") for name in files)
        for name in ("DeckBridge", "control", "service"):
            data = files["Contents/MacOS/" + name]
            assert b"\r" not in data and b"@@" not in data
            path = audit / (architecture + "-" + name + ".sh")
            path.write_bytes(data)
            result = subprocess.run([str(BASH), "--noprofile", "--norc", "-n", posix(path)],
                                    capture_output=True, text=True)
            (audit / (architecture + "-" + name + "-syntax.log")).write_text(result.stdout + result.stderr)
            assert result.returncode == 0, name
        return {"archive": str(archive), "sha256": sha(archive.read_bytes()), "bytes": archive.stat().st_size,
                "app_files": len(files), "crc_manifest_plist_modes_pass": True,
                "all_revision2_bytes_preserved": True, "shell_syntax_passed": 3,
                "only_three_runtime_lines_changed_from_r3": True,
                "owner_mac_control_preflight_exit": 0,
                "no_user_state_packaged": True, "actual_mac_tested": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm64", type=Path, required=True)
    parser.add_argument("--intel", type=Path, required=True)
    parser.add_argument("--audit", type=Path, required=True)
    args = parser.parse_args()
    assert args.audit.resolve().is_relative_to(ROOT), "Audit stays on approved F: volume"
    args.audit.mkdir(parents=True, exist_ok=True)
    original_root = ROOT / "builds/host/deckbridge-macos-revision2"
    result = {
        "arm64": inspect(args.arm64, original_root / "arm64/DeckBridge-Freenove-macOS26-arm64.zip", "arm64", 26, args.audit),
        "x86_64": inspect(args.intel, original_root / "x86_64/DeckBridge-Freenove-macOS15-x86_64.zip", "x86_64", 15, args.audit),
        "gatekeeper_or_launchd_or_mac_network_tested": False,
    }
    (args.audit / "archive-verification.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
