import json,sys
from pathlib import Path
# usage: frame_at.py SCENE t1 t2 ... -> prints frame paths
sc=sys.argv[1]; tl=json.load(open(f'scenes/{sc}/timeline.json'))
fr=tl['frames']
for t in map(float,sys.argv[2:]):
    ts=tl['t0']+t; best=fr[0][1]
    for f_ts,fn in fr:
        if f_ts<=ts: best=fn
    print(f'scenes/{sc}/frames/{best}')
