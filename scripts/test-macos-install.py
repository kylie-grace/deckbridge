#!/usr/bin/env python3
"""Run real Mac installer templates against F:-only fixtures and command mocks.

No HOME assignment, Mac command, network listener, user agent or Mach-O process
is used. Only fixture copies change HOME references and the fixed PATH line.
The archive verifier separately checks real release payloads and their modes.
"""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
import subprocess
import sys

ROOT = Path("F:/ESP32Platform").resolve()
REPO = Path(__file__).resolve().parents[1]
BASH = Path("C:/Program Files/Git/bin/bash.exe")
LABEL = "xyz.katrax.deckbridge-freenove"
MARKER = b"katrax.deckbridge-freenove.v1\n"
MANIFEST = "Contents/Resources/PAYLOAD-SHA256SUMS"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def posix(path):
    value = str(path.resolve()).replace("\\", "/")
    return "/" + value[0].lower() + value[2:]


MOCK_ROUTER = r'''
import hashlib,json,os,plistlib,shutil,sys
from pathlib import Path

def native(value):
    if len(value)>2 and value[0]=='/' and value[2]=='/' and value[1].isalpha():
        return Path(value[1].upper()+':'+value[2:])
    return Path(value)

def canonical(value):
    # MSYS converts F: path arguments/environment when invoking Windows Python.
    # Normalize only the captured mock evidence back to the script's POSIX view.
    if value and len(value)>2 and value[1]==':' and value[0].isalpha():
        return '/'+value[0].lower()+value[2:].replace('\\','/')
    return value

root=native(os.environ['TASK_MAC_CASE_DIR'])
state_path=root/'mock-state.json'
state=json.loads(state_path.read_text())
command=sys.argv[1]; args=sys.argv[2:]
event={'command':command,'args':args}
with (root/'events.jsonl').open('a',encoding='utf-8') as log:
    log.write(json.dumps(event)+'\n')

def save(): state_path.write_text(json.dumps(state))
def exit_with(code=0): save();sys.exit(code)

if command=='uname':
    print(state['os'] if args==['-s'] else state['arch']);exit_with()
if command=='sw_vers': print(state['version']);exit_with()
if command=='id': print('501');exit_with()
if command=='osascript': exit_with(1 if state.get('cancel') else 0)
if command=='plutil':
    try:
        obj=plistlib.loads(native(args[-1]).read_bytes())
        if args[0]=='-extract':
            for part in args[1].split('.'):
                obj=obj[int(part)] if isinstance(obj,list) else obj[part]
            print(obj)
        exit_with()
    except (OSError,KeyError,ValueError,IndexError,plistlib.InvalidFileException):exit_with(1)
if command=='shasum':
    path=native(args[-1]);print(hashlib.sha256(path.read_bytes()).hexdigest()+'  '+args[-1]);exit_with()
if command=='ditto':
    shutil.copytree(native(args[0]),native(args[1]),symlinks=True);exit_with()
if command=='xattr':
    if args[0]=='-r':print('com.apple.quarantine')
    elif args[:2]==['-dr','com.apple.quarantine']:state['trusted'].append(canonical(args[2]))
    else:exit_with(2)
    exit_with()
if command=='launchctl':
    op=args[0]
    if op=='print':
        if not state['loaded']:exit_with(1)
        print('state = running\npid = 4242\nlast exit code = 0');exit_with()
    if op=='enable':state['disabled']=False;exit_with()
    if op=='disable':state['disabled']=True;exit_with()
    if op=='bootstrap':
        if state['disabled']:exit_with(119)
        state['loaded']=True;exit_with()
    if op=='bootout':state['loaded']=False;state['listener']=False;exit_with()
    if op=='kickstart':
        if not state['loaded'] or state['disabled']:exit_with(1)
        state['listener']=not state.get('foreign');exit_with()
    exit_with(2)
if command=='lsof':
    if '-p' in args:
        exit_with(0 if state['listener'] and args[args.index('-p')+1]=='4242' else 1)
    exit_with(0 if state['listener'] or state.get('foreign') else 1)
if command=='curl':exit_with(0 if state['listener'] or state.get('foreign') else 1)
if command=='open':state['opened'].extend(args);exit_with()
if command=='sleep':exit_with()
if command=='runtime':
    state['runtime']={'args':[canonical(value) for value in args],'cwd':canonical(os.getcwd()),'environment':{key:canonical(os.environ.get(key)) for key in
        ['DECKBRIDGE_NATIVE_LIB','HIDAPI_LIB','DECKBRIDGE_CACHE_DIR','DECKBRIDGE_NO_DAILY_PING',
         'DECKBRIDGE_NO_EXTENSIONS','DECKBRIDGE_DECK_PORT','DECKBRIDGE_NO_MDNS','DECKBRIDGE_BIND']}}
    exit_with()
raise SystemExit('Unexpected mock command: '+command)
'''


