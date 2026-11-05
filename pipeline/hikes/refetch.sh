#!/usr/bin/env bash
# Refetch all raw hike sources, then rebuild. Usage (from anywhere):
#   pipeline/hikes/refetch.sh            # reuse local Geofabrik pbfs if present
#   pipeline/hikes/refetch.sh --download # also redownload the ~600 MB pbfs (slow)
# Keys are sourced from /workspace/ona/.secrets/env and never printed.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
set -a; . /workspace/ona/.secrets/env; set +a
mkdir -p hikes/raw/pbf
for s in utah arizona nevada; do
  [ -e hikes/raw/pbf/$s.osm.pbf ] || [ -e /workspace/ona/hikes_proto/$s.osm.pbf ] && ln -sf /workspace/ona/hikes_proto/$s.osm.pbf hikes/raw/pbf/$s.osm.pbf || true
done
$PY -m hikes.fetch_arcgis            # nps, usfs, ugrc ArcGIS layers (about 2 min)
$PY -m hikes.fetch_keyed             # NPS API + RIDB (keyed)
$PY -m hikes.osm_extract "$@"        # OSM from pbf (about 5 min, longer with --download)
$PY -m hikes.build                   # merge, elevation (uses raw/elev_cache.json), review state
$PY -m hikes.camping fetch && $PY -m hikes.camping build
