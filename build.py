#!/usr/bin/env python3
"""Static site builder for EHI Heating And Cooling.
Usage: python3 build.py   -> writes ./site/
Each page lives in content/<name>.py and defines PAGE = {...} (see content/heat-pump.py for the exemplar).
"""
import os, sys, re, json, glob, importlib.util, html, datetime, shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "site")
SITE = "https://efficienthomeimprovements.ca"
BRAND = "EHI Heating And Cooling"
SITE_NAME = "EHI Heating And Cooling"   # the name we want Google to show as the site name
LEGAL = "Efficient Home Improvements"
PHONE = "1-647-694-5845"
PHONE_TEL = "+16476945845"
EMAIL = "efficienthomecomfort@gmail.com"
ADDRESS = {"street": "4261 Bloomington Road", "city": "Whitchurch-Stouffville", "region": "ON", "postal": "L4A 3Y6"}
TODAY = datetime.date.today().isoformat()
GBP_URL = "https://maps.app.goo.gl/hPDoCQ6tHRCjxoDd9"
GBP_LAT, GBP_LNG = "43.9919795", "-79.3224239"
# Location Google Business Profiles with their own phone line. On that city's page every visible phone number,
# the map and a LocalBusiness entry use the profile; the site-wide Organization keeps the main number.
LOCAL_PROFILES = {
 "stouffville": {"name": "EHI Heating and Cooling Stouffville", "phone": "1-647-898-2315", "tel": "+16478982315", "label": "Gene's Landing",
                 "street": "6 Gene's Landing", "city": "Whitchurch-Stouffville", "postal": "L4A 1N6",
                 "lat": "44.0455063", "lng": "-79.2760082", "cid": "10345994007157006383",
                 "embed": "https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d2867.8329390961503!2d-79.27600819999999!3d44.04550629999999!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0x89d52fd37fb8102b%3A0x8f945abbece9e02f!2sEHI%20Heating%20and%20Cooling%20stouffville!5e0!3m2!1sen!2sca!4v1794803804407!5m2!1sen!2sca"},
 "ottawa": {"name": "EHI Heating and Cooling Ottawa", "phone": "1-343-809-8353", "tel": "+13438098353", "label": "Riverside South",
            "street": "1515 Earl Armstrong Rd", "city": "Ottawa", "postal": "K1X 1E5",
            "lat": "45.280882", "lng": "-75.6696844", "cid": "6033263897235718789", "review_badge": True,
            "embed": "https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d2806.5!2d-75.6696844!3d45.280882!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0x4ccde372a7fb7a91%3A0x53ba758c86ec8285!2sEHI%20Heating%20and%20Cooling%20Ottawa!5e0!3m2!1sen!2sca!4v1798542000000!5m2!1sen!2sca"},
}
# Public review counts, checked December 29, 2026: (platform, listing, rating out of 5, reviews). Feeds the combined
# "190+ reviews" line in the hero of pages whose profile has "review_badge". Real counts only; update when they change.
REVIEW_COUNTS = [("Google", "EHI Heating And Cooling, Bloomington Rd", 4.6, 94), ("Google", "EHI Heating and Cooling Ottawa", 5.0, 2),
                 ("HomeStars", "Efficient Home Comfort", 4.6, 94)]
GBP_RATING = ("4.5", "87")
# Licensing and guarantee: shown site-wide once EHI supplies them. Leave empty to hide.
TSSA_NUMBER = ""          # e.g. "FSR0001234567"
ESA_NUMBER = ""           # e.g. "ECRA/ESA 7001234"
GUARANTEE = ""            # one sentence, e.g. "If a repair we did fails within 90 days, we come back and fix it free."   # from the Google listing embed data; update when it changes
GBP_FTID = "0x882b2b96937f7999:0x4e1e3d096ab36ce7"
GBP_PLACE_ID = "ChIJmXl_k5YrK4gR52yzagk9Hk4"
GBP_REVIEWS_URL = f"https://search.google.com/local/reviews?placeid={GBP_PLACE_ID}"
GBP_WRITE_REVIEW_URL = f"https://search.google.com/local/writereview?placeid={GBP_PLACE_ID}"
MAP_EMBED = (f"https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d2872.4!2d{GBP_LNG}!3d{GBP_LAT}!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1"
             f"!3m3!1m2!1s{GBP_FTID}!2sEfficient%20Home%20Improvements!5e0!3m2!1sen!2sca!4v1760300000000!5m2!1sen!2sca")
DIRECTIONS_URL = f"https://www.google.com/maps/dir/?api=1&destination={GBP_LAT},{GBP_LNG}"

# ---------------------------------------------------------------- registry
# url -> (nav title, short blurb used in related-service cards)
REG = {
 "/": ("Home", "HVAC contractor serving Ontario homes and businesses."),
 "/services/": ("All HVAC Services", "Every heating, cooling and water heating service we offer across Ontario."),
 "/services/hvac-installation-replacement/": ("HVAC Installation & Replacement", "Full system replacements: furnace, AC, heat pump or all three, sized right and installed in a day."),
 "/services/hvac-repair-maintenance/": ("HVAC Repair & Maintenance", "Diagnosis, honest repair quotes and tune-ups that keep your system out of trouble."),
 "/services/emergency-hvac/": ("Emergency HVAC Service", "No heat or no cooling? Same-day emergency furnace and AC repair across Ontario."),
 "/furnace/": ("Furnace Installation & Replacement", "High-efficiency Lennox and Midea gas furnaces, from $3,300 installed."),
 "/furnace/repair-maintenance/": ("Furnace Repair & Tune-Up", "Furnace not heating? Repairs, blower motors, ignitors and annual maintenance."),
 "/furnace/high-efficiency/": ("High-Efficiency Furnaces", "96% to 97% AFUE two-stage, variable-speed furnaces that cut gas bills."),
 "/furnace/electric-air-handlers/": ("Electric Furnaces & Air Handlers", "Electric heating and air handlers for homes without gas, or paired with a heat pump."),
 "/ac/": ("AC Installation & Replacement", "Central air conditioner installation and replacement, sized for Ontario summers."),
 "/ac/repair-maintenance/": ("AC Repair & Tune-Up", "AC not cooling, leaking or short cycling? Fast repair and seasonal maintenance."),
 "/ac/ductless-mini-split/": ("Ductless Mini-Split Installation", "Heat and cool rooms without ductwork: single-zone mini-split heat pumps."),
 "/ac/ductless-mini-split/repair/": ("Ductless Mini-Split Repair", "Mini-split repair, cleaning and maintenance for any brand."),
 "/ac/multi-zone-ductless-system/": ("Multi-Zone Ductless Systems", "One outdoor unit, up to five indoor heads, each room on its own thermostat."),
 "/heat-pump/": ("Heat Pump Installation", "Cold-climate heat pump installation with up to $7,500 in Ontario rebates, plus a new federal rebate."),
 "/heat-pump/repair-maintenance/": ("Heat Pump Repair & Maintenance", "Heat pump not heating or cooling? Repairs and tune-ups for every brand."),
 "/heat-pump/cold-climate/": ("Cold Climate Heat Pumps", "Heat pumps rated to -30°C that replace your furnace and AC in one."),
 "/heat-pump/central/": ("Ducted (Central) Heat Pumps", "Central heat pumps that use your existing ductwork to heat and cool the whole house."),
 "/heat-pump/hybrid-furnace-systems/": ("Hybrid Furnace + Heat Pump", "Dual-fuel systems: heat pump most of the year, gas furnace on the coldest nights."),
 "/heat-pump/electric-air-handler-systems/": ("Heat Pump + Electric Air Handler", "All-electric central heating and cooling for homes without gas."),
 "/water-heater/": ("Tankless Water Heater Installation", "Rinnai condensing tankless water heaters, endless hot water from $3,300."),
 "/water-heater/repair-maintenance/": ("Tankless Water Heater Repair", "Rinnai and other tankless repair, descaling flush and maintenance."),
 "/brands/": ("Brands We Install", "Authorized dealer for Midea, Lennox, Kepler, Goodman and Rinnai."),
 "/brands/midea/": ("Authorized Midea Dealer", "EVOX G3 heat pumps, MGH96 furnaces and Hyper Heat ductless, installed and registered."),
 "/brands/lennox/": ("Authorized Lennox Dealer", "Lennox furnaces, heat pumps and central air, installed and registered."),
 "/brands/kepler/": ("Authorized Kepler Dealer", "Kepler cold-climate heat pumps, 1.5 to 5 ton, rated to -30°C."),
 "/brands/rinnai/": ("Authorized Rinnai Dealer", "Rinnai RX160iN and RX199iN condensing tankless water heaters."),
 "/brands/goodman/furnaces/": ("Goodman Furnaces", "Goodman GMVC96 and GMEC96 two-stage furnaces, up to 96% AFUE."),
 "/brands/goodman/heat-pumps/": ("Goodman Heat Pumps", "Goodman GSZH5 heat pumps, 1.5 to 5 ton, for hybrid systems."),
 "/brands/midea/heat-pumps/": ("Midea Heat Pumps", "Midea EVOX G3 and Extreme Hyper Heat cold-climate heat pumps, 2 to 5 ton."),
 "/brands/midea/ductless-mini-splits/": ("Midea Ductless Mini-Splits", "Midea Hyper Heat single-zone and multi-zone ductless systems."),
 "/brands/midea/furnaces/": ("Midea Furnaces & Air Handlers", "Midea MGH96 furnaces and EVOX G3 electric air handlers."),
 "/brands/kepler/heat-pumps/": ("Kepler Heat Pumps", "Kepler cold-climate heat pumps built for Canadian winters."),
 "/brands/lennox/furnaces/": ("Lennox Furnaces", "Lennox ML296V and EL297V two-stage, variable-speed gas furnaces."),
 "/brands/lennox/air-conditioners/": ("Lennox Air Conditioners", "Lennox central air conditioners installed by an authorized dealer."),
 "/brands/lennox/heat-pumps/": ("Lennox Heat Pumps", "Lennox heat pumps and cold-climate options."),
 "/brands/rinnai/tankless-water-heaters/": ("Rinnai Tankless Water Heaters", "Rinnai RX160iN and RX199iN condensing tankless water heaters."),
 "/brands/goodman/": ("Authorized Goodman Dealer", "Goodman furnaces, heat pumps and central air, installed and registered."),
 "/ontario-heat-pump-rebate-2027/": ("Heat Pump Rebates 2027", "The new federal rebate of $2,000 or up to $10,000, how it may combine with Ontario's program, and how to get ready."),
 "/sitemap/": ("Website Sitemap", "Every service, brand, guide and city page in one place."),
 "/heat-pump-rebates/": ("Heat Pump Rebates Ontario", "Ontario's rebate and the new federal rebate, explained separately. We handle the paperwork."),
 "/financing/": ("HVAC Financing", "0% interest for 3, 6 or 9 months, or open loans from 2.99% OAC."),
 "/offers/": ("Offers", "Guaranteed final pricing and we may beat comparable quotes by up to 10%."),
 "/our-work/": ("Our Work", "Recent heat pump, furnace, AC and tankless installations across Ontario."),
 "/warranty/": ("Warranty", "Up to 12 years parts and labour on select systems."),
 "/about-ehi/": ("About EHI", "20+ years of HVAC experience, voted Best Company 2019 to 2021."),
 "/reviews/": ("Reviews", "What Ontario homeowners and business owners say about EHI."),
 "/blog/": ("Blog", "Heating, cooling and rebate guides for Ontario homeowners."),
 "/answers/": ("Your Questions Answered", "Straight answers to the HVAC questions Ontario homeowners and businesses ask us."),
 "/contact/": ("Contact / Get a Quote", "Call 1-647-694-5845 or request a free guaranteed quote."),
 "/service-areas/": ("Service Areas", "Where we work across Ontario."),
 "/privacy-policy/": ("Privacy Policy", ""),
 "/terms/": ("Terms of Service", ""),
}

TOP_NAV = [
 ("Home", "/", None),
 ("About EHI", "/about-ehi/", [("About EHI", ["/about-ehi/", "/our-work/", "/warranty/", "/offers/"])]),
 ("Reviews", "/reviews/", None),
 ("Service Areas", "/service-areas/", None),
 ("Resources", "/answers/", [("Resources", ["/answers/", "/blog/", "/financing/"])]),
]
NAV = [
 ("Services", "/services/", [("General HVAC", ["/services/", "/services/hvac-installation-replacement/", "/services/hvac-repair-maintenance/", "/services/emergency-hvac/"])]),
 ("Heat Pumps", "/heat-pump/", [("Heat Pumps", ["/heat-pump/", "/heat-pump/repair-maintenance/", "/heat-pump/cold-climate/", "/heat-pump/central/", "/heat-pump/hybrid-furnace-systems/", "/heat-pump/electric-air-handler-systems/"])]),
 ("Furnaces", "/furnace/", [("Furnaces", ["/furnace/", "/furnace/repair-maintenance/", "/furnace/high-efficiency/", "/furnace/electric-air-handlers/"])]),
 ("Air Conditioning", "/ac/", [("Air Conditioning", ["/ac/", "/ac/repair-maintenance/", "/ac/ductless-mini-split/", "/ac/ductless-mini-split/repair/", "/ac/multi-zone-ductless-system/"])]),
 ("Water Heaters", "/water-heater/", [("Tankless", ["/water-heater/", "/water-heater/repair-maintenance/"])]),
 ("Brands", "/brands/", [
   (("Midea", "/brands/midea/"), ["/brands/midea/heat-pumps/", "/brands/midea/furnaces/", "/brands/midea/ductless-mini-splits/"]),
   (("Lennox", "/brands/lennox/"), ["/brands/lennox/furnaces/", "/brands/lennox/heat-pumps/", "/brands/lennox/air-conditioners/"]),
   (("Goodman", "/brands/goodman/"), ["/brands/goodman/furnaces/", "/brands/goodman/heat-pumps/"]),
   (("Kepler", "/brands/kepler/"), ["/brands/kepler/heat-pumps/"]),
   (("Rinnai", "/brands/rinnai/"), ["/brands/rinnai/tankless-water-heaters/"]),
 ]),
 ("Rebates & Financing", "/heat-pump-rebates/", [("Save money", ["/ontario-heat-pump-rebate-2027/", "/heat-pump-rebates/", "/financing/", "/offers/", "/warranty/"])]),
]

AREA_GROUPS = [
 ("Toronto and York Region", ["Toronto", "Scarborough", "North York", "Etobicoke", "East York", "Markham", "Richmond Hill", "Vaughan", "Thornhill", "Woodbridge", "Maple", "Aurora", "Newmarket", "King City", "Stouffville", "East Gwillimbury", "Georgina", "Keswick"]),
 ("Peel and Halton", ["Mississauga", "Brampton", "Caledon", "Bolton", "Oakville", "Burlington", "Milton", "Halton Hills", "Georgetown"]),
 ("Durham Region", ["Pickering", "Ajax", "Whitby", "Oshawa", "Clarington", "Bowmanville", "Courtice", "Uxbridge", "Port Perry", "Beaverton"]),
 ("Simcoe, Muskoka and cottage country", ["Barrie", "Innisfil", "Bradford", "Orillia", "Collingwood", "Wasaga Beach", "Midland", "Penetanguishene", "Alliston", "Angus", "Gravenhurst", "Bracebridge", "Huntsville", "Parry Sound"]),
 ("Hamilton and Niagara", ["Hamilton", "Stoney Creek", "Ancaster", "Dundas", "Grimsby", "St. Catharines", "Niagara Falls", "Welland", "Thorold", "Niagara-on-the-Lake", "Fort Erie", "Port Colborne"]),
 ("Southwestern Ontario", ["Kitchener", "Waterloo", "Cambridge", "Guelph", "Brantford", "Woodstock", "Stratford", "London", "St. Thomas", "Sarnia", "Chatham-Kent", "Windsor", "Leamington", "Tillsonburg", "Ingersoll", "Owen Sound"]),
 ("Eastern Ontario", ["Kingston", "Belleville", "Quinte West", "Cobourg", "Port Hope", "Peterborough", "Lindsay", "Kawartha Lakes", "Brockville", "Cornwall", "Ottawa", "Kanata", "Orleans", "Nepean", "Pembroke", "Petawawa", "Renfrew", "Arnprior"]),
 ("Northern Ontario", ["North Bay", "Sudbury", "Timmins", "Sault Ste. Marie", "Thunder Bay", "Elliot Lake", "Temiskaming Shores", "Kirkland Lake", "Kenora"]),
]
AREAS = ["Toronto", "Stouffville", "Markham", "Richmond Hill", "Vaughan", "Aurora", "Newmarket", "Brampton", "Mississauga",
         "Milton", "Oakville", "Ajax", "Pickering", "Whitby", "Oshawa", "Barrie", "Wasaga Beach", "Hamilton",
         "Kitchener-Waterloo", "London", "Sarnia", "Kingston", "Ottawa", "Pembroke", "North Bay", "Sudbury", "Timmins"]

# ---------------------------------------------------------------- helpers
def esc(s): return html.escape(str(s), quote=True)

def title_of(url): return REG[url][0]
def blurb_of(url): return REG[url][1]

def img_frame(desc, ratio="4/3", cls="", src=None, fit="contain", credit=None, eager=False, pos="50% 55%", title=None):
    """Real image when src is given, otherwise a labelled placeholder frame to replace later."""
    if src:
        cap = f'<figcaption class="credit">{esc(credit)}</figcaption>' if credit else ""
        load = 'fetchpriority="high"' if eager else 'loading="lazy"'
        return (f'<figure class="img-real fit-{fit} {cls}" style="aspect-ratio:{ratio}"><img src="{src}" alt="{esc(desc)}"{f' title="{esc(title)}"' if title else ''} {load} decoding="async" style="object-position:{pos}">{cap}</figure>')
    return (f'<figure class="img-frame {cls}" style="aspect-ratio:{ratio}" role="img" aria-label="{esc(desc)}">'
            f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h16a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1zm1 2v9l4.5-4.5L13 15l3-3 3 3V7H5zm12 2.5a1.5 1.5 0 1 1 0-3 1.5 1.5 0 0 1 0 3z"/></svg>'
            f'<figcaption>Image: {esc(desc)}</figcaption></figure>')

ICONS = {
 # stroke icons, 24x24, drawn for this site. Keys are referenced by content files.
 "heatpump": '<rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="10" cy="12" r="4"/><path d="M10 9.5v5M7.5 12h5M17.5 9v6"/>',
 "furnace": '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M9 7h6M12 10.5c.4 2 2.5 2.8 2.5 5a2.5 2.5 0 0 1-5 0c0-1.2.6-2 1.2-2.6.2.7.6 1.1 1.3 1.4-.3-1.4-.2-2.6 0-3.8z"/>',
 "flame": '<path d="M12 2.5c.5 3.5 4.5 5 4.5 10a4.5 4.5 0 0 1-9 0c0-2 1-3.5 2-4.5.3 1.2 1 2 2 2.5-.5-3 0-5.5.5-8z"/><path d="M12 21.5v-2"/>',
 "snow": '<path d="M12 2v20M3.3 7l17.4 10M20.7 7 3.3 17M12 2l-2.5 2.5M12 2l2.5 2.5M12 22l-2.5-2.5M12 22l2.5-2.5M3.3 7l3.4.5M3.3 7 4 10.4M20.7 17l-3.4-.5M20.7 17 20 13.6"/>',
 "ac": '<rect x="2" y="5" width="20" height="11" rx="2"/><path d="M6 9h12M6 12.5h12M8 19l-1 2.5M12 19v2.5M16 19l1 2.5"/>',
 "ductless": '<rect x="2" y="6" width="20" height="9" rx="2"/><path d="M5 12h14M5 9h3M7 18l-1 3M12 18v3M17 18l1 3"/>',
 "multizone": '<rect x="2" y="4" width="9" height="6" rx="1.5"/><rect x="13" y="4" width="9" height="6" rx="1.5"/><rect x="2" y="14" width="9" height="6" rx="1.5"/><path d="M15 17h5M17.5 14.5v5"/>',
 "wrench": '<path d="M14.5 5.5a4.5 4.5 0 0 1 5.6 5.6l-8.4 8.4a2 2 0 0 1-2.8-2.8l8.4-8.4"/><path d="M14.5 5.5 18 9M4.5 19.5l.1.1"/>',
 "bolt": '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
 "water": '<path d="M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z"/><path d="M9.5 14a2.5 2.5 0 0 0 2 2.5"/>',
 "tankless": '<rect x="7" y="3" width="10" height="14" rx="2"/><path d="M10 7h4M12 10c.3 1.2 1.5 1.7 1.5 3a1.5 1.5 0 0 1-3 0c0-1 .8-1.6 1.5-3zM9 17v2a3 3 0 0 0 3 3 3 3 0 0 0 3-3v-2"/>',
 "air": '<path d="M3 8h10.5a2.5 2.5 0 1 0-2.5-2.5M3 12h15a3 3 0 1 1-3 3M3 16h7a2.5 2.5 0 1 1-2.5 2.5"/>',
 "humidity": '<path d="M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z"/><path d="M8 15c1.3-1 2.7-1 4 0s2.7 1 4 0"/>',
 "hrv": '<path d="M4 8h14l-3-3M20 16H6l3 3"/><path d="M4 4v16M20 4v16"/>',
 "thermostat": '<circle cx="12" cy="12" r="9"/><path d="M8 14.5a4.5 4.5 0 1 1 8 0M12 12V9"/>',
 "install": '<path d="M3 11.5 12 4l9 7.5M5.5 10v10h13V10"/><path d="M12 12.5v5M9.5 15h5"/>',
 "house": '<path d="M3 11.5 12 4l9 7.5M5.5 10v10h13V10"/><path d="M10 20v-5h4v5"/>',
 "dollar": '<circle cx="12" cy="12" r="9"/><path d="M12 6.5v11M14.8 9.3c-.2-1.1-1.3-1.8-2.8-1.8-1.6 0-2.8.8-2.8 2 0 2.6 5.6 1.4 5.6 4 0 1.3-1.2 2.1-2.8 2.1-1.7 0-2.9-.8-3-2"/>',
 "percent": '<circle cx="12" cy="12" r="9"/><path d="M8.5 15.5l7-7"/><circle cx="9" cy="9" r="1.2"/><circle cx="15" cy="15" r="1.2"/>',
 "rebate": '<path d="M3 6.5A1.5 1.5 0 0 1 4.5 5h15A1.5 1.5 0 0 1 21 6.5V9a2 2 0 0 0 0 4v2.5a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 15.5V13a2 2 0 0 0 0-4z"/><path d="M9 9.5l6 5M9 14.5l6-5"/>',
 "shield": '<path d="M12 3l7 3v5c0 5-3.5 8.5-7 10-3.5-1.5-7-5-7-10V6z"/><path d="M9 12l2 2 4-4"/>',
 "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
 "calendar": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4M8 14h3M13 14h3M8 17.5h3"/>',
 "leaf": '<path d="M4 20c0-9 5.5-14.5 16-15.5C19 15 13.5 20.5 4 20z"/><path d="M4 20c3-5 7-8.5 12-11.5"/>',
 "check": '<path d="M5 12.5l4.5 4.5L19 7"/>',
 "phone": '<path d="M5 4h3l2 5-2.5 1.5a11 11 0 0 0 6 6L15 14l5 2v3a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z"/>',
 "pin": '<path d="M12 21s-7-6.5-7-12a7 7 0 0 1 14 0c0 5.5-7 12-7 12z"/><circle cx="12" cy="9" r="2.5"/>',
 "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
 "chat": '<path d="M4 5h16v11H9l-5 4z"/><path d="M8 9h8M8 12h5"/>',
 "truck": '<path d="M3 7h11v9H3zM14 10h4l3 3v3h-7z"/><circle cx="7" cy="18" r="1.8"/><circle cx="17" cy="18" r="1.8"/>',
 "clipboard": '<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4V3h6v1M9 11l2 2 4-4M9 16.5h6"/>',
 "gauge": '<path d="M4 16a8 8 0 1 1 16 0"/><path d="M12 16l4-5M12 16h.01"/>',
 "noise": '<path d="M4 10v4h3l5 4V6l-5 4z"/><path d="M15 9.5a3.5 3.5 0 0 1 0 5M17.5 7a7 7 0 0 1 0 10"/>',
 "alert": '<path d="M12 3 2.5 19.5h19z"/><path d="M12 10v4M12 17h.01"/>',
 "plug": '<path d="M9 3v5M15 3v5M6 8h12v3a6 6 0 0 1-12 0zM12 17v4"/>',
 "duct": '<path d="M3 6h8a4 4 0 0 1 4 4v8h6"/><path d="M3 9h8a1 1 0 0 1 1 1v8h9"/>',
 "tag": '<path d="M3 12V4h8l9 9-8 8z"/><circle cx="7.5" cy="8.5" r="1.3"/>',
 "star": '<path class="fill" d="M12 3l2.8 5.7 6.2.9-4.5 4.4 1.1 6.2L12 17.3 6.4 20.2l1.1-6.2L3 9.6l6.2-.9z"/>',
}

