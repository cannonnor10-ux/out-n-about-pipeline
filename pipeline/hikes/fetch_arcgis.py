"""Fetch official trail lines (public domain US Gov / Utah open data) inside the hikes region.

Writes raw/<name>.json as a list of {"attrs": {...}, "paths": [[(lat, lon), ...], ...]}.
Polite: one request at a time, 1 s pause, paged with resultOffset.
"""
import json
import os
import sys
import time

import requests

from .region import BBOX_STR

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "OutNAboutHikes/1.0 (research; contact via site)"}
LAYERS = {
    "nps": dict(url="https://mapservices.nps.gov/arcgis/rest/services/NationalDatasets/NPS_Public_Trails/FeatureServer/0",
                where="TRLNAME IS NOT NULL", fields="OBJECTID,TRLNAME,TRLALTNAME,TRLSTATUS,TRLSURFACE,TRLUSE,UNITCODE,UNITNAME,SEASONAL,SEASDESC,OPENTOPUBLIC,TRLCLASS",
                home="https://www.nps.gov/subjects/gisandmapping/index.htm", license="Public domain (US Government work)", label="National Park Service trails"),
    "usfs": dict(url="https://apps.fs.usda.gov/arcx/rest/services/EDW/EDW_TrailNFSPublish_01/MapServer/0",
                 where="trail_name IS NOT NULL AND hiker_pedestrian_managed IS NOT NULL",
                 fields="objectid,trail_name,trail_no,trail_cn,managing_org,gis_miles,segment_length,trail_class,trail_surface,typical_trail_grade,national_trail_designation,allowed_terra_use",
                 home="https://data.fs.usda.gov/geodata/edw/datasets.php", license="Public domain (US Government work)", label="USDA Forest Service trails"),
    "ugrc": dict(url="https://services1.arcgis.com/99lidPhWCzftIe9K/arcgis/rest/services/TrailsAndPathways/FeatureServer/0",
                 where="PrimaryName IS NOT NULL AND (MotorizedAllowed IS NULL OR MotorizedAllowed <> 'Yes') AND (Status IS NULL OR Status <> 'Proposed')",
                 fields="OBJECTID,PrimaryName,Status,DesignatedUses,SurfaceType,Class,HikeDifficulty,OwnerSteward,County,RecreationArea,SystemName,DataSource,ADAAccessible,MotorizedAllowed",
                 home="https://gis.utah.gov/products/sgid/transportation/trails-and-pathways/", license="Utah SGID open data (free to use, credit UGRC)", label="Utah UGRC Trails and Pathways"),
}


def fetch(name):
    L = LAYERS[name]
    out, off = [], 0
    while True:
        p = dict(where=L["where"], outFields=L["fields"], geometry=BBOX_STR, geometryType="esriGeometryEnvelope", inSR=4326,
                 spatialRel="esriSpatialRelIntersects", outSR=4326, returnGeometry="true", resultOffset=off,
                 resultRecordCount=1000, maxAllowableOffset=0.00001, f="json")
        for attempt in range(4):
            try:
                r = requests.get(L["url"] + "/query", params=p, headers=UA, timeout=180)
                d = r.json()
                if "error" in d:
                    raise RuntimeError(d["error"])
                break
            except Exception as e:  # 502s happen on the NPS service; back off and retry
                print(name, "retry", attempt, str(e)[:120], file=sys.stderr)
                time.sleep(5 * (attempt + 1))
        else:
            raise SystemExit(f"{name}: failed at offset {off}")
        feats = d.get("features", [])
        for f in feats:
            g = f.get("geometry") or {}
            paths = [[(round(y, 6), round(x, 6)) for x, y in path] for path in g.get("paths", [])]
            if paths:
                out.append({"attrs": f["attributes"], "paths": paths})
        off += len(feats)
        print(name, off, file=sys.stderr)
        if not feats or not d.get("exceededTransferLimit"):
            break
        time.sleep(1)
    json.dump({"layer": name, "url": L["url"], "license": L["license"], "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
               "features": out}, open(os.path.join(HERE, "raw", f"{name}.json"), "w"))
    return len(out)


if __name__ == "__main__":
    for n in sys.argv[1:] or LAYERS:
        print(n, fetch(n))
