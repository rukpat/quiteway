import json, collections
src = open('work/route.py').read().split("legs = {}")[0]
exec(src)
# components over back-street edges
par = list(range(N))
def find(x):
    while par[x] != x:
        par[x] = par[par[x]]; x = par[x]
    return x
for u,v,L,hw,ow,paved,name,wid in edges:
    if hw in BACK:
        a,b = find(u),find(v)
        if a!=b: par[a]=b
comp_len = collections.defaultdict(float)
for u,v,L,hw,ow,paved,name,wid in edges:
    if hw in BACK: comp_len[find(u)] += L
back_tot = sum(comp_len.values())
# network road-km by class
bycls = collections.Counter()
for u,v,L,hw,ow,paved,name,wid in edges: bycls[hw]+=L
main = sum(bycls[c] for c in ('tertiary','secondary','primary','trunk'))
print('back km', back_tot/1000, 'main km', main/1000, {k: round(v/1000,1) for k,v in bycls.items()})
print('ratio quiet:main', back_tot/main, 'quiet share', back_tot/(back_tot+main))
# key5 -> nodes
k5 = collections.defaultdict(list)
for i,c in enumerate(coords): k5[(round(c[0],5),round(c[1],5))].append(i)
def comp_of(pt):
    ns = k5.get((round(pt[0],5),round(pt[1],5)))
    if not ns: return None
    # prefer a node that touches a back-street edge
    for n in ns:
        if any(edges[e][3] in BACK for _,_,e in adj[n]): return find(n)
    return None
files = {'cor':'data/segments.geojson','ring':'data/rings_segments.geojson'}
res = {}; allc = {}
for fk,fn in files.items():
    g = json.load(open(fn))
    for f in g['features']:
        p=f['properties']; cid=p['corridor']
        r = res.setdefault(cid, dict(isl=collections.Counter(), quiet_m=0, nq=0, miss=0,
                 fix=collections.Counter(), fixkm=collections.Counter(), unp=0, contra=0, tot=0, links=0))
        r['tot']+=p['len_m']
        if p['kind']=='quiet':
            r['quiet_m']+=p['len_m']
            cs = set()
            for pt in f['geometry']['coordinates']:
                c = comp_of(pt)
                if c is None: r['miss']+=1
                else: cs.add(c)
            for c in cs: r['isl'][c]+=p['len_m']/max(len(cs),1)
        else:
            r['links']+=1; r['fix'][p['fix']]+=1; r['fixkm'][p['fix']]+=p['len_m']
        if p.get('unpaved'): r['unp']+=p['len_m']
        if p.get('contraflow'): r['contra']+=p['len_m']
out={}
for cid,r in res.items():
    isl = r['isl']
    sizes = sorted((comp_len[c]/1000 for c in isl), reverse=True)
    sub = sum(comp_len[c] for c in isl)
    out[cid]=dict(islands=len(isl), isl_km=round(sub/1000), isl_share=round(100*sub/back_tot,1),
        sizes_top=[round(s,1) for s in sizes[:6]], miss=r['miss'], links=r['links'],
        fix=dict(r['fix']), fixkm={k:round(v/1000,1) for k,v in r['fixkm'].items()},
        unp=round(r['unp']), contra=round(r['contra']), tot=round(r['tot']/1000,1))
    print(cid, out[cid])
# unions
for name, ids in (('corridors',['A','B','C','D']),('rings',['R1','R2']),('all',['A','B','C','D','R1','R2'])):
    u=set()
    for i in ids: u|=set(res[i]['isl'])
    sub=sum(comp_len[c] for c in u)
    big=sum(1 for c in u if comp_len[c]>=5000)
    print(name,'distinct islands',len(u),'km',round(sub/1000),'share',round(100*sub/back_tot,1),'islands >=5km',big)
    out[name]=dict(islands=len(u), isl_km=round(sub/1000), isl_share=round(100*sub/back_tot,1))
# sum of per-corridor (double counting hub)
print('sum of per-corridor islands', sum(out[i]['islands'] for i in 'ABCD'))
# fix totals
for name, ids in (('corridors',['A','B','C','D']),('rings',['R1','R2'])):
    fk=collections.Counter(); fc=collections.Counter()
    for i in ids:
        for k,v in res[i]['fix'].items(): fc[k]+=v
        for k,v in res[i]['fixkm'].items(): fk[k]+=v
    print(name, dict(fc), {k:round(v/1000,1) for k,v in fk.items()})
    out[name]['fixkm']={k:round(v/1000,1) for k,v in fk.items()}
json.dump(dict(per=out, back_km=back_tot/1000, main_km=main/1000, cls={k:round(v/1000,1) for k,v in bycls.items()}), open('data/island_stats.json','w'))
