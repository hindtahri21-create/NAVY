"""Company settings: markets, sectors, team, ranks and points. Change numbers here."""
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CLIENTS = ROOT / "clients"


def load_env():
    env = ROOT / ".env"
    if not env.exists():
        shutil.copy(ROOT / ".env.example", env)
    for line in env.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"'))


def env(name, default=""):
    return os.environ.get(name, "") or default


def env_int(name, default):
    try:
        return max(0, int(env(name, str(default))))
    except ValueError:
        return default


# mail: "open"  = the app may email businesses that publish an address (with opt-out)
#       "check" = locked until you confirm the local rules (button in Markets)
# corp_only     = only addresses on the company's own domain
# generic       = only shared addresses such as info@ or contact@ (French rule for first emails to businesses)
# map           = the part of the world on the first map server below
# price / monthly = the limits, in USD, inside which the CEO chooses
MARKETS = {
    "us": dict(name="United States", map="api-na", region="North America", lang="English", mail="open", price=(450, 1200), monthly=(29, 79),
               cities={"Austin": (30.267, -97.743), "Denver": (39.739, -104.990), "Portland": (45.515, -122.678), "Chicago": (41.878, -87.629),
                       "New York": (40.730, -73.990), "Los Angeles": (34.050, -118.250), "Miami": (25.775, -80.200), "Seattle": (47.608, -122.335), "Boston": (42.360, -71.060),
                       "Philadelphia": (39.952, -75.165), "Houston": (29.760, -95.370), "San Diego": (32.716, -117.160), "Atlanta": (33.750, -84.390)}),
    "in": dict(name="India", map="api-as", region="South Asia", lang="English", mail="open", price=(150, 450), monthly=(12, 35),
               cities={"Bengaluru": (12.972, 77.594), "Mumbai": (19.076, 72.877), "Jaipur": (26.912, 75.787),
                       "Delhi": (28.614, 77.209), "Chennai": (13.083, 80.270), "Hyderabad": (17.385, 78.487), "Kochi": (9.931, 76.267), "Pune": (18.520, 73.857)}),
    "lk": dict(name="Sri Lanka", map="api-as", region="South Asia", lang="English", mail="check", price=(140, 400), monthly=(10, 30),
               cities={"Colombo": (6.927, 79.861), "Kandy": (7.291, 80.636)}),
    "jp": dict(name="Japan", map="api-as", region="East Asia", lang="Japanese", mail="check", price=(450, 1100), monthly=(29, 75),
               cities={"Osaka": (34.694, 135.502), "Kyoto": (35.011, 135.768)}),
    "kr": dict(name="South Korea", map="api-as", region="East Asia", lang="Korean", mail="check", price=(400, 1000), monthly=(25, 70),
               cities={"Seoul": (37.566, 126.978), "Busan": (35.180, 129.075)}),
    "fr": dict(name="France", map="api", region="Europe", lang="French", mail="open", generic=True, price=(400, 1000), monthly=(25, 69),
               cities={"Lyon": (45.764, 4.836), "Bordeaux": (44.838, -0.579), "Lille": (50.629, 3.057),
                       "Nantes": (47.218, -1.554), "Toulouse": (43.604, 1.444), "Montpellier": (43.611, 3.877), "Strasbourg": (48.573, 7.752)}),
    "uk": dict(name="United Kingdom", map="api", region="Europe", lang="English", mail="check", corp_only=True, price=(450, 1100), monthly=(29, 75),
               cities={"Manchester": (53.481, -2.242), "Bristol": (51.455, -2.588)}),
    "es": dict(name="Spain", map="api", region="Europe", lang="Spanish", mail="check", price=(350, 900), monthly=(22, 60),
               cities={"Madrid": (40.417, -3.704), "Valencia": (39.470, -0.376)}),
    "br": dict(name="Brazil", map="api-sa", region="Latin America", lang="Portuguese", mail="check", price=(200, 600), monthly=(15, 45),
               cities={"Curitiba": (-25.429, -49.267), "Florianopolis": (-27.595, -48.548)}),
    "mx": dict(name="Mexico", map="api-na", region="Latin America", lang="Spanish", mail="check", price=(220, 650), monthly=(15, 45),
               cities={"Guadalajara": (20.660, -103.349), "Merida": (20.967, -89.624)}),
    "co": dict(name="Colombia", map="api-sa", region="Latin America", lang="Spanish", mail="check", price=(200, 600), monthly=(14, 42),
               cities={"Medellin": (6.244, -75.581), "Bogota": (4.711, -74.072)}),
    "ma": dict(name="Morocco", map="api-af", region="Morocco", lang="French", mail="check", price=(180, 500), monthly=(12, 38),
               cities={"Tangier": (35.768, -5.800), "Casablanca": (33.573, -7.590), "Rabat": (34.021, -6.841), "Marrakesh": (31.630, -7.990), "Agadir": (30.420, -9.598), "Fes": (34.034, -5.000)}),
}
DEFAULT_MARKETS = ["us", "in", "fr", "ma"]
# Free OpenStreetMap servers whose rules allow commercial use. {map} comes from the market. The second one helps when the first is busy.
MAPS = ["https://ovp.dresel.systems/{map}/interpreter", "https://overpass.private.coffee/api/interpreter"]
AREA = 0.22  # degrees around the city centre, about 24 km
GENERIC = "^(info|infos|contact|contacts|bonjour|hello|hi|accueil|reception|reservation|reservations|resa|commande|commandes|boutique|magasin|hotel|restaurant|cafe|bar|agence|cabinet|office|sales|shop|mail)@"
MOROCCO_SHARE = 0.10

