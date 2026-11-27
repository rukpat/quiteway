import json, math, collections, io, contextlib, sys
src=open('work/route.py').read().split("legs = {}")[0]
with contextlib.redirect_stdout(io.StringIO()):
    exec(src)
H=(HUB[0],HUB[1])
def dh(c): return hav(c,H)
NDH=[dh(c) for c in coords]
def offset(r,brg):
    lat=H[1]+ (r*math.cos(math.radians(brg)))/110574
    lon=H[0]+ (r*math.sin(math.radians(brg)))/(111320*math.cos(math.radians(H[1])))
    return lon,lat
def ring_try(r,n,rot=0,zone=1300):
    wps=[]
    for k in range(n):
        lon,lat=offset(r,rot+360*k/n)
        nd,sd=snap(lon,lat,maxd=900)
        wps.append((nd,sd))
    def weight(w,e):
        u,v=edges[e][0],edges[e][1]
        return w*(60 if min(NDH[u],NDH[v])<zone else 1)
    tot=0;chord=0;legs=[]
    for i in range(n):
        a=wps[i][0]; b=wps[(i+1)%n][0]
        if a==b: continue
        res=dijkstra(a,b,weight)
        if res is None: return None
        p,es=res
        L=sum(edges[e][2] for e in es); c=hav(coords[a],coords[b])
        tot+=L;chord+=c;legs.append((L,c))
    return tot/1000,chord/1000,tot/chord,max(l/c for l,c in legs if c>50)
if __name__=='__main__':
    for r in (2500,3000,3500):
        for n in (6,8):
            for rot in (0,22):
                out=ring_try(r,n,rot,zone=int(r*0.45))
                print("R1",r,n,rot,[round(x,2) for x in out] if out else None)
    for r in (5500,6500,7500):
        for n in (8,10):
            for rot in (0,18):
                out=ring_try(r,n,rot,zone=2500)
                print("R2",r,n,rot,[round(x,2) for x in out] if out else None)
