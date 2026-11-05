"""Coverage area gazetteer: the southern half of Utah (everything south of Payson, Nov 4, 2026 scope),
plus northern Arizona and the Nevada edge out to Mesquite and Moapa Valley.

Each town maps to a state and an IANA time zone. Arizona (outside the Navajo
Nation) does not observe DST, so AZ towns use America/Phoenix. Nevada edge
towns are on Pacific time (America/Los_Angeles).
"""
import re

TZ_UT = "America/Denver"
TZ_AZ = "America/Phoenix"
TZ_NV = "America/Los_Angeles"

# town -> (state, tz, county or area)
TOWNS = {
    # Washington County, UT
    "St. George": ("UT", TZ_UT, "Washington"), "Washington City": ("UT", TZ_UT, "Washington"),
    "Hurricane": ("UT", TZ_UT, "Washington"), "Ivins": ("UT", TZ_UT, "Washington"),
    "Santa Clara": ("UT", TZ_UT, "Washington"), "LaVerkin": ("UT", TZ_UT, "Washington"),
    "Toquerville": ("UT", TZ_UT, "Washington"), "Leeds": ("UT", TZ_UT, "Washington"),
    "Springdale": ("UT", TZ_UT, "Washington"), "Rockville": ("UT", TZ_UT, "Washington"),
    "Virgin": ("UT", TZ_UT, "Washington"), "Hildale": ("UT", TZ_UT, "Washington"),
    "Enterprise": ("UT", TZ_UT, "Washington"), "Veyo": ("UT", TZ_UT, "Washington"),
    "Pine Valley": ("UT", TZ_UT, "Washington"), "New Harmony": ("UT", TZ_UT, "Washington"),
    "Apple Valley": ("UT", TZ_UT, "Washington"), "Gunlock": ("UT", TZ_UT, "Washington"),
    "Central": ("UT", TZ_UT, "Washington"),
    # Iron County, UT
    "Cedar City": ("UT", TZ_UT, "Iron"), "Enoch": ("UT", TZ_UT, "Iron"),
    "Parowan": ("UT", TZ_UT, "Iron"), "Brian Head": ("UT", TZ_UT, "Iron"),
    "Paragonah": ("UT", TZ_UT, "Iron"), "Kanarraville": ("UT", TZ_UT, "Iron"),
    "Beryl": ("UT", TZ_UT, "Iron"), "Newcastle": ("UT", TZ_UT, "Iron"),
    # Kane County, UT
    "Kanab": ("UT", TZ_UT, "Kane"), "Orderville": ("UT", TZ_UT, "Kane"),
    "Glendale": ("UT", TZ_UT, "Kane"), "Mount Carmel": ("UT", TZ_UT, "Kane"),
    "Big Water": ("UT", TZ_UT, "Kane"),
    # Garfield County, UT
    "Panguitch": ("UT", TZ_UT, "Garfield"), "Tropic": ("UT", TZ_UT, "Garfield"),
    "Escalante": ("UT", TZ_UT, "Garfield"), "Boulder": ("UT", TZ_UT, "Garfield"),
    "Bryce Canyon City": ("UT", TZ_UT, "Garfield"), "Cannonville": ("UT", TZ_UT, "Garfield"),
    "Henrieville": ("UT", TZ_UT, "Garfield"), "Antimony": ("UT", TZ_UT, "Garfield"),
    # Beaver County, UT
    "Beaver": ("UT", TZ_UT, "Beaver"), "Milford": ("UT", TZ_UT, "Beaver"),
    "Minersville": ("UT", TZ_UT, "Beaver"),
    # ---- southern half of Utah, added Nov 4, 2026 (Cannon: everything south of Payson) ----
    # Utah County south edge
    "Payson": ("UT", TZ_UT, "Utah"), "Santaquin": ("UT", TZ_UT, "Utah"), "Genola": ("UT", TZ_UT, "Utah"),
    "Elk Ridge": ("UT", TZ_UT, "Utah"), "Salem": ("UT", TZ_UT, "Utah"),
    # Juab
    "Nephi": ("UT", TZ_UT, "Juab"), "Levan": ("UT", TZ_UT, "Juab"), "Mona": ("UT", TZ_UT, "Juab"),
    "Eureka": ("UT", TZ_UT, "Juab"),
    # Sanpete
    "Manti": ("UT", TZ_UT, "Sanpete"), "Ephraim": ("UT", TZ_UT, "Sanpete"), "Mount Pleasant": ("UT", TZ_UT, "Sanpete"),
    "Gunnison": ("UT", TZ_UT, "Sanpete"), "Moroni": ("UT", TZ_UT, "Sanpete"), "Fairview": ("UT", TZ_UT, "Sanpete"),
    "Spring City": ("UT", TZ_UT, "Sanpete"), "Fountain Green": ("UT", TZ_UT, "Sanpete"),
    "Centerfield": ("UT", TZ_UT, "Sanpete"), "Mayfield": ("UT", TZ_UT, "Sanpete"), "Sterling": ("UT", TZ_UT, "Sanpete"),
    # Sevier
    "Richfield": ("UT", TZ_UT, "Sevier"), "Salina": ("UT", TZ_UT, "Sevier"), "Monroe": ("UT", TZ_UT, "Sevier"),
    "Aurora": ("UT", TZ_UT, "Sevier"), "Elsinore": ("UT", TZ_UT, "Sevier"), "Joseph": ("UT", TZ_UT, "Sevier"),
    "Koosharem": ("UT", TZ_UT, "Sevier"), "Glenwood": ("UT", TZ_UT, "Sevier"), "Sigurd": ("UT", TZ_UT, "Sevier"),
    "Annabella": ("UT", TZ_UT, "Sevier"), "Sevier": ("UT", TZ_UT, "Sevier"),
    # Millard
    "Fillmore": ("UT", TZ_UT, "Millard"), "Delta": ("UT", TZ_UT, "Millard"), "Hinckley": ("UT", TZ_UT, "Millard"),
    "Kanosh": ("UT", TZ_UT, "Millard"), "Meadow": ("UT", TZ_UT, "Millard"), "Scipio": ("UT", TZ_UT, "Millard"),
    "Holden": ("UT", TZ_UT, "Millard"), "Oak City": ("UT", TZ_UT, "Millard"),
    # Carbon and Emery
    "Price": ("UT", TZ_UT, "Carbon"), "Helper": ("UT", TZ_UT, "Carbon"), "Wellington": ("UT", TZ_UT, "Carbon"),
    "East Carbon": ("UT", TZ_UT, "Carbon"), "Scofield": ("UT", TZ_UT, "Carbon"),
    "Castle Dale": ("UT", TZ_UT, "Emery"), "Huntington": ("UT", TZ_UT, "Emery"), "Ferron": ("UT", TZ_UT, "Emery"),
    "Orangeville": ("UT", TZ_UT, "Emery"), "Green River": ("UT", TZ_UT, "Emery"), "Emery": ("UT", TZ_UT, "Emery"),
    "Cleveland": ("UT", TZ_UT, "Emery"), "Elmo": ("UT", TZ_UT, "Emery"),
    # Wayne
    "Torrey": ("UT", TZ_UT, "Wayne"), "Loa": ("UT", TZ_UT, "Wayne"), "Bicknell": ("UT", TZ_UT, "Wayne"),
    "Lyman": ("UT", TZ_UT, "Wayne"), "Teasdale": ("UT", TZ_UT, "Wayne"), "Hanksville": ("UT", TZ_UT, "Wayne"),
    # Piute
    "Junction": ("UT", TZ_UT, "Piute"), "Circleville": ("UT", TZ_UT, "Piute"), "Marysvale": ("UT", TZ_UT, "Piute"),
    "Kingston": ("UT", TZ_UT, "Piute"),
    # Grand and San Juan
    "Moab": ("UT", TZ_UT, "Grand"), "Castle Valley": ("UT", TZ_UT, "Grand"),
    "Monticello": ("UT", TZ_UT, "San Juan"), "Blanding": ("UT", TZ_UT, "San Juan"), "Bluff": ("UT", TZ_UT, "San Juan"),
    "Mexican Hat": ("UT", TZ_UT, "San Juan"), "La Sal": ("UT", TZ_UT, "San Juan"),
    # northern Arizona (no DST outside the Navajo Nation)
    "Flagstaff": ("AZ", TZ_AZ, "Coconino AZ"), "Tusayan": ("AZ", TZ_AZ, "Coconino AZ"),
    # Nevada edge
    "Mesquite": ("NV", TZ_NV, "Clark NV"), "Bunkerville": ("NV", TZ_NV, "Clark NV"),
    "Overton": ("NV", TZ_NV, "Clark NV"), "Logandale": ("NV", TZ_NV, "Clark NV"),
    "Moapa": ("NV", TZ_NV, "Clark NV"), "Caliente": ("NV", TZ_NV, "Lincoln NV"),
    "Panaca": ("NV", TZ_NV, "Lincoln NV"), "Pioche": ("NV", TZ_NV, "Lincoln NV"),
    # Arizona edge (no DST)
    "Page": ("AZ", TZ_AZ, "Coconino AZ"), "Fredonia": ("AZ", TZ_AZ, "Coconino AZ"),
    "Colorado City": ("AZ", TZ_AZ, "Mohave AZ"), "Littlefield": ("AZ", TZ_AZ, "Mohave AZ"),
    "Beaver Dam": ("AZ", TZ_AZ, "Mohave AZ"), "Marble Canyon": ("AZ", TZ_AZ, "Coconino AZ"),
    "Jacob Lake": ("AZ", TZ_AZ, "Coconino AZ"), "North Rim": ("AZ", TZ_AZ, "Coconino AZ"),
}

