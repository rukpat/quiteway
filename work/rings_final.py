import json, math, io, collections
_b=open('work/rings4.py').read().split('\nif __name__')[0]
exec(_b)
def bearing(c):
    dx=(c[0]-H[0])*math.cos(math.radians(17.44)); dy=c[1]-H[1]
    return (math.degrees(math.atan2(dx,dy))+360)%360
# HealthWay nodes
hwn=set()
for u,v,L,hw,ow,paved,name,wid in edges:
    if name=='Healthway': hwn.add(u); hwn.add(v)
hwn=[n for n in hwn if comp[n]==mainc]
def hw_at(b):
    c=[n for n in hwn if 4500<NDH[n]<9500]
    return min(c,key=lambda n:abs(((bearing(coords[n])-b+180)%360)-180))
def build(kind):
    if kind=='R1': r,n,rot,zone,k=3500,10,10,1500,3.0
    else: r,n,rot,zone,k=7000,16,10,2500,3.0
    wps=[]
    for j in range(n):
        brg=rot+360*j/n
        if kind=='R2' and 190<=brg<=275: continue
        lon,lat=offset(r,brg); nd,sd=snap_main(lon,lat)
        if nd is None: continue
        if wps and wps[-1][1]==nd: continue
        wps.append((brg,nd))
    if kind=='R2':
        for b in (200,222,246,270): wps.append((b,hw_at(b)))
        wps.sort()
    wps=[n for _,n in wps]
    def weight(w,e):
        u,v=edges[e][0],edges[e][1]
        m=0.5*(NDH[u]+NDH[v]); pen=1+k*max(0,abs(m-r)/r-0.15)
        f=0.3 if (kind=='R2' and edges[e][6]=='Healthway') else 1
        return w*pen*f*(60 if min(NDH[u],NDH[v])<zone else 1)
    full=[];es_all=[];chord=0
    for i in range(len(wps)):
        a=wps[i]; b=wps[(i+1)%len(wps)]
        if a==b: continue
        p,es=dijkstra(a,b,weight)
        full+= p if not full else p[1:]; es_all+=es; chord+=hav(coords[a],coords[b])
    return wps,full,es_all,chord
def runs_for2(path,es):
    cur=None;res=[]
    for i,e in enumerate(es):
        u,v,L,hw,ow,paved,name,wid=edges[e]
        kind='quiet' if hw in BACK else 'link'
        a,b=path[i],path[i+1]
        pt=[round(coords[a][0],5),round(coords[a][1],5)]; pt2=[round(coords[b][0],5),round(coords[b][1],5)]
        contra=(ow!=0 and kind=='quiet'); hwy=(name=='Healthway')
        if cur and cur['kind']==kind and (kind=='quiet' or cur['cls']==hw):
            cur['pts'].append(pt2);cur['len']+=L;cur['contra']+=L if contra else 0;cur['unpaved']+=0 if paved else L;cur['hw']+=L if hwy else 0
            if name and not cur['name']: cur['name']=name
        else:
            if cur: res.append(cur)
            cur=dict(kind=kind,cls=hw,pts=[pt,pt2],len=L,contra=L if contra else 0,unpaved=0 if paved else L,name=name,hw=L if hwy else 0)
    if cur: res.append(cur)
    return res
segs=[];summ=[]
names={'R1':'Inner Ring','R2':'Outer Ring'}
for kind in ('R1','R2'):
    wps,full,es,ch=build(kind)
    runs=runs_for2(full,es)
    q=sum(r['len'] for r in runs if r['kind']=='quiet'); l=sum(r['len'] for r in runs if r['kind']=='link')
    links=[r for r in runs if r['kind']=='link']
    xing=sum(1 for r in links if r['len']<60); short=sum(1 for r in links if 60<=r['len']<400); trk=sum(1 for r in links if r['len']>=400)
    hwk=sum(r['hw'] for r in runs)
    s=dict(id=kind,name=names[kind],ends=['Phase 2','indicative'],total_km=round((q+l)/1000,1),quiet_km=round(q/1000,1),link_km=round(l/1000,1),
           quiet_pct=round(100*q/(q+l)),links=len(links),junction_fixes=xing,protected_stretches=short,protected_tracks=trk,
           contraflow_m=round(sum(r['contra'] for r in runs)),unpaved_m=round(sum(r['unpaved'] for r in runs)),healthway_km=round(hwk/1000,1),
           detour=round((q+l)/ch,2),phase=2)
    summ.append(s); print(s)
    for r in runs:
        sev=None
        if r['kind']=='link': sev='junction' if r['len']<60 else ('stretch' if r['len']<400 else 'track')
        segs.append(dict(type='Feature',properties=dict(corridor=kind,kind=r['kind'],cls=r['cls'],len_m=round(r['len']),fix=sev,name=r['name'],
                    contraflow=r['contra']>20,unpaved=r['unpaved']>20,healthway=r['hw']>20),geometry=dict(type='LineString',coordinates=r['pts'])))
json.dump(dict(type='FeatureCollection',features=segs),open('data/rings_segments.geojson','w'))
json.dump(summ,open('data/rings_summary.json','w'),indent=1)
print('segments',len(segs))