def icon(name):
    if name not in ICONS: raise KeyError(f"unknown icon {name}")
    return f'<svg class="ic" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>'

def fill_cta(n, cols=(4,2), tag="li", h="Not sure which option fits your home?", text="Tell us about your house and we'll recommend the right system, with a guaranteed price and your rebate estimate."):
    """CTA card that occupies the leftover cells of a grid. cols = (desktop columns, tablet columns)."""
    cd, ct = cols
    rd, rt = (-n) % cd, (-n) % ct
    return (f'<{tag} class="fill-cta d{cd}-{rd} t{ct}-{rt}"><div><h3>{h}</h3><p>{text}</p></div>'
            f'<div class="btn-group small"><a class="btn btn-primary" href="/contact/">Get a Free Quote{icon("arrow")}</a>'
            f'<a class="btn btn-secondary" href="tel:{PHONE_TEL}">{icon("phone")}Call {PHONE}</a></div></{tag}>')

def cta_buttons(primary="Get a Free Quote", secondary=True, small=False, href="/contact/"):
    cls = "btn-group small" if small else "btn-group"
    s = f'<div class="{cls}"><a class="btn btn-primary" href="{href}">{esc(primary)}{icon("arrow")}</a>'
    if secondary:
        s += f'<a class="btn btn-secondary" href="tel:{PHONE_TEL}">{icon("phone")}Call {PHONE}</a>'
    return s + '</div>'

# ---------------------------------------------------------------- chrome
def nav_label(u, colname):
    """Under a brand heading in the menu, drop the repeated brand name: Midea > Heat Pumps, not Midea > Midea Heat Pumps."""
    t = title_of(u)
    return t[len(colname[0]) + 1:] if isinstance(colname, tuple) and t.startswith(colname[0] + " ") else t

def nav_items(nav):
    items = []
    for label, href, cols in nav:
        if cols:
            colhtml = ""
            branded = any(isinstance(cn, tuple) for cn, _ in cols)
            for colname, urls in cols:
                links = "".join(f'<li><a href="{u}">{esc(nav_label(u, colname))}</a></li>' for u in urls)
                head = f'<a class="mega-h" href="{colname[1]}">{esc(colname[0])}{icon("arrow")}</a>' if isinstance(colname, tuple) else f'<p class="mega-h">{esc(colname)}</p>'
                colhtml += f'<div class="mega-col">{head}<ul>{links}</ul></div>'
            items.append(f'<li class="has-mega{" mega-wide" if branded else ""}"><a href="{href}" aria-haspopup="true" aria-expanded="false">{esc(label)}<span class="chev"></span></a>'
                         f'<div class="mega">{colhtml}</div></li>')
        else:
            items.append(f'<li><a href="{href}">{esc(label)}</a></li>')
    return "".join(items)

def header():
    return f'''<a class="skip" href="#main">Skip to content</a>
<div class="topbar"><div class="wrap">
  <span>{icon("pin")} Serving homes and businesses across Ontario</span>
  <span class="topbar-right"><span>{icon("clock")} Mon to Sat 8 am to 8 pm, Sun 10 am to 5 pm</span>
  <a href="tel:{PHONE_TEL}">{icon("phone")} {PHONE}</a></span>
</div></div>
<header class="site-header" id="top">
 <div class="wrap top-row">
  <a class="logo" href="/" aria-label="{esc(BRAND)} home"><img src="/assets/img/ehi-logo-320.webp" srcset="/assets/img/r/ehi-logo-160.webp 160w, /assets/img/ehi-logo-320.webp 320w" sizes="(max-width: 959px) 120px, 160px" alt="{esc(BRAND)} logo" width="160" height="80"></a>
  <nav class="top-nav" aria-label="Company"><ul>{nav_items(TOP_NAV)}</ul></nav>
  <div class="header-cta">
    <a class="emerg" href="/services/emergency-hvac/">{icon("phone")}<span><small>Emergency?</small><strong>Book here</strong></span></a>
    <a class="btn btn-service" href="/services/emergency-hvac/">I Need Service</a>
    <a class="btn btn-quote" href="/contact/">Contact Us</a>
  </div>
  <a class="btn btn-call mob-call" href="tel:{PHONE_TEL}" aria-label="Call {PHONE}">{icon("phone")}</a>
  <button class="nav-toggle" aria-label="Open menu" aria-expanded="false" aria-controls="mobile-nav"><span></span><span></span><span></span></button>
 </div>
 <div class="main-bar"><nav class="main-nav wrap" aria-label="Services"><ul>{nav_items(NAV)}</ul></nav></div>
</header>'''

def footer(show_cta=True):
    svc = "".join(f'<li><a href="{u}">{esc(title_of(u))}</a></li>' for u in
                  ["/heat-pump/", "/furnace/", "/ac/", "/ac/ductless-mini-split/", "/water-heater/", "/services/emergency-hvac/", "/services/hvac-repair-maintenance/", "/services/"])
    co = "".join(f'<li><a href="{u}">{esc(title_of(u))}</a></li>' for u in
                 ["/about-ehi/", "/reviews/", "/heat-pump-rebates/", "/financing/", "/offers/", "/warranty/", "/brands/", "/answers/", "/blog/", "/contact/"])
    areas = ", ".join(f'<a href="{city_href(a) or "/service-areas/"}">{a}</a>' if (i == 0 or city_href(a)) else a for i, a in enumerate(AREAS))
    cta = f'''<section class="final-cta" aria-labelledby="final-cta-h"><div class="wrap">
  <div><h2 id="final-cta-h">Ready for a guaranteed quote?</h2>
  <p>Home or business, tell us what's going on with your heating, cooling or hot water. We'll size it right, price it once, and show you every rebate you qualify for.</p></div>
  {cta_buttons("Request My Free Quote")}
</div></section>''' if show_cta else ""
    return f'''{cta}
<footer class="site-footer"><div class="wrap grid-4">
  <div class="f-brand">
    <img src="/assets/img/ehi-logo-320.webp" srcset="/assets/img/r/ehi-logo-160.webp 160w, /assets/img/ehi-logo-320.webp 320w" sizes="180px" alt="{esc(BRAND)}" width="180" height="90" loading="lazy">
    <p><strong>{esc(BRAND)}</strong> ({esc(LEGAL)}) is a licensed residential and commercial HVAC contractor with 20+ years of experience. Authorized dealer for Midea, Lennox, Kepler, Goodman and Rinnai.</p>
    <p><a href="tel:{PHONE_TEL}">{PHONE}</a><br><a href="mailto:{EMAIL}">{EMAIL}</a><br>{ADDRESS["street"]}, {ADDRESS["city"]}, {ADDRESS["region"]} {ADDRESS["postal"]}</p>
    <img class="badge" src="/assets/img/homestars-verified.webp" alt="HomeStars Verified badge" width="90" height="90" loading="lazy">
  </div>
  <div><h3>Services</h3><ul>{svc}</ul></div>
  <div><h3>Company</h3><ul>{co}</ul></div>
  <div><h3>Service Areas</h3><p class="areas">{areas} and surrounding communities.</p>
    <h3>Hours</h3><p>Monday to Saturday, 8:00 am to 8:00 pm<br>Sunday, 10:00 am to 5:00 pm<br>Emergency service evenings, weekends and holidays</p></div>
</div>
<div class="wrap foot-bottom"><p>&copy; {datetime.date.today().year} {esc(BRAND)} ({esc(LEGAL)}). All rights reserved. <a href="/privacy-policy/">Privacy Policy</a> · <a href="/terms/">Terms</a> · <a href="/sitemap/">Sitemap</a></p>
<p class="small">Rebate amounts and eligibility are set by each program, including Ontario's Home Renovation Savings Program and the federal National Heat Pump Rebate, and can change. This website is not operated by any government program. Financing on approved credit.</p>
<p class="dev-credit">Website developed and SEO optimized by <a href="https://weblab4u.ca/" target="_blank" rel="noopener">WebLab4u</a></p></div>
</footer>
<div class="sticky-cta" aria-hidden="false">
  <a class="btn btn-call" href="tel:{PHONE_TEL}">{icon("phone")}Call Now</a>
  <a class="btn btn-primary" href="/contact/">Free Quote</a>
</div>
<nav id="mobile-nav" class="mobile-nav" aria-label="Mobile" hidden><button class="m-close" type="button" aria-label="Close menu">Close &#10005;</button>{mobile_nav()}</nav>
<script src="/assets/js/main.js?v={ASSET_V['js']}" defer></script>'''

def mobile_nav():
    out = []
    for label, href, cols in NAV + TOP_NAV:
        if cols:
            inner = ""
            for colname, urls in cols:
                inner += (f'<a class="m-col" href="{colname[1]}">{esc(colname[0])}</a><ul>' if isinstance(colname, tuple) else f'<p class="m-col">{esc(colname)}</p><ul>')
                inner += "".join(f'<li><a href="{u}">{esc(nav_label(u, colname))}</a></li>' for u in urls) + '</ul>'
            out.append(f'<details><summary>{esc(label)}</summary><a class="m-all" href="{href}">All {esc(label)}</a>{inner}</details>')
        else:
            out.append(f'<a class="m-top" href="{href}">{esc(label)}</a>')
    out.append(f'<a class="btn btn-primary" href="/contact/">Get a Free Quote</a><a class="btn btn-secondary" href="tel:{PHONE_TEL}">Call {PHONE}</a>')
    return "".join(out)

def breadcrumbs(url):
    parts = [p for p in url.split("/") if p]
    crumbs = [("/", "Home")]
    acc = ""
    for p in parts:
        acc += "/" + p
        u = acc + "/"
        if u in REG:
            crumbs.append((u, title_of(u)))
    if url in CITY_URLS or ("/" + url.strip("/").split("/")[0] + "/") in CITY_URLS:
        crumbs.insert(1, ("/service-areas/", title_of("/service-areas/")))
    # heat-pump-rebates etc live under none; fine.
    if len(crumbs) < 2: return "", ""
    lis = "".join(
        (f'<li><a href="{u}">{esc(t)}</a></li>' if i < len(crumbs) - 1 else f'<li aria-current="page">{esc(t)}</li>')
        for i, (u, t) in enumerate(crumbs))
    ld = {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": t, "item": SITE + u} for i, (u, t) in enumerate(crumbs)]}
    return f'<nav class="crumbs" aria-label="Breadcrumb"><div class="wrap"><ol>{lis}</ol></div></nav>', ld

# ---------------------------------------------------------------- blocks
def h2(b, default=""):
    t = b.get("h2", default)
    return f'<h2>{t}</h2>' if t else ""

def lead(b):
    return f'<p class="lead">{b["lead"]}</p>' if b.get("lead") else ""

def render_block(b, page):
    t = b["type"]
    if t == "text":
        return f'<section class="sec text"><div class="wrap narrow">{h2(b)}{b["html"]}</div></section>'
    if t == "problems":
        items = "".join(f'<li class="prob"><h3>{i["problem"]}</h3><p>{i["solution"]}</p></li>' for i in b["items"])
        items += fill_cta(len(b["items"]), (3, 2), "li", "Sound familiar?", "Describe the problem and we'll tell you what it usually is, what it costs to fix, and whether it's worth fixing.")
        return f'<section class="sec problems"><div class="wrap">{h2(b, "Problems we fix")}{lead(b)}<ul class="prob-grid">{items}</ul></div></section>'
    if t == "cards":
        items = ""
        for i in b["items"]:
            link = f'<a class="more" href="{i["link"]}">{esc(i.get("link_text") or "More on " + html.unescape(re.sub("<[^>]+>", "", i["title"])))}{icon("arrow")}</a>' if i.get("link") else ""
            ic = f'<span class="card-icon">{icon(i["icon"])}</span>' if i.get("icon") else ""
            items += f'<article class="card">{ic}<h3>{i["title"]}</h3><p>{i["text"]}</p>{link}</article>'
        if not b.get("no_fill"): items += fill_cta(len(b["items"]), (4, 2), "div", *([b["fill_h"], b["fill_text"]] if b.get("fill_h") else []))
        return f'<section class="sec cards-sec {b.get("cls","")}"><div class="wrap">{h2(b)}{lead(b)}<div class="cards">{items}</div></div></section>'
    if t == "checklist":
        items = "".join(f'<li>{icon("check")}<span>{i}</span></li>' for i in b["items"])
        img = img_frame(b["image"], src=b.get("image_src"), fit=b.get("image_fit", "contain"), credit=b.get("image_credit"), pos=b.get("image_pos", "50% 55%"), title=b.get("image_title")) if b.get("image") else ""
        inner = f'<div class="split"><div>{h2(b)}{lead(b)}<ul class="checklist">{items}</ul></div>{img}</div>' if img else f'{h2(b)}{lead(b)}<ul class="checklist cols">{items}</ul>'
        return f'<section class="sec checklist-sec"><div class="wrap">{inner}</div></section>'
    if t == "steps":
        items = "".join(f'<li><span class="num">{n+1}</span><div><h3>{i["title"]}</h3><p>{i["text"]}</p></div></li>' for n, i in enumerate(b["items"]))
        return f'<section class="sec steps-sec"><div class="wrap"><div class="steps-head"><div>{h2(b, "How it works")}{lead(b)}</div>{cta_buttons(b.get("cta","Start With a Free Quote"), small=True, href=b.get("href", "/contact/"))}</div><ol class="steps n{len(b["items"])}">{items}</ol></div></section>'
    if t == "split":
        img = img_frame(b.get("image", "Photo"), src=b.get("image_src"), fit=b.get("image_fit", "contain"), credit=b.get("image_credit"), pos=b.get("image_pos", "50% 55%"), title=b.get("image_title"))
        rev = " reverse" if b.get("reverse") else ""
        body = re.sub(r'<ul class="checklist">(.*?)</ul>', lambda m: '<ul class="checklist">' + re.sub(r'<li>(?!<svg)', '<li>' + icon("check") + '<span>', m.group(1)).replace('</li>', '</span></li>') + '</ul>', b["html"], flags=re.S)
        return f'<section class="sec split-sec"><div class="wrap split{rev}"><div>{h2(b)}{body}</div>{img}</div></section>'
    if t == "table":
        head = "".join(f"<th>{h}</th>" for h in b["headers"])
        rows = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in b["rows"])
        note = f'<p class="note">{b["note"]}</p>' if b.get("note") else ""
        return f'<section class="sec table-sec"><div class="wrap narrow">{h2(b)}{lead(b)}<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>{note}</div></section>'
    if t == "money":
        return money_block(b)
    if t == "part":      # divider that opens a part of the page (installation, replacement, repair); quick links jump here
        return (f'<section class="sec part-sec" id="{b["anchor"]}"><div class="wrap"><p class="part-kicker"><span class="card-icon">{icon(b.get("icon", "wrench"))}</span>{b["kicker"]}</p>'
                f'<h2>{b["h2"]}</h2>{lead(b)}</div></section>')
    if t == "payment":
        return payment_block(b)
    if t == "brand_links":
        return brand_links_block(b)
    if t == "emergency":
        return emergency_block(b)
    if t == "video":
        n = len(b["items"])
        sizes = "(max-width: 840px) calc(100vw - 32px), 760px" if n == 1 else "(max-width: 760px) calc(100vw - 32px), 560px"
        cards = "".join(video_card(vid, cap, sizes) for vid, cap in b["items"])
        return f'<section class="sec video-sec"><div class="wrap{" narrow" if n == 1 else ""}">{h2(b)}{lead(b)}<div class="yt-grid n{n}">{cards}</div></div></section>'
    if t == "cta":
        return (f'<section class="sec cta-band"><div class="wrap"><div><h2>{b.get("h2","Want a guaranteed price for your home?")}</h2>'
                f'<p>{b.get("text","Free quote, honest sizing, and every rebate you qualify for.")}</p></div>{cta_buttons(b.get("primary","Get a Free Quote"), href=b.get("href", "/contact/"))}</div></section>')
    if t == "image":
        return f'<section class="sec img-sec"><div class="wrap">{img_frame(b["desc"], b.get("ratio","21/9"))}</div></section>'
    if t == "gallery":
        items = "".join(f'<figure class="work">{img_frame(i["image"], "4/3", src=i.get("src"), fit="cover", pos=i.get("pos", "50% 55%"))}<figcaption><span class="work-tag">{i["tag"]}</span><h3>{i["title"]}</h3><p>{i["meta"]}</p></figcaption></figure>' for i in b["items"])
        return f'<section class="sec gallery-sec"><div class="wrap">{h2(b)}{lead(b)}<div class="work-grid">{items}</div></div></section>'
    if t == "gbp":
        return gbp_block(b)
    if t == "g_reviews":
        return g_reviews_block(b)
    if t == "testimonials":
        return testimonials_block(b)
    if t == "svc_cards":
        cards = "".join(f'<a class="svc-card" href="{u}"><span class="card-icon">{icon(ic)}</span><h3>{esc(title)}</h3><p>{esc(txt)}</p></a>' for ic, title, txt, u in b["items"])
        return f'<section class="sec svc-cards-sec"><div class="wrap"><h2 class="center">{b["h2"]}</h2><div class="svc-cards">{cards}</div></div></section>'
    if t == "type_lists":
        cols = "".join(f'<div><h3>{esc(g)}</h3><ul class="type-list">' + "".join(f'<li>{icon("check")}<a href="{u}">{esc(title_of(u) if not lbl else lbl)}</a></li>' for u, lbl in links) + '</ul></div>' for g, links in b["groups"])
        img = img_frame(b["image"], "4/5", src=b.get("image_src"), fit="cover", credit=b.get("image_credit"), pos=b.get("image_pos", "50% 55%"))
        return f'<section class="sec type-lists-sec"><div class="wrap split"><div><h2>{b["h2"]}</h2><div class="type-cols">{cols}</div></div>{img}</div></section>'
    if t == "locations_cta":
        pins = "".join(f'<li>{icon("pin")}{city_name_link(c)}</li>' for g, cities in AREA_GROUPS for c in cities[:6])
        return (f'<section class="sec loc-cta-sec"><div class="wrap loc-cta"><div><h2>{b["h2"]}</h2><p class="lead">{b["lead"]}</p><ul class="pin-list">{pins}</ul>'
                f'<p><a class="more" href="/service-areas/">See every city we serve{icon("arrow")}</a></p></div>'
                f'<aside class="quote-card"><h3>{b["cta_h"]}</h3><p>{b["cta_text"]}</p>{cta_buttons("Get a Fast Quote", small=True)}'
                f'{img_frame(b["image"], "4/3", src=b.get("image_src"), fit="cover", pos=b.get("image_pos","50% 40%"))}</aside></div></section>')
    if t == "linkgrid":
        cols = ""
        for g in b["groups"]:
            links = "".join(f'<li><a href="{u}">{icon("arrow")}{esc(g.get("labels", {}).get(u, title_of(u)))}</a></li>' for u in g["urls"])
            head = f'<a href="{g["href"]}">{g["title"]}</a>' if g.get("href") else g["title"]
            cols += f'<div class="lg-col"><h3><span class="card-icon">{icon(g["icon"])}</span>{head}</h3><ul>{links}</ul></div>'
        return f'<section class="sec linkgrid-sec {b.get("cls","")}"><div class="wrap">{h2(b)}{lead(b)}<div class="lg-grid">{cols}</div></div></section>'
    if t == "promo":
        return (f'<section class="promo"><div class="wrap"><div class="promo-card">{img_frame(b["image"], "4/3", "promo-img", src=b.get("image_src"), fit="cover", credit=b.get("image_credit"), pos=b.get("image_pos", "50% 60%"))}'
                f'<div class="promo-body"><h2><span class="hl">{b["h2_hl"]}</span> {b["h2"]}</h2><p>{b["text"]}</p>'
                f'<div class="btn-group small"><a class="btn btn-primary" href="{b.get("href","/contact/")}">{b.get("button","Get Pre-Approved")}{icon("arrow")}</a>'
                f'<a class="btn btn-secondary" href="{b.get("href2","/heat-pump-rebates/")}">{b.get("button2","How the rebate works")}</a></div></div></div></div></section>')
    if t == "stats":
        items = "".join(f'<li><strong>{i["value"]}</strong><span>{i["label"]}</span></li>' for i in b["items"])
        return f'<section class="sec stats"><div class="wrap"><ul>{items}</ul></div></section>'
    if t == "html":
        return b["html"]
    if t == "why":
        return why_block()
    if t == "areas":
        return "" if page["url"] in HUB_PAGES else areas_block(page)
    if t == "blog_index":
        live = sorted([pg for pg in ALL_PAGES if pg.get("guide")], key=lambda pg: pg.get("published", TODAY), reverse=True)
        items = "".join(f'<article{" class=\"has-img\"" if pg.get("featured") else ""}>' + (f'<a class="bl-img" href="{pg["url"]}" tabindex="-1" aria-hidden="true"><img src="{(featured_crops(pg) or [(pg["featured"][0], 0)])[0][0]}" alt="{esc(re.sub("<[^>]+>", "", pg["h1"]))}" loading="lazy" decoding="async" width="480" height="320"></a>' if pg.get("featured") else "") + f'<div><h3><a href="{pg["url"]}">{re.sub("<[^>]+>", "", pg["h1"])}</a></h3><time datetime="{pg.get("published", TODAY)}">{datetime.date.fromisoformat(pg.get("published", TODAY)).strftime("%B %Y")}</time><p>{esc(pg["description"])}</p></div></article>' for pg in live)
        items += "".join(f'<article class="planned"><h3>{t_}</h3><time>Coming soon</time><p>{d}</p></article>' for t_, d, u in b.get("planned", []))
        return f'<section class="sec"><div class="wrap narrow blog-list">{h2(b)}{items}</div></section>'
    if t == "area_dir":
        cols = "".join(f'<div class="area-col"><h3>{icon("pin")}{g}</h3><ul>' + "".join(f'<li>{city_name_link(c)}</li>' for c in cities) + '</ul></div>' for g, cities in AREA_GROUPS)
        return f'<section class="sec"><div class="wrap">{h2(b)}{lead(b)}<div class="area-cols">{cols}</div></div></section>'
    if t == "brands":
        return brands_block()
    if t == "reviews":
        return reviews_block(page)
    if t == "faq":
        return faq_block(b["items"], b.get("h2", "Frequently asked questions"))
    if t == "html_sitemap":
        return html_sitemap()
    if t == "form":
        return form_block(b)
    if t == "rebate_form":
        items = "".join(f'<li>{icon("check")}<span>{i}</span></li>' for i in b.get("items", []))
        return (f'<section class="sec rebate-form-sec" id="{b.get("id", "check")}"><div class="wrap split"><div>{h2(b)}{lead(b)}<ul class="checklist">{items}</ul>{b.get("html", "")}</div>'
                f'<div>{rebate_form(b.get("where", "rebate_section_form"), h=b.get("form_h", "Check Your Heat Pump Rebate Eligibility"), button=b.get("button", "Check My Rebate Eligibility"))}</div></div></section>')
    raise ValueError(f"unknown block {t}")

