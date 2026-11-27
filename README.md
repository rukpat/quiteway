# Quietways: A back-street cycling grid for Cyberabad

**Winner, Cyberabad Moves Innovation Challenge**, held 26-28 November 2026 at T-Hub, Cyberabad.

Team Third Lane Riders (Rukesh Patel, Bhaskar Jayaraman, Dr B Janardhan Reddy). 

[Entry to the Cyberabad Moves Citizens Innovation Challenge 2026.](https://cyberabadmoves.in/innovation-challenge/).

Interactive website: https://quiteway.netlify.app/

# Routes and Replication kit

**Status: desk-study proposal.** Routes come from OpenStreetMap data and a cost model. They have not been physically surveyed.

![Cyberabad Quietways: four corridors and two rings meeting at Raidurg Metro / T-Hub](images/quietways_routes.png)

## Watch the 2 mins video
[![Watch the Cyberabad Quietways video on YouTube](https://img.youtube.com/vi/AX0ZwD6Kfss/hqdefault.jpg)](https://youtu.be/AX0ZwD6Kfss)



## What is here
| Path | What it is |
|---|---|
| `routes/quietways_routes.geojson` | 6 routes (corridors A-D, Inner Ring R1, Outer Ring R2) plus the 3 km pilot, as LineStrings with statistics, plus the hub point |
| `routes/quietways_routes.json` | the same routes as plain JSON (`[lon, lat]`), with statistics and the full list of links to fix |
| `routes/quietways_segments.geojson` | every route split into quiet-street and main-road-link segments (class, length, fix type, name, contraflow/unpaved flags) |
| `routes/quietways_links_to_fix.csv` | one row per link to fix: 97 on corridors A-D, 46 on R1, 94 on R2 (rings share some links with corridors) |
| `gpx/quietways_a.gpx` ... `quietways_pilot.gpx` | one GPX track per route |
| `gpx/quietways_all_routes.gpx` | all tracks plus one waypoint per link to fix |
| `parameters/quietways_parameters.json` | every input: hub, 8 end points, cost weights, filters, ring settings, fix thresholds |
| `work/` | the Python scripts |
| `data/roads.geojson` | the exact OpenStreetMap extract used (18 Nov 2026, bbox 17.36-17.56 N, 78.28-78.46 E), converted to GeoJSON |
| `images/quietways_routes.png` | the route map used above (OpenStreetMap basemap, routes drawn by us) |
| `LICENSE`, `LICENSE-CODE`, `LICENSE-RESULTS` | licences (see the end of this file) |

All coordinates are WGS84, `[lon, lat]` in JSON/GeoJSON, `lat`/`lon` attributes in GPX.

## The OpenStreetMap extract
`data/roads.geojson` was downloaded from the Overpass API on 18 Nov 2026 with this query, then converted from Overpass JSON to GeoJSON (the `way/...` ids and `@id` properties follow the osmtogeojson convention):

```
[out:json][timeout:240];
(
  way["highway"~"^(trunk|primary|secondary|tertiary|unclassified|residential|living_street|cycleway)$"](17.36,78.28,17.56,78.46);
  node["railway"="station"](17.36,78.28,17.56,78.46);
);
out geom;
```
Run it in [Overpass Turbo](https://overpass-turbo.eu/) to see the data on a map. OpenStreetMap changes daily, so a new download will not match this extract exactly. Use `data/roads.geojson` to reproduce our numbers.

## Replicate
Needs Python 3 and numpy. From this folder:

```
python3 work/route.py          # corridors A-D, statistics, links; writes data/routes.geojson, segments.geojson, corridors_summary.json, stats.json
python3 work/rings_final.py    # Phase 2 rings R1 and R2; writes data/rings_segments.geojson, rings_summary.json
python3 work/island_stats.py   # island (connected quiet-street) statistics
```
Expected: corridors total 87.6 km (A 16.3, B 24.1, C 20.8, D 26.4 km) with 97 links; R1 41.1 km, R2 93.1 km; 4,777 km of quiet streets, 2,386 islands. The scripts read and write paths relative to this folder (`data/`, `work/`), so run them from here.

`routes/` and `gpx/` are built from `data/segments.geojson` and `data/rings_segments.geojson`: each route is its segments joined in order. The pilot is the 3.0 km window along corridor C with the highest share of quiet street, then the fewest links (100% quiet, 1 link).

## Method in brief
1. Build a street graph from OSM (quiet streets and main roads, minus private/no-bicycle/motorway/tunnel ways).
2. Give each street a cost per metre by class (cycleway 0.6, living street 0.9, residential 1.0, tertiary 2.5, secondary 6, primary 10, trunk 25); unpaved x1.4, against one-way x1.6.
3. Find the cheapest route from each of eight end points to the Raidurg Metro / T-Hub hub and join opposite ends into four corridors.
4. Every stretch on a main road is a link to fix: under 60 m junction fix, 60-400 m protected stretch, 400 m or more protected track.
5. Island = a group of quiet streets that join each other, separated from the rest by main roads.

## Limits
Check every route on the ground before riding; link locations are indicative. The cost weights and the eight end points are our choices; different choices give different routes. Service and campus roads are not in the data. Rings are indicative and share links with corridors. Fix types come from link length only and are not designs or costs.

## Licences
- **Code** (`work/`): MIT, see `LICENSE-CODE`.
- **Results** (our statistics, analysis, parameters, documentation and the route files in `routes/` and `gpx/`): CC BY 4.0, see `LICENSE-RESULTS`. Credit "Team Third Lane Riders, Cyberabad Quietways".
- **OpenStreetMap data** (`data/roads.geojson`, and the street geometry inside the route files): (c) OpenStreetMap contributors, Open Database Licence (ODbL), https://www.openstreetmap.org/copyright. Credit OpenStreetMap, and keep ODbL terms (including share-alike) for the OSM data and anything that is a derived database of it. Our CC BY 4.0 grant does not override ODbL for that data.

This is a plain-language summary, not legal advice.