# Landmarks, parks and venues that imply a town.
LANDMARKS = {
    "zion national park": "Springdale", "zion canyon": "Springdale", "kolob": "New Harmony",
    "snow canyon": "Ivins", "tuacahn": "Ivins", "kayenta": "Ivins",
    "sand hollow": "Hurricane", "quail creek": "Hurricane",
    "gunlock state park": "Gunlock", "gunlock reservoir": "Gunlock",
    "red cliffs": "St. George", "dixie state": "St. George", "utah tech": "St. George",
    "greater zion stadium": "St. George", "dixie center": "St. George",
    "frontier homestead": "Cedar City", "southern utah university": "Cedar City",
    "cedar breaks": "Brian Head", "coral pink sand dunes": "Kanab",
    "kodachrome basin": "Cannonville", "escalante petrified forest": "Escalante",
    "anasazi state park": "Boulder", "bryce canyon": "Bryce Canyon City",
    "minersville state park": "Minersville", "pipe spring": "Fredonia",
    "lake powell": "Page", "glen canyon": "Page", "horseshoe bend": "Page",
    "valley of fire": "Overton",
    # southern half of Utah (Nov 4, 2026)
    "arches national park": "Moab", "canyonlands": "Moab", "dead horse point": "Moab",
    "goblin valley": "Green River", "capitol reef": "Torrey", "fremont indian": "Sevier",
    "otter creek": "Antimony", "piute state park": "Junction", "yuba state park": "Scipio",
    "palisade state park": "Sterling", "territorial statehouse": "Fillmore",
    "huntington state park": "Huntington", "millsite": "Ferron", "scofield state park": "Scofield",
    "edge of the cedars": "Blanding", "natural bridges": "Blanding", "goosenecks state park": "Mexican Hat",
    "snow college": "Ephraim", "usu eastern": "Price", "sevier valley center": "Richfield",
    "northern arizona university": "Flagstaff",
    # Washington City (the city's own name; plain "Washington" needs a state hint, see match_town)
    "washington city": "Washington City", "washington fields": "Washington City",
    "coral canyon": "Washington City", "green spring": "Washington City",
    "washington county legacy park": "Hurricane", "sand hollow resort": "Hurricane",
    "southern utah museum of art": "Cedar City", "randall l. jones": "Cedar City",
    "cox auditorium": "St. George", "vernon worthen park": "St. George", "ancestor square": "St. George",
}