# ---------------------------------------------------------------- shared product-page sections
# Rebate facts here follow WRITING_BRIEF.md (Ontario Home Renovation Savings Program and the federal National Heat Pump Rebate).
PAY_ROWS = {
 "finance": ["0% financing", "Interest-free for 3, 6 or 9 months on approved credit", "<a href='/financing/'>Financing</a>"],
 "loan": ["Open loans", "From 2.99% on approved credit, pay off early with no penalty", "<a href='/financing/'>Financing</a>"],
 "ontario_hp": ["Ontario Home Renovation Savings Program", "Up to $7,500 on a qualifying cold-climate heat pump for homes heated by electricity, oil or propane; gas-heated homes commonly up to $2,000. Pre-approval before installation", "<a href='/heat-pump-rebates/'>Rebate guide</a>"],
 "federal_hp": ["Federal National Heat Pump Rebate", "$2,000, or up to $10,000 for income-qualified households. Applications expected in early 2027; installs from November 1, 2026 may qualify", "<a href='/heat-pump-rebates/#federal'>Federal rebate</a>"],
 "hybrid": ["Rebate through a hybrid system", "There is no stand-alone furnace rebate in Ontario, but pairing the new furnace with a qualifying heat pump lets you claim the heat pump rebate", "<a href='/heat-pump/hybrid-furnace-systems/'>Hybrid systems</a>"],
 "ac_to_hp": ["Replace the AC with a heat pump", "Air conditioners do not qualify for rebates; a qualifying cold-climate heat pump in the same spot does", "<a href='/heat-pump-rebates/'>Rebate guide</a>"],
 "hpwh": ["Heat pump water heater", "Ontario's program lists $500 for a heat pump water heater as part of a home assessment bundle. Tankless gas heaters are not part of the program", "<a href='/heat-pump-rebates/'>Rebate guide</a>"],
 "price": ["Guaranteed pricing", "The number on your quote is the number on your invoice, and we may beat comparable reputable quotes by up to 10%", "<a href='/offers/'>Offers</a>"],
}
PAY_SETS = {"heat pump": ["finance", "loan", "ontario_hp", "federal_hp", "price"], "furnace": ["finance", "loan", "hybrid", "ontario_hp", "price"],
            "air conditioner": ["finance", "loan", "ac_to_hp", "ontario_hp", "price"], "tankless water heater": ["finance", "loan", "hpwh", "price"],
            "ductless mini split": ["finance", "loan", "ontario_hp", "federal_hp", "price"]}
def payment_block(b):
    p = b["product"]
    rows = "".join(f"<tr><td><strong>{PAY_ROWS[k][0]}</strong></td><td>{PAY_ROWS[k][1]}</td><td>{PAY_ROWS[k][2]}</td></tr>" for k in PAY_SETS[p])
    return (f'<section class="sec table-sec" id="{b.get("anchor", "payment")}"><div class="wrap narrow">{h2(b, f"Payment options and rebates for your {p}")}'
            f'{lead(b) or f"<p class=lead>Ways to pay for a new {p}, and the rebate programs that apply. Program terms can change, so we confirm eligibility before you buy.</p>"}'
            f'<div class="table-wrap"><table><thead><tr><th>Option</th><th>What you get</th><th>Details</th></tr></thead><tbody>{rows}</tbody></table></div></div></section>')

BRAND_LINES = {
 "furnace": [("Lennox", "/brands/lennox/furnaces/", "ML296V at 96% and EL297V at 97% AFUE, two-stage, variable-speed"), ("Midea", "/brands/midea/furnaces/", "MGH96 at 96.5% AFUE, plus electric air handlers"),
             ("Goodman", "/brands/goodman/furnaces/", "GMVC96 and GMEC96, two-stage, up to 96% AFUE")],
 "heat pump": [("Midea", "/brands/midea/heat-pumps/", "EVOX G3 cold-climate, 2 to 5 ton, rated to -30°C"), ("Kepler", "/brands/kepler/heat-pumps/", "Cold-climate, 1.5 to 5 ton, quiet and compact"),
               ("Lennox", "/brands/lennox/heat-pumps/", "Dual-fuel and air handler systems"), ("Goodman", "/brands/goodman/heat-pumps/", "GSZH5 for hybrid systems with a gas furnace")],
 "air conditioner": [("Lennox", "/brands/lennox/air-conditioners/", "Single-stage, two-stage and variable-capacity central air"), ("Goodman", "/brands/goodman/", "GSXH5 central air, 1.5 to 5 ton"),
                     ("Midea", "/brands/midea/", "EVOX G3 heat pump, which cools as well as a central AC")],
 "ductless mini split": [("Midea", "/brands/midea/ductless-mini-splits/", "Hyper Heat single-zone and Extreme Hyper Heat multi-zone"), ("Lennox", "/brands/lennox/heat-pumps/", "Lennox mini split systems")],
 "tankless water heater": [("Rinnai", "/brands/rinnai/tankless-water-heaters/", "RX160iN and RX199iN condensing, natural gas or propane")],
}
def brand_links_block(b):
    p = b["product"]
    cards = "".join(f'<article class="card"><span class="card-icon">{icon("shield")}</span><h3>{n} {p}s</h3><p>{t}</p><a class="more" href="{u}">{esc(n)} {esc(p)}s{icon("arrow")}</a></article>' for n, u, t in BRAND_LINES[p])
    cards += fill_cta(len(BRAND_LINES[p]), (4, 2), "div", f"Not sure which {p} brand to pick?", "Tell us about your home and we'll quote the brands that fit side by side, each with a guaranteed price.")
    return (f'<section class="sec cards-sec"><div class="wrap">{h2(b, f"{p.capitalize()} brands we install and service")}'
            f'{lead(b) or "<p class=lead>We are an authorized dealer for these brands, and we repair every major brand, whoever installed it.</p>"}<div class="cards">{cards}</div></div></section>')

def emergency_block(b):
    items = "".join(f"<li>{icon('check')}<span>{i}</span></li>" for i in b["items"])
    return (f'<section class="sec emergency-sec" id="{b.get("anchor", "emergency")}"><div class="wrap emergency"><div><p class="part-kicker"><span class="card-icon">{icon("alert")}</span>Emergency service</p>'
            f'{h2(b)}<p>{b["text"]}</p><ul class="checklist">{items}</ul></div>'
            f'<aside class="emergency-card"><h3>{b.get("card_h", "Call now")}</h3><p>{b.get("card_text", "Evenings, weekends and holidays. Tell us the symptom and we will give you an honest arrival time.")}</p>'
            f'<a class="btn btn-call big" href="tel:{PHONE_TEL}">{icon("phone")}{PHONE}</a><a class="btn btn-secondary" href="/services/emergency-hvac/">Emergency HVAC service</a></aside></div></section>')

def money_block(b):
    cols = b.get("items") or [
        {"icon": "dollar", "title": "Guaranteed pricing", "text": "Your quote is your final price. No surprise extras on the agreed scope of work."},
        {"icon": "leaf", "title": "Ontario and federal rebates", "text": 'Ontario\'s <a href="/heat-pump-rebates/">Home Renovation Savings Program</a> pays up to $7,500, with the biggest rebates for homes heated by electricity, oil or propane. The separate <a href="/ontario-heat-pump-rebate-2027/">2027 federal heat pump rebate</a> is $2,000, or up to $10,000 for income-qualified households. We check both and file the paperwork.'},
        {"icon": "clock", "title": "0% financing", "text": '<a href="/financing/">Interest-free for 3, 6 or 9 months</a>, or open loans from 2.99% on approved credit.'},
        {"icon": "shield", "title": "Up to 12 years parts and labour", "text": '<a href="/warranty/">Extended warranty</a> on select systems when registered.'},
    ]
    items = "".join(f'<li><span class="card-icon">{icon(c["icon"])}</span><h3>{c["title"]}</h3><p>{c["text"]}</p></li>' for c in cols)
    items += fill_cta(len(cols), (4, 2), "li", "Want the real number for your home?", "A guaranteed quote takes one visit. Rebate and financing options come with it.")
    return f'<section class="sec money"><div class="wrap">{h2(b, "What it costs, and how we keep it lower")}{lead(b)}<ul class="money-grid">{items}</ul></div></section>'

def why_block():
    items = [
        ("shield", "20+ years in Ontario homes", "We've installed through more January cold snaps and July heat waves than we can count. That experience shows up in the sizing, the ductwork and the little details."),
        ("star", "Voted Best Company 2019 to 2021", "HomeStars Verified. Our reviews come from real Ontario homeowners and business owners."),
        ("check", "Authorized Midea, Lennox, Kepler, Goodman and Rinnai dealer", "Factory-backed equipment, factory-backed warranties, and techs trained on the gear we install."),
        ("dollar", "Guaranteed final pricing", "The number on your quote is the number on your invoice. We may also beat comparable reputable quotes by up to 10%."),
        ("leaf", "Rebate paperwork handled", "Pre-approval, heat-loss calculation and documentation for the Home Renovation Savings Program. You just sign."),
        ("wrench", "Licensed, certified crews", "TSSA-certified gas technicians, licensed refrigeration techs and ESA-licensed electrical work on every job."
                   + (f" TSSA {TSSA_NUMBER}." if TSSA_NUMBER else "") + (f" {ESA_NUMBER}." if ESA_NUMBER else "")),
    ] + ([("clipboard", "Our guarantee", GUARANTEE)] if GUARANTEE else [])
    lis = "".join(f'<li><span class="card-icon">{icon(i)}</span><h3>{t}</h3><p>{d}</p></li>' for i, t, d in items)
    lis += fill_cta(len(items), (4, 2), "li", "Ready when you are", "Call us or send the form. Quotes are free, guaranteed and come with your rebate estimate.")
    return f'<section class="sec why" id="why-ehi"><div class="wrap"><h2>Why Ontario homes and businesses choose EHI Heating And Cooling</h2><ul class="why-grid">{lis}</ul></div></section>'

CITY_ALIASES = {"Kitchener": "kitchener-waterloo", "Waterloo": "kitchener-waterloo", "East York": "toronto", "Maple": "vaughan",
                "Keswick": "georgina", "Bolton": "caledon", "Halton Hills": "georgetown", "Clarington": "bowmanville",
                "Penetanguishene": "midland", "Angus": "alliston", "Thorold": "st-catharines", "Dundas": "hamilton",
                "Lindsay": "kawartha-lakes", "Petawawa": "pembroke", "Orleans": "orleans"}
def city_href(name):
    """URL of the city landing page for a place name, or None if that page doesn't exist (yet)."""
    slug = CITY_ALIASES.get(name, re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-"))
    u = f"/{slug}/"
    return u if u in CITY_PAGES else None

def city_name_link(name, cls=""):
    u = city_href(name)
    return f'<a href="{u}"{f" class={chr(34)}{cls}{chr(34)}" if cls else ""}>{esc(name)}</a>' if u else esc(name)

AREAS_HEAD = {"heat-pump": ("Heat pump installation across Ontario", "Pick your city for its own heat pump page: local sizing numbers, prices and rebate details."),
              "furnace": ("Furnace installation across Ontario", "Pick your city for its own furnace page: sizing for the local design temperature, prices and repair help."),
              "furnace-repair": ("Furnace repair across Ontario", "Pick your city for local furnace repair: what we check, what it costs and how fast we get there."),
              "tankless-water-heater": ("Tankless water heaters across Ontario", "Pick your city for its own tankless page: winter water temperatures, sizing and prices."),
              "ac-repair": ("AC repair across Ontario", "Pick your city for local AC repair details."),
              "heat-pump#repair": ("Heat pump repair across Ontario", "Pick your city for its heat pump page, with local repair and maintenance help."),
              "tankless-water-heater#repair": ("Tankless water heater repair across Ontario", "Pick your city for its tankless page, with local repair and descaling help.")}
def areas_block(page=None):
    kinds = page_city_kinds(page["url"]) if page else None
    head, ld_ = AREAS_HEAD.get(kinds[0][0] + ("#repair" if kinds[0][1] == "#repair" else ""), (None, None)) if kinds else (None, None)
    cols = "".join(f'<div class="area-col"><h3>{icon("pin")}{g}</h3><ul>' + "".join(f'<li>{city_name_link(c)}</li>' for c in cities) + '</ul></div>' for g, cities in AREA_GROUPS)
    head = head or "HVAC service across Ontario"
    ld_ = (ld_ + " Towns without their own page link to our local HVAC page.") if kinds else "We\'re a service-area business. Our crews come to your home or business, from the GTA to Northern Ontario. Don\'t see your town? Call, we probably cover it."
    return (f'<section class="sec areas-sec"><div class="wrap"><div class="areas-head"><div><h2>{head}</h2>'
            f'<p class="lead">{ld_}</p></div>'
            f'{cta_buttons("Check My Area", small=True)}</div>'
            f'<div class="area-cols">{cols}</div><p><a class="more" href="/service-areas/">See all service areas{icon("arrow")}</a></p></div></section>')

def brands_block():
    bl = [("Midea", "/brands/midea/", "midea"), ("Lennox", "/brands/lennox/", "lennox"), ("Kepler", "/brands/kepler/", "kepler"), ("Rinnai", "/brands/rinnai/", "rinnai"), ("Goodman", "/brands/goodman/", "goodman")]
    items = "".join(brand_logo_card(n, u, f) for n, u, f in bl)
    return f'<section class="sec brands-sec"><div class="wrap"><h2>Brands we sell, install and service</h2><ul class="brand-grid">{items}</ul></div></section>'

def map_iframe(h=380):
    return (f'<div class="map-wrap"><iframe src="{MAP_EMBED}" width="100%" height="{h}" style="border:0" loading="lazy" allowfullscreen '
            f'referrerpolicy="no-referrer-when-downgrade" title="Map showing EHI Heating And Cooling (Efficient Home Improvements) in Whitchurch-Stouffville, Ontario"></iframe></div>')

def gbp_block(b=None):
    b = b or {}
    hours = "".join(f'<li><span>{d}</span><span>8:00 am to 8:00 pm</span></li>' for d in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]) + '<li><span>Sunday</span><span>10:00 am to 5:00 pm</span></li>'
    rating = (f'<p class="gbp-rating"><span class="stars" aria-hidden="true">{icon("star")*5}</span><strong>{GBP_RATING[0]}</strong>&nbsp;on Google · <a href="{GBP_REVIEWS_URL}" target="_blank" rel="noopener">Read reviews</a> · <a href="{GBP_WRITE_REVIEW_URL}" target="_blank" rel="noopener">Write a review</a></p>') if GBP_RATING else \
             f'<p class="gbp-rating"><span class="stars" aria-hidden="true">{icon("star")*5}</span>Rated on Google. <a href="{GBP_URL}" target="_blank" rel="noopener">Read our Google reviews</a></p>'
    return f'''<section class="sec gbp-sec"><div class="wrap">
  <h2>{b.get("h2", "Find EHI Heating And Cooling on Google")}</h2>
  <p class="lead">{b.get("lead", "Verified business listing, office location and hours. We come to your home or business anywhere in our Ontario service area.")}</p>
  <div class="gbp-grid">
    <div class="gbp-info">
      <h3>{esc(BRAND)} <span class="small">({esc(LEGAL)})</span></h3>
      {rating}
      <ul class="gbp-list">
        <li>{icon("phone")}<span><strong>Phone</strong><br><a href="tel:{PHONE_TEL}">{PHONE}</a></span></li>
        <li>{icon("chat")}<span><strong>Email</strong><br><a href="mailto:{EMAIL}">{EMAIL}</a></span></li>
        <li>{icon("truck")}<span><strong>Service area</strong><br>All of Ontario. <a href="/service-areas/">See the cities we serve</a></span></li>
      </ul>
      <h4>{icon("clock")} Hours</h4>
      <ul class="gbp-hours">{hours}</ul>
      <p class="small">Emergency service available outside these hours.</p>
      <ul class="gbp-list gbp-office">
        <li>{icon("pin")}<span><strong>Office</strong><br>{ADDRESS["street"]}, {ADDRESS["city"]}, {ADDRESS["region"]} {ADDRESS["postal"]}</span></li>
      </ul>
      <div class="btn-group small">
        <a class="btn btn-primary" href="{DIRECTIONS_URL}" target="_blank" rel="noopener">Get Directions{icon("arrow")}</a>
        <a class="btn btn-secondary" href="{GBP_URL}" target="_blank" rel="noopener">View on Google Maps</a>
      </div>
    </div>
    {map_iframe(b.get("height", 520))}
  </div>
</div></section>'''

import importlib.util as _ilu
def _load_gallery():
    path = os.path.join(ROOT, "data", "gallery.py")
    spec = _ilu.spec_from_file_location("ehi_gallery", path); m = _ilu.module_from_spec(spec); spec.loader.exec_module(m)
    return m.P, m.GALLERY
GALLERY_PHOTOS, SERVICE_GALLERIES = _load_gallery()

GALLERY_ALLOC = {}

def allocate_galleries(pages):
    """Hand out job photos to every service gallery: least-used first across the whole site,
    counting photos already used in page sections, and never repeating a photo within a page."""
    usage = {k: 0 for k in GALLERY_PHOTOS}
    per_page = {}
    for pg in pages:
        txt = repr(pg)
        used = {k for k in GALLERY_PHOTOS if f"/assets/img/work/{k}.webp" in txt}
        per_page[pg["url"]] = used
        for k in used: usage[k] += 1
    order = [pg["url"] for pg in pages if pg["url"] in SERVICE_GALLERIES]
    for url in order:
        heading, spec = SERVICE_GALLERIES[url]
        chosen = []
        for cat, n in spec:
            pool = [k for k, (c, _) in GALLERY_PHOTOS.items() if c == cat and k not in per_page[url] and k not in chosen
                    and os.path.exists(os.path.join(ROOT, "assets", "img", "work", k + ".webp"))]
            pool.sort(key=lambda k: (usage[k], list(GALLERY_PHOTOS).index(k)))
            for k in pool[:n]:
                chosen.append(k); usage[k] += 1
        GALLERY_ALLOC[url] = chosen
    return usage

def service_gallery(url):
    g = SERVICE_GALLERIES.get(url)
    keys = GALLERY_ALLOC.get(url, [])
    if not g or not keys:
        return ""
    heading = g[0]
    arrow = icon("arrow")
    cards = "".join(
        f'<figure class="sg-card"><button type="button" class="sg-open" data-full="/assets/img/work/{k}.webp" data-alt="{esc(GALLERY_PHOTOS[k][1])}" aria-label="Enlarge photo: {esc(GALLERY_PHOTOS[k][1])}">'
        f'<img src="/assets/img/work/{k}.webp" alt="{esc(GALLERY_PHOTOS[k][1])}" loading="lazy" decoding="async" sizes="(max-width: 640px) 72vw, 300px"><span class="sg-zoom" aria-hidden="true">{icon("arrow")}</span></button>'
        f'<figcaption>{esc(GALLERY_PHOTOS[k][1])}</figcaption></figure>' for k in keys)
    nav = (f'<div class="sg-nav"><button class="sg-prev" type="button" aria-label="Previous photos">{arrow}</button>'
           f'<button class="sg-next" type="button" aria-label="Next photos">{arrow}</button></div>') if len(keys) > 4 else ""
    return (f'<section class="sec gallery-strip"><div class="wrap"><div class="sg-head"><div><p class="sg-kicker">Our work · {len(keys)} photos</p><h2>{esc(heading)}</h2>'
            f'<p class="lead">Real jobs by our licensed crews in Ontario homes. Tap a photo to see it full size.</p></div>'
            f'<div class="sg-actions">{nav}<a class="more" href="/our-work/">See all our work{arrow}</a></div></div>'
            f'<div class="sg-rail" data-gallery><div class="sg-track count-{len(keys)}">{cards}</div></div></div></section>')

def partners_strip():
    logos = ""
    for name, file in [("Midea", "midea"), ("Lennox", "lennox"), ("Kepler", "kepler"), ("Rinnai", "rinnai"), ("Goodman", "goodman")]:
        path = os.path.join(ROOT, "assets", "img", f"{file}.webp")
        logos += (f'<li class="p-{file}"><img src="/assets/img/{file}.webp" {logo_srcset(file, "(max-width: 600px) 104px, 150px")} alt="{name}" loading="lazy" width="160" height="56"></li>' if os.path.exists(path)
                  else f'<li class="p-{file}"><span class="wordmark">{name}</span></li>')
    return (f'<section class="partners" aria-label="Our brand partners"><div class="wrap">'
            f'<h2 class="partners-label"><span>Our Brand Partners</span></h2>'
            f'<ul class="partners-logos">{logos}</ul></div></section>')

def brand_logo_card(name, url, file):
    path = os.path.join(ROOT, "assets", "img", f"{file}.webp")
    if os.path.exists(path):
        lg = f'<span class="brand-logo"><img src="/assets/img/{file}.webp" {logo_srcset(file, "190px")} alt="{name} logo" loading="lazy" width="200" height="70"></span>'
    else:
        lg = f'<span class="brand-logo wordmark" role="img" aria-label="{name} logo">{name}</span>'
    return f'<li><a href="{url}">{lg}<span>Authorized {name} dealer</span></a></li>'

