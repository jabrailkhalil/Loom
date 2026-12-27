from pathlib import Path
import subprocess as sp
import re
import hashlib

def git(*args):
    return sp.check_output(["git",*args],text=True).strip()

def verify(label,negative=False):
    key = "SVGStyleSheetTests/testCascade" if negative else "SVGStyleSheetTests"
    result = sp.run(["swift","test","--jobs","3","--filter",key],
                    stdout=sp.PIPE,stderr=sp.STDOUT,text=True)
    stream = result.stdout
    print(label,stream[-3200:],flush=True)
    if negative:
        case = tests.read_text().splitlines()
        n = next(i+1 for i,line in enumerate(case) if "stroke: blue !important; fill: red }" in line)
        assert result.returncode != 0
        assert re.search(r"SVGStyleSheetTests.swift:"+str(n)+r"(:\d+)?: error: .*testCascade.*XCTAssertEqual failed",stream)
        assert "Executed 1 test, with" in stream
    else:
        assert result.returncode == 0 and "testCascade" in stream
        assert re.search(r"Executed [1-9]\d* tests, with 0 failures",stream)
    print("verified",label,flush=True)

source=Path("Sources/LoomCompiler/SVGStyleSheet.swift")
tests=Path("Tests/LoomTests/SVGStyleSheetTests.swift")
assert git("rev-parse","HEAD")=="4758aed92d6f25df0423bbd23851265fe1420fac"
assert not git("status","--porcelain")
patch=Path("../candidate.patch")
assert hashlib.sha256(patch.read_bytes()).hexdigest()=="937a6f50ac83567c5d62b757b35421c2fa52bceb28bfbc325ede5f622374fe40"
verify("upstream")
git("apply","--index","--whitespace=error",str(patch))
git("diff","--cached","--check")
assert git("write-tree")=="857d225f0e0ed56c4ec25eb867459c6cfbd94515"
verify("candidate")
saved=source.read_text()
needle="        for declaration in winners {\n            if declaration.isImportant {"
assert saved.count(needle)==1
try:
    source.write_text(saved.replace(needle,"        for declaration in winners {\n            if !declaration.isImportant && winners.contains(where: { $0.isImportant }) { continue }\n            if declaration.isImportant {"))
    verify("mixed declaration dropped",True)
finally:
    source.write_text(saved)
verify("restored")
git("diff","--exit-code","--",str(source))
