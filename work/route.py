import json, math, heapq, collections, sys
import numpy as np

SRC = 'data/roads.geojson'
d = json.load(open(SRC))

def hav(a, b):
    R = 6371008.8
    la1, lo1, la2, lo2 = map(math.radians, (a[1], a[0], b[1], b[0]))
    dl = la2 - la1; dg = lo2 - lo1
    h = math.sin(dl/2)**2 + math.cos(la1)*math.cos(la2)*math.sin(dg/2)**2
    return 2*R*math.asin(math.sqrt(h))

MULT = {'cycleway': .6, 'living_street': .9, 'residential': 1.0, 'unclassified': 1.0,
        'tertiary': 2.5, 'secondary': 6.0, 'primary': 10.0, 'trunk': 25.0}
BACK = {'cycleway', 'living_street', 'residential', 'unclassified'}

def key(c):
    return (round(c[0], 6), round(c[1], 6))

nid = {}
coords = []
def node(c):
    k = key(c)
    i = nid.get(k)
    if i is None:
        i = len(coords); nid[k] = i; coords.append(k)
    return i

edges = []  # (u,v,len,cls,oneway_flag,paved,name,wayid)
stations = []
skipped = collections.Counter()
for f in d['features']:
    g = f['geometry']; p = f['properties']
    if g['type'] == 'Point':
        stations.append((g['coordinates'], p.get('name'), p.get('network') or p.get('railway')))
        continue
    if g['type'] != 'LineString':
        continue
    hw = p.get('highway')
    if hw not in MULT:
        continue
    if p.get('access') in ('private', 'no', 'military') or p.get('bicycle') in ('no', 'private') \
       or p.get('motor_vehicle') in ('private',) and False:
        skipped['access'] += 1; continue
    if p.get('motorroad') == 'yes':
        skipped['motorroad'] += 1; continue
    if p.get('tunnel') in ('yes', 'building_passage') and hw in BACK:
        skipped['tunnel'] += 1; continue
    ow = p.get('oneway')
    paved = p.get('surface') not in ('unpaved', 'dirt', 'sand', 'ground', 'gravel')
    cs = g['coordinates']
    for a, b in zip(cs, cs[1:]):
        u, v = node(a), node(b)
        if u == v: continue
        L = hav(a, b)
        edges.append((u, v, L, hw, 1 if ow in ('yes', '1', 'true') else (-1 if ow == '-1' else 0),
                      paved, p.get('name') or p.get('ref'), f.get('id')))
print('nodes', len(coords), 'edges', len(edges), 'skipped ways', dict(skipped))

N = len(coords)
adj = [[] for _ in range(N)]
for ei, (u, v, L, hw, ow, paved, name, wid) in enumerate(edges):
    m = MULT[hw]
    if not paved: m *= 1.4
    fw = L*m*(1.0 if ow >= 0 else 1.6)   # u->v ; against oneway penalised (contraflow exemption needed)
    bw = L*m*(1.0 if ow <= 0 else 1.6)
    adj[u].append((v, fw, ei)); adj[v].append((u, bw, ei))

arr = np.array(coords)  # lon, lat

def snap(lon, lat, back_only=True, maxd=900):
    # nearest node that touches a back-street class edge
    coslat = math.cos(math.radians(lat))
    dx = (arr[:, 0]-lon)*111320*coslat; dy = (arr[:, 1]-lat)*110574
    dist = np.hypot(dx, dy)
    order = np.argsort(dist)[:4000]
    for i in order:
        if dist[i] > maxd: break
        if not back_only or any(edges[e][3] in BACK for _, _, e in adj[i]):
            return int(i), float(dist[i])
    return None, None

def dijkstra(s, t, weight_fn):
    distd = {s: 0.0}; prev = {}
    pq = [(0.0, s)]
    while pq:
        dd, u = heapq.heappop(pq)
        if u == t: break
        if dd > distd.get(u, 1e18): continue
        for v, w, e in adj[u]:
            nd = dd + weight_fn(w, e)
            if nd < distd.get(v, 1e18):
                distd[v] = nd; prev[v] = (u, e); heapq.heappush(pq, (nd, v))
    if t not in prev and s != t: return None
    path = [t]; es = []
    while path[-1] != s:
        u, e = prev[path[-1]]; es.append(e); path.append(u)
    path.reverse(); es.reverse()
    return path, es

HUB = (78.3772, 17.4422, 'Raidurg Metro / T-Hub')
ENDS = {
 'N':  (78.3500, 17.4840, 'Madinaguda (Miyapur side)'),
 'S':  (78.3780, 17.4020, 'Manikonda'),
 'W':  (78.3040, 17.4560, 'Gopanpally'),
 'E':  (78.4084, 17.4307, 'Peddamma Gudi (Jubilee Hills edge)'),
 'NW': (78.3322, 17.4873, 'Chandanagar'),
 'SE': (78.4120, 17.4040, 'Tolichowki'),
 'NE': (78.4116, 17.4851, 'Kukatpally Metro'),
 'SW': (78.3400, 17.3950, 'Narsingi / Kokapet'),
}
CORR = [
 ('A', 'North-South', 'N', 'S'),
 ('B', 'East-West', 'W', 'E'),
 ('C', 'NW-SE', 'NW', 'SE'),
 ('D', 'NE-SW', 'NE', 'SW'),
]

