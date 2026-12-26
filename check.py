from pathlib import Path
import json
import platform
import re
import subprocess
import sys
import tempfile
import shutil

sys.stdout.reconfigure(encoding="utf-8")
base, variant = sys.argv[1:]
app = Path("app").resolve()
system = platform.system()
manifest = json.loads(Path("blobs.json").read_text())
frame = "Tests/LoomUIPortableTests/WindowFrameLinksTests.swift"
names = {
    "OverridePortableTests": ["testRecordPersistsBaseAndPendingRequest", "testEditingAfterUndoReplacesTheRedoBranch"],
    "TokenSelectionTests": ["testAListChangeSeparatesRemovedAddedAndRearrangedTokens", "testTokensComeFromRecordsAndPlainValues", "testTheFieldReportsEachChangeOnce", "testTheBoundTextWinsAndAQueryClearedByATokenIsReported"],
    "WindowFrameLinksTests": ["testLinksMoveToTheWindowInFront"],
}
flags = {"Darwin": ["-Xswiftc","-Xfrontend","-Xswiftc","-disable-round-trip-debug-types"],
         "Windows":["--jobs","2","-Xswiftc","-driver-batch-count","-Xswiftc","8","-Xlinker","/STACK:8388608"]}.get(system,[])
def git(*args):
    return subprocess.check_output(["git",*args],cwd=app,encoding="utf-8").strip()

def stage(label, suite, broken=None):
    selectors = ["WindowFrameLinksTests/testLinksMoveToTheWindowInFront"] + suite
    print("Starting",variant,label,selectors,flush=True)
    with tempfile.TemporaryDirectory(dir=app.parent,prefix="t") as scratch:
        opts = ["--scratch-path",scratch] if system=="Windows" else []
        assert system=="Windows"
        build=["swift","build",*flags,*opts]
        subprocess.run(build+["--product","loom-plans"],cwd=probe,check=True)
        binpath=Path(subprocess.check_output(build+["--show-bin-path"],cwd=probe,encoding="utf-8").strip()).resolve()
        assert binpath.is_relative_to(Path(scratch).resolve())
        generator=binpath/"loom-plans.exe"
        assert generator.is_file() and generator.stat().st_size>0
        tool=binpath/"loom-plans"
        if not tool.exists():
            shutil.copyfile(generator,tool)
        assert tool.read_bytes()==generator.read_bytes()
        print("Verified the SwiftPM plugin input against the native generator",flush=True)
        with tempfile.TemporaryFile() as output:
            result = subprocess.run(["swift","test",*flags,*opts,"--filter","|".join(selectors)],cwd=probe,
                                    stdout=output,stderr=subprocess.STDOUT)
            output.seek(0)
            tail=[]
            diagnostics=set()
            for b in output:
                line=b.decode("utf8","replace").strip()
                if not line:
                    continue
                if re.search(r"\berror:|fatal error|stack dump|terminated|exit code|unknown argument|assertion failed|could not |unhandled exception|lld-link:|failed:|not found|[A-Z]{2,6}\d{4}:",line,re.I):
                    if len(diagnostics)<90 and line[:650] not in diagnostics:
                        print(line[:650])
                        diagnostics.add(line[:650])
                if "Test Case" in line or "Executed " in line or "XCTAssert" in line or "Test Suite" in line:
                    if len(line)<1600:
                        tail.append(line)
                if len(line)<1800:
                    recent.append(line)
                    if len(recent)>70:
                        recent.pop(0)
    print("\n".join(tail[-50:]),flush=True)
    if bool(result.returncode)!=bool(broken):
        print("\n".join(recent))
        print("SwiftPM diagnostics",sorted(diagnostics)[:12])
        raise RuntimeError(f"{label} exited with {result.returncode}")
    required=[(group,name) for group in suite+["WindowFrameLinksTests"] for name in names[group]]
    for group,name in required:
        outcome="failed" if name==broken else "passed"
        assert any("Test Case" in line and group in line and name in line and outcome in line for line in tail), (group,name,outcome)
    assert any(re.search(r"\bExecuted "+str(len(required))+r" tests?\b",l) for l in tail),required
    if broken:
        if variant=="timestamps":
            assert any("XCTAssertEqual failed" in l and "1970-01-01T00:02:40Z" in l and "1970-01-01T00:01:40Z" in l for l in tail)
        else:
            assert any("XCTAssertFalse failed" in l for l in tail)
    print("verified",variant,label,flush=True)

recent=[]
assert system in ("Windows","Darwin")
assert git("rev-parse","HEAD")==base and not git("status","--porcelain")
for f,pair in manifest.items():
    assert git("rev-parse",base+":"+f)==pair["old"]
assert (20.0 / 144 + 1.0 / 144 - 1.0 / 60).hex()==(21.0 / 144.0 - 1.0 / 60.0).hex()
assert variant in ("baseline","timestamps","tokens")
git("apply","--index","--whitespace=error","../frames.patch")
expected={frame}
if variant!="baseline":
    git("apply","--index","--whitespace=error","../"+variant+".patch")
    expected.update(p for p in manifest if ("Override" if variant=="timestamps" else "TokenSelection") in p)
assert set(git("diff","--cached","--name-only").splitlines())==expected
for f in expected:
    assert git("rev-parse",":"+f)==manifest[f]["new"]
git("diff","--cached","--check")
print(git("diff","--cached","--shortstat","--","*.swift"))
assert git("rev-parse","HEAD:Package.swift")=="b58b42d245182338ff22531ea401f4e9c6009416"
probe=Path("scope/app").resolve()
shutil.copytree(app,probe,ignore=shutil.ignore_patterns(".git"),symlinks=True)
with (probe/"Package.swift").open("ab") as fp:
    fp.write(Path("target.swift").read_bytes())
files=git("ls-files","--","Tests/LoomUIPortableTests").splitlines()
def unchanged():
    assert len(files)>=670 and all((app/f).read_bytes()==(probe/f).read_bytes() for f in files)
    assert all((app/f).read_bytes()==(probe/f).read_bytes() for f in expected)
unchanged()
print("Testing the selected module in the same package with",len(files),"unchanged files from the staged test tree")
if variant=="baseline":
    stage("shared test baseline",["OverridePortableTests","TokenSelectionTests"])
else:
    if variant=="timestamps":
        path=probe/"Sources/LoomUI/Portable/OverrideRecord.swift"
        source=b'"changed": LoomOverrideHistory.reportDate(updated)'
        fault=b'"changed": LoomOverrideHistory.reportDate(created)'
        suite=["OverridePortableTests"]
        broken="testRecordPersistsBaseAndPendingRequest"
    else:
        path=probe/"Sources/LoomUI/Portable/TokenSelection.swift"
        source=b"binding.edited(text)"
        fault=b'binding.edited(text.isEmpty ? " " : text)'
        suite=["TokenSelectionTests"]
        broken="testTheFieldReportsEachChangeOnce"
    stage("candidate",suite)
    original=path.read_bytes()
    assert original.count(source)==1
    try:
        path.write_bytes(original.replace(source,fault))
        stage("negative control",suite,broken)
    finally:
        path.write_bytes(original)
    git("diff","--exit-code")
    unchanged()
    stage("restored",suite)
git("diff","--exit-code")

unchanged()