class Fixture:
    def __init__(self, audit, name, originals, architecture="arm64", minimum=26):
        self.root = audit / name
        self.root.mkdir()
        self.home = self.root / "fixture-user"
        self.mockbin = self.root / "mock-bin"
        self.mockbin.mkdir()
        self.source = self.root / "download" / "DeckBridge.app"
        self.target = self.home / "Applications" / "DeckBridge.app"
        self.support = self.home / "Library" / "Application Support" / "DeckBridge-Freenove"
        self.state_dir = self.support / "state"
        self.agent = self.home / "Library" / "LaunchAgents" / (LABEL + ".plist")
        self.originals = originals
        self.architecture = architecture
        self.minimum = minimum
        self.state_path = self.root / "mock-state.json"
        self.state_path.write_text(json.dumps({"os":"Darwin","arch":architecture,"version":str(minimum)+".0",
                                             "cancel":False,"disabled":False,"loaded":False,"listener":False,
                                             "foreign":False,"trusted":[],"opened":[]}))
        self.router = self.root / "mock-router.py"
        self.router.write_text(MOCK_ROUTER, encoding="utf-8")
        wrapper = '#!/bin/sh\nexec "' + posix(Path(sys.executable)) + '" "' + posix(self.router) + '" "$(basename "$0")" "$@"\n'
        for command in ("uname","sw_vers","id","osascript","plutil","shasum","ditto","xattr","launchctl","lsof","open","curl","sleep"):
            path = self.mockbin / command
            checksum_wrapper = '#!/bin/sh\n[ "$1" = -a ] && [ "$2" = 256 ] || exit 2\nshift 2\nexec /usr/bin/sha256sum "$@"\n'
            path.write_text(checksum_wrapper if command == "shasum" else wrapper, encoding="utf-8", newline="\n")
            path.chmod(0o755)
        self.env = os.environ.copy()
        # A new task variable, not HOME. The real user's HOME remains untouched.
        self.env["TASK_MAC_FIXTURE_DIR"] = posix(self.home)
        self.env["TASK_MAC_CASE_DIR"] = posix(self.root)
        self.env["DECKBRIDGE_NO_MDNS"] = "1"
        self.env["DECKBRIDGE_BIND"] = "127.0.0.1"
        self.calls = 0
        self.adaptations = {}
        self.make_app(self.source, b"fixture-v1\n")
        (self.root / "fixture-adaptations.json").write_text(json.dumps(self.adaptations, indent=2)+"\n")

    def state(self):
        return json.loads(self.state_path.read_text())

    def change(self, **values):
        state = self.state();state.update(values);self.state_path.write_text(json.dumps(state))

    def events(self):
        path = self.root / "events.jsonl"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def manifest(self, app):
        values = {}
        for path in app.rglob("*"):
            if path.is_file() and path.relative_to(app).as_posix() != MANIFEST:
                values[path.relative_to(app).as_posix()] = path.read_bytes()
        (app / MANIFEST).write_text("".join(sha(data)+"  "+name+"\n" for name,data in sorted(values.items())), encoding="utf-8", newline="\n")

    def make_app(self, app, payload):
        (app / "Contents" / "MacOS").mkdir(parents=True)
        bridge = app / "Contents" / "Resources" / "bridge"
        (bridge / "runtime").mkdir(parents=True)
        for source_name, executable in (("app-launcher.sh","DeckBridge"),("service.sh","service"),("control.sh","control")):
            text = self.originals[source_name].decode("utf-8")
            rendered = text.replace("@@ARCH@@", self.architecture).replace("@@MINOS@@", str(self.minimum))
            fixed_path = "PATH=/usr/bin:/bin:/usr/sbin:/sbin"
            if rendered.count(fixed_path) != 1:
                raise AssertionError("Unexpected template PATH; adaptations must be reviewed")
            adapted = rendered.replace("${HOME}", "${TASK_MAC_FIXTURE_DIR}").replace("$HOME", "$TASK_MAC_FIXTURE_DIR")
            adapted = adapted.replace(fixed_path, "PATH='"+posix(self.mockbin)+":/usr/bin:/bin'")
            if re.search(r"\$(?:HOME\b|\{HOME\})", adapted):
                raise AssertionError("Unadapted HOME reference in fixture")
            path = app / "Contents" / "MacOS" / executable
            path.write_text(adapted, encoding="utf-8", newline="\n");path.chmod(0o755)
            self.adaptations[source_name] = {"original_sha256":sha(self.originals[source_name]),
                "rendered_sha256":sha(rendered.encode()),"adapted_sha256":sha(adapted.encode())}
        (app / "Contents" / "Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier":LABEL}))
        (app / "Contents" / "Resources" / "INSTALLATION-OWNER").write_bytes(MARKER)
        (bridge / "bundle.js").write_bytes(payload)
        (bridge / "notice.txt").write_text("Host fixture; no release or native binary.\n")
        runtime = '#!/bin/sh\nexec "'+posix(Path(sys.executable))+'" "'+posix(self.router)+'" runtime "$@"\n'
        (bridge / "runtime" / "tjs").write_text(runtime, encoding="utf-8", newline="\n")
        (bridge / "runtime" / "tjs").chmod(0o755)
        self.manifest(app)

    def run(self, *args, app=None, executable="control", expected=0):
        self.calls += 1
        app = app or self.source
        result = subprocess.run([str(BASH),"--noprofile","--norc",posix(app/"Contents"/"MacOS"/executable),*args],
                                cwd=self.root, env=self.env, capture_output=True, text=True, timeout=90)
        (self.root/(str(self.calls)+"-stdout.log")).write_text(result.stdout, encoding="utf-8")
        (self.root/(str(self.calls)+"-stderr.log")).write_text(result.stderr, encoding="utf-8")
        if expected is None:
            assert result.returncode != 0, (self.root.name, "unexpected success")
        else:
            assert result.returncode == expected, (self.root.name,result.returncode,result.stderr[-1800:])
        return result

    def no_install_mutation(self):
        assert not self.home.exists(), self.root.name
        assert not any(event["command"] in ("ditto","xattr") for event in self.events()), self.root.name