ZIPS = {
    "84770": "St. George", "84790": "St. George", "84771": "St. George", "84780": "Washington City",
    "84737": "Hurricane", "84738": "Ivins", "84765": "Santa Clara", "84745": "LaVerkin",
    "84774": "Toquerville", "84746": "Leeds", "84767": "Springdale", "84763": "Rockville",
    "84779": "Virgin", "84784": "Hildale", "84725": "Enterprise", "84782": "Veyo",
    "84781": "Pine Valley", "84757": "New Harmony", "84720": "Cedar City", "84721": "Cedar City",
    "84761": "Parowan", "84719": "Brian Head", "84760": "Paragonah", "84714": "Beryl",
    "84741": "Kanab", "84755": "Orderville", "84729": "Glendale", "84759": "Panguitch",
    "84776": "Tropic", "84726": "Escalante", "84716": "Boulder", "84764": "Bryce Canyon City",
    "84713": "Beaver", "84751": "Milford", "84752": "Minersville",
    "89027": "Mesquite", "89024": "Mesquite", "89007": "Bunkerville", "89040": "Overton",
    "89021": "Logandale", "89025": "Moapa", "89008": "Caliente", "89042": "Panaca", "89043": "Pioche",
    "86040": "Page", "86022": "Fredonia", "86021": "Colorado City", "86432": "Littlefield",
    # southern half of Utah and northern Arizona (Nov 4, 2026)
    "84651": "Payson", "84655": "Santaquin", "84653": "Salem", "84648": "Nephi", "84639": "Levan", "84645": "Mona",
    "84628": "Eureka", "84642": "Manti", "84627": "Ephraim", "84647": "Mount Pleasant", "84634": "Gunnison",
    "84646": "Moroni", "84629": "Fairview", "84662": "Spring City", "84632": "Fountain Green", "84622": "Centerfield",
    "84643": "Mayfield", "84665": "Sterling", "84701": "Richfield", "84654": "Salina", "84754": "Monroe",
    "84620": "Aurora", "84724": "Elsinore", "84739": "Joseph", "84723": "Circleville", "84750": "Marysvale",
    "84740": "Junction", "84631": "Fillmore", "84624": "Delta", "84635": "Hinckley", "84637": "Kanosh",
    "84638": "Meadow", "84656": "Scipio", "84636": "Holden", "84649": "Oak City", "84501": "Price", "84526": "Helper",
    "84542": "Wellington", "84520": "East Carbon", "84513": "Castle Dale", "84528": "Huntington", "84523": "Ferron",
    "84537": "Orangeville", "84525": "Green River", "84522": "Emery", "84518": "Cleveland", "84775": "Torrey",
    "84747": "Loa", "84715": "Bicknell", "84773": "Teasdale", "84734": "Hanksville", "84532": "Moab",
    "84535": "Monticello", "84511": "Blanding", "84512": "Bluff", "84531": "Mexican Hat",
    "86001": "Flagstaff", "86004": "Flagstaff", "86005": "Flagstaff", "86011": "Flagstaff", "86023": "Tusayan",
}