# OpenStreetMap filters
SECTORS = {
    "restaurants": dict(name="Restaurants & cafes", osm='["amenity"~"^(restaurant|cafe|bar|pub|ice_cream|fast_food)$"]'),
    "shops": dict(name="Shops", osm='["shop"~"^(clothes|boutique|fabric|tailor|furniture|kitchen|carpet|curtain|antiques|art|frame|craft|jewelry|watches|bag|gift|toys|books|stationery|florist|garden_centre|shoes|bakery|pastry|confectionery|chocolate|deli|cheese|butcher|wine|tea|coffee|spices|interior_decoration|houseware|hardware|electronics|computer|mobile_phone|photo|musical_instrument|sports|outdoor|pet|optician|travel_agency|copyshop|printing|laundry|dry_cleaning)$"]'),
    "offices": dict(name="Offices", osm='["office"~"^(company|lawyer|notary|accountant|tax_advisor|financial_advisor|estate_agent|property_management|architect|engineer|surveyor|insurance|consulting|advertising_agency|graphic_design|it|logistics|moving_company|construction_company|event_management|travel_agent|coworking|educational_institution|tutoring)$"]'),
    "hotels": dict(name="Hotels & guest houses", osm='["tourism"~"^(hotel|guest_house|hostel|apartment|motel|camp_site|gallery)$"]'),
    "beauty": dict(name="Beauty & hair", osm='["shop"~"^(beauty|hairdresser|cosmetics|massage|tattoo|perfumery|nails)$"]'),
    "auto": dict(name="Cars & bikes", osm='["shop"~"^(car|car_repair|car_parts|tyres|motorcycle|motorcycle_repair|bicycle)$"]'),
    "clinics": dict(name="Dentists & vets", osm='["amenity"~"^(dentist|veterinary)$"]'),
    "fitness": dict(name="Gyms & studios", osm='["leisure"~"^(fitness_centre|dance)$"]'),
}

RANKS = ["Trainee", "Employee", "Expert", "Head of department"]
THRESHOLDS = [0, 100, 300, 600]
BATCH = [2, 3, 5, 7]  # companies handled per shift, by rank

TEAM = {
    "ceo": dict(title="CEO", duty="Sets prices, approves work, reports to the founder", rank=2, points=300),
    "researcher": dict(title="Researcher", duty="Finds real businesses and checks their websites"),
    "sales": dict(title="Sales manager", duty="Writes one personal email per company"),
    "writer": dict(title="Content writer", duty="Writes the texts of client websites"),
    "designer": dict(title="Web designer", duty="Chooses the look of each website"),
    "developer": dict(title="Developer", duty="Builds the website pages"),
    "qa": dict(title="Quality control", duty="Checks every email and website"),
    "accountant": dict(title="Accountant", duty="Records payments and prepares invoices"),
}
NAMES = ["Atlas", "Mira", "Leo", "Nora", "Iris", "Ravi", "Sora", "Omar", "Luna", "Kenji", "Alma", "Hugo",
         "Zaid", "Clara", "Milo", "Dina", "Theo", "Yuna", "Sami", "Vera", "Nilo", "Aya", "Remy", "Tara"]

# what happened -> who gets how many points
POINTS = {
    "won": dict(label="Client accepted and paid the deposit", who=dict(sales=50, ceo=50, researcher=50)),
    "delivered": dict(label="Website delivered, client happy", who=dict(writer=30, designer=30, developer=30, qa=30)),
    "paid": dict(label="Payment recorded with its invoice", who=dict(accountant=10)),
    "interested": dict(label="Positive reply from a company", who=dict(sales=10, researcher=10)),
    "error": dict(label="Mistake found by quality control", who=-15),
    "spam": dict(label="Invented fact or copy-paste email", who=-50),
}
DEPOSIT = 0.5
