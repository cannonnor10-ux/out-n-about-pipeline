"""Keyed public-domain sources. Each one runs only when its key is in the environment and skips cleanly otherwise.

  NPS_API_KEY   -> raw/nps_api.json   (developer.nps.gov thingstodo, hiking activities: official distance text,
                                        pets, season, reservation, fee, location description, page URL)
  RIDB_API_KEY  -> raw/ridb.json      (ridb.recreation.gov facilities of type Trailhead inside the region)
Keys are read from the environment only (source /workspace/ona/.secrets/env). They are never written to output.
    python -m hikes.fetch_keyed
"""
import json
import os
import sys
import time

import requests

from .region import inside

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "OutNAboutHikes/1.0"}


def nps():
    key = os.environ.get("NPS_API_KEY")
    if not key:
        print("NPS_API_KEY not set, skipping NPS API", file=sys.stderr)
        return None
    out, start = [], 0
    while True:
        r = requests.get("https://developer.nps.gov/api/v1/thingstodo", params={"stateCode": "UT,AZ,NV", "limit": 200, "start": start},
                         headers=dict(UA, **{"X-Api-Key": key}), timeout=90)
        r.raise_for_status()
        d = r.json()
        for x in d["data"]:
            acts = " ".join(a["name"] for a in x.get("activities", []))
            try:
                lat, lon = float(x["latitude"]), float(x["longitude"])
            except (TypeError, ValueError):
                continue
            if "Hiking" in acts and inside(lat, lon):
                out.append({k: x.get(k) for k in ("id", "url", "title", "shortDescription", "location", "locationDescription", "season",
                                                  "seasonDescription", "arePetsPermitted", "arePetsPermittedWithRestrictions", "petsDescription",
                                                  "isReservationRequired", "reservationDescription", "doFeesApply", "feeDescription",
                                                  "duration", "durationDescription", "activityDescription", "age", "ageDescription",
                                                  "relatedParks", "tags", "accessibilityInformation")} | {"lat": lat, "lon": lon})
        start += len(d["data"])
        if not d["data"] or start >= int(d["total"]):
            break
        time.sleep(1)
    json.dump({"source": "NPS API thingstodo", "license": "Public domain (US Government work)", "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
               "items": out}, open(os.path.join(HERE, "raw", "nps_api.json"), "w"))
    return len(out)


def ridb():
    key = os.environ.get("RIDB_API_KEY")
    if not key:
        print("RIDB_API_KEY not set, skipping recreation.gov RIDB", file=sys.stderr)
        return None
    out, off = [], 0
    while True:  # untested until the key arrives; shape per https://ridb.recreation.gov/docs
        r = requests.get("https://ridb.recreation.gov/api/v1/facilities", params={"latitude": 37.5, "longitude": -111.9, "radius": 250,
                         "limit": 50, "offset": off, "full": "true"}, headers=dict(UA, apikey=key), timeout=90)
        r.raise_for_status()
        d = r.json()
        rec = d.get("RECDATA", [])
        for f in rec:
            if "trail" in (f.get("FacilityTypeDescription") or "").lower() and f.get("FacilityLatitude") and inside(f["FacilityLatitude"], f["FacilityLongitude"]):
                out.append({k: f.get(k) for k in ("FacilityID", "FacilityName", "FacilityTypeDescription", "FacilityLatitude", "FacilityLongitude",
                                                  "FacilityDirections", "FacilityUseFeeDescription", "Reservable")})
        off += len(rec)
        if not rec or off >= d.get("METADATA", {}).get("RESULTS", {}).get("TOTAL_COUNT", 0):
            break
        time.sleep(1)
    json.dump({"source": "recreation.gov RIDB", "license": "Public domain (US Government work)", "items": out},
              open(os.path.join(HERE, "raw", "ridb.json"), "w"))
    return len(out)


if __name__ == "__main__":
    print("nps_api", nps(), "ridb", ridb())