# Places that are clearly outside the coverage area (used to reject, not guess).
# Nov 4, 2026: Moab, Nephi, Richfield, Fillmore, Delta, Green River, Flagstaff and the
# central Utah state parks moved inside the area. Everything here is north of Payson or far off.
OUTSIDE = ["salt lake", "provo", "orem", "ogden", "logan", "vernal", "springville", "spanish fork",
           "american fork", "lehi", "antelope island", "park city", "heber", "las vegas", "henderson",
           "jordanelle", "wasatch", "bear lake", "steinaker", "red fleet", "starvation", "duchesne",
           "willard bay", "east canyon", "rockport", "deer creek", "utah lake", "hyrum",
           "great salt lake", "phoenix", "sedona", "prescott", "kingman", "tooele", "roosevelt"]

_town_res = sorted(TOWNS, key=len, reverse=True)
_town_patterns = [(t, re.compile(r"\b" + re.escape(t).replace(r"\.", r"\.?").replace(r"\ ", r"\s+") + r"\b", re.I))
                  for t in _town_res]
# Ambiguous town names that need a state hint to count.
_AMBIG = {"Central", "Enterprise", "Boulder", "Glendale", "Beaver", "Virgin",
          "Page", "Leeds", "Escalante", "Newcastle", "Moapa",
          # Nov 4, 2026 additions that are common words or names used elsewhere
          "Payson", "Salem", "Mona", "Eureka", "Manti", "Ephraim", "Moroni", "Fairview", "Centerfield",
          "Mayfield", "Sterling", "Richfield", "Salina", "Monroe", "Aurora", "Joseph", "Glenwood", "Sevier",
          "Delta", "Meadow", "Holden", "Oak City", "Price", "Helper", "Wellington", "Huntington",
          "Green River", "Emery", "Cleveland", "Elmo", "Lyman", "Junction", "Kingston", "Monticello",
          "Bluff", "La Sal", "Loa", "Genola", "Elk Ridge", "Levan", "Gunnison", "Ferron", "Orangeville",
          "Hinckley", "Kanosh", "Scipio", "Torrey", "Teasdale", "Circleville", "Castle Valley", "Spring City",
          "Fountain Green", "Annabella", "Sigurd", "Koosharem", "Elsinore", "Marysvale", "Bicknell",
          "East Carbon", "Castle Dale", "Scofield", "Santaquin", "Tusayan"}


def match_town(*texts):
    """Return a coverage town for the given location texts, or None.

    Order: landmark, explicit town name, ZIP code. Ambiguous names (Page,
    Washington, Beaver...) only match with a state hint next to them.
    """
    blob = " | ".join(t for t in texts if t)
    if not blob:
        return None
    low = blob.lower()
    for key, town in LANDMARKS.items():
        if key in low:
            return town
    # "Washington, UT" / "Washington, Utah" means Washington City (never the county or the state)
    if re.search(r"\bwashington(?!\s+county)[\s,]+(ut|utah)\b", blob, re.I):
        return "Washington City"
    for town, pat in _town_patterns:
        for m in pat.finditer(blob):
            if town in _AMBIG:
                tail = blob[m.end():m.end() + 25]
                st = TOWNS[town][0]
                names = {"UT": "Utah", "AZ": "Arizona", "NV": "Nevada"}
                if not re.match(r"[\s,]*(" + st + r"|" + names[st] + r")\b", tail, re.I):
                    continue
            return town
    for z in re.findall(r"\b(8[4-9]\d{3})\b", blob):
        if z in ZIPS:
            return ZIPS[z]
    return None


def is_outside(*texts):
    low = " ".join(t for t in texts if t).lower()
    return any(re.search(r"\b" + re.escape(o) + r"\b", low) for o in OUTSIDE)


def town_tz(town):
    return TOWNS.get(town, ("UT", TZ_UT, ""))[1]


def town_state(town):
    return TOWNS.get(town, ("UT", TZ_UT, ""))[0]
