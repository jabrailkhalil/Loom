from statistics import median
import subprocess
for mode in ('burst','steady'):
    series={k:[] for k in ['old','new']}
    for version in ('old','new','new','old')*3:
        line=subprocess.check_output(['./'+version,mode],text=True)
        series[version].append([int(v) for v in line.strip().split()])
    print(mode, 'capacity=bytes, median_us', {k: list(map(median,zip(*values))) for k,values in series.items()})
    if mode=='burst':
        assert max(v[0] for v in series['new']) < min(v[0] for v in series['old'])
