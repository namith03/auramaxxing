import math, datetime, random
random.seed(1)
import sys
# usage: python tests/make_sample_gpx.py [ragged|pats]
RES={'ragged':(43.483,-71.843,'tests/data/ragged-sample.gpx'),'pats':(43.170,-71.812,'tests/data/pats-peak-sample.gpx')}
lat0,lon0,OUT=RES[sys.argv[1] if len(sys.argv)>1 else 'ragged']; base=330.0; top=560.0
t=datetime.datetime(2026,12,13,14,0,0)  # 9:00 local (UTC-5)
pts=[]; x=0.0; e=base
def add(dx,de,dt):
    global x,e,t
    x+=dx; e+=de; t+=datetime.timedelta(seconds=dt)
    pts.append((lat0+x/111000.0, lon0, e+random.uniform(-1.5,1.5), t))
plan=[0.13,0.25,0.25,0.38,0.13,0.52]  # grades: g,b,b,k,g,d
for g in plan:
    # lift: up 230m over 900m horiz, 7 min
    for i in range(140): add(-900/140, 230/140, 3)
    # run: drop 230 m at grade g, ~12 m/s
    horiz=230/g; n=max(20,int(horiz/30))
    for i in range(n): add(horiz/n, -230/n, 3)
    for i in range(20): add(0,0,3)  # lift line
xml=['<?xml version="1.0"?><gpx version="1.1" creator="test"><trk><trkseg>']
for la,lo,el,tt in pts: xml.append(f'<trkpt lat="{la:.6f}" lon="{lo:.6f}"><ele>{el:.1f}</ele><time>{tt.strftime("%Y-%m-%dT%H:%M:%SZ")}</time></trkpt>')
xml.append('</trkseg></trk></gpx>'); open(OUT,'w').write("\n".join(xml)); print(len(pts))
