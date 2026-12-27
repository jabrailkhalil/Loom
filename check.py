from pathlib import Path
import re,sys,subprocess as sp,hashlib
mac=sys.platform=="darwin"
def git(*args):
    return sp.check_output(["git",*args],text=True).strip()
def test(label,suite,method,flags=()):
    print("Starting",label,flush=True)
    proc=sp.run(["swift","test",*flags,"--filter",suite],stdout=sp.PIPE,stderr=sp.STDOUT,text=True,errors="replace")
    text=proc.stdout
    print("\n".join(l[:250] for l in text.splitlines() if "error:" in l or "TIMING" in l or method in l)[-2100:],flush=True)
    print(text[-920:],flush=True)
    assert method in text and re.search(r"Executed [1-9]\d* tests?, with",text)
    return proc.returncode,text
assert not git("status","--porcelain")
if not mac:
    assert git("rev-parse","HEAD")=="4758aed92d6f25df0423bbd23851265fe1420fac"
    patch=Path("../write.patch")
    assert hashlib.sha256(patch.read_bytes()).hexdigest()=="f8f2eded19734928ccdb7664519e458ec927e87cda45bb1d6a0c167155de4a21"
    name="testNothingIsWrittenThroughALinkOutOfTheFolderOrIntoAFolderThatIsReadOnly"
    flags=["-Xlinker","/STACK:8388608"]
    status,log=test("unmodified","CheckFixTests",name,flags)
    assert status!=0 and all(re.search(r"CheckFixTests\.swift:"+str(n)+r"(:\d+)?: error: .*"+name+".*XCTAssertEqual failed",log) for n in (140,141))
    assert re.search(r"Executed \d+ tests, with 2 failures",log)
    git("apply","--index","--whitespace=error",str(patch))
    git("diff","--cached","--check")
    assert git("write-tree")=="c67a8f0bb293623b59a19570d967404af33686e0"
    status,log=test("candidate","CheckFixTests",name,flags)
    assert status==0 and re.search(r"Executed \d+ tests, with 0 failures",log)
    assert re.search(r"Test Case .*"+name+r".* passed",log)
    print("verified candidate and original read-only regression")
else:
    assert git("rev-parse","HEAD")=="ccad3fd56a4d42a7016a5bd849a2284d8d30aa68"
    name="testSteadyCheapWorkIsNeverCut"
    flags=["-Xswiftc","-Xfrontend","-Xswiftc","-disable-round-trip-debug-types"]
    code,text=test("unmodified","LoomTests.LimitsTests/"+name,name,flags)
    path=Path("Tests/LoomTests/LimitsTests.swift")
    saved=path.read_text()
    i=saved.index("    func "+name)
    j=saved.index("\n    }",i)
    body=saved[i:j]
    body=body.replace("        var row = 0","        var row = 0\n        var times = [Double](repeating: 0, count: 5)")
    for n,line in enumerate(['r.handle("tick")','_ = r.flush()','r.realize(list, row: row % 1000)','r.unrealize(list, row: (row + 990) % 1000)','Thread.sleep(forTimeInterval: 0.003)']):
        prefix="            "+line+"\n"
        assert body.count(prefix)==1
        body=body.replace(prefix,f"            let t{n} = Date()\n"+prefix+f"            times[{n}] += Date().timeIntervalSince(t{n})\n")
    body=body.replace("        XCTAssertNil(r.exceeded)",'        print("TIMING: handle flush realize unrealize sleep", row, times)\n        XCTAssertNil(r.exceeded)')
    try:
        path.write_text(saved[:i]+body+saved[j:])
        profiled,metrics=test("instrumented","LoomTests.LimitsTests/"+name,name,flags)
        assert "TIMING:" in metrics
    finally:
        path.write_text(saved)
    git("diff","--exit-code")
    again,log=test("restored","LoomTests.LimitsTests/"+name,name,flags)
    assert code==profiled==again==0
    print("verified unchanged runtime workload")