def run_cases(audit, originals):
    results = []
    def passed(name):
        results.append({"case":name,"passed":True})

    case=Fixture(audit,"cancel",originals);case.change(cancel=True)
    case.run("--install",expected=10);case.no_install_mutation();passed("cancel-before-mutation")

    case=Fixture(audit,"normal-lifecycle",originals)
    case.run("--install")
    assert case.target.is_dir() and case.agent.is_file()
    agent=plistlib.loads(case.agent.read_bytes())
    assert agent["Label"]==LABEL
    assert agent["ProgramArguments"]==["/bin/sh",posix(case.target/"Contents"/"MacOS"/"service")]
    assert agent["WorkingDirectory"]==posix(case.target/"Contents"/"Resources"/"bridge")
    assert agent["RunAtLoad"] and agent["KeepAlive"]=={"SuccessfulExit":False}
    assert case.state()["trusted"]==[posix(case.target)]
    case.run("--verify",app=case.target)
    case.run("--open",app=case.target)
    assert case.state()["opened"]==["http://127.0.0.1:44661/"]
    passed("install-verify-agent-and-owned-ready-open")

    case.run("--stop",app=case.target);assert not case.state()["loaded"]
    case.run("--disable",app=case.target);assert case.state()["disabled"]
    before=len(case.events());case.run("--enable",app=case.target)
    order=[event["args"][0] for event in case.events()[before:] if event["command"]=="launchctl"]
    assert order.index("enable")<order.index("bootstrap")<order.index("kickstart")
    assert not case.state()["disabled"] and case.state()["loaded"]
    passed("stop-disable-enable-order")

    case.state_dir.mkdir(parents=True,exist_ok=True)
    settings=case.state_dir/"settings.json";settings.write_bytes(b'{"fixture":"preserved"}\n')
    unrelated=case.home/"Applications"/"Unrelated.txt";unrelated.write_bytes(b"must stay\n")
    update=case.root/"update"/"DeckBridge.app";case.make_app(update,b"fixture-v2\n")
    case.run("--install",app=update)
    assert settings.read_bytes()==b'{"fixture":"preserved"}\n' and unrelated.read_bytes()==b"must stay\n"
    assert (case.target/"Contents"/"Resources"/"bridge"/"bundle.js").read_bytes()==b"fixture-v2\n"
    assert list((case.home/"Applications").glob("DeckBridge.backup.*.app"))
    passed("update-keeps-state-and-unrelated-files")

    # Exercise the exact service script with a harmless fixture runtime.
    case.change(listener=False,foreign=False)
    case.run(app=case.target,executable="service")
    runtime=case.state()["runtime"];env=runtime["environment"]
    assert runtime["args"]==["run",posix(case.target/"Contents"/"Resources"/"bridge"/"bundle.js"),"run","--headless","--webui-port","44661","--cache-dir",posix(case.state_dir),"--no-daily-ping","--no-extensions"]
    assert env["DECKBRIDGE_DECK_PORT"]=="44660" and env["DECKBRIDGE_NO_MDNS"] is None and env["DECKBRIDGE_BIND"] is None
    assert env["DECKBRIDGE_CACHE_DIR"]==posix(case.state_dir)
    assert env["DECKBRIDGE_NATIVE_LIB"]==posix(case.target/"Contents"/"Resources"/"bridge"/"native"/"libdeckbridge_native.dylib")
    assert env["HIDAPI_LIB"]==posix(case.target/"Contents"/"Resources"/"bridge"/"native"/"libhidapi.dylib")
    passed("service-ports-state-native-paths-bonjour-not-disabled")

    case.change(loaded=True,listener=False,foreign=True)
    opened=list(case.state()["opened"]);case.run("--open",app=case.target,expected=None)
    assert case.state()["opened"]==opened
    passed("loaded-job-rejects-unrelated-http-listener")
    case.change(foreign=False)

    case.run("--uninstall",app=case.source)
    assert not case.target.exists() and not case.agent.exists()
    assert settings.read_bytes()==b'{"fixture":"preserved"}\n' and unrelated.read_bytes()==b"must stay\n"
    assert list((case.home/"Applications").glob("DeckBridge.uninstalled.*.app"))
    assert not case.state()["loaded"] and case.state()["disabled"]
    passed("uninstall-retains-state-and-unrelated-files")

    return negative_cases(audit, originals, results)


