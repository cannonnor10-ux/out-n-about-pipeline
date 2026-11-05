"""Source registry. Add a source by adding a dict here (see README)."""
from .adapters import (civicplus, ical_feed, libcal, mesquite, newsletter_inbox, page_rss, revize, simpleview, tribe,
                       utahtech, washington_city)

SOURCES = [
    {"name": "greater-zion", "label": "Greater Zion (events.greaterzion.com)", "adapter": tribe,
     "base": "https://events.greaterzion.com", "default_town": None, "civic_source": False,
     "regional": True},
    {"name": "tuacahn", "label": "Tuacahn Center for the Arts", "adapter": tribe,
     "base": "https://www.tuacahn.org", "default_town": "Ivins", "civic_source": False},
    {"name": "utah-state-parks", "label": "Utah State Parks (statewide, filtered)", "adapter": tribe,
     "base": "https://stateparks.utah.gov", "default_town": None, "civic_source": False,
     "title_as_location": True},
    {"name": "cedar-city", "label": "Cedar City (CivicPlus iCal, RSS fallback)", "adapter": civicplus,
     "base": "https://www.cedarcityut.gov", "default_town": "Cedar City", "civic_source": True},
    {"name": "springdale", "label": "Town of Springdale (CivicPlus iCal)", "adapter": civicplus,
     "base": "https://www.springdale.utah.gov", "default_town": "Springdale", "civic_source": True},
    {"name": "kanab", "label": "Kanab City (CivicPlus iCal, mostly meetings)", "adapter": civicplus,
     "base": "https://www.kanab.utah.gov", "default_town": "Kanab", "civic_source": True},
    {"name": "hurricane", "label": "Hurricane City (CivicPlus iCal, mostly meetings)", "adapter": civicplus,
     "base": "https://www.cityofhurricane.com", "default_town": "Hurricane", "civic_source": True},
    {"name": "utah-tech", "label": "Utah Tech University public events (RSS)", "adapter": utahtech,
     "feed": "https://calendar.utahtech.edu/rss/public_events/", "civic_source": False},
    {"name": "city-of-page", "label": "City of Page, AZ (news RSS)", "adapter": page_rss,
     "feed": "https://cityofpage.org/feed/", "civic_source": True},
    # ---- added Nov 3, 2026 (coverage expansion, Washington City first) ----
    {"name": "washington-city", "label": "Washington City community calendar", "adapter": washington_city,
     "default_town": "Washington City", "civic_source": True, "months": 3},
    {"name": "wc-library", "label": "Washington County Library (LibCal iCal, all branches)", "adapter": libcal,
     "civic_source": False, "window_days": 45},
    {"name": "st-george", "label": "City of St. George and St. George Recreation (city calendar)", "adapter": revize,
     "base": "https://sgcityutah.gov", "default_town": "St. George", "civic_source": True},

    {"name": "santa-clara", "label": "Santa Clara City (Events Calendar API)", "adapter": tribe,
     "base": "https://www.santaclarautah.gov", "default_town": "Santa Clara", "civic_source": True},
    {"name": "virgin", "label": "Town of Virgin (CivicPlus iCal, mostly meetings)", "adapter": civicplus,
     "base": "https://virgin.utah.gov", "default_town": "Virgin", "civic_source": True},
    {"name": "hv-chamber", "label": "Hurricane Valley Chamber of Commerce (Events Calendar API)", "adapter": tribe,
     "base": "https://hvchamber.com", "default_town": None, "civic_source": False},

    {"name": "visit-cedar-city", "label": "Visit Cedar City and Brian Head (Simpleview)", "adapter": simpleview,
     "base": "https://visitcedarcity.com", "default_town": None, "civic_source": False, "window_days": 120},
    {"name": "brian-head", "label": "Brian Head Resort (Events Calendar API)", "adapter": tribe,
     "base": "https://www.brianhead.com", "default_town": "Brian Head", "civic_source": False, "max_pages": 3},
    {"name": "mesquite", "label": "City of Mesquite, NV (event pages)", "adapter": mesquite,
     "default_town": "Mesquite", "civic_source": True},
    {"name": "page-chamber", "label": "Page-Lake Powell Chamber (iCal)", "adapter": ical_feed,
     "feed": "https://pagechamber.com/events/?ical=1", "default_town": "Page", "civic_source": False},
    # ---- added Nov 4, 2026: event newsletters received at pivottrue@mail.grokbot.com ----
    # Reads newsletters/inbox/ (*.eml or *.json, written by the inbound mail step). Empty folder = 0 events.
    # Always pending; review.py refuses bulk approve-source for it. See NEWSLETTER-SOURCES.md.
    {"name": "newsletters", "label": "Event newsletters (project inbox)", "adapter": newsletter_inbox,
     "default_town": None, "civic_source": False},
    # Not active (robots.txt disallows the feed path; see SOURCES-TRIED.md):
    #   ivins: Tockify iCal https://tockify.com/api/feeds/ics/ivins (tockify.com robots.txt: Disallow /api/)
    #   dixie-center: public Google Calendar iCal (calendar.google.com robots.txt disallows /calendar/)
]

# Higher number wins when duplicates are merged (the venue's own site beats an aggregator).
PRIORITY = {"tuacahn": 90, "utah-tech": 80, "utah-state-parks": 80, "cedar-city": 70, "springdale": 70,
            "kanab": 70, "hurricane": 70, "greater-zion": 50, "city-of-page": 40,
            # venue or city's own calendar beats a chamber or tourism aggregator
            "brian-head": 85, "dixie-center": 85, "wc-library": 80, "st-george": 75, "washington-city": 75,
            "ivins": 70, "santa-clara": 70, "virgin": 70, "mesquite": 70, "page-chamber": 60,
            "hv-chamber": 55, "visit-cedar-city": 55,
            "newsletters": 30}  # a newsletter mention loses to any calendar listing of the same event
