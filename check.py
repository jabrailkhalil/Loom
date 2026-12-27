"""Run in the unprivileged Linux job, never in the controller process."""
from pathlib import Path
import hashlib
import re
import subprocess as sp
import sys


def require(condition):
    if not condition:
        raise RuntimeError("unexpected proof result")


def git(*args):
    return sp.check_output(["git", *args], text=True).strip()


def main():
    base, digest, control, package, suite, method, test, number = sys.argv[1:]
    require(git("rev-parse","HEAD")==base and not git("status","--porcelain"))
    for name,pin in (("candidate",digest),("control",control)):
        require(hashlib.sha256(Path("../"+name+".patch").read_bytes()).hexdigest()==pin)

    def verify(stage,negative=False):
        result=sp.run(["swift","test","--package-path",package,"--filter",suite],
                      stdout=sp.PIPE,stderr=sp.STDOUT,text=True,errors="replace")
        log=result.stdout
        print(log[-1250:])
        require(re.search(r"Executed [1-9]\d* tests?, with",log) and method in log)
        if negative:
            errors=[line for line in log.splitlines() if ": error:" in line]
            print("\n".join(errors)[:1300])
            require(result.returncode!=0 and errors and any(
                re.search(re.escape(test)+":"+number+r"(?::\d+)?: error: .*"+re.escape(method)+r".*XCTAssert\w* failed",line)
                for line in errors))
        else:
            require(result.returncode==0 and re.search(r"Executed [1-9]\d* tests?, with 0 failures",log))
        print("verified "+stage,flush=True)

    verify("upstream")
    git("apply","--index","--whitespace=error","../candidate.patch")
    git("diff","--cached","--check")
    tree=git("write-tree")
    verify("candidate")
    git("apply","--index","--whitespace=error","../control.patch")
    verify("negative",True)
    git("apply","--index","-R","../control.patch")
    require(tree==git("write-tree") and not git("diff","--name-only"))
    verify("restored")
    require(tree==git("write-tree") and not git("diff","--name-only"))
    print("verified tree "+tree)


if __name__=="__main__":
    main()