def negative_cases(audit, originals, results):
    def passed(name):
        results.append({"case":name,"passed":True})

    for name in ("tampered","unlisted","bad-owner","bad-plist","missing-manifest","duplicate-manifest"):
        case=Fixture(audit,name,originals)
        resources=case.source/"Contents"/"Resources"
        if name=="tampered":(resources/"bridge"/"bundle.js").write_bytes(b"changed")
        elif name=="unlisted":(resources/"extra.txt").write_text("not in whitelist")
        elif name=="bad-owner":(resources/"INSTALLATION-OWNER").write_text("not owned\n")
        elif name=="bad-plist":(case.source/"Contents"/"Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier":"unrelated"}))
        elif name=="missing-manifest":(case.source/MANIFEST).unlink()
        else:
            path=case.source/MANIFEST;path.write_bytes(path.read_bytes()+path.read_bytes().splitlines(keepends=True)[0])
        case.run("--install",expected=None);case.no_install_mutation()
        assert not any(event["command"]=="osascript" for event in case.events())
        passed(name+"-rejected-before-consent-copy-trust")

    case=Fixture(audit,"symlink",originals)
    link=case.source/"Contents"/"Resources"/"linked.txt"
    target=case.root/"outside.txt";target.write_bytes(b"outside fixture data")
    try:
        os.symlink(target,link)
    except OSError as error:
        if getattr(error, "winerror", None) != 1314:
            raise
        results.append({"case":"native-symlink-payload", "passed":None,
                        "executed":False,"reason":"Windows test user lacks symlink privilege (WinError1314); source/type checks remain separate"})
    else:
        assert link.is_symlink(), "A real symlink is required for this case"
        case.run("--install",expected=None);case.no_install_mutation()
        assert target.read_bytes()==b"outside fixture data"
        passed("symlink-rejected-before-copy-trust")
    return remaining_cases(audit, originals, results)