def load_reviews():
    path = os.path.join(ROOT, "data", "reviews.json")
    try:
        return [r for r in json.load(open(path, encoding="utf-8")).get("reviews", []) if r.get("text")]
    except (OSError, ValueError):
        return []

def google_g():
    return ('<svg class="g-logo" viewBox="0 0 48 48" aria-hidden="true"><path fill="#EA4335" d="M24 9.5c3.5 0 6.6 1.2 9 3.6l6.7-6.7C35.6 2.4 30.2 0 24 0 14.6 0 6.6 5.4 2.7 13.3l7.8 6C12.4 13.7 17.7 9.5 24 9.5z"/>'
            '<path fill="#4285F4" d="M46.5 24.5c0-1.6-.1-3.1-.4-4.5H24v8.5h12.7c-.6 3-2.3 5.5-4.8 7.2l7.5 5.8c4.4-4 7.1-10 7.1-17z"/>'
            '<path fill="#FBBC05" d="M10.5 28.7c-.5-1.4-.8-3-.8-4.7s.3-3.2.8-4.7l-7.8-6C1 16.6 0 20.2 0 24s1 7.4 2.7 10.7l7.8-6z"/>'
            '<path fill="#34A853" d="M24 48c6.5 0 11.9-2.1 15.9-5.8l-7.5-5.8c-2.1 1.4-4.8 2.3-8.4 2.3-6.3 0-11.6-4.2-13.5-10l-7.8 6C6.6 42.6 14.6 48 24 48z"/></svg>')

def has_review_badge(page):
    return bool((LOCAL_PROFILES.get((page or {}).get("city") or (page or {}).get("city_service")) or {}).get("review_badge"))

def hero_reviews(page):
    """Combined review count from REVIEW_COUNTS, rounded down to the nearest ten, for the hero."""
    if not has_review_badge(page): return ""
    total = sum(r[3] for r in REVIEW_COUNTS); avg = f"{sum(r[2] * r[3] for r in REVIEW_COUNTS) / total:.1f}"
    names = " and ".join(dict.fromkeys(r[0] for r in REVIEW_COUNTS))
    return (f'<a class="hero-reviews" href="#reviews"><span class="stars" aria-hidden="true">{icon("star")*5}</span>'
            f'<span class="hr-txt"><strong>{total // 10 * 10}+ reviews</strong> <span>{avg} average on {names}</span></span></a>')

def reviews_block(page=None):
    """Google rating panel plus real reviews from data/reviews.json (never placeholder text).
    On a city page, reviews that name that city or a nearby one come first."""
    rating, count = GBP_RATING if GBP_RATING else ("", "")
    if has_review_badge(page): rating = str(REVIEW_COUNTS[0][2])      # same checked figure as the hero line
    stars = icon("star") * 5
    panel = (f'<div class="g-panel">{google_g()}<div class="g-score"><strong>{rating}</strong><span class="stars" aria-hidden="true">{stars}</span>'
             f'<span class="g-count">Google rating from verified customers</span></div>'
             f'<div class="btn-group small"><a class="btn btn-primary" href="{GBP_REVIEWS_URL}" target="_blank" rel="noopener">Read our Google reviews{icon("arrow")}</a>'
             f'<a class="btn btn-secondary" href="{GBP_WRITE_REVIEW_URL}" target="_blank" rel="noopener">Write a review</a></div></div>')
    revs = [r for r in load_reviews() if not r.get("reviews_page_only")]
    if page and page.get("city"):
        c = CITY_BY_SLUG[page["city"]]
        near = {c["name"].lower()} | {CITY_BY_SLUG[n]["name"].lower() for n in c["nearby"]}
        revs.sort(key=lambda r: 0 if (r.get("city") or "").lower() in near else 1)
    cards = "".join(review_card(r, i, "rv-slide") for i, r in enumerate(revs[:12]))
    grid = (f'<div class="rv-carousel" data-carousel><button class="rv-nav prev" type="button" aria-label="Previous reviews">{icon("arrow")}</button>'
            f'<div class="rv-track" tabindex="0">{cards}</div><button class="rv-nav next" type="button" aria-label="Next reviews">{icon("arrow")}</button></div>') if cards else ""
    h = f'What {esc(CITY_BY_SLUG[page["city"]]["name"])} homeowners can expect: our customers in their own words' if page and page.get("city") else "What our customers say"
    rid = ' id="reviews"' if has_review_badge(page) else ""
    return (f'<section class="sec reviews-sec"{rid}><div class="wrap"><h2>{h}</h2>'
            f'<p class="lead">Rated {rating} on Google and voted Best Company 2019, 2020 and 2021 on HomeStars.</p>{panel}{grid}'
            f'<p><a class="more" href="{GBP_REVIEWS_URL}" target="_blank" rel="noopener">See all our Google reviews{icon("arrow")}</a></p></div></section>')

AVATAR_COLOURS = ["#138A36", "#0B5FA8", "#C8322B", "#7B4BB7", "#E07B00", "#0E7A6F"]

def review_card(r, i, cls="review"):
    n = max(1, min(5, int(r.get("stars", 5))))
    name = r.get("name", "Google reviewer")
    initial = esc(name[:1].upper())
    when = esc(r.get("date", ""))
    meta = " · ".join(esc(x) for x in [r.get("city"), r.get("service")] if x)
    return (f'<article class="{cls}"><header class="rv-head"><span class="rv-avatar" style="background:{AVATAR_COLOURS[i % len(AVATAR_COLOURS)]}">{initial}</span>'
            f'<span class="rv-who"><strong>{esc(name)}</strong><span>{when}</span></span>{google_g()}</header>'
            f'<p class="stars" role="img" aria-label="{n} star rating">{icon("star")*n}</p><blockquote>{esc(r["text"])}</blockquote>'
            + (f'<p class="meta">{meta}</p>' if meta else "") + '</article>')

def g_reviews_block(b):
    rating = GBP_RATING[0] if GBP_RATING else ""
    summary = (f'<aside class="g-summary"><img src="/assets/img/favicon-192.png" alt="EHI Heating And Cooling" width="56" height="56">'
               f'<a class="g-name" href="{GBP_REVIEWS_URL}" target="_blank" rel="noopener">EHI Heating And Cooling (Efficient Home Improvements)</a>'
               f'<p class="g-rate"><strong>{rating}</strong><span class="stars" aria-hidden="true">{icon("star")*5}</span></p>'
               f'<p class="g-powered">Powered by {google_g()} Google</p>'
               f'<a class="btn btn-primary" href="{GBP_WRITE_REVIEW_URL}" target="_blank" rel="noopener">Review us on Google</a>'
               f'<a class="more" href="{GBP_REVIEWS_URL}" target="_blank" rel="noopener">Read all reviews{icon("arrow")}</a></aside>')
    revs = [r for r in load_reviews() if not r.get("best")] or load_reviews()
    if revs:
        cards = "".join(review_card(r, i, "rv-slide") for i, r in enumerate(revs[:12]))
        right = (f'<div class="rv-carousel" data-carousel><button class="rv-nav prev" type="button" aria-label="Previous reviews">{icon("arrow")}</button>'
                 f'<div class="rv-track" tabindex="0">{cards}</div><button class="rv-nav next" type="button" aria-label="Next reviews">{icon("arrow")}</button></div>')
    else:
        right = f'<div class="rv-live">{map_iframe(380)}</div>'
    return f'<section class="sec g-reviews-sec"><div class="wrap"><h2 class="center">{b.get("h2","Latest Reviews on Google")}</h2><div class="g-reviews">{summary}{right}</div></div></section>'

def testimonials_block(b):
    revs = [r for r in load_reviews() if r.get("best")] or load_reviews()
    if not revs:
        return ""
    cards = "".join(review_card(r, i, "testimonial") for i, r in enumerate(revs))
    return f'<section class="sec testimonials-sec"><div class="wrap"><h2 class="center">{b.get("h2","All-Time Best Reviews From Our Customers")}</h2><div class="testimonial-grid">{cards}</div></div></section>'

def faq_block(items, heading="Frequently asked questions"):
    lis = "".join(f'<details class="faq"><summary><h3>{q}</h3></summary><div class="faq-a">{a if a.strip().startswith("<") else "<p>"+a+"</p>"}</div></details>' for q, a in items)
    return f'<section class="sec faq-sec" id="faq"><div class="wrap narrow"><h2>{heading}</h2>{lis}</div></section>'

def related_block(urls):
    urls = [u for u in urls if u in REG]          # never card a page that no longer exists
    if not urls: return ""
    cards = "".join(f'<a class="card rel" href="{u}"><h3>{esc(title_of(u))}</h3><p>{esc(blurb_of(u))}</p><span class="more">View service{icon("arrow")}</span></a>' for u in urls)
    cards += fill_cta(len(urls), (4, 2), "div", "Need something else?", "If you don't see it here, call us. We'll point you to the right service or the right person.")
    return f'<section class="sec related"><div class="wrap"><h2>Related services</h2><div class="cards">{cards}</div></div></section>'

import hashlib
GA_ID = "G-V5HRT0TJDR"
# gtag.js is ~180 KB, so it loads after the page has finished loading; calls made before then queue in dataLayer
GTAG = f'''<!-- Google tag (gtag.js) -->
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());

  gtag('config', '{GA_ID}');
  if(/(^|\\.)efficienthomeimprovements\\.ca$/.test(location.hostname))window.addEventListener('load', function(){{var s=document.createElement('script');s.async=true;s.src='https://www.googletagmanager.com/gtag/js?id={GA_ID}';document.head.appendChild(s);}});
</script>'''
def _min_css(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"\s+", " ", css)
    return re.sub(r"\s*([{};,])\s*", r"\1", css).replace(";}", "}")
# ---------------------------------------------------------------- responsive images
# Smaller copies of every large photo live in assets/img/r/ (made once, kept in git) and every <img> gets a srcset,
# so phones download a 480 or 720 px file instead of the full-size original.
IMG_WIDTHS = (400, 600, 800, 1080)
_IMG_W = {}
def _r_path(src, w):
    return "/assets/img/r/" + src[len("/assets/img/"):-len(".webp")] + f"-{w}.webp"
# EHI's YouTube videos. Thumbnails are self-hosted in assets/img/video/; the player loads only when someone presses play.
VIDEOS = {
 "YrIMeO2l7r4": {"title": "How Much Can a Heat Pump Save You in Ontario? Real Energy Bill Savings Explained", "date": "2026-11-04T22:52:12-08:00", "secs": 92,
                 "desc": "Dustin, owner of EHI Heating And Cooling, explains how much a cold-climate heat pump can save on Ontario energy bills depending on how the home is heated today, plus the savings on summer cooling."},
 "iocuwNDiIW4": {"title": "Ontario Heat Pump Rebates Explained: Up to $7,500 | Home Renovation Savings Program", "date": "2026-11-04T22:49:22-08:00", "secs": 82,
                 "desc": "Dustin, owner of EHI Heating And Cooling, breaks down the Home Renovation Savings Program heat pump rebate amounts and why the rebate depends on how the home is heated today."},
 "rD0_LoGYAmo": {"title": "Tankless Water Heater Installation in Ontario | Endless Hot Water & Lower Energy Bills | EHI", "date": "2026-11-04T22:46:30-08:00", "secs": 39,
                 "desc": "A tankless water heater installation by EHI Heating And Cooling: a compact, wall-mounted unit with on-demand hot water for the whole family."},
}
def video_thumb(vid):
    return f"/assets/img/video/{vid}.webp"
def video_card(vid, cap, sizes):
    v = VIDEOS[vid]
    full, small = video_thumb(vid), f"/assets/img/video/{vid}-640.webp"
    srcset = f' srcset="{small} 640w, /assets/img/video/{vid}-800.webp 800w, {full} 1280w" sizes="{sizes}"' if os.path.exists(os.path.join(ROOT, small.lstrip("/"))) else ""
    m, s = divmod(v["secs"], 60)
    return (f'<figure class="yt"><a class="yt-link" href="https://www.youtube.com/watch?v={vid}" data-yt="{vid}" data-title="{esc(v["title"])}" aria-label="Play video: {esc(v["title"])} {m}:{s:02d}">'
            f'<img src="{small if srcset else full}"{srcset} alt="{esc(v["title"])}" width="640" height="360" loading="lazy" decoding="async">'
            f'<span class="yt-play" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg></span><span class="yt-time" aria-hidden="true">{m}:{s:02d}</span></a>'
            + (f'<figcaption>{cap}</figcaption>' if cap else "") + '</figure>')

FEATURED_SIZES = "(max-width: 840px) calc(100vw - 32px), 800px"
FEATURED_W = (480, 800, 1200)
def featured_crops(page):
    """Real 3:2 crops of the featured photo at the post's focal point (assets/img/featured/<slug>-<w>.webp), so phones
    download a small file instead of the full portrait photo. Widths 480/800/1200, plus the source's full crop width when it
    is smaller than 1200, never upscaled. Remade if the source photo changes."""
    from PIL import Image as _Img
    src, _, pos = page["featured"]
    slug = page["url"].strip("/").split("/")[-1]
    srcp = os.path.join(ROOT, src.lstrip("/"))
    im = None; W, H = _Img.open(srcp).size
    cw, ch = (W, round(W * 2 / 3)) if W / H < 1.5 else (round(H * 1.5), H)
    widths = [w for w in FEATURED_W if w <= cw] + ([cw] if cw < FEATURED_W[-1] and cw not in FEATURED_W else [])
    out = []
    for w in widths:
        dst = os.path.join(ROOT, "assets", "img", "featured", f"{slug}-{w}.webp")
        if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(srcp):
            im = im or _Img.open(srcp).convert("RGB")
            fx, fy = [float(v.strip("%")) / 100 for v in pos.split()]
            x0 = min(max(0, round(fx * W - cw / 2)), W - cw); y0 = min(max(0, round(fy * H - ch / 2)), H - ch)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            im.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, round(w * 2 / 3)), _Img.LANCZOS).save(dst, "WEBP", quality=72, method=6)
        out.append((f"/assets/img/featured/{slug}-{w}.webp", w))
    return out

def featured_img(page, eager=True):
    """Blog featured photo: wide 3:2 crop of a job photo, focal point set per post."""
    src, alt, pos = page["featured"]
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    crops = featured_crops(page)
    if crops:
        srcset = ", ".join(f"{u} {w}w" for u, w in crops)
        main_src = next((u for u, w in crops if w >= 800), crops[-1][0])
        return (f'<figure class="img-real fit-cover featured-img" style="aspect-ratio:3/2"><img src="{main_src}" srcset="{srcset}" sizes="{FEATURED_SIZES}" '
                f'alt="{esc(alt)}" width="1200" height="800" {load} decoding="async"><figcaption class="credit">EHI install</figcaption></figure>')
    return (f'<figure class="img-real fit-cover featured-img" style="aspect-ratio:3/2"><img src="{src}" alt="{esc(alt)}" {load} decoding="async" '
            f'sizes="{FEATURED_SIZES}" style="object-position:{pos}"><figcaption class="credit">EHI install</figcaption></figure>')
def infographic_html(page):
    """Infographic drawn by tools/make_infographics.py: 800 px for the page, 1620 px behind the full-size link."""
    slug = page["url"].strip("/").split("/")[-1]
    full, small = f"/assets/img/infographics/{slug}.webp", f"/assets/img/infographics/{slug}-800.webp"
    import hashlib
    v = hashlib.md5(open(os.path.join(ROOT, full.lstrip("/")), "rb").read()).hexdigest()[:8]   # static files cache for a year; a redraw gets a new URL
    full, small = f"{full}?v={v}", f"{small}?v={v}"
    from PIL import Image
    w, h = Image.open(os.path.join(ROOT, small.split("?")[0].lstrip("/"))).size
    ig = page["infographic"]
    return (f'<figure class="infographic"><img src="{small}" srcset="{small} 800w, {full} 1620w" sizes="{FEATURED_SIZES}" width="{w}" height="{h}" alt="{esc(ig["alt"])}" loading="lazy" decoding="async">'
            + (f'<figcaption>{ig["caption"]} <a href="{full}">Open the full-size infographic</a> to save, print or share it.</figcaption>' if ig.get("caption") else "") + '</figure>')
def og_image(page):
    """1200x630 JPEG share image cropped from the featured photo at its focal point; the logo for every other page."""
    if not page.get("featured"): return f"{SITE}/assets/img/ehi-logo.webp", None
    src, _, pos = page["featured"]
    rel = f"/assets/img/og/{os.path.splitext(os.path.basename(src))[0]}.jpg"
    out, full = os.path.join(ROOT, rel.lstrip("/")), os.path.join(ROOT, src.lstrip("/"))
    if not (os.path.exists(out) and os.path.getmtime(out) >= os.path.getmtime(full)):
        from PIL import Image
        os.makedirs(os.path.dirname(out), exist_ok=True)
        im = Image.open(full).convert("RGB")
        fx, fy = (float(v.rstrip("%")) / 100 for v in pos.split())
        cw, ch = (im.width, round(im.width * 630 / 1200)) if im.width / im.height < 1200 / 630 else (round(im.height * 1200 / 630), im.height)
        x, y = round((im.width - cw) * fx), round((im.height - ch) * fy)
        im.crop((x, y, x + cw, y + ch)).resize((1200, 630), Image.LANCZOS).save(out, "JPEG", quality=82, optimize=True, progressive=True)
    dst = os.path.join(OUT, rel.lstrip("/"))      # assets were copied to site/ before pages render, so a fresh crop needs copying too
    if not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(out, dst)
    return SITE + rel, (1200, 630)

def make_img_variants():
    try:
        from PIL import Image
    except ImportError:
        print("WARN Pillow missing, responsive image copies not refreshed"); return
    base = os.path.join(ROOT, "assets", "img")
    for f in glob.glob(os.path.join(base, "*.webp")) + glob.glob(os.path.join(base, "work", "*.webp")) + glob.glob(os.path.join(base, "brands", "*.webp")):
        src = "/assets/img/" + os.path.relpath(f, base).replace(os.sep, "/")
        im = None
        for w in IMG_WIDTHS:
            out = os.path.join(ROOT, _r_path(src, w).lstrip("/"))
            if os.path.exists(out) and os.path.getmtime(out) >= os.path.getmtime(f): continue
            im = im or Image.open(f)
            if im.width < w + 120: break
            os.makedirs(os.path.dirname(out), exist_ok=True)
            im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(out, "WEBP", quality=80, method=6)
    for b in ("midea", "lennox", "kepler", "rinnai", "goodman"):
        f = os.path.join(base, f"{b}.webp"); out = os.path.join(base, "r", f"{b}-h{LOGO_SMALL_H}.webp")
        if os.path.exists(f) and not (os.path.exists(out) and os.path.getmtime(out) >= os.path.getmtime(f)):
            im = Image.open(f); im.resize((round(im.width * LOGO_SMALL_H / im.height), LOGO_SMALL_H), Image.LANCZOS).save(out, "WEBP", quality=90, method=6)
    f = os.path.join(base, "ehi-logo-320.webp"); out = os.path.join(base, "r", "ehi-logo-160.webp")
    if not os.path.exists(out):
        im = Image.open(f); im.resize((160, round(im.height * 160 / im.width)), Image.LANCZOS).save(out, "WEBP", quality=90, method=6)
LOGO_SMALL_H = 60
def logo_srcset(file, sizes):
    """Brand logos: a 60 px tall copy for phones and the 120 px original for larger and sharper screens."""
    small = f"/assets/img/r/{file}-h{LOGO_SMALL_H}.webp"
    if not os.path.exists(os.path.join(ROOT, small.lstrip("/"))): return ""
    full = f"/assets/img/{file}.webp"
    return f'srcset="{small} {round(_img_width(full) * LOGO_SMALL_H / 120)}w, {full} {_img_width(full)}w" sizes="{sizes}"'
def _img_width(src):
    if src not in _IMG_W:
        try:
            from PIL import Image
            _IMG_W[src] = Image.open(os.path.join(ROOT, src.lstrip("/"))).width
        except Exception:
            _IMG_W[src] = 0
    return _IMG_W[src]
DEFAULT_SIZES = "(max-width: 959px) 92vw, 560px"
def srcset_of(src):
    cands = [(_r_path(src, w), w) for w in IMG_WIDTHS if os.path.exists(os.path.join(ROOT, _r_path(src, w).lstrip("/")))]
    return ", ".join(f"{u} {w}w" for u, w in cands) + f", {src} {_img_width(src)}w" if cands else ""
def responsive_imgs(html):
    def fix(m):
        tag = m.group(0)
        if "srcset=" in tag: return tag
        s = re.search(r'src="(/assets/img/(?:work/|brands/)?[^"/]+\.webp)"', tag)
        if not s: return tag
        src = s.group(1)
        srcset = srcset_of(src)
        if not srcset: return tag
        extra = f' srcset="{srcset}"' + ("" if "sizes=" in tag else f' sizes="{DEFAULT_SIZES}"')
        return tag.replace(s.group(0), s.group(0) + extra, 1)
    return re.sub(r"<img\b[^>]*>", fix, html)

