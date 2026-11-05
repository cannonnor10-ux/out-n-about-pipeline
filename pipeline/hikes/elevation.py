"""USGS 3DEP 1/3 arc-second (about 10 m) elevation, public domain, read straight from the USGS
Cloud Optimized GeoTIFFs on prd-tnm.s3.amazonaws.com (only the needed blocks are downloaded).
Results are cached in raw/elev_cache.json keyed by rounded coordinate so re-runs are free.
"""
import json
import math
import os

import rasterio

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE_F = os.path.join(HERE, "raw", "elev_cache.json")
URL = "/vsicurl/https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current/{t}/USGS_13_{t}.tif"
os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
os.environ.setdefault("GDAL_CACHEMAX", "1024")
os.environ.setdefault("CPL_VSIL_CURL_CACHE_SIZE", "400000000")
_ds, _cache = {}, None


def _tile(lat, lon):
    return f"n{math.ceil(lat):02d}w{math.ceil(-lon):03d}"


def _open(t):
    if t not in _ds:
        try:
            _ds[t] = rasterio.open(URL.format(t=t))
        except Exception:
            _ds[t] = None
    return _ds[t]


def cache():
    global _cache
    if _cache is None:
        _cache = json.load(open(CACHE_F)) if os.path.exists(CACHE_F) else {}
    return _cache


def save():
    if _cache is not None:
        tmp = CACHE_F + ".tmp"
        json.dump(_cache, open(tmp, "w"))
        os.replace(tmp, CACHE_F)


def sample(pts):
    """pts [(lat, lon)] -> list of metres (None where no data)."""
    c = cache()
    out = [None] * len(pts)
    need = {}
    for i, (la, lo) in enumerate(pts):
        k = f"{la:.5f},{lo:.5f}"
        if k in c:
            out[i] = c[k]
        else:
            need.setdefault(_tile(la, lo), []).append((i, k, la, lo))
    for t, items in need.items():
        ds = _open(t)
        if ds is None:
            continue
        vals = list(ds.sample([(lo, la) for _, _, la, lo in items]))
        for (i, k, _, _), v in zip(items, vals):
            e = float(v[0])
            e = None if e < -1000 else round(e, 1)
            out[i] = c[k] = e
    return out
