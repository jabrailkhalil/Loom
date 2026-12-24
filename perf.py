import json, statistics, subprocess
from pathlib import Path
out={}
for mode in ('avatar','grid','crop'):
    samples={'original':[],'updated':[]}
    hashes=set()
    for name in ('original','updated','updated','original')*3:
        p=subprocess.run(['/usr/bin/time','-f','%M','./bench-'+name, mode],capture_output=True,check=True,text=True)
        _, digest, us=p.stdout.split()
        hashes.add(digest)
        samples[name].append([int(us),int(p.stderr.strip())])
    assert len(hashes)==1
    out[mode]=samples
    print(mode, 'median [us incl. checksum, peak KiB]', {k:list(map(statistics.median,zip(*v))) for k,v in samples.items()})
Path('micro.json').write_text(json.dumps(out))