hub_n, hd = snap(HUB[0], HUB[1], maxd=1200)
print('hub snap', hub_n, hd, coords[hub_n])

def summarise(es, path):
    tot = sum(edges[e][2] for e in es)
    by = collections.Counter()
    for e in es: by[edges[e][3]] += edges[e][2]
    back = sum(by[c] for c in BACK)
    contra = 0.0; unp = 0.0
    # contraflow detection
    for i, e in enumerate(es):
        u, v, L, hw, ow, paved, name, wid = edges[e]
        a, b = path[i], path[i+1]
        if ow == 1 and a == v and b == u: contra += L
        if ow == -1 and a == u and b == v: contra += L
        if not paved: unp += L
    # arterial runs (tertiary+) : count of contiguous runs
    runs = []
    cur = None
    for i, e in enumerate(es):
        hw = edges[e][3]
        if hw not in BACK:
            if cur is None: cur = [i, i, edges[e][2], hw, edges[e][6]]
            else: cur[1] = i; cur[2] += edges[e][2]
        else:
            if cur: runs.append(cur); cur = None
    if cur: runs.append(cur)
    return dict(total_m=tot, back_m=back, back_pct=100*back/tot if tot else 0, by_class=dict(by),
                contraflow_m=contra, unpaved_m=unp,
                arterial_runs=[dict(at_idx=r[0], len_m=round(r[2]), cls=r[3], name=r[4],
                                    at=[coords[path[r[0]]][0], coords[path[r[0]]][1]]) for r in runs])

legs = {}
feats = []
snapinfo = {}
for code, (lon, lat, nm) in ENDS.items():
    s, sd = snap(lon, lat, maxd=1500)
    snapinfo[code] = dict(name=nm, snapped_m=round(sd), at=coords[s])
    r = dijkstra(s, hub_n, lambda w, e: w)
    if r is None:
        print('NO PATH', code); continue
    path, es = r
    # direct (arterials-allowed, unit multiplier) baseline: shortest length
    r0 = dijkstra(s, hub_n, lambda w, e: edges[e][2])
    base = sum(edges[e][2] for e in r0[1])
    sm = summarise(es, path)
    sm['direct_m'] = base
    sm['detour'] = sm['total_m']/base if base else None
    legs[code] = (path, es, sm)
    print(code, nm, 'snap', round(sd), 'm | len %.0f m | back %.0f%% | direct %.0f m | detour x%.2f | arterial runs %d | contra %.0f m | unpaved %.0f m' % (
        sm['total_m'], sm['back_pct'], base, sm['detour'], len(sm['arterial_runs']), sm['contraflow_m'], sm['unpaved_m']))

# --- corridor assembly + export
out = []
for cid, cname, a, b in CORR:
    if a not in legs or b not in legs: continue
    pa, ea, sa = legs[a]; pb, eb, sb = legs[b]
    # a: end->hub ; b: end->hub; corridor = a path + reversed b path
    full = pa + list(reversed(pb))[1:]
    coords_line = [list(coords[i]) for i in full]
    props = dict(id=cid, name=cname + ' corridor', ends=[ENDS[a][2], ENDS[b][2]], via=HUB[2],
                 length_km=round((sa['total_m']+sb['total_m'])/1000, 2),
                 back_street_pct=round((sa['back_pct']*sa['total_m']+sb['back_pct']*sb['total_m'])/(sa['total_m']+sb['total_m']), 1),
                 direct_km=round((sa['direct_m']+sb['direct_m'])/1000, 2),
                 contraflow_m=round(sa['contraflow_m']+sb['contraflow_m']),
                 unpaved_m=round(sa['unpaved_m']+sb['unpaved_m']),
                 arterial_hops=len(sa['arterial_runs'])+len(sb['arterial_runs']))
    props['detour'] = round(props['length_km']/props['direct_km'], 2)
    out.append(dict(type='Feature', properties=props, geometry=dict(type='LineString', coordinates=coords_line)))
    # per-leg crossing points
    for code, sm in ((a, sa), (b, sb)):
        for r in sm['arterial_runs']:
            out.append(dict(type='Feature', properties=dict(kind='crossing', corridor=cid, cls=r['cls'], len_m=r['len_m'], name=r['name']),
                            geometry=dict(type='Point', coordinates=r['at'])))
for code, info in snapinfo.items():
    out.append(dict(type='Feature', properties=dict(kind='end', code=code, name=info['name']), geometry=dict(type='Point', coordinates=info['at'])))
