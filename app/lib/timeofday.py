"""Pick the event illustration from its local start time and the real sunset.

Rule (also in DEMO.md):
  all-day events                         -> day
  start < sunset - 2 h                   -> day     (includes mornings)
  sunset - 2 h <= start < sunset + 20 m  -> sunset
  start >= sunset + 20 m                 -> night
Sunset comes from astral for the event's date at its own lat/lon, else its town center,
else St. George. Times are in the event's zone (Arizona events use America/Phoenix).
Computed at build time, so pages never swap images in the browser.
"""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from astral import Observer
from astral.sun import sunset as _sunset

ST_GEORGE = (37.0965, -113.5684)
# Approximate town centers (public map coordinates), used only for sunset math.
TOWN_LL = {
    # southern half of Utah and northern Arizona (Nov 4, 2026)
    "Payson": (40.0444, -111.7321), "Santaquin": (39.9755, -111.7849), "Nephi": (39.7102, -111.8363),
    "Manti": (39.2683, -111.6366), "Ephraim": (39.3597, -111.5863), "Mount Pleasant": (39.5469, -111.4555),
    "Gunnison": (39.1552, -111.8188), "Richfield": (38.7725, -112.0841), "Salina": (38.9578, -111.8599),
    "Monroe": (38.6297, -112.1208), "Fillmore": (38.9689, -112.3233), "Delta": (39.3522, -112.5772),
    "Price": (39.5994, -110.8107), "Helper": (39.6841, -110.8546), "Castle Dale": (39.2122, -111.0196),
    "Huntington": (39.3264, -110.9646), "Ferron": (39.0936, -111.1338), "Green River": (38.9953, -110.1615),
    "Torrey": (38.2997, -111.4199), "Loa": (38.4025, -111.6430), "Bicknell": (38.3394, -111.5474),
    "Hanksville": (38.3730, -110.7140), "Junction": (38.2372, -112.2199), "Circleville": (38.1722, -112.2705),
    "Marysvale": (38.4497, -112.2311), "Moab": (38.5733, -109.5498), "Monticello": (37.8714, -109.3429),
    "Blanding": (37.6244, -109.4785), "Bluff": (37.2836, -109.5521), "Mexican Hat": (37.1497, -109.8557),
    "Flagstaff": (35.1983, -111.6513), "Tusayan": (35.9736, -112.1266),
    "St. George": (37.0965, -113.5684), "Washington City": (37.1305, -113.5083), "Washington": (37.1305, -113.5083), "Hurricane": (37.1753, -113.2899),
    "Ivins": (37.1686, -113.6794), "Santa Clara": (37.1330, -113.6541), "LaVerkin": (37.2011, -113.2697),
    "Toquerville": (37.2530, -113.2847), "Leeds": (37.2347, -113.3603), "Springdale": (37.1889, -112.9986),
    "Rockville": (37.1610, -113.0400), "Virgin": (37.2050, -113.1880), "Hildale": (37.0036, -112.9666),
    "Veyo": (37.3405, -113.6988), "Enterprise": (37.5733, -113.7191), "Cedar City": (37.6775, -113.0619),
    "Enoch": (37.7733, -113.0244), "Parowan": (37.8422, -112.8280), "Brian Head": (37.6919, -112.8497),
    "Kanab": (37.0475, -112.5263), "Orderville": (37.2764, -112.6377), "Panguitch": (37.8228, -112.4358),
    "Tropic": (37.6264, -112.0821), "Escalante": (37.7703, -111.6021), "Beaver": (38.2767, -112.6411),
    "Mesquite": (36.8055, -114.0672), "Page": (36.9147, -111.4558), "Fredonia": (36.9455, -112.5266),
    "Duck Creek Village": (37.5197, -112.6672), "Kanarraville": (37.5372, -113.1844), "New Harmony": (37.4794, -113.3060),
    "Overton": (36.5436, -114.4467), "Pine Valley": (37.3892, -113.5150),
}


def _zone(ev):
    if (ev.get("state") or "").upper() == "AZ":
        return ZoneInfo("America/Phoenix")
    return ZoneInfo(ev.get("timezone") or "America/Denver")


def classify(ev):
    """Return (scene, info) for a raw pipeline event."""
    if ev.get("all_day") or len(ev.get("start") or "") <= 10:
        return "day", {"reason": "all day"}
    tz = _zone(ev)
    start = datetime.fromisoformat(ev["start"]).astimezone(tz)
    if ev.get("lat") and ev.get("lon"):
        lat, lon, src = float(ev["lat"]), float(ev["lon"]), "event"
    elif ev.get("town") in TOWN_LL:
        (lat, lon), src = TOWN_LL[ev["town"]], "town"
    else:
        (lat, lon), src = ST_GEORGE, "default"
    ss = _sunset(Observer(lat, lon), date=start.date(), tzinfo=tz)
    if start < ss - timedelta(hours=2):
        scene = "day"
    elif start < ss + timedelta(minutes=20):
        scene = "sunset"
    else:
        scene = "night"
    return scene, {"start": start.strftime("%H:%M"), "sunset": ss.strftime("%H:%M"), "zone": str(tz), "ll": src}
