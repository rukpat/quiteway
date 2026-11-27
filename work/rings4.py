import json, math, io, contextlib
_b=open('work/rings2.py').read().split('\nif __name__')[0]
_c=open('work/rings3.py').read().split('\nif __name__')[0].split('\n',3)[3]
exec(_b); exec(_c)
def ring_route(r,n,rot,zone,k=5.0):
    wps=[]
    for j in range(n):
        lon,lat=offset(r,rot+360*j/n)
        nd,sd=snap_main(lon,lat)
        if nd is None: continue
        if wps and wps[-1]==nd: continue
        wps.append(nd)
    def weight(w,e):
        u,v=edges[e][0],edges[e][1]
        m=0.5*(NDH[u]+NDH[v])
        dev=abs(m-r)/r
        pen=1+k*max(0,dev-0.15)
        return w*pen*(60 if min(NDH[u],NDH[v])<zone else 1)
    full=[];es_all=[];chord=0
    for i in range(len(wps)):
        a=wps[i]; b=wps[(i+1)%len(wps)]
        if a==b: continue
        res=dijkstra(a,b,weight)
        p,es=res
        full+= p if not full else p[1:]; es_all+=es; chord+=hav(coords[a],coords[b])
    return wps,full,es_all,chord
if __name__=='__main__':
    for r,n,z in ((3500,10,1500),(3500,12,1500),(3000,10,1300),(6000,14,2500),(6000,18,2500),(7000,16,2500)):
        for k in (3.0,8.0):
            wps,full,es,ch=ring_route(r,n,10,z,k)
            L=sum(edges[e][2] for e in es)
            print(r,n,k,'len %.1f km chord %.1f ratio %.2f'%(L/1000,ch/1000,L/ch),'circ %.1f'%(2*math.pi*r/1000))