# the stylesheet is inlined into every page so the first paint never waits on a second request
CSS_INLINE = _min_css(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "css", "style.css")).read())
# cache-busting versions: change whenever the file content changes
ASSET_V = {k: hashlib.md5(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", f)).read().encode()).hexdigest()[:8]
           for k, f in (("js", "js/main.js"), ("css", "css/style.css"))}

SERVICE_OPTIONS = ["Heat pump installation", "Furnace installation or replacement", "AC installation or replacement", "Ductless mini-split",
                   "Tankless water heater", "Repair (furnace, AC or heat pump)", "Emergency, no heat or no cooling", "Maintenance / tune-up",
                   "Rebate eligibility check", "Commercial HVAC (office, retail, warehouse, multi-unit)", "Something else"]

SERVICE_PREFIXES = ("/services/", "/furnace/", "/ac/", "/heat-pump/", "/water-heater/")
def preselect_for(url):
    rules = [("/heat-pump-installation/", "Heat pump installation"), ("/furnace-repair/", "Repair (furnace, AC or heat pump)"), ("/ac-repair/", "Repair (furnace, AC or heat pump)"),("/services/emergency-hvac/", "Emergency, no heat or no cooling"), ("repair-maintenance", "Repair (furnace, AC or heat pump)"), ("/repair/", "Repair (furnace, AC or heat pump)"),
             ("/water-heater/", "Tankless water heater"), ("tankless-water-heater", "Tankless water heater"), ("ductless", "Ductless mini-split"), ("/heat-pump", "Heat pump installation"), ("/furnace/", "Furnace installation or replacement"), ("/ac/", "AC installation or replacement")]
    for k, v in rules:
        if k in url: return v
    return None

def form_block(b=None, compact=False, preselect=None):
    b = b or {}
    opts = "".join(f'<option{" selected" if o == preselect else ""}>{o}</option>' for o in SERVICE_OPTIONS)
    cls = "quote-form compact" if compact else "quote-form"
    return f'''<form class="{cls}" action="/api/quote.php" method="post" data-quote-form novalidate toolname="request_hvac_quote" tooldescription="Request a free, written HVAC quote or service call from EHI Heating And Cooling in Ontario: furnaces, heat pumps, air conditioners, ductless mini-splits, tankless water heaters, repairs and rebate checks. A person calls back, usually within a few business hours. The visitor reviews and submits the form.">
  <h2 class="form-h">{b.get("h3","Get your free guaranteed quote")}</h2>
  <p class="form-sub">{b.get("sub","We reply fast during business hours. No pressure, no spam.")}</p>
  <div class="f-row"><label>Name<input type="text" name="name" autocomplete="name" required toolparamdescription="Full name of the person requesting the quote"></label>
  <label>Phone<input type="tel" name="phone" autocomplete="tel" inputmode="tel" required toolparamdescription="Phone number we should call back, with area code"></label></div>
  <div class="f-row"><label>Email<input type="email" name="email" autocomplete="email" toolparamdescription="Email address (optional)"></label>
  <label>City<input type="text" name="city" autocomplete="address-level2" placeholder="e.g. Markham" toolparamdescription="Ontario city or town where the work is needed"{f' value="{esc(b["city"])}"' if b.get("city") else ""} required></label></div>
  <label>What do you need?<select name="service" toolparamdescription="Type of HVAC work needed; pick the closest option">{opts}</select></label>
  <label>Tell us a bit more (optional)<textarea name="message" rows="3" toolparamdescription="Optional details: equipment age, home size, symptoms, rebate questions" placeholder="e.g. 15-year-old furnace, 2,000 sq ft, want to look at a heat pump and the rebate"></textarea></label>
  <input type="text" name="company" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true" toolparamdescription="Spam trap. Always leave this empty.">
  <input type="hidden" name="page" value="">
  <button class="btn btn-primary btn-block" type="submit">{b.get("button","Request My Free Quote")}{icon("arrow")}</button>
  <p class="form-note">Or call <a href="tel:{PHONE_TEL}">{PHONE}</a>. By submitting you agree to our <a href="/privacy-policy/">privacy policy</a>.</p>
  <p class="form-ok" hidden role="status">Thanks, we got it. We'll be in touch shortly.</p>
  <p class="form-err" hidden role="alert"></p>
</form>'''

HEAT_SOURCES = ["Electric baseboards", "Electric furnace", "Natural gas furnace or boiler", "Oil furnace or boiler", "Propane furnace or boiler", "Wood", "Not sure"]
HOME_SIZES = ["Under 1,000 sq ft", "1,000 to 1,500 sq ft", "1,500 to 2,000 sq ft", "2,000 to 2,500 sq ft", "2,500 to 3,500 sq ft", "Over 3,500 sq ft", "Not sure"]
def rebate_form(where, compact=False, h="Check Your Heat Pump Rebate Eligibility", button="Check My Rebate Eligibility"):
    """Short rebate lead form: name, phone, postal code, current heating and home size. Same handler and thank-you flow as the quote form;
    data-form-location tells GA4 which rebate form the lead came from."""
    sel = lambda name, opts, desc: (f'<select name="{name}" required toolparamdescription="{desc}"><option value="">Choose one</option>' + "".join(f"<option>{o}</option>" for o in opts) + "</select>")
    cls = "quote-form rebate-form compact" if compact else "quote-form rebate-form"
    return f'''<form class="{cls}" action="/api/quote.php" method="post" data-quote-form data-form-location="{where}" novalidate toolname="check_heat_pump_rebate" tooldescription="Ask EHI Heating And Cooling, an Ontario HVAC contractor, to check which heat pump rebates a home may qualify for and quote the installation. Not a government application.">
  <h2 class="form-h">{h}</h2>
  <p class="form-sub">Takes 30 seconds. We call you back with your likely rebate tier and a sizing visit time.</p>
  <div class="f-row"><label>Name<input type="text" name="name" autocomplete="name" required toolparamdescription="Full name of the homeowner"></label>
  <label>Phone<input type="tel" name="phone" autocomplete="tel" inputmode="tel" required toolparamdescription="Phone number we should call back, with area code"></label></div>
  <div class="f-row"><label>Postal code<input type="text" name="postal_code" autocomplete="postal-code" maxlength="7" placeholder="e.g. L4A 3Y6" required toolparamdescription="Ontario postal code of the home"></label>
  <label>Current heating{sel("heating_source", HEAT_SOURCES, "How the home is heated today")}</label></div>
  <label>Approximate home size{sel("home_size", HOME_SIZES, "Approximate finished floor area of the home")}</label>
  <input type="hidden" name="service" value="Rebate eligibility check">
  <input type="text" name="company" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true" toolparamdescription="Spam trap. Always leave this empty.">
  <input type="hidden" name="page" value="">
  <button class="btn btn-primary btn-block" type="submit">{button}{icon("arrow")}</button>
  <p class="form-note">Or call <a href="tel:{PHONE_TEL}">{PHONE}</a>. We are an HVAC contractor, not a government agency. By submitting you agree to our <a href="/privacy-policy/">privacy policy</a>.</p>
  <p class="form-ok" hidden role="status">Thanks, we got it. We'll be in touch shortly.</p>
  <p class="form-err" hidden role="alert"></p>
</form>'''

# ---------------------------------------------------------------- page
def photo_hero(page):
    pts = "".join(f'<li>{icon("check")}{p}</li>' for p in page.get("hero_points", []))
    rating = GBP_RATING[0] if GBP_RATING else ""
    badge = (f'<a class="hh-badge" href="{GBP_REVIEWS_URL}" target="_blank" rel="noopener">{google_g()}'
             f'<span><strong>{rating}</strong><span class="stars" aria-hidden="true">{icon("star")*5}</span><small>Google rating</small></span></a>') if rating else ""
    return f'''<section class="hero home-hero">
  <div class="wrap hh-grid">
    <div class="hero-copy">
      <h1 class="kicker">{page.get("kicker","")}</h1>
      <p class="hh-title"><span class="l1">{page["h1_line1"]}</span> <span class="l2">{page["h1_line2"]}</span></p>
      <p class="sub">{page["intro"]}</p>
      <div class="btn-group"><a class="btn btn-call big" href="tel:{PHONE_TEL}">{icon("phone")}Call Today: {PHONE}</a><a class="btn btn-primary big" href="/contact/">Get a Free Quote{icon("arrow")}</a></div>
      <ul class="hero-points two">{pts}</ul>
    </div>
    <div class="hh-visual">
      <picture><source media="(max-width:767px)" srcset="/assets/img/r/ehi-team-mobile-400.webp 400w, /assets/img/r/ehi-team-mobile-600.webp 600w, /assets/img/ehi-team-mobile.webp 900w" sizes="calc(100vw - 32px)"><img class="hh-photo" sizes="(max-width: 1279px) 55vw, 700px" src="{page["hero_photo"]}" alt="{esc(page.get("hero_photo_alt","The EHI Heating And Cooling team"))}" width="1800" height="982" fetchpriority="low"></picture>
      {badge}
    </div>
  </div>
</section>'''

def hero(page):
    if page.get("hero_photo"): return photo_hero(page)
    pts = "".join(f'<li>{icon("check")}{p}</li>' for p in page.get("hero_points", []))
    eyebrow = f'<p class="eyebrow">{page["eyebrow"]}</p>' if page.get("eyebrow") else ""
    for b in ("midea", "lennox", "rinnai", "kepler", "goodman"):
        if page["url"].startswith(f"/brands/{b}") and os.path.exists(os.path.join(ROOT, "assets", "img", f"{b}.webp")):
            eyebrow = f'<img class="hero-brand" src="/assets/img/{b}.webp" alt="{b.title()} logo" width="180" height="60">' + eyebrow
    is_service = (page["url"].startswith(SERVICE_PREFIXES) and page["url"] != "/services/") or bool(page.get("city_service"))
    use_form = page.get("hero_form", is_service)
    right = form_block({"h3": page.get("form_h3", "Get your free guaranteed quote"), "sub": page.get("form_sub", "Same-day reply in most cases. No pressure, no spam."),
                        "city": CITY_BY_SLUG[page["city_service"]]["name"] if page.get("city_service") else None}, compact=True, preselect=preselect_for(page["url"])) if use_form else img_frame(page.get("hero_image", "Hero photo"), "4/3", "hero-img", src=page.get("hero_img"), fit=page.get("hero_img_fit", "contain"), credit=page.get("hero_img_credit"), eager=True, pos=page.get("hero_img_pos", "50% 55%"))
    cls = page.get("hero_cls", "svc-hero" if is_service else ("page-hero" if page["url"] != "/" else ""))
    if page.get("hero_rebate_form"): right = rebate_form("rebate_hero_form", compact=True)
    if page.get("hero_mid"): cls += " hero-mid"      # image centred against the copy instead of pinned to the top
    if page.get("hero_center"): cls += " hero-center"; right = ""      # centred copy, no image or form beside it
    return f'''<section class="hero {cls}"><div class="wrap hero-grid">
  <div class="hero-copy">{eyebrow}<h1>{page["h1"]}</h1>{f'<p class="tagline">{page["tagline"]}</p>' if page.get("tagline") else ""}{hero_reviews(page)}{page["intro"]}
    {f'<ul class="hero-points">{pts}</ul>' if pts else ""}{cta_buttons(page.get("cta_primary","Get a Free Quote"), href=page.get("cta_href", "/contact/"))}
    <p class="hero-trust">{icon("star")} Voted Best Company 2019 to 2021 · Authorized Midea, Lennox, Kepler, Goodman &amp; Rinnai dealer · 20+ years</p>
  </div>
  {f'<div class="hero-side">{right}</div>' if right else ""}
</div></section>'''

def _review_date(d):
    """'August 2026' -> '2026-08'; '2025' -> '2025'; anything else -> None."""
    if not d: return None
    m = re.match(r"^(?:([A-Za-z]+) )?(\d{4})$", d.strip())
    if not m: return None
    months = ["january","february","march","april","may","june","july","august","september","october","november","december"]
    if m.group(1) and m.group(1).lower() in months: return f"{m.group(2)}-{months.index(m.group(1).lower())+1:02d}"
    return m.group(2)

VARIANT_TYPES = {"problems": 0, "cards": 1, "checklist": 2, "steps": 0, "table": 1, "money": 2, "why": 1, "faq": 2, "split": 0, "linkgrid": 1}
def page_seed(url):
    return sum((i + 1) * ord(c) for i, c in enumerate(url))

DARK = {"problems": {2}, "checklist": {2}, "steps": {2}, "money": {1}, "why": {0, 2}, "cta": {0, 1, 2}}

def pick_variant(btype, page, prev_dark):
    if page["url"] == "/" or btype not in VARIANT_TYPES or page.get("no_variants"):
        return 0
    v = (page_seed(page["url"]) + VARIANT_TYPES[btype] * 7 + len(btype)) % 3
    if prev_dark:
        for k in range(3):
            cand = (v + k) % 3
            if cand not in DARK.get(btype, set()):
                return cand
    return v

def with_variant(html_out, btype, page, prev_dark=False):
    """Tag a section with v0/v1/v2 so pages mix section designs. Homepage stays v0. Never stacks two dark bands."""
    if btype == "cta":
        if prev_dark:
            return html_out.replace('class="sec cta-band"', 'class="sec cta-band cta-light"', 1), False
        return html_out, True
    v = pick_variant(btype, page, prev_dark)
    return html_out.replace('class="sec ', f'class="sec v{v} ', 1), (v in DARK.get(btype, set()))

def render_fixed(page):
    """Pages outside the sitemap (thank-you, 404): dated with the build day."""
    return render(page).replace(LASTMOD_ISO, TODAY).replace(LASTMOD_HUMAN, datetime.date.fromisoformat(TODAY).strftime("%B %d, %Y").replace(" 0", " "))

def render(page):
    url = page["url"]
    canonical = SITE + url
    crumbs_html, crumbs_ld = breadcrumbs(url)
    article = page.get("layout") == "article"
    if article:
        texts = [b for b in page.get("blocks", []) if b["type"] == "text"]
        toc = ""
        if page.get("guide"):
            heads = [(re.sub(r"[^a-z0-9]+", "-", re.sub("<[^>]+>", "", b["h2"]).lower()).strip("-"), b["h2"]) for b in texts if b.get("h2")]
            toc = '<nav class="toc" aria-label="In this guide"><p class="toc-h">In this guide</p><ol>' + "".join(f'<li><a href="#{i}">{h}</a></li>' for i, h in heads) + '</ol></nav>' if heads else ""
        sections = "".join((f'<h2 id="{re.sub(r"[^a-z0-9]+", "-", re.sub("<[^>]+>", "", b["h2"]).lower()).strip("-")}">{b["h2"]}</h2>' if b.get("h2") else "") + b["html"]
                           + (infographic_html(page) if page.get("infographic") and i == page["infographic"]["after"] else "") for i, b in enumerate(texts))
        reviewer = (f'<aside class="reviewer-box"><img src="/assets/img/favicon-192.png" alt="" aria-hidden="true" width="56" height="56" loading="lazy">'
                    f'<div><p class="rb-h">Reviewed by Dustin, owner of {esc(BRAND)}</p><p>Dustin owns {esc(BRAND)}, the licensed HVAC contractor in '
                    f'Whitchurch-Stouffville behind this site, serving Ontario homes for more than 20 years. He reviews our guides against the work our '
                    f'crews do every day, and explains rebates and savings in our <a href="/heat-pump-rebates/">rebate videos</a>. '
                    f'<a href="/about-ehi/">More about our team</a>.</p></div></aside>') if page.get("guide") and page.get("reviewed", True) else ""
        tail = reviewer + (f'<div class="guide-cta"><h2>{page.get("cta_h2", "Want a quote from us?")}</h2><p>{page.get("cta_text", "Free, written and guaranteed, with your rebate estimate. No pressure.")}</p>{cta_buttons()}</div>') if page.get("guide") else ""
        body = (f'<article class="legal{" guide" if page.get("guide") else ""}"><div class="wrap narrow"><header class="legal-head"><h1>{page["h1"]}</h1>'
                f'<p class="legal-meta">{page.get("meta_line", "Last updated " + datetime.date.today().strftime("%B %Y"))}</p>{featured_img(page) if page.get("featured") else ""}{page["intro"]}</header>{toc}'
                + sections + tail + '</div></article>')
        blocks = []
    elif page.get("banner"):
        body = (f'<section class="banner-hero"><div class="wrap"><h1>{page["h1"]}</h1><p>{page["intro"]}</p>'
                f'{cta_buttons(page.get("cta_primary","Get a Free Quote"))}</div></section>')
        blocks = list(page.get("blocks", []))
    elif page.get("city"):
        body = city_hero(page)
        blocks = list(page.get("blocks", []))
    else:
        body = page.get("custom_hero") or (hero(page) if page.get("h1") else "")
        blocks = list(page.get("blocks", []))
    has_brand_grid = any(b.get("type") == "brands" for b in page.get("blocks", []))
    strip = "" if page.get("no_partners") or not page.get("h1") or article or has_brand_grid or page.get("banner") else partners_strip()
    if strip and blocks and blocks[0].get("type") == "promo":
        body += render_block(blocks.pop(0), page)
    body += jump_nav(page) + strip
    prev_dark = False
    gal = service_gallery(page["url"]) if not page.get("no_gallery") else ""
    mid = len(blocks) // 2
    for i, b in enumerate(blocks):
        if gal and i == mid:
            body += gal; prev_dark = False
        html_b = (city_block(b, page) if (page.get("city") or page.get("city_service")) else None) or render_block(b, page)
        out, prev_dark = with_variant(html_b, b["type"], page, prev_dark)
        body += out
    linked = set()
    if page.get("city_service"):
        cl, linked = city_cluster(page); body += cl
        body += reviews_block({"city": page["city_service"]})
        body += city_map_block(page["city_service"])
        body += nearby_block({"city": page["city_service"], "nearby_h2": f"More HVAC help in {esc(CITY_BY_SLUG[page['city_service']]['name'])} and nearby"})
    if page["url"].startswith(SERVICE_PREFIXES) and page["url"] != "/services/" and not page.get("no_gbp"):
        body += gbp_block({"h2": "Serving Ontario from our Stouffville office", "lead": "Find us on Google, get directions, or check our hours. Our crews travel to your home or business across the province."})
    if page.get("city"):
        body += city_local_links(page)
        if not any(b["type"] in ("reviews", "g_reviews", "testimonials") for b in page.get("blocks", [])):
            body += reviews_block(page)
        if not any(b["type"] == "gbp" for b in page.get("blocks", [])):
            body += city_map_block(page["city"])
        body += nearby_block(page)
    if page["url"] in HUB_PAGES:
        hb, more = product_city_hub(page); body += hb; linked |= more
    if page["url"].startswith("/brands/"):
        bf, more = brand_family(page); body += bf; linked |= more
    if page.get("faqs"):
        body += with_variant(faq_block(page["faqs"], page.get("faq_h2", "Frequently asked questions")), "faq", page)[0]
    rel = []
    for u in page.get("related", []):
        u = retarget_url(page, u).split("#")[0]
        if u not in linked and u != page["url"] and u not in rel: rel.append(u)
    body += related_block(rel)      # retargeted to the city's own pages; no card for a page the sections above already link
    if page.get("city") or page.get("city_service") or page.get("show_updated"):
        body += f'<p class="wrap updated">Page reviewed and updated {(datetime.date.fromisoformat(page["updated"]).strftime("%B %d, %Y").replace(" 0", " ") if page.get("updated") else LASTMOD_HUMAN)}. Prices, rebates and program terms are checked at each update.</p>'

    body = retarget_links(page, body)
    _crumbs_ld = crumbs_ld
    crumbs_top = crumbs_html
    m = re.search(r'<section class="(?:hero [^"]*|banner-hero)"[^>]*>', body) if crumbs_html else None
    if m:
        body = body[:m.end()] + crumbs_html.replace('class="crumbs"', 'class="crumbs in-hero"', 1) + body[m.end():]
        crumbs_top = ""
    og_url, og_wh = og_image(page)
    og_dims = (f'\n<meta property="og:image:width" content="{og_wh[0]}">\n<meta property="og:image:height" content="{og_wh[1]}">\n<meta property="og:image:alt" content="{esc(page["featured"][1])}">') if og_wh else ""
    graph = SCHEMA.graph(page, canonical, _crumbs_ld)
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)

    # desktop: the home hero photo is the largest paint, so fetch it early; phones show the headline first and skip this
    hero_preload = (f'\n<link rel="preload" as="image" href="{page["hero_photo"]}" imagesrcset="{srcset_of(page["hero_photo"])}" imagesizes="(max-width: 1279px) 55vw, 700px" media="(min-width: 768px)" fetchpriority="high">'
                    if page.get("hero_photo") else "")
    if page.get("featured") and page.get("layout") == "article" and featured_crops(page):
        _c = featured_crops(page)
        hero_preload += (f'\n<link rel="preload" as="image" href="{_c[min(1, len(_c) - 1)][0]}" imagesrcset="{", ".join(f"{u} {w}w" for u, w in _c)}" '
                         f'imagesizes="{FEATURED_SIZES}" fetchpriority="high">')
    return local_phone(page, responsive_imgs(f'''<!DOCTYPE html>
<html lang="en-CA">
<head>
<meta charset="utf-8">
{GTAG}
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(page["title"])}</title>
<meta name="description" content="{esc(page["description"])}">
<link rel="canonical" href="{canonical}">
<meta name="robots" content="{page.get("robots","index, follow, max-image-preview:large")}">
<meta property="og:type" content="{"article" if page.get("guide") else "website"}">
<meta property="og:site_name" content="{esc(SITE_NAME)}">
<meta property="og:title" content="{esc(page["title"])}">
<meta property="og:description" content="{esc(page["description"])}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{og_url}">{og_dims}
<meta property="og:locale" content="en_CA">
<meta name="twitter:card" content="summary_large_image">
<meta name="geo.region" content="CA-ON">
<meta name="geo.placename" content="Ontario">
<meta name="theme-color" content="#0B5FA8">
<link rel="icon" href="/assets/img/favicon-48.png" type="image/png" sizes="48x48">
<link rel="icon" href="/assets/img/favicon-192.png" type="image/png" sizes="192x192">
<link rel="apple-touch-icon" href="/assets/img/apple-touch-icon-180.png" sizes="180x180">
<link rel="preload" href="/assets/fonts/inter-latin.woff2" as="font" type="font/woff2" crossorigin>{hero_preload}
<style>{CSS_INLINE}</style>
<script type="application/ld+json">{ld}</script>
</head>
<body class="{page.get("body_cls","")}">
{header()}
{crumbs_top}
<main id="main">
{body}
</main>
{footer(show_cta=not (page.get('layout') == 'article' or page.get('no_final_cta')))}
</body>
</html>'''))


# ---------------------------------------------------------------- city landing pages (/city-slug/)
def _load_data(name, file):
    spec = _ilu.spec_from_file_location(name, os.path.join(ROOT, "data", file)); m = _ilu.module_from_spec(spec); spec.loader.exec_module(m)
    return m
_cities_mod = _load_data("ehi_cities", "cities.py")
CITIES, CITY_BY_SLUG = _cities_mod.CITIES, _cities_mod.CITY_BY_SLUG
CITY_URLS = {f"/{c['slug']}/": c for c in CITIES}
_cp = _load_data("ehi_city_photos", "city_photos.py")
PRICING = _load_data("ehi_pricing", "pricing.py")
CLIMATE = _load_data("ehi_climate", "climate.py").CLIMATE
REBATE_CITIES = {"toronto", "markham", "richmond-hill", "vaughan", "ottawa", "barrie", "sudbury", "north-bay", "kingston", "london", "windsor", "thunder-bay"}
REBATE_URL = "/ontario-heat-pump-rebate-2027/"
CITY_PHOTOS = dict(_cp.NEW)
CITY_PHOTOS.update(_cp.DRIVE)
CITY_DRIVE = set(_cp.DRIVE)
for _k, (_cat, _alt) in GALLERY_PHOTOS.items():
    CITY_PHOTOS.setdefault(_k, (_cp.OLD_KIND.get(_cat, "sys"), _alt))
CITY_NEW = set(_cp.NEW)
CITY_PAGES = set()          # city urls that have a content file (filled in main)
SEARCH_AREAS = _load_data("ehi_search_aliases", "search_aliases.py").SERVED
ALL_PAGES = []              # every loaded page dict (filled in main)
HERO_SLOTS = {"A": ["out", "in", "any"], "B": ["out"], "C": ["out", "in", "in"], "D": ["out", "in", "sys", "in"], "E": ["out"], "F": []}
MOSAIC_KINDS = ["out", "in", "sys", "in", "out", "detail"]

