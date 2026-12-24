import json, statistics, subprocess
from pathlib import Path
out=[]
def measure(side,mode,w,h,count):
    cmd=['/usr/bin/time','-o','peak','-f','%M','./bench-'+side,str(w),str(h),str(count),mode]
    process=subprocess.run(cmd, check=True, stdout=subprocess.PIPE, text=True, timeout=70)
    adapter,samples=process.stdout.strip().rsplit(" [",1)
    times=json.loads("["+samples)
    assert len(times)==count
    return dict(adapter=adapter,side=side,mode=mode,width=w,height=h,KiB=int(Path('peak').read_text()),us=times)
for side in ('base','change'):
    print(measure(side,"reversed",64,64,1))
    print(measure(side,"mixed",512,288,2))
for mode in ('ordered','reversed','mixed'):
    for side in ('base','change','change','base')*3:
        out.append(measure(side,mode,1920,1080,6))
    for side in ('base','change'):
        rows=[r for r in out if r['side']==side and r['mode']==mode]
        print(mode,side,'RSS KiB',statistics.median(r['KiB'] for r in rows),'frame us incl. readback after warmup',statistics.median(statistics.median(r['us'][1:]) for r in rows))
assert len({r['adapter'] for r in out})==1
Path('measurements.json').write_text(json.dumps(out))
