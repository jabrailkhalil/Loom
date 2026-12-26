from pathlib import Path
import subprocess, os, sys, re, platform

def run(*args, fail=False):
    p = subprocess.run(args,cwd='app',stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf-8',errors='replace')
    if p.returncode and not fail:
        print(p.stdout,flush=True)
    else:
        print(p.stdout[-5400:],flush=True)
    if bool(p.returncode)!=fail:
        raise RuntimeError(f'unexpected status {p.returncode} for {args}')
    return p.stdout

sys.stdout.reconfigure(encoding='utf-8')
target = 'OverridePortableTests'
names = ('testRecordPersistsBaseAndPendingRequest','testEditingAfterUndoReplacesTheRedoBranch')
flags = {'Darwin':['-Xswiftc','-Xfrontend','-Xswiftc','-disable-round-trip-debug-types'],'Windows':['--jobs','2','-Xswiftc','-driver-batch-count','-Xswiftc','8','-Xlinker','/STACK:8388608']}.get(platform.system(),[])
def test(stage,fail=False):
    print(stage,flush=True)
    out=run('swift','test',*flags,'--filter',target,fail=fail)
    for name in names:
        wanted = 'failed' if fail and name==names[0] else 'passed'
        assert any('Test Case' in l and name in l and wanted in l for l in out.splitlines()), (stage,name,wanted)
    if fail:
        assert 'XCTAssertEqual failed' in out and '1970-01-01T00:02:40Z' in out and '1970-01-01T00:01:40Z' in out
    print('verified',stage,flush=True)

assert run('git','rev-parse','HEAD').strip()==sys.argv[1]
test('upstream')
run('git','apply','--index','--whitespace=error','../candidate.patch')
run('git','diff','--cached','--check')
print(run('git','diff','--cached','--shortstat','--','*.swift'))
test('candidate')
p=Path('app/Sources/LoomUI/Portable/OverrideRecord.swift')
src=p.read_bytes()
needle=b'"changed": LoomOverrideHistory.reportDate(updated)'
assert src.count(needle)==1
try:
    p.write_bytes(src.replace(needle,needle.replace(b'(updated)',b'(created)')))
    test('wrong-date control',True)
finally:
    p.write_bytes(src)
run('git','diff','--exit-code')
test('restored')