def remaining_cases(audit, originals, results):
    def passed(name):
        results.append({"case":name,"passed":True})

    for name,fields in [("wrong-cpu",{"arch":"x86_64"}),("old-os",{"version":"25.9"}),("wrong-os",{"os":"Linux"})]:
        case=Fixture(audit,name,originals);case.change(**fields)
        case.run("--install",expected=None);case.no_install_mutation()
        assert not any(event["command"]=="osascript" for event in case.events())
        passed(name+"-rejected-before-consent")

    case=Fixture(audit,"intel",originals,"x86_64",15)
    case.run("--verify")
    passed("intel-minimum15-rendered-verification")

    case=Fixture(audit,"foreign-target",originals)
    case.target.mkdir(parents=True);(case.target/"keep.txt").write_bytes(b"unrelated")
    case.run("--install",expected=None)
    assert (case.target/"keep.txt").read_bytes()==b"unrelated"
    assert not any(event["command"] in ("ditto","xattr","osascript") for event in case.events())
    passed("unowned-app-not-replaced")
    return results


def focused_cases(audit, originals):
    # Windows cannot rename a tree containing the currently executing shell.
    # Invoke the unchanged downloaded control against an owned target instead.
    case = Fixture(audit, "uninstall-owned-target", originals)
    case.target.parent.mkdir(parents=True)
    shutil.copytree(case.source, case.target)
    case.state_dir.mkdir(parents=True)
    sentinel = case.state_dir / "settings.json"
    sentinel.write_bytes(b'{"fixture":"keep"}\n')
    unrelated = case.home / "Applications" / "Unrelated.txt"
    unrelated.write_bytes(b"keep unrelated\n")
    case.agent.parent.mkdir(parents=True)
    case.agent.write_bytes(plistlib.dumps({"Label": LABEL, "ProgramArguments": ["/bin/sh", posix(case.target / "Contents" / "MacOS" / "service")]}))
    case.change(loaded=True, listener=True)
    case.run("--uninstall")
    assert not case.target.exists() and not case.agent.exists()
    assert sentinel.read_bytes() == b'{"fixture":"keep"}\n'
    assert unrelated.read_bytes() == b"keep unrelated\n"
    assert list((case.home / "Applications").glob("DeckBridge.uninstalled.*.app"))
    assert not case.state()["loaded"] and case.state()["disabled"]
    return negative_cases(audit, originals, [{"case":"uninstall-retains-state-and-unrelated-files", "passed":True}])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--focused", action="store_true", help="Run uninstall/negative guards without repeating an earlier lifecycle run")
    parser.add_argument("--prior-audit", type=Path)
    parser.add_argument("--remaining", action="store_true", help="Only finish CPU/OS/Intel/unowned guards after recorded fixture limits")
    parser.add_argument("--prior-focused-audit", type=Path)
    args = parser.parse_args()
    if args.prior_audit and not args.prior_audit.resolve().is_relative_to(ROOT):
        raise ValueError("Prior audit must stay on F:")
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
    audit=ROOT/"audit"/"host-tests"/(stamp+"-macos-install")
    audit.mkdir(parents=True)
    originals={name:(REPO/"scripts"/"macos"/name).read_bytes() for name in ("app-launcher.sh","service.sh","control.sh")}
    manifest={"runner_sha256":sha(Path(__file__).read_bytes()),
              "templates":{name:sha(data) for name,data in originals.items()},
              "adaptations":["Render architecture/minimum OS placeholders normally", "Replace $HOME/${HOME} references only in fixture copies with $TASK_MAC_FIXTURE_DIR", "Replace fixed PATH line only in fixture copies with F: mock-bin and Git /usr/bin:/bin"],
              "real_home_assigned":False,"mock_router_sha256":sha(MOCK_ROUTER.encode()),
              "network_listener_started":False,"actual_mac_tested":False}
    (audit/"source-manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    if args.prior_audit:
        prior = json.loads((args.prior_audit / "source-manifest.json").read_text())
        assert prior["templates"] == manifest["templates"], "Prior run used different templates"
        manifest["prior_partial_audit"] = str(args.prior_audit)
        manifest["prior_fixture_failure"] = "Windows denied rename of a directory containing the running shell; focused run invokes identical downloaded control"
        manifest["prior_runner_sha256"] = sha((args.prior_audit / "runner-before-uninstall-fixture-fix.py").read_bytes())
        assert manifest["prior_runner_sha256"] == prior["runner_sha256"]
        manifest["prior_passed_assertions"] = ["cancel-before-mutation", "install-verify-agent-and-owned-ready-open", "stop-disable-enable-order", "update-keeps-state-and-unrelated-files", "service-ports-state-native-paths-bonjour-not-disabled", "loaded-job-rejects-unrelated-http-listener"]
        (audit/"source-manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    if args.prior_focused_audit:
        assert args.prior_focused_audit.resolve().is_relative_to(ROOT)
        prior_focused = json.loads((args.prior_focused_audit / "source-manifest.json").read_text())
        assert prior_focused["templates"] == manifest["templates"]
        runner_copy = args.prior_focused_audit / "runner-before-symlink-fixture-limit.py"
        assert sha(runner_copy.read_bytes()) == prior_focused["runner_sha256"]
        manifest["prior_focused_audit"] = str(args.prior_focused_audit)
        manifest["prior_focused_passed_assertions"] = ["uninstall-retains-state-and-unrelated-files", "tampered-rejected-before-consent-copy-trust", "unlisted-rejected-before-consent-copy-trust", "bad-owner-rejected-before-consent-copy-trust", "bad-plist-rejected-before-consent-copy-trust", "missing-manifest-rejected-before-consent-copy-trust", "duplicate-manifest-rejected-before-consent-copy-trust"]
        manifest["prior_focused_fixture_limit"] = "Native symlink creation denied WinError1314 before product script; not executed"
        (audit/"source-manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    try:
        if args.remaining:
            results=remaining_cases(audit, originals, [{"case":"native-symlink-payload", "passed":None, "executed":False, "reason":"WinError1314; no native symlink product test"}])
        else:
            results=focused_cases(audit,originals) if args.focused else run_cases(audit,originals)
        assert all((REPO/"scripts"/"macos"/name).read_bytes()==data for name,data in originals.items()), "Templates changed during test; rerun final frozen sources"
    except Exception as error:
        (audit/"result.json").write_text(json.dumps({"passed":False,"exception":type(error).__name__,"detail":str(error),"actual_mac_tested":False},indent=2)+"\n")
        raise
    (audit/"result.json").write_text(json.dumps({"passed":True,"cases":results,"case_count":len(results),"actual_mac_tested":False,"gatekeeper_launchd_radio_tested":False,"prior_partial_audit":str(args.prior_audit) if args.prior_audit else None,"omitted":["redundant full reinstall after uninstall", "Finder drag full install (Windows running-tree rename limitation)"]},indent=2)+"\n")
    print(json.dumps({"passed":True,"cases":len(results),"audit":str(audit),"actual_mac_tested":False},indent=2))


if __name__=="__main__":
    main()