out.append(dict(type='Feature', properties=dict(kind='hub', name=HUB[2]), geometry=dict(type='Point', coordinates=coords[hub_n])))
json.dump(dict(type='FeatureCollection', features=out), open('data/routes.geojson', 'w'))

# --- network connectivity (back streets only)
par = list(range(N))
def find(x):
    while par[x] != x:
        par[x] = par[par[x]]; x = par[x]
    return x
bl = collections.defaultdict(float)
for u, v, L, hw, ow, paved, name, wid in edges:
    if hw in BACK:
        ru, rv = find(u), find(v)
        if ru != rv: par[ru] = rv
for u, v, L, hw, ow, paved, name, wid in edges:
    if hw in BACK: bl[find(u)] += L
tot = sum(bl.values())
comps = sorted(bl.values(), reverse=True)
deg = collections.Counter()
for u, v, L, hw, ow, paved, name, wid in edges:
    if hw in BACK: deg[u] += 1; deg[v] += 1
dead = sum(1 for n, c in deg.items() if c == 1)
stats = dict(back_km=round(tot/1000), components=len(comps), largest_km=round(comps[0]/1000),
             largest_pct=round(100*comps[0]/tot, 1), top5_pct=round(100*sum(comps[:5])/tot, 1),
             comps_under_1km=sum(1 for c in comps if c < 1000), dead_end_nodes=dead, back_nodes=len(deg),
             dead_end_pct=round(100*dead/len(deg), 1))
print('NETWORK', stats)
json.dump(dict(stats=stats, snap=snapinfo, legs={k: v[2] for k, v in legs.items()}), open('data/stats.json', 'w'), default=float)


# ---- segment-level export: quiet runs vs link runs, per corridor
segs = []; summ = []
def runs_for(path, es):
    cur = None; res = []
    for i, e in enumerate(es):
        u, v, L, hw, ow, paved, name, wid = edges[e]
        kind = 'quiet' if hw in BACK else 'link'
        a, b = path[i], path[i+1]
        contra = (ow != 0 and kind == 'quiet')
        pt = [round(coords[a][0], 5), round(coords[a][1], 5)]
        pt2 = [round(coords[b][0], 5), round(coords[b][1], 5)]
        if cur and cur['kind'] == kind and (kind == 'quiet' or cur['cls'] == hw):
            cur['pts'].append(pt2); cur['len'] += L; cur['contra'] += L if contra else 0
            cur['unpaved'] += 0 if paved else L
            if name and not cur['name']: cur['name'] = name
        else:
            if cur: res.append(cur)
            cur = dict(kind=kind, cls=hw, pts=[pt, pt2], len=L, contra=L if contra else 0, unpaved=0 if paved else L, name=name)
    if cur: res.append(cur)
    return res

for cid, cname, a, b in CORR:
    pa, ea, sa = legs[a]; pb, eb, sb = legs[b]
    full = pa + list(reversed(pb))[1:]
    es = ea + list(reversed(eb))
    runs = runs_for(full, es)
    q = sum(r['len'] for r in runs if r['kind'] == 'quiet'); l = sum(r['len'] for r in runs if r['kind'] == 'link')
    links = [r for r in runs if r['kind'] == 'link']
    xing = sum(1 for r in links if r['len'] < 60); short = sum(1 for r in links if 60 <= r['len'] < 400); trk = sum(1 for r in links if r['len'] >= 400)
    named = sum(r['len'] for r in runs if r['name'])
    summ.append(dict(id=cid, name=cname, ends=[ENDS[a][2], ENDS[b][2]], total_km=round((q+l)/1000, 1), quiet_km=round(q/1000, 1), link_km=round(l/1000, 1),
                     quiet_pct=round(100*q/(q+l)), links=len(links), junction_fixes=xing, protected_stretches=short, protected_tracks=trk,
                     contraflow_m=round(sum(r['contra'] for r in runs)), unpaved_m=round(sum(r['unpaved'] for r in runs)), named_pct=round(100*named/(q+l))))
    for k, r in enumerate(runs):
        sev = None
        if r['kind'] == 'link':
            sev = 'junction' if r['len'] < 60 else ('stretch' if r['len'] < 400 else 'track')
        segs.append(dict(type='Feature', properties=dict(corridor=cid, kind=r['kind'], cls=r['cls'], len_m=round(r['len']), fix=sev, name=r['name'],
                    contraflow=r['contra'] > 20, unpaved=r['unpaved'] > 20), geometry=dict(type='LineString', coordinates=r['pts'])))
json.dump(dict(type='FeatureCollection', features=segs), open('data/segments.geojson', 'w'))
json.dump(summ, open('data/corridors_summary.json', 'w'), indent=1)
for x in summ: print(x)
tot = sum(x['total_km'] for x in summ); print('total km', tot)
