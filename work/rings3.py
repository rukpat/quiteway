import json, math, collections, io, contextlib, sys
import numpy as np
exec(open('work/rings2.py').read().split("if __name__")[0])
# main connected component of the whole routing graph
comp=[-1]*N; cid=0
for s in range(N):
    if comp[s]!=-1 or not adj[s]: continue
    st=[s]; comp[s]=cid
    while st:
        u=st.pop()
        for v,w,e in adj[u]:
            if comp[v]==-1: comp[v]=cid; st.append(v)
    cid+=1
mainc=comp[hub_n]
print('components',cid,'hub comp size',sum(1 for c in comp if c==mainc),'of',N)
def snap_main(lon,lat,maxd=700):
    coslat=math.cos(math.radians(lat))
    dx=(arr[:,0]-lon)*111320*coslat; dy=(arr[:,1]-lat)*110574
    dist=np.hypot(dx,dy)
    for i in np.argsort(dist)[:6000]:
        if dist[i]>maxd: break
        if comp[i]==mainc and any(edges[e][3] in BACK for _,_,e in adj[i]): return int(i),float(dist[i])
    return None,None
def ring_try(r,n,rot=0,zone=1300,keep=False):
    wps=[]
    for k in range(n):
        lon,lat=offset(r,rot+360*k/n)
        nd,sd=snap_main(lon,lat)
        if nd is None: continue
        if wps and wps[-1]==nd: continue
        wps.append(nd)
    def weight(w,e):
        u,v=edges[e][0],edges[e][1]
        return w*(60 if min(NDH[u],NDH[v])<zone else 1)
    legs=[]
    for i in range(len(wps)):
        a=wps[i]; b=wps[(i+1)%len(wps)]
        if a==b: continue
        p,es=dijkstra(a,b,weight)
        legs.append((p,es,hav(coords[a],coords[b])))
    tot=sum(sum(edges[e][2] for e in es) for p,es,c in legs); chord=sum(c for p,es,c in legs)
    if keep: return wps,legs
    return round(tot/1000,1),round(chord/1000,1),round(tot/chord,2),len(wps)
if __name__=='__main__':
    for r in (3000,3500):
        for n in (10,12,16):
            print('R1',r,n,ring_try(r,n,10,zone=int(r*0.45)))
    for r in (6000,7000):
        for n in (14,18,24):
            print('R2',r,n,ring_try(r,n,10,zone=2500))