def write_image_slots(pages):
    """image-slots.csv: every image slot on the city heat pump and furnace pages, the photo to take, and the stand-in shown now."""
    import csv
    rows = [(pg["url"], re.sub("<[^>]+>", "", b.get("h2", "")), b["shot"], (b["_imgs"][0] + ".webp") if b.get("_imgs") else b.get("image_src", "").replace("/assets/img/", ""))
            for pg in pages if pg.get("heating") for b in pg.get("blocks", []) if b.get("shot")]
    with open(os.path.join(ROOT, "image-slots.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(["Page", "Section", "Photo to take", "Stand-in photo now (assets/img/work/ unless a folder is shown)"]); w.writerows(rows)

def allocate_city_photos(pages):
    """Give every city page its own photo set. Batches are allocated in order, so adding a new batch never
    changes photos on pages that are already published. Within a batch: heroes first (never a hero another
    city already uses while unused ones remain, never a hero a neighbouring city uses), then section photos
    least-used first (new photos before older ones). Nothing repeats within a page."""
    import zlib
    have = [k for k in CITY_PHOTOS if os.path.exists(os.path.join(ROOT, "assets", "img", "work", k + ".webp"))]
    usage = {k: 0 for k in have}
    hero_count = {k: 0 for k in have}
    hero_by_url = {}
    neighbours = {}
    for c in CITIES:
        u = f"/{c['slug']}/"
        neighbours.setdefault(u, set()).update(f"/{n}/" for n in c["nearby"])
        for n in c["nearby"]: neighbours.setdefault(f"/{n}/", set()).add(u)
    def pick(url, kind, taken, hero=False, keys=None, drive=False):
        src = have if drive else [k for k in have if k not in CITY_DRIVE]       # Drive photos only on the heating pages
        pool = [k for k in (keys or []) if k in usage and k not in taken] or [k for k in src if k not in taken and (kind == "any" or CITY_PHOTOS[k][0] == kind)]
        if not pool: pool = [k for k in src if k not in taken]
        if hero:
            near = {k for n in neighbours.get(url, ()) for k in hero_by_url.get(n, [])}
            pool = [k for k in pool if k not in near] or pool
            pool.sort(key=lambda k: (hero_count[k], usage[k], k not in CITY_NEW, zlib.crc32((url + k).encode())))
        else:
            pool.sort(key=lambda k: (usage[k], k not in CITY_DRIVE, k not in CITY_NEW, zlib.crc32((url + k).encode())))
        k = pool[0]; usage[k] += 1; taken.add(k)
        if hero: hero_count[k] += 1; hero_by_url.setdefault(url, []).append(k)
        return k
    city_pages = [pg for pg in pages if pg.get("city")]
    def sections(pg):
        taken = set()
        for b in pg.get("blocks", []):
            if b.get("photo"): b["_imgs"] = [pick(pg["url"], b["photo"], taken, keys=b.get("photo_keys"), drive=bool(pg.get("heating")))]
    for pg in [x for x in pages if x.get("city_service") and not x.get("heating")]:   # city-service pages: section photos only, least-used first
        sections(pg)
    for batch in sorted({CITY_BY_SLUG[pg["city"]].get("batch", 1) for pg in city_pages}):
        group = [pg for pg in city_pages if CITY_BY_SLUG[pg["city"]].get("batch", 1) == batch]
        taken_by = {pg["url"]: set() for pg in group}
        for pg in group:                          # pass 1: heroes
            pg["_hero_imgs"] = [pick(pg["url"], kind, taken_by[pg["url"]], hero=True) for kind in HERO_SLOTS[pg["layout"]]]
        for pg in group:                          # pass 2: section photos
            for b in pg.get("blocks", []):
                if b["type"] == "mosaic":
                    b["_imgs"] = [pick(pg["url"], k, taken_by[pg["url"]]) for k in MOSAIC_KINDS[:b.get("count", 5)]]
                elif b.get("photo"):
                    b["_imgs"] = [pick(pg["url"], b["photo"], taken_by[pg["url"]])]
    for pg in [x for x in pages if x.get("heating")]:      # city heat pump and furnace pages last, so they never move a published page's photos
        sections(pg)
    return usage

def city_img(k, cls="", eager=False):
    alt = esc(CITY_PHOTOS[k][1])
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    return f'<figure class="ci {cls}"><img src="/assets/img/work/{k}.webp" alt="{alt}" {load} decoding="async" sizes="(max-width: 760px) 50vw, 420px"></figure>'

def city_hero(page):
    c = CITY_BY_SLUG[page["city"]]; L = page["layout"]; imgs = page.get("_hero_imgs", [])
    pts = "".join(f'<li>{icon("check")}<span>{p}</span></li>' for p in page.get("hero_points", []))
    eyebrow = f'<p class="ch-pin">{icon("pin")}<span>{esc(page.get("eyebrow", c["name"] + " · " + c["region"]))}</span></p>'
    tagline = f'<p class="tagline">{page["tagline"]}</p>' if page.get("tagline") else ""
    copy = f'{eyebrow}<h1>{page["h1"]}</h1>{tagline}{hero_reviews(page)}{page["intro"]}'
    btns = cta_buttons(page.get("cta_primary", "Get a Free Quote"))
    form = form_block({"h3": page.get("form_h3", f"Get your free {c['name']} HVAC quote"), "sub": "Same-day reply in most cases. No pressure, no spam.", "city": c["name"]}, compact=True)
    trust = f'<p class="hero-trust">{icon("star")} Voted Best Company 2019 to 2021 · Authorized Midea, Lennox, Kepler, Goodman &amp; Rinnai dealer · 20+ years</p>'
    if L == "A":
        strip = "".join(city_img(k, "ch-strip-img", eager=(i == 0)) for i, k in enumerate(imgs))
        return (f'<section class="hero city-hero ch-a"><div class="wrap ch-grid"><div class="hero-copy">{copy}<ul class="hero-points">{pts}</ul>{trust}</div>'
                f'<div class="hero-side">{form}</div></div><div class="wrap"><div class="ch-strip">{strip}</div></div></section>')
    if L == "B":
        bg = f'<img class="ch-bg" src="/assets/img/work/{imgs[0]}.webp" alt="{esc(CITY_PHOTOS[imgs[0]][1])}" fetchpriority="high" sizes="100vw">' if imgs else ""
        return (f'<section class="hero city-hero ch-b">{bg}<div class="wrap ch-grid"><div class="hero-copy">{copy}<ul class="hero-points">{pts}</ul>{btns}</div>'
                f'<div class="hero-side">{form}</div></div></section>')
    if L == "C":
        mos = "".join(city_img(k, f"m{i}", eager=(i == 0)) for i, k in enumerate(imgs))
        stats = "".join(f'<li><strong>{v}</strong><span>{l}</span></li>' for v, l in page.get("hero_stats", []))
        return (f'<section class="hero city-hero ch-c"><div class="wrap ch-grid"><div class="hero-copy">{copy}<ul class="hero-points">{pts}</ul>{btns}'
                + (f'<ul class="ch-stats">{stats}</ul>' if stats else "") + f'</div><div class="ch-mosaic">{mos}</div></div></section>')
    if L == "D":
        tiles = "".join(city_img(k, "ch-tile", eager=(i < 2)) for i, k in enumerate(imgs))
        chips = "".join(f'<li>{icon("check")}{p}</li>' for p in page.get("hero_points", []))
        return (f'<section class="hero city-hero ch-d"><div class="wrap narrow ch-center">{copy}{btns}<ul class="ch-chips">{chips}</ul></div>'
                f'<div class="wrap"><div class="ch-tiles">{tiles}</div></div></section>')
    if L == "E":
        card = city_img(imgs[0], "ch-card", eager=True) if imgs else ""
        label = f'<span class="ch-card-label">{icon("pin")}Serving {esc(c["name"])} and area</span>'
        return (f'<section class="hero city-hero ch-e"><div class="wrap ch-grid"><div class="hero-copy">{copy}<ul class="hero-points">{pts}</ul>{btns}{trust}</div>'
                f'<div class="ch-card-wrap">{card}{label}</div></div></section>')
    # F: navy, form on the right, local facts bar underneath
    facts = page.get("hero_stats") or []
    bar = "".join(f'<li><span>{l}</span><strong>{v}</strong></li>' for v, l in facts)
    return (f'<section class="hero city-hero ch-f"><div class="wrap ch-grid"><div class="hero-copy">{copy}<ul class="hero-points">{pts}</ul>{trust}</div>'
            f'<div class="hero-side">{form}</div></div>' + (f'<div class="wrap"><ul class="ch-factbar">{bar}</ul></div>' if bar else "") + '</section>')

SVC_ICON = {"/furnace/": "furnace", "/furnace/repair-maintenance/": "wrench", "/ac/": "snow", "/ac/repair-maintenance/": "wrench", "/heat-pump/": "heatpump",
            "/heat-pump/cold-climate/": "heatpump", "/heat-pump/hybrid-furnace-systems/": "flame", "/ac/ductless-mini-split/": "ductless",
            "/ac/multi-zone-ductless-system/": "multizone", "/water-heater/": "tankless", "/services/emergency-hvac/": "alert",
            "/services/hvac-repair-maintenance/": "wrench", "/services/hvac-installation-replacement/": "install", 
            "/heat-pump-rebates/": "rebate", "/financing/": "dollar",
            "/furnace/high-efficiency/": "flame", "/heat-pump/central/": "heatpump"}

def rebate_local(c, page):
    """Local section on the 2027 rebates: the city's Building Code design temperature and heating load, its utilities and how
    homes there are usually heated. Every figure is the city's own, so no two cities read the same."""
    import zlib
    s, n = c["slug"], c["name"]; d = CLIMATE.get(s); V = lambda k, *o: o[zlib.crc32((page["url"] + k).encode()) % len(o)]
    N = n + "'" if n.endswith("s") else n + "'s"
    offgas = "propane" in c["housing"] or "oil" in c["housing"]
    hi, lo = "about $1,250 per ton of heat pump, up to $7,500", "about $500 per ton, up to $2,000"
    fuel = (V("f", f"Plenty of homes around {n} still heat with oil, propane or electricity. Those sit in Ontario's higher tier, {hi}; natural gas homes get {lo}.",
                   f"Around {n}, a lot of houses run on oil, propane or electric heat, and that puts them in Ontario's higher tier: {hi}. Gas-heated homes get {lo}.")
            if offgas else
            V("f", f"Most {n} homes heat with natural gas from {c['gas']}, Ontario's lower tier: {lo}. Homes on electric, oil or propane heat get {hi}.",
                   f"Natural gas from {c['gas']} heats most houses in {n}, and gas homes are Ontario's lower tier at {lo}. Electric, oil and propane homes get {hi}.",
                   f"If your {n} home is on {c['gas']} natural gas, Ontario pays {lo}. On electric, oil or propane heat it is {hi}."))
    fed = V("fd", "Federal National Heat Pump Rebate: $2,000, or up to $10,000 if your after-tax household income is at or below the Ontario median for your household size ($92,884 for two people). Applications are expected to open in early 2027 and are not open yet.",
                  "On top of that, the federal National Heat Pump Rebate is expected to open in early 2027 (not open yet): $2,000, or up to $10,000 for households under the Ontario income cut-off, for example $46,981 after tax for one person.")
    clim = ""
    if d:
        pct = round((d["hdd"] / CLIMATE["toronto"]["hdd"] - 1) * 100)
        load = (f"about {pct}% more heating than downtown Toronto" if pct >= 5 else f"about {-pct}% less heating than downtown Toronto" if pct <= -5 else "about the same heating as downtown Toronto")
        clim = V("c", f"{N} January design temperature is {d['dt']}°C, and a winter here takes {load} ({d['hdd']:,} degree days). The federal program backs systems that can heat the whole home, so we size from a heat-loss calculation at {d['dt']}°C, not from the old furnace's label.",
                      f"We size for {d['dt']}°C, the Building Code design temperature for {n}, where a winter needs {load} ({d['hdd']:,} degree days). The federal rebate is aimed at systems that heat the whole home, which only works if the size is right.")
    gasnote = (V("g", " If you heat with gas, we compare running costs first: the Government of Canada notes a heat pump may not lower bills in every gas-heated home.",
                      " On gas, a heat pump does not always lower the bill, as the Government of Canada itself points out, so we show you the numbers before you decide.") if not offgas
               else " For oil and propane homes the savings case is usually strongest; the Government of Canada puts average savings above $1,400 a year for these fuels and electric heat.")
    util = (V("u", f"Electricity in {n} comes from {c['utility']}. Bring a winter hydro and fuel bill to the visit and we estimate your running costs.{gasnote}",
                   f"{c['utility']} supplies power in {n}. Share a January hydro and fuel bill and we work out what the heat pump would cost to run.{gasnote}")
            if c.get("utility") else
            V("u", f"Bring a winter hydro and fuel bill from your {n} home to the visit and we estimate your running costs.{gasnote}",
                   f"Share a January hydro and fuel bill and we work out what a heat pump would cost to run in your {n} home.{gasnote}"))
    if page.get("heating"):      # city heat pump pages already give the Ontario and federal figures and the pre-approval rule above
        bullets = [fuel, clim, util]
    else:
      bullets = [fuel, fed, clim, util,
               V("p", "Want Ontario's rebate as well? Its pre-approval has to be in place before we install. Federal eligibility can start from installs on or after November 1, 2026, subject to approval once the portal opens.",
                      "Planning to claim both? File Ontario's pre-approval before install day. Installs from November 1, 2026 may still count for the federal rebate once applications open, subject to approval.")]
    items = "".join(f'<li>{icon("check")}<span>{x}</span></li>' for x in bullets if x)
    h = V("h", f"2027 heat pump rebates for {n} homes", f"Federal and Ontario heat pump rebates in {n}", f"The new federal heat pump rebate in {n}")
    ld = V("l", f"What the new federal rebate and Ontario's Home Renovation Savings Program mean for a house in {n}.", f"How the 2027 federal rebate and Ontario's program apply to {n} homes, using local numbers.")
    return (f'<section class="sec rebate-local-sec"><div class="wrap narrow"><h2>{h}</h2><p class="lead">{ld}</p><ul class="checklist">{items}</ul>'
            f'<div class="btn-group"><a class="btn btn-primary" href="{REBATE_URL}#check">Check Your Heat Pump Rebate Eligibility{icon("arrow")}</a>'
            f'<a class="btn btn-secondary" href="{REBATE_URL}">Read the 2027 rebate guide</a></div>'
            f'<p class="note">Rebate rules, amounts and combining are set by each program and can change. We are an HVAC contractor, not a government agency.</p></div></section>')

def city_block(b, page):
    t = b["type"]; c = CITY_BY_SLUG[page.get("city") or page["city_service"]]
    if t == "rebate_local":
        return rebate_local(c, page)
    if t == "gbp":
        return city_map_block(page.get("city") or page["city_service"])
    if t == "cost_guide":
        keys = b.get("keys", ["furnace_repair", "ac_repair", "furnace_install", "ac_install", "heat_pump_ducted", "ductless_single", "tankless_install"])
        rows = "".join(f'<tr><td><strong>{PRICING.LABELS[k][0]}</strong><br><small>{PRICING.LABELS[k][1]}</small></td><td class="num">{PRICING.price_cell(k)}</td></tr>' for k in keys)
        note = b.get("note", f"Installed pricing depends on size and installation requirements, and every job gets a written, guaranteed quote. Qualifying cold-climate heat pumps can bring back up to $7,500 through the Home Renovation Savings Program in homes heated by electricity, oil or propane (gas-heated homes get a smaller amount). A separate federal rebate of $2,000, or up to $10,000 for income-qualified households, is expected to open for applications in early 2027. Financing runs 0% for 3, 6 or 9 months on approved credit.")
        return (f'<section class="sec table-sec cost-guide"><div class="wrap narrow">{h2(b)}{lead(b)}<div class="table-wrap"><table><thead><tr><th>Service</th><th>Typical price in {esc(c["name"])}</th></tr></thead><tbody>{rows}</tbody></table></div>'
                f'<p class="note">{note}</p></div></section>')
    if t == "equipment":
        groups = b.get("groups", ["heat_pumps", "furnaces"])
        titles = {"furnaces": "Gas furnaces", "heat_pumps": "Heat pumps and ductless", "water_heaters": "Tankless water heaters"}
        cards = ""
        for g in groups:
            for model, kind, specs, warr in PRICING.EQUIPMENT[g]:
                img = PRICING.EQUIPMENT_IMG.get(model)
                pic = (f'<span class="eq-pic"><img src="/assets/img/brands/{img}.webp" alt="{esc(model)} {esc(kind.lower())}" loading="lazy" decoding="async" sizes="72px"></span>'
                       if img and os.path.exists(os.path.join(ROOT, "assets", "img", "brands", img + ".webp"))
                       else f'<span class="eq-pic eq-pic-ic">{icon({"furnaces": "furnace", "heat_pumps": "heatpump", "water_heaters": "tankless"}[g])}</span>')
                cards += (f'<article class="eq-card"><div class="eq-top">{pic}<div class="eq-name"><span class="eq-kind">{esc(kind)}</span><h3>{esc(model)}</h3></div></div>'
                          f'<p class="eq-specs">{esc(specs)}</p><p class="eq-warr">{icon("shield")}{esc(warr)}</p></article>')
        return f'<section class="sec equipment-sec"><div class="wrap">{h2(b)}{lead(b)}<div class="eq-grid">{cards}</div></div></section>'
    if t == "snapshot":
        items = "".join(f'<li><span class="snap-ic">{icon(i.get("icon","pin"))}</span><span class="snap-label">{i["label"]}</span><strong>{i["value"]}</strong><p>{i["text"]}</p></li>' for i in b["items"])
        return f'<section class="sec snapshot-sec"><div class="wrap">{h2(b)}{lead(b)}<ul class="snapshot">{items}</ul></div></section>'
    if t == "neighbourhoods":
        chips = "".join(f'<li>{icon("pin")}{esc(n)}</li>' for n in c["neighbourhoods"])
        return (f'<section class="sec hoods-sec"><div class="wrap hoods"><div>{h2(b)}{lead(b)}<ul class="hood-chips">{chips}</ul></div>'
                f'<aside class="hood-card"><h3>{b.get("card_h", "Not sure if we cover your street?")}</h3><p>{b.get("card_text", "If you are in or around " + c["name"] + ", we probably do. Call or send the form and we will confirm the same day.")}</p>'
                f'{cta_buttons("Check My Address", small=True)}</aside></div></section>')
    if t == "mosaic":
        figs = "".join(f'<figure class="mz mz{i}"><img src="/assets/img/work/{k}.webp" alt="{esc(CITY_PHOTOS[k][1])}" loading="lazy" decoding="async" sizes="(max-width: 700px) 50vw, 420px"><figcaption>{esc(CITY_PHOTOS[k][1])}</figcaption></figure>' for i, k in enumerate(b.get("_imgs", [])))
        return (f'<section class="sec mosaic-sec"><div class="wrap"><div class="mz-head"><div>{h2(b)}{lead(b)}</div><a class="more" href="/our-work/">See more of our work{icon("arrow")}</a></div>'
                f'<div class="mz-grid n{len(b.get("_imgs", []))}">{figs}</div></div></section>')
    if t == "svc_links":
        cards = "".join(f'<a class="svc-link" href="{i["url"]}"><span class="card-icon">{icon(SVC_ICON.get(i["url"], "wrench"))}</span><span><strong>{i["title"]}</strong><small>{i["text"]}</small></span>{icon("arrow")}</a>' for i in b["items"])
        return f'<section class="sec svclinks-sec"><div class="wrap">{h2(b)}{lead(b)}<div class="svc-links">{cards}</div></div></section>'
    if t == "quote_split":
        img = city_img(b["_imgs"][0], "qs-img") if b.get("_imgs") else ""
        body = re.sub(r'<ul class="checklist">(.*?)</ul>', lambda m: '<ul class="checklist">' + re.sub(r'<li>(?!<svg)', '<li>' + icon("check") + '<span>', m.group(1)).replace('</li>', '</span></li>') + '</ul>', b["html"], flags=re.S)
        form = form_block({"h3": b.get("form_h3", f"Book your {c['name']} HVAC quote"), "sub": "We reply fast during business hours.", "city": c["name"]}, compact=True)
        return f'<section class="sec quote-split-sec"><div class="wrap qs"><div class="qs-copy">{h2(b)}{body}{img}</div><div class="qs-form">{form}</div></div></section>'
    if t in ("split", "checklist") and (b.get("_imgs") or (b.get("image_src") and b.get("kw"))):
        if b.get("_imgs"):
            k = b["_imgs"][0]
            b = dict(b, image=CITY_PHOTOS[k][1], image_src=f"/assets/img/work/{k}.webp", image_fit="cover", image_pos=b.get("image_pos", "50% 50%" if t == "split" else "50% 55%"))
        if b.get("kw"):        # keyword and location go in alt and title; the photo itself is never said to be from this city
            b = dict(b, image=f'{b["image"]}, {b["kw"][0].lower() + b["kw"][1:]} for {c["name"]} homes', image_title=f'{b["kw"]} in {c["name"]}, Ontario')
        return render_block(dict(b, type=t), page)
    return None

HOURS = [("Monday", "8:00 AM to 8:00 PM"), ("Tuesday", "8:00 AM to 8:00 PM"), ("Wednesday", "8:00 AM to 8:00 PM"), ("Thursday", "8:00 AM to 8:00 PM"),
         ("Friday", "8:00 AM to 8:00 PM"), ("Saturday", "8:00 AM to 8:00 PM"), ("Sunday", "10:00 AM to 5:00 PM")]

def local_phone(page, html_out):
    """On a city page with its own Google Business Profile, the page's phone number (header, buttons, sticky bar) is that
    location's line, and the footer lists both offices. Text between <!--keep--> and <!--/keep--> (the main office's own
    details) and the JSON-LD keep the main number; the location gets its own LocalBusiness entry (schema.py)."""
    prof = LOCAL_PROFILES.get(page.get("city") or page.get("city_service"))
    if not prof: return html_out
    street = f'{ADDRESS["street"]}, {ADDRESS["city"]}, {ADDRESS["region"]} {ADDRESS["postal"]}'
    both = f'{street}<br>{prof["street"]}, {prof["city"]}, {ADDRESS["region"]} {prof["postal"]}'
    parts = re.split(r'(<script type="application/ld\+json">.*?</script>|<!--keep-->.*?<!--/keep-->)', html_out, flags=re.S)
    return "".join(p if p.startswith('<script type="application/ld+json">') else p[11:-12] if p.startswith("<!--keep-->") else
                   p.replace(f"tel:{PHONE_TEL}", f"tel:{prof['tel']}").replace(PHONE, prof["phone"]).replace(street, both) for p in parts)

def location_card(n, name, street, phone, tel, maps, embed):
    return (f'<article class="loc-card"><div class="loc-body"><p class="loc-tag">Location {n}</p><h3>{esc(name)}</h3><ul class="cm-contact">'
            f'<li><span class="cm-ic">{icon("pin")}</span><span><strong>Address</strong><a href="{maps}" target="_blank" rel="noopener">{esc(street)}</a></span></li>'
            f'<li><span class="cm-ic">{icon("phone")}</span><span><strong>Phone</strong><a href="tel:{tel}">{phone}</a></span></li></ul></div>'
            f'<div class="cm-map loc-map"><iframe src="{embed}" width="100%" height="320" style="border:0" loading="lazy" allowfullscreen referrerpolicy="strict-origin-when-cross-origin" '
            f'title="Google map for {esc(BRAND)}, {esc(name)}"></iframe></div></article>')

def city_map_block(slug):
    """Contact and map section for city and city-service pages. The office address is shown only on the
    Stouffville page, where the Google Business Profile is; every page embeds the GBP map with its rating."""
    c = CITY_BY_SLUG[slug]; cn = esc(c["name"]); home = slug == "stouffville"; prof = LOCAL_PROFILES.get(slug)
    intro = (f"{esc(BRAND)} has kept Ontario homes and businesses comfortable for more than 20 years. Our licensed crews are out across {cn} and the rest of Whitchurch-Stouffville every day, with a written, guaranteed quote before any work starts."
             if home and prof else
             f"{esc(BRAND)} has kept Ontario homes and businesses comfortable for more than 20 years. Our office is right here on Bloomington Road, and our licensed crews are out across {cn} and the rest of Whitchurch-Stouffville every day."
             if home else
             f"{esc(BRAND)} has kept Ontario homes and businesses comfortable for more than 20 years. Our licensed crews come to your home or business anywhere in {cn}, with a written, guaranteed quote before any work starts.")
    rows = (f'<li><span class="cm-ic">{icon("truck")}</span><span><strong>Serving</strong><span class="cm-val">{cn}, Ontario</span></span></li>'
            f'<li><span class="cm-ic">{icon("phone")}</span><span><strong>Phone</strong><a href="tel:{PHONE_TEL}">{PHONE}</a></span></li>'
            f'<li><span class="cm-ic">{icon("chat")}</span><span><strong>Email</strong><a href="mailto:{EMAIL}">{EMAIL}</a></span></li>')
    if home and not prof:
        rows += (f'<li><span class="cm-ic">{icon("pin")}</span><span><strong>Office</strong><a href="{GBP_URL}" target="_blank" rel="noopener">'
                 f'{ADDRESS["street"]}, {ADDRESS["city"]}, {ADDRESS["region"]} {ADDRESS["postal"]}</a></span></li>')
    links = ""
    if prof and not home:
        gmaps = f"https://www.google.com/maps?cid={prof['cid']}"
        rows = (f'<li><span class="cm-ic">{icon("pin")}</span><span><strong>Address</strong><a href="{gmaps}" target="_blank" rel="noopener">'
                f'{prof["street"]}, {prof["city"]}, {ADDRESS["region"]} {prof["postal"]}</a></span></li>') + rows
        links = (f'<p class="btn-group small"><a class="btn btn-primary" href="https://www.google.com/maps/dir/?api=1&amp;destination={prof["lat"]},{prof["lng"]}" target="_blank" rel="noopener">Get Directions{icon("arrow")}</a>'
                 f'<a class="btn btn-secondary" href="{gmaps}" target="_blank" rel="noopener">View on Google Maps</a></p>')
    hours = "".join(f'<li><span>{d}</span><span>{h}</span></li>' for d, h in HOURS)
    if home and prof:
        main_st = f'{ADDRESS["street"]}, {ADDRESS["city"]}, {ADDRESS["region"]} {ADDRESS["postal"]}'
        new_st = f'{prof["street"]}, {prof["city"]}, {ADDRESS["region"]} {prof["postal"]}'
        cards = ("<!--keep-->" + location_card(1, "Bloomington Road", main_st, PHONE, PHONE_TEL, GBP_URL, MAP_EMBED) + "<!--/keep-->"
                 + location_card(2, prof["label"], new_st, prof["phone"], prof["tel"], f"https://www.google.com/maps?cid={prof['cid']}", prof["embed"]))
        extra = (f'<li><span class="cm-ic">{icon("truck")}</span><span><strong>Serving</strong><span class="cm-val">{cn}, Ballantrae, Gormley and all of Whitchurch-Stouffville</span></span></li>'
                 f'<li><span class="cm-ic">{icon("chat")}</span><span><strong>Email</strong><a href="mailto:{EMAIL}">{EMAIL}</a></span></li>')
        return (f'<section class="sec city-map-sec"><div class="wrap">'
                f'<p class="cm-kicker">Licensed HVAC Contractor · Serving Ontario for 20+ Years</p>'
                f'<h2>Our Two Stouffville Service Locations</h2>'
                f'<p class="cm-intro">{esc(BRAND)} has two locations in Whitchurch-Stouffville: our office on Bloomington Road and our location on Gene\'s Landing. '
                f'With crews based at both, a service call anywhere in {cn} is a short trip. Call whichever location is closer to you.</p>'
                f'<div class="loc-cards">{cards}</div>'
                f'<div class="loc-extra"><ul class="cm-contact">{extra}</ul>'
                f'<div class="cm-hours"><h3>Business Hours</h3><ul>{hours}</ul><p>Emergency service available evenings, weekends and holidays.</p></div></div></div></section>')
    return (f'<section class="sec city-map-sec"><div class="wrap">'
            f'<p class="cm-kicker">Licensed HVAC Contractor · Serving Ontario for 20+ Years</p>'
            f'<h2>{"Our " + cn + " Location in " + esc(prof["label"]) if prof and not home else "Proudly Serving " + cn}{"" if prof and not home else ", Ontario" if not home else ("" if prof else " From Our Bloomington Road Office")}</h2>'
            f'<p class="cm-intro">{intro}</p>'
            f'<div class="cm-grid"><div class="cm-info"><ul class="cm-contact">{rows}</ul>{links}'
            f'<div class="cm-hours"><h3>Business Hours</h3><ul>{hours}</ul><p>Emergency service available evenings, weekends and holidays.</p></div></div>'
            f'<div class="cm-map"><iframe src="{prof["embed"] if prof else MAP_EMBED}" width="100%" height="460" style="border:0" loading="lazy" allowfullscreen referrerpolicy="{"strict-origin-when-cross-origin" if prof else "no-referrer-when-downgrade"}" '
            f'title="Google map and reviews for {esc(prof["name"] if prof else BRAND)}"></iframe></div></div></div></section>')

def jump_nav(page):
    """Sticky quick links under the hero to the parts of a long service page (installation, replacement, repair)."""
    parts = [b for b in page.get("blocks", []) if b.get("type") == "part"]
    if len(parts) < 2: return ""
    short = {"installation": "Install", "replacement": "Replace", "repair": "Repair"}
    links = "".join(f'<li><a href="#{b["anchor"]}">{icon(b.get("icon", "wrench"))}<span class="jl">{b["jump"]}</span><span class="js">{short.get(b["anchor"], b["jump"])}</span></a></li>' for b in parts)
    return f'<nav class="jump-nav" aria-label="On this page"><div class="wrap"><ul>{links}</ul></div></nav>'

# ---------------------------------------------------------------- internal linking
# City service pages, one row per kind: (path, icon, keyword anchor, short description, Ontario-wide hub, nearby-city anchor).
# Anchors match each page's target keyword (title and H1), so links reinforce what the page ranks for.
CS_KINDS = [
 ("heat-pump", "heatpump", "{c} heat pump installation", "Sizing, rebates, replacement and repair", "/heat-pump/"),
 ("heat-pump-installation", "heatpump", "{c} heat pump installation", "Cold-climate heat pumps sized for local homes", "/heat-pump/"),
 ("furnace", "furnace", "{c} furnace installation and repair", "New furnaces from $3,300, replacement and repair", "/furnace/"),
 ("furnace-repair", "furnace", "{c} furnace repair", "No heat, short cycling, ignitors and blowers", "/furnace/repair-maintenance/"),
 ("tankless-water-heater", "tankless", "{c} tankless water heater installation", "Rinnai installs, tank replacement and descaling", "/water-heater/"),
 ("ac-repair", "ac", "{c} AC repair", "Warm air, iced coils, leaks and tripped breakers", "/ac/repair-maintenance/"),
]
CS_BY_KIND = {k[0]: k for k in CS_KINDS}
CS_FAMILY = {"heat-pump": ("heat-pump", "heat-pump-installation"), "heat-pump-installation": ("heat-pump", "heat-pump-installation"),
             "furnace": ("furnace", "furnace-repair"), "furnace-repair": ("furnace", "furnace-repair"),
             "tankless-water-heater": ("tankless-water-heater",), "ac-repair": ("ac-repair",)}
HUB_ANCHOR = {"/heat-pump/": "heat pump installation across Ontario", "/furnace/": "furnace installation and replacement across Ontario",
              "/furnace/repair-maintenance/": "furnace repair and maintenance across Ontario", "/water-heater/": "tankless water heater installation across Ontario",
              "/ac/repair-maintenance/": "AC repair and maintenance across Ontario"}

# Link intent. A general service page and a city's page for the same service must not compete, so:
#  1. on a general service, brand or rebate page, a link to a city goes to that city's page for the same service
#     (its main city page only when no such page exists yet);
#  2. on a city page, a link to a general service page goes to the city's own page for that service when it exists.
# Repair topics land on the city page's #repair section. A city page keeps one upward link to its own Ontario-wide guide.
_HP = [("heat-pump", ""), ("heat-pump-installation", "")]
CITY_FOR = {"/heat-pump/": _HP, "/heat-pump/cold-climate/": _HP, "/heat-pump/central/": _HP, "/heat-pump/hybrid-furnace-systems/": _HP,
            "/heat-pump/electric-air-handler-systems/": _HP, "/heat-pump/repair-maintenance/": [("heat-pump", "#repair")],
            "/furnace/": [("furnace", "")], "/furnace/high-efficiency/": [("furnace", "")],
            "/furnace/repair-maintenance/": [("furnace-repair", ""), ("furnace", "#repair")],
            "/water-heater/": [("tankless-water-heater", "")], "/water-heater/repair-maintenance/": [("tankless-water-heater", "#repair")],
            "/ac/repair-maintenance/": [("ac-repair", "")]}

def page_city_kinds(url):
    """Which city service page a general page should point a city link at."""
    if url in CITY_FOR: return CITY_FOR[url]
    if re.match(r"^/(heat-pump-rebates/|ontario-heat-pump-rebate-2027/|brands/[a-z]+/heat-pumps/|brands/kepler/$)", url): return _HP
    if re.match(r"^/brands/[a-z]+/furnaces/", url): return [("furnace", "")]
    if url.startswith("/brands/rinnai/"): return [("tankless-water-heater", "")]
    return None

def retarget_url(page, href):
    base, _, frag = href.partition("#"); frag = "#" + frag if frag else ""
    own = page.get("city") or page.get("city_service")
    if own:
        for k, fr in CITY_FOR.get(base, ()):
            t = f"/{own}/{k}/"
            if t in REG: return href if t == page["url"] else t + (frag or fr)
        return href
    kinds = page_city_kinds(page["url"])
    m = re.fullmatch(r"/([a-z-]+)/", base)
    if kinds and m and m.group(1) in CITY_BY_SLUG:
        for k, fr in kinds:
            t = f"/{m.group(1)}/{k}/"
            if t in REG: return t + fr
    return href

def retarget_links(page, html_):
    return re.sub(r"""href=(["'])(/[^"']*)\1""", lambda m: f'href={m.group(1)}{retarget_url(page, m.group(2))}{m.group(1)}', html_)

def city_children(slug):
    cn = CITY_BY_SLUG[slug]["name"]
    return [(f"/{slug}/{k}/", ic, t.format(c=cn), d, hub) for k, ic, t, d, hub in CS_KINDS if f"/{slug}/{k}/" in REG]

def same_service(slug, kind):
    """The page for this kind of service in another city, if it has one (heat-pump and heat-pump-installation count as one)."""
    for k in CS_FAMILY[kind]:
        if f"/{slug}/{k}/" in REG: return f"/{slug}/{k}/", k
    return None, None

def city_cluster(page):
    """On a city service page: link up to the city page, across to every other service page in that city, out to the same
    service in nearby cities, and up to the Ontario-wide guide. Returns (html, urls linked)."""
    import zlib
    slug = page["city_service"]; c = CITY_BY_SLUG[slug]; cn = esc(c["name"]); kind = page["url"].strip("/").split("/")[1]
    pick = lambda k, *o: o[zlib.crc32((page["url"] + k).encode()) % len(o)]
    parent = (f"/{slug}/", "pin", pick("p", f"HVAC contractor in {cn}", f"{cn} HVAC services", f"Heating and cooling in {cn}"),
              pick("pd", "Every service we offer here, local reviews and our service area", "All heating and cooling services, reviews and the areas we cover"), None)
    kids = [x for x in city_children(slug) if x[0] != page["url"]]
    cards = "".join(f'<a class="svc-link" href="{u}"><span class="card-icon">{icon(ic)}</span><span><strong>{t}</strong><small>{d}</small></span>{icon("arrow")}</a>' for u, ic, t, d, _ in [parent] + kids)
    linked = {parent[0]} | {x[0] for x in kids}
    slugs = list(c["nearby"]) + [o["slug"] for o in CITIES if slug in o["nearby"] and o["slug"] not in c["nearby"]]
    near = []
    for x in slugs:
        u, k = same_service(x, kind) if kind in CS_FAMILY else (None, None)
        if u and u not in linked: near.append((u, CS_BY_KIND[k][2].format(c=CITY_BY_SLUG[x]["name"]))); linked.add(u)
        if len(near) == 5: break
    hub = CS_BY_KIND[kind][4] if kind in CS_BY_KIND else None
    hub_line = f' Comparing options first? Read our guide to <a href="{hub}">{HUB_ANCHOR[hub]}</a>.' if hub else ""
    if hub: linked.add(hub)
    near_html = (f'<h3 class="cl-h">{pick("nh", "The same service in nearby cities", "Nearby cities we also serve for this")}</h3><ul class="pin-list">'
                 + "".join(f'<li>{icon("pin")}<a href="{u}">{esc(t)}</a></li>' for u, t in near) + '</ul>') if near else ""
    h = pick("h", f"More HVAC services in {cn}", f"Other {cn} services from our team", f"Everything else we do in {cn}")
    ld = pick("l", f"Same licensed crews, same written pricing, for every job in {cn}.", f"One local team for heating, cooling and hot water in {cn}.")
    html_out = (f'<section class="sec svclinks-sec city-cluster"><div class="wrap"><h2>{h}</h2><p class="lead">{ld}{hub_line}</p>'
                f'<div class="svc-links">{cards}</div>{near_html}</div></section>')
    return html_out, linked

# Ontario-wide product pages list every city page for that product, grouped by region (two clicks from the menu).
HUB_PAGES = {"/heat-pump/": (("heat-pump", "heat-pump-installation"), "Heat pump installation by city", "{c} heat pump installation",
                             "Local pages with each city's Building Code design temperature, snow load, prices and rebate details."),
             "/furnace/": (("furnace", "furnace-repair"), "Furnace installation and repair by city", "{c} furnace installation and repair",
                           "Local pages with sizing numbers, prices and what a repair visit includes in each city."),
             "/water-heater/": (("tankless-water-heater",), "Tankless water heater installation by city", "{c} tankless water heaters",
                                "Local pages with winter water temperatures, sizing and prices for each city."),
             "/ac/": (("ac-repair",), "AC repair by city", "{c} AC repair", "Local AC repair pages for the cities where we get the most calls.")}

HUB_KIND_ANCHOR = {"heat-pump": "{c} heat pump installation", "heat-pump-installation": "{c} heat pump installation", "furnace": "{c} furnace installation and repair",
                   "furnace-repair": "{c} furnace repair", "tankless-water-heater": "{c} tankless water heaters", "ac-repair": "{c} AC repair"}
def product_city_hub(page):
    kinds, h, anchor, ld = HUB_PAGES[page["url"]]
    cols, seen, linked = [], set(), set()
    for g, names in AREA_GROUPS:
        items = []
        for nm in names:
            u0 = city_href(nm); s_ = u0.strip("/") if u0 else None
            if not s_ or s_ in seen or s_ not in CITY_BY_SLUG: continue
            for k in kinds:
                u = f"/{s_}/{k}/"
                if u in REG:
                    a_ = HUB_KIND_ANCHOR.get(k, anchor).format(c=CITY_BY_SLUG[s_]["name"])
                    seen.add(s_); linked.add(u); items.append(f'<li><a href="{u}">{esc(a_)}</a></li>'); break
        if items: cols.append(f'<div><h3>{esc(g)}</h3><ul class="type-list">{"".join(items)}</ul></div>')
    if not cols: return "", linked
    return (f'<section class="sec hub-cities"><div class="wrap"><h2>{h}</h2><p class="lead">{ld} Not listed? We serve <a href="/service-areas/">all of these areas</a>.</p>'
            f'<div class="hub-regions">{"".join(cols)}</div></div></section>'), linked

# Brand pages: up to the brand's main page, across to the brand's other products, and out to other brands.
PRODUCT_NAMES = {"heat-pumps": "heat pump", "furnaces": "furnace", "air-conditioners": "air conditioner", "ductless-mini-splits": "ductless mini-split", "tankless-water-heaters": "tankless water heater"}
def brand_family(page):
    m = re.match(r"^/brands/([a-z]+)/(?:([a-z-]+)/)?$", page["url"])
    if not m: return "", set()
    b, prod = m.group(1), m.group(2)
    mains = sorted(u for u in REG if re.fullmatch(r"/brands/[a-z]+/", u) and any(x.startswith(u) and x != u for x in REG))
    if f"/brands/{b}/" not in mains: return "", set()
    name = lambda u: u.split("/")[2].title()
    kids = lambda mu: sorted(x for x in REG if x.startswith(mu) and x != mu and x.count("/") == 4)
    cols, linked = [], set()
    if prod:
        own = [(f"/brands/{b}/", f"Authorized {b.title()} dealer in Ontario")] + [(x, title_of(x)) for x in kids(f"/brands/{b}/") if x != page["url"]]
        cols.append((f"More from {b.title()}", own))
        same = [(f"{mu}{prod}/", f"{name(mu)} {PRODUCT_NAMES.get(prod, prod)}s") for mu in mains if mu != f"/brands/{b}/" and f"{mu}{prod}/" in REG]
        if same: cols.append((f"Other {PRODUCT_NAMES.get(prod, prod)} brands we install", same))
    others = [(mu, f"Authorized {name(mu)} dealer") for mu in mains if mu != f"/brands/{b}/"]
    cols.append(("Other brands we install", others + [("/brands/", "All brands we install")]))
    for _, ls in cols: linked |= {u for u, _ in ls}
    h = f"More {b.title()} equipment and other brands" if prod else f"Other brands we install besides {b.title()}"
    ld = ("We are an authorized dealer for each of these brands, and we repair every major brand, whoever installed it.")
    body = "".join(f'<div><h3>{esc(t)}</h3><ul class="type-list">' + "".join(f'<li>{icon("check")}<a href="{u}">{esc(a)}</a></li>' for u, a in ls) + '</ul></div>' for t, ls in cols)
    return f'<section class="sec brand-family"><div class="wrap"><h2>{h}</h2><p class="lead">{ld}</p><div class="hub-regions">{body}</div></div></section>', linked

def html_sitemap():
    """Every indexable page, grouped: company pages, each service family, brands, rebates and money, guides, then every
    city by region with its own service pages underneath."""
    hidden = {"/thank-you/", "/sitemap/"}
    live = {pg["url"] for pg in ALL_PAGES} - hidden          # noindex legal pages are still worth linking for visitors
    city_urls = {u for u in live if re.fullmatch(r"/[a-z-]+/", u) and u.strip("/") in CITY_BY_SLUG}
    child = {u for u in live if re.fullmatch(r"/[a-z-]+/[a-z-]+/", u) and u.split("/")[1] in CITY_BY_SLUG}
    def col(h, urls, label=None):
        urls = [u for u in urls if u in live]
        if not urls: return ""
        return (f'<div><h3>{esc(h)}</h3><ul class="type-list">'
                + "".join(f'<li><a href="{u}">{esc(label(u) if label else re.sub("<[^>]+>", "", title_of(u)))}</a></li>' for u in urls) + '</ul></div>')
    pref = lambda *ps: sorted((u for u in live if u.startswith(ps) and u not in city_urls and u not in child), key=lambda u: (u.count("/"), u))
    groups = [
        ("Company", ["/", "/about-ehi/", "/reviews/", "/our-work/", "/service-areas/", "/contact/", "/answers/", "/privacy-policy/", "/terms/"]),
        ("Heat pumps", pref("/heat-pump/")), ("Furnaces", pref("/furnace/")), ("Air conditioning and ductless", pref("/ac/")),
        ("Water heaters", pref("/water-heater/")), ("More HVAC services", pref("/services/")),
        ("Brands we install", pref("/brands/")),
        ("Rebates and financing", ["/ontario-heat-pump-rebate-2027/", "/heat-pump-rebates/", "/financing/", "/offers/", "/warranty/"]),
        ("Blog and guides", pref("/blog/"))]
    top = "".join(col(h, us) for h, us in groups)
    kind_label = {k[0]: k[2] for k in CS_KINDS}
    regions, seen = [], set()
    for g, names in AREA_GROUPS:
        items = []
        for nm in names:
            u = city_href(nm)
            if not u or u in seen or u not in city_urls: continue
            seen.add(u); slug = u.strip("/"); cn = CITY_BY_SLUG[slug]["name"]
            kids = [x for x, *_ in city_children(slug) if x in live]
            sub = "".join(f'<li><a href="{x}">{esc(kind_label[x.strip("/").split("/")[1]].format(c=cn))}</a></li>' for x in kids)
            items.append(f'<li><a href="{u}"><strong>HVAC {esc(cn)}</strong></a>' + (f'<ul class="sm-sub">{sub}</ul>' if sub else "") + '</li>')
        if items: regions.append(f'<div><h3>{esc(g)}</h3><ul class="type-list sm-cities">{"".join(items)}</ul></div>')
    rest = sorted(city_urls - seen)
    if rest: regions.append('<div><h3>Other cities</h3><ul class="type-list sm-cities">' + "".join(f'<li><a href="{u}"><strong>HVAC {esc(CITY_BY_SLUG[u.strip("/")]["name"])}</strong></a></li>' for u in rest) + '</ul></div>')
    return (f'<section class="sec sitemap-sec"><div class="wrap"><h2>Services, brands and guides</h2><div class="hub-regions">{top}</div></div></section>'
            f'<section class="sec sitemap-sec"><div class="wrap"><h2>Cities we serve</h2><p class="lead">Each city page, with its heat pump, furnace, tankless water heater and repair pages underneath.</p>'
            f'<div class="hub-regions">{"".join(regions)}</div><p class="note">Search engines can use the <a href="/sitemap.xml">XML sitemap</a>.</p></div></section>')

def city_local_links(page):
    """Links from a city page to its own service pages and guide, when they exist."""
    slug = page["city"]; cn = esc(CITY_BY_SLUG[slug]["name"])
    svcs = [(u, ic, t, d) for u, ic, t, d, _ in city_children(slug)]
    ac = f"/{slug}/ac-repair/" if f"/{slug}/ac-repair/" in REG else "/ac/"
    if not any(u == ac for u, *_ in svcs):
        svcs.append((ac, "ac", f"Air conditioning in {cn}", "Air conditioner installation, AC repair and tune-ups"))
    guide = f"/blog/how-to-choose-an-hvac-company-in-{slug}/"
    if not svcs and guide not in REG: return ""
    areas = SEARCH_AREAS.get(slug, [])
    served = f" We cover {' and '.join(areas)} too." if areas else ""
    cards = "".join(f'<a class="svc-link" href="{u}"><span class="card-icon">{icon(ic)}</span><span><strong>{t}</strong><small>{d}</small></span>{icon("arrow")}</a>' for u, ic, t, d in svcs)
    if guide in REG:
        cards += f'<a class="svc-link guide-link" href="{guide}"><span class="card-icon">{icon("clipboard")}</span><span><strong>How to choose an HVAC company in {cn}</strong><small>Licences to check, questions to ask, red flags and a quote checklist</small></span>{icon("arrow")}</a>'
    return f'<section class="sec svclinks-sec local-svc"><div class="wrap"><h2>{cn} service pages</h2><p class="lead">Residential HVAC installation, repairs and maintenance in {cn}, page by page.{served}</p><div class="svc-links">{cards}</div></div></section>'

def region_of(slug):
    """(region name, [slugs of city pages in that region]) from AREA_GROUPS, via the same aliases the Service Areas page uses."""
    for g, cities in AREA_GROUPS:
        slugs = []
        for n in cities:
            u = city_href(n)
            if u and u.strip("/") not in slugs: slugs.append(u.strip("/"))
        if slug in slugs: return g, slugs
    return None, []

def nearby_block(page):
    c = CITY_BY_SLUG[page["city"]]; cn = esc(c["name"])
    slugs = list(c["nearby"]) + [o["slug"] for o in CITIES if c["slug"] in o["nearby"] and o["slug"] not in c["nearby"]]
    near = [x for x in slugs if f"/{x}/" in CITY_PAGES][:7]
    region, members = region_of(c["slug"])
    others = [x for x in members if x != c["slug"]]
    out = ""
    if near:
        links = "".join(f'<li><a href="/{x}/">{icon("pin")}HVAC {esc(CITY_BY_SLUG[x]["name"])}</a></li>' for x in near)
        out += (f'<section class="sec nearby-sec"><div class="wrap"><h2>{page.get("nearby_h2", "We also serve communities near " + cn)}</h2>'
                f'<ul class="nearby">{links}</ul></div></section>')
    if region and others:
        pretty = {"Toronto and York Region": "Toronto and York Region", "Peel and Halton": "Peel and Halton", "Durham Region": "Durham Region",
                  "Simcoe, Muskoka and cottage country": "Simcoe County and Muskoka", "Hamilton and Niagara": "Hamilton and the Niagara Region",
                  "Southwestern Ontario": "Southwestern Ontario", "Eastern Ontario": "Eastern Ontario", "Northern Ontario": "Northern Ontario"}
        region = pretty.get(region, region)
        cards = "".join(f'<li><a href="/{x}/"><span class="rg-name">{esc(CITY_BY_SLUG[x]["name"])}</span><span class="rg-sub">HVAC services</span>{icon("arrow")}</a></li>' for x in others)
        out += (f'<section class="sec region-sec"><div class="wrap"><div class="rg-head"><div><h2>Other cities in {esc(region)} we serve</h2>'
                f'<p class="lead">Every city gets the same licensed crews, guaranteed pricing and rebate paperwork. Pick yours for local details.</p></div>'
                f'<a class="more" href="/service-areas/">All service areas{icon("arrow")}</a></div><ul class="region-grid">{cards}</ul></div></section>')
    return out

import schema as SCHEMA
class _BuildGlobals:
    """Live view of this module's globals for schema.py, however build.py was loaded (script, import or spec)."""
    def __getattr__(self, k): return globals()[k]
if SCHEMA.B is None:                    # content files import `build` again; keep the copy that runs the build
    SCHEMA.B = _BuildGlobals()
# ---------------------------------------------------------------- lint
BANNED = ["meticulous", "navigating", "complexities", "realm", "bespoke", "tailored", "towards", "underpins", "ever changing", "ever-evolving",
          "the world of", "not only", "seeking more than just", "designed to enhance", "it's not merely", "it’s not merely", "our suite", "it is advisable",
          "daunting", "in the heart of", "when it comes to", "in the realm of", "amongst", "unlock the secrets", "unveil the secrets", "robust",
          "elevate", "seamless", "leverage", "delve", "cutting-edge", "state-of-the-art", "game-changer", "look no further", "rest assured",
          "top-notch", "hassle-free", "in conclusion", "furthermore", "moreover", "additionally"]
LIMIT3 = ["unique", "ensure", "utmost"]

def lint(url, html_out):
    text = re.sub(r"<(script|style)\b.*?</\1>", "", html_out, flags=re.S)
    text = re.sub(r"<blockquote>.*?</blockquote>", "", text, flags=re.S)  # customer reviews stay verbatim
    text = re.sub(r"<[^>]+>", " ", text)
    # strip shared chrome noise is overkill; chrome is lint-clean by construction
    probs = []
    if "—" in text or "–" in text: probs.append("dash")
    low = text.lower()
    for w in BANNED:
        if re.search(r"\b" + re.escape(w) + r"\b", low): probs.append(f"banned:{w}")
    for w in LIMIT3:
        n = len(re.findall(r"\b" + w + r"\b", low))
        if n >= 3: probs.append(f"{w}x{n}")
    n_ex = text.count("!")
    if n_ex > 1: probs.append(f"exclaim:{n_ex}")
    return probs

# ---------------------------------------------------------------- main
# ---------------------------------------------------------------- last-modified dates
# A page's date moves only when its main content changes (Google uses sitemap lastmod only when it is verifiably accurate).
# data/page_dates.json keeps a fingerprint of each page's <main> and the date it last changed. Pages not yet in the file
# take the date of the last published build if their content still matches it, otherwise today.
LASTMOD_ISO, LASTMOD_HUMAN = "@@LASTMOD_ISO@@", "@@LASTMOD_HUMAN@@"
DATES_FILE = os.path.join(ROOT, "data", "page_dates.json")
def _main_sig(html_):
    m = re.search(r'<main id="main">(.*)</main>', html_, re.S)
    t = m.group(1) if m else html_
    t = re.sub(r'<p class="wrap updated">.*?</p>', "", t, flags=re.S)
    return hashlib.sha1(re.sub(r"\s+", " ", t).encode()).hexdigest()
def _published_date(url, sig):
    import subprocess
    path = "site/" + (url.strip("/") + "/index.html" if url != "/" else "index.html")
    try:
        old = subprocess.run(["git", "show", f"HEAD:{path}"], cwd=ROOT, capture_output=True, text=True, timeout=20)
        if old.returncode == 0 and _main_sig(old.stdout) == sig:
            d = subprocess.run(["git", "log", "-1", "--format=%cs", "HEAD", "--", path], cwd=ROOT, capture_output=True, text=True, timeout=20).stdout.strip()
            if d: return d
    except Exception: pass
    return TODAY
def page_lastmod(page, html_, dates):
    url, sig = page["url"], _main_sig(html_)
    prev = dates.get(url)
    if prev and prev["hash"] == sig: d = prev["date"]
    elif prev: d = TODAY
    else: d = _published_date(url, sig)
    if page.get("updated") and page["updated"] > d: d = page["updated"]
    dates[url] = {"hash": sig, "date": d}
    return d

def load_pages():
    pages = []
    for f in sorted(glob.glob(os.path.join(ROOT, "content", "*.py"))):
        spec = importlib.util.spec_from_file_location(os.path.basename(f)[:-3], f)
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        if hasattr(m, "PAGE"): pages.append(m.PAGE)
        if hasattr(m, "PAGES"): pages.extend(m.PAGES)
    return pages

# Old efficienthomeimprovements.ca (GoDaddy builder) URLs. The new site is HVAC only,
# so the non-HVAC pages (doors and windows, renovations, decks, insulation) go to the homepage.
# Brand pages moved under their brand's main page (November 2026).
BRAND_MOVES = [
    ("brands/midea-heat-pumps", "/brands/midea/heat-pumps/"),
    ("brands/midea-furnace-air-handlers", "/brands/midea/furnaces/"),
    ("brands/midea-ductless-mini-splits", "/brands/midea/ductless-mini-splits/"),
    ("brands/lennox-furnaces", "/brands/lennox/furnaces/"),
    ("brands/lennox-heat-pumps", "/brands/lennox/heat-pumps/"),
    ("brands/lennox-air-conditioners", "/brands/lennox/air-conditioners/"),
    ("brands/kepler-heat-pumps", "/brands/kepler/heat-pumps/"),
    ("brands/rinnai-tankless-water-heaters", "/brands/rinnai/tankless-water-heaters/"),
]
OLD_REDIRECTS = BRAND_MOVES + [
    ("about-us", "/about-ehi/"), ("contact-us-1", "/contact/"), ("rebates", "/heat-pump-rebates/"),
    ("payment-plans", "/financing/"), ("tankless-water-heaters", "/water-heater/"),
    ("heating-&-cooling", "/services/"), ("commercial", "/"),
    ("luxury-doors-&-windows", "/"), ("home-renovations", "/"), ("custom-design-decks", "/"), ("insulation/air-sealing", "/"),
    # air quality services no longer offered (December 2026): humidifiers, HRV/ERV and thermostats go to the homepage
    ("services/humidifiers", "/"), ("services/hrv-erv", "/"), ("services/thermostats", "/"),
]
HTACCESS = "\n".join([
    "ErrorDocument 404 /404.html", "Options -Indexes",
    "# Static files cache for a year (CSS is inlined and main.js carries a ?v= version, so changes still reach visitors)",
    "AddType font/woff2 .woff2",
    "<IfModule mod_expires.c>", "ExpiresActive On",
    'ExpiresByType image/webp "access plus 1 year"', 'ExpiresByType image/png "access plus 1 year"', 'ExpiresByType image/jpeg "access plus 1 year"',
    'ExpiresByType image/svg+xml "access plus 1 year"', 'ExpiresByType font/woff2 "access plus 1 year"',
    'ExpiresByType text/css "access plus 1 year"', 'ExpiresByType application/javascript "access plus 1 year"', 'ExpiresByType text/javascript "access plus 1 year"',
    "</IfModule>",
    "<IfModule mod_headers.c>", r'<FilesMatch "\.(webp|png|jpe?g|svg|woff2|css|js)$">', 'Header set Cache-Control "public, max-age=31536000"', "</FilesMatch>", "</IfModule>",
    "RewriteEngine On",
    "# One address: https://efficienthomeimprovements.ca (the temporary Hostinger address is left alone)",
    r"RewriteCond %{HTTP_HOST} ^www\.efficienthomeimprovements\.ca$ [NC]",
    "RewriteRule ^(.*)$ https://efficienthomeimprovements.ca/$1 [R=301,L]",
    r"RewriteCond %{HTTP_HOST} ^efficienthomeimprovements\.ca$ [NC]",
    "RewriteCond %{HTTPS} !=on",
    "RewriteCond %{HTTP:X-Forwarded-Proto} !https",
    "RewriteRule ^(.*)$ https://efficienthomeimprovements.ca/$1 [R=301,L]",
    "# Old site URLs",
] + [f"RewriteRule ^{re.escape(a).replace(chr(92)+'-', '-')}/?$ {b} [NC,L,R=301]" for a, b in OLD_REDIRECTS] + [""])

def llms_txt(pages):
    """/llms.txt (llmstxt.org): a plain Markdown map of the site for AI assistants and agents."""
    def links(urls):
        return "\n".join(f"- [{title_of(u)}]({SITE}{u}): {blurb_of(u)}".rstrip(": ") for u in urls if u in REG)
    by_url = {p["url"]: p for p in pages}
    main_urls = [u for g in NAV for _, us in g[2] for u in us]
    cities = sorted((p for p in pages if p.get("city")), key=lambda p: CITY_BY_SLUG[p["city"]]["name"])
    guides = [p for p in pages if p.get("guide")]
    hours = "; ".join(f"{d} {h}" for d, h in HOURS)
    return "\n".join([
        f"# {BRAND}",
        "",
        f"> {BRAND} ({LEGAL}) is a licensed residential and commercial HVAC contractor in Ontario, Canada, with 20+ years of experience. "
        "We install, repair and maintain heat pumps, furnaces, air conditioners, ductless mini-splits and tankless water heaters, "
        "and handle Home Renovation Savings Program heat pump rebate paperwork.",
        "",
        f"- Phone: {PHONE}",
        f"- Email: {EMAIL}",
        f"- Office: {ADDRESS['street']}, {ADDRESS['city']}, {ADDRESS['region']} {ADDRESS['postal']} (service-area business; crews come to you)",
        f"- Hours: {hours}",
        "- Service area: the GTA, York, Durham, Peel, Halton, Simcoe, Niagara, Hamilton, Kitchener-Waterloo, Ottawa, and towns across Eastern, Southwestern and Northern Ontario",
        "- Authorized dealer: Midea, Lennox, Kepler, Goodman and Rinnai.",
        f"- Prices: furnaces installed from ${PRICING.FROM['furnace']}, cold-climate heat pumps from ${PRICING.FROM['heat_pump']}, tankless water heaters from ${PRICING.FROM['tankless']}. Every job gets a written, guaranteed quote.",
        "- Voted Best Company 2019 to 2021 on HomeStars",
        f"- Free quote: [{SITE}/contact/]({SITE}/contact/)",
        "",
        "## Services and brands",
        "",
        links(main_urls),
        "",
        "## Company",
        "",
        links(["/about-ehi/", "/reviews/", "/our-work/", "/warranty/", "/offers/", "/contact/", "/service-areas/"]),
        "",
        "## Cities we serve",
        "",
        "\n".join(f"- [HVAC in {CITY_BY_SLUG[p['city']]['name']}]({SITE}{p['url']})" for p in cities),
        "",
        "## Guides",
        "",
        "\n".join(f"- [{re.sub('<[^>]+>', '', p['h1'])}]({SITE}{p['url']})" for p in guides),
        "",
        "## Optional",
        "",
        links(["/answers/", "/blog/", "/privacy-policy/", "/terms/"]),
        "",
    ])

def main():
    SCHEMA.B = _BuildGlobals()
    make_img_variants()
    if os.path.exists(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT)
    shutil.copytree(os.path.join(ROOT, "assets"), os.path.join(OUT, "assets"))
    from PIL import Image as _Img                       # /favicon.ico, the path browsers and Google request by default
    _Img.open(os.path.join(ROOT, "assets", "img", "favicon-192.png")).save(os.path.join(OUT, "favicon.ico"), sizes=[(48, 48), (96, 96), (192, 192)])
    pages = load_pages()
    ALL_PAGES[:] = pages
    for pg in pages:          # local 2027 rebate section: the 12 priority cities' main pages and every city heat pump page
        cs = pg.get("city") or pg.get("city_service")
        if (pg.get("city") in REBATE_CITIES) or (cs and pg["url"].endswith(("/heat-pump/", "/heat-pump-installation/"))):
            bl = pg["blocks"]; at = next((i + 1 for i, x in enumerate(bl) if x["type"] in ("svc_links", "table")), len(bl) // 3)
            bl.insert(at, {"type": "rebate_local"})
    for pg in pages:
        if pg.get("city_service") or pg.get("guide"):
            REG.setdefault(pg["url"], (re.sub("<[^>]+>", "", pg["h1"]), pg["description"]))
        if pg.get("city"):
            CITY_PAGES.add(pg["url"])
            REG.setdefault(pg["url"], (f'HVAC {CITY_BY_SLUG[pg["city"]]["name"]}', f'HVAC services, repairs and installs in {CITY_BY_SLUG[pg["city"]]["name"]}.'))
    photo_usage = allocate_galleries([pg for pg in pages if not pg.get("city") and "reviewed" not in pg])   # city pages and scheduled blog posts never shift the service galleries
    city_usage = allocate_city_photos(pages)
    write_image_slots(pages)
    urls = []
    issues = {}
    DATES = json.load(open(DATES_FILE)) if os.path.exists(DATES_FILE) else {}
    for p in pages:
        url = p["url"]
        if url not in REG: print("WARN not in registry:", url)
        out = render(p)
        lm = page_lastmod(p, out, DATES)
        out = out.replace(LASTMOD_ISO, lm).replace(LASTMOD_HUMAN, datetime.date.fromisoformat(lm).strftime("%B %d, %Y").replace(" 0", " "))
        d = os.path.join(OUT, url.strip("/"))
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as fh: fh.write(out)
        if p.get("robots", "").startswith("noindex") is False or "noindex" not in p.get("robots", ""):
            urls.append((url, p.get("priority", "0.7"), lm))
        pr = lint(url, out)
        if pr: issues[url] = pr
        tl = len(p["title"]); dl = len(p["description"])
        if tl > 62 or dl > 158: print(f"META  {url}: title {tl} chars, description {dl} chars")
        strict = p.get("heating") or (url.startswith("/brands/") and url != "/brands/") or url == "/ontario-heat-pump-rebate-2027/"
        if strict and not (50 <= tl <= 55 and 140 <= dl <= 150):      # house standard for the pages optimized in November 2026
            print(f"META  {url}: title {tl} (want 50-55), description {dl} (want 140-150)")
    # sitemap
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u, pr, lm in urls:
        sm.append(f"<url><loc>{SITE}{u}</loc><lastmod>{lm}</lastmod><priority>{pr}</priority></url>")
    json.dump(DATES, open(DATES_FILE, "w"), indent=0, sort_keys=True)
    sm.append("</urlset>")
    open(os.path.join(OUT, "sitemap.xml"), "w").write("\n".join(sm))
    open(os.path.join(OUT, "llms.txt"), "w", encoding="utf-8").write(llms_txt(pages))
    open(os.path.join(OUT, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
    shutil.copytree(os.path.join(ROOT, "server"), OUT, dirs_exist_ok=True)
    open(os.path.join(OUT, ".htaccess"), "w").write(HTACCESS)
    # thank-you page: every successful quote form lands here (JS redirect, or the PHP 303 without JS)
    os.makedirs(os.path.join(OUT, "thank-you"), exist_ok=True)
    ty_hero = f'''<section class="ty-hero"><div class="wrap narrow">
  <div class="ty-check" aria-hidden="true"><svg viewBox="0 0 52 52"><circle cx="26" cy="26" r="24"/><path d="M15 27l7 7 15-16"/></svg></div>
  <p class="kicker">Request received</p>
  <h1>Thanks<span class="ty-name" data-ty-name></span>, we got your request</h1>
  <p class="ty-lead">A real person from our team will call you back, usually within a few business hours. Requests that come in after hours get a call first thing the next morning.</p>
  <div class="ty-summary" data-ty-summary hidden><p class="ty-summary-h">What you sent us</p><dl data-ty-list></dl></div>
  <div class="btn-group ty-actions"><a class="btn btn-call" href="tel:{PHONE_TEL}">{icon("phone")}Call {PHONE}</a><a class="btn btn-secondary" href="/">Back to the homepage</a></div>
  <p class="ty-hours">{icon("clock")}Monday to Saturday 8 am to 8 pm, Sunday 10 am to 5 pm</p>
</div></section>'''
    ty_next = [
        ("1", "phone", "We call you back", "Usually within a few business hours. We'll ask about your home or building, your current system and what's bugging you about it."),
        ("2", "house", "We take a look", "An in-home visit or a quick video call, whichever suits you. We measure, check the ductwork and electrical, and answer every question."),
        ("3", "clipboard", "You get a written, guaranteed quote", "One price that won't change, with your rebate estimate and monthly financing options laid out. No pressure to sign anything."),
    ]
    steps_html = "".join(f'<li><span class="ty-num">{n}</span><span class="ty-ic">{icon(ic)}</span><h3>{t}</h3><p>{x}</p></li>' for n, ic, t, x in ty_next)
    ty_body = (f'<section class="sec ty-next"><div class="wrap"><h2 class="center">What happens next</h2><ol class="ty-steps">{steps_html}</ol></div></section>'
               f'<section class="sec ty-urgent-sec"><div class="wrap"><div class="ty-urgent"><div><h2>No heat or no cooling right now?</h2>'
               "<p>Don't wait for our callback. Call us and we'll get a technician moving. We handle emergencies evenings, weekends and holidays.</p></div>"
               f'<a class="btn btn-call big" href="tel:{PHONE_TEL}">{icon("phone")}Call {PHONE}</a></div></div></section>')
    open(os.path.join(OUT, "thank-you", "index.html"), "w", encoding="utf-8").write(render_fixed({
        "url": "/thank-you/", "title": "Thanks, We Got Your Request", "description": "Your quote request is in. A real person will call you back, usually within a few business hours.",
        "robots": "noindex, nofollow", "h1": "Thanks, we got your request", "intro": "", "no_partners": True, "no_final_cta": True, "body_cls": "ty-page",
        "custom_hero": ty_hero + ty_body,
        "blocks": [{"type": "cards", "h2": "While you wait", "items": [{"title": t, "text": b, "link": u} for u, (t, b) in REG.items() if u in ("/heat-pump-rebates/", "/financing/", "/reviews/", "/our-work/")]}]}))
    # 404
    open(os.path.join(OUT, "404.html"), "w", encoding="utf-8").write(render_fixed({
        "url": "/404/", "title": "Page Not Found", "description": "That page moved or never existed. Find HVAC services, rebates and contact info here.",
        "robots": "noindex, follow", "h1": "Hmm, that page isn't here", "intro": "<p>The link may be old, or the page moved. Here's where most people are headed.</p>",
        "hero_points": [], "hero_image": "The EHI Heating And Cooling team in front of two EHI service vans", "hero_img": "/assets/img/ehi-team.webp", "hero_img_fit": "cover", "hero_img_pos": "50% 40%",
        "blocks": [{"type": "cards", "items": [{"title": t, "text": b, "link": u} for u, (t, b) in REG.items() if u in ("/heat-pump/", "/furnace/", "/ac/", "/services/emergency-hvac/", "/heat-pump-rebates/", "/contact/")]}]}))
    print(f"Built {len(pages)} pages -> {OUT}")
    reused = sorted(((v, k) for k, v in photo_usage.items() if v > 1), reverse=True)
    print(f"Job photos: {len(photo_usage)} in library, {sum(1 for v in photo_usage.values() if v)} used, {len(reused)} appear on more than one page")
    missing = [u for u in REG if u not in {p['url'] for p in pages} and u not in ("/privacy-policy/", "/terms/")]
    if missing: print("MISSING pages:", missing)
    if CITY_PAGES:
        cu = [v for v in city_usage.values() if v]
        print(f"City pages: {len(CITY_PAGES)}, photos used {len(cu)}, max uses of one photo {max(cu) if cu else 0}")
    for u, pr in issues.items(): print("LINT", u, pr)

if __name__ == "__main__":
    main()
