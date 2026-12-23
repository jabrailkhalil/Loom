from pathlib import Path
import subprocess
import hashlib

def get(ref,path):
    return subprocess.check_output(['git','show',ref+':Devkit/gpui/src/v2/'+path],cwd='loom').decode()
assert subprocess.check_output(['git','rev-parse','HEAD^'],cwd='loom').decode().strip()=='2ec4a385a121d8a1485df19ffc0f405af89149ca'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd='loom').decode().strip()=='c8e25cfd815c528e0397985bb2d3bd0816154c23'
cache = get('HEAD','paint/cache.rs')
assert cache == get('HEAD^','paint/cache.rs')
common = cache[cache.index('#[derive(Default)]'):cache.index('struct FrameUse')]
assert hashlib.sha256(common.encode()).hexdigest()=='2608a8b9ec433e4bc206011ddc28a8fd77a3526bcd54cba2cba263a324b52f1a'
def implementation(ref):
    frame=get(ref,'frame.rs')
    table=next(s for s in frame.splitlines() if s.startswith('type Table<'))
    types=frame[frame.index('struct Edits<'):frame.index("    fn lookup(",frame.index('struct Edits<'))]
    return table+'\n'+types+'}\n'
before,after=implementation('HEAD^'),implementation('HEAD')
assert before==after.replace('        if self.0.is_empty() {\n            return base.get(&id);\n        }\n','')
assert hashlib.sha256(after.encode()).hexdigest()=='398016c9b13b24641216a51b58ef6a65b62b7e3a65cff4c1e6a2730541c06eee'
prologue='mod v2 {\nmod paint {\nuse std::collections::HashMap;\nuse std::hash::{BuildHasherDefault, Hasher};\n'+common+'}\nuse std::rc::Rc;\n'
for name,impl in [('before',before),('after',after),('deleted',after.replace('Some(edit) => edit.as_ref(),','Some(edit) => edit.as_ref().or_else(|| base.get(&id)),')),('empty',after.replace('return base.get(&id);','return None;'))]:
    if name not in ('before','after'): assert impl!=after
    Path(name+'.rs').write_text(prologue+impl+Path('cases.rs').read_text()+'\n}\nfn main() { v2::check(); }\n')
