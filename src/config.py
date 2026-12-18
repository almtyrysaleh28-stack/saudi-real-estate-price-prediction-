"""Project settings. Everything you may want to tune lives here."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
MODEL_PATH = ROOT / "models" / "model.joblib"
META_PATH = ROOT / "models" / "meta.json"
REPORTS_DIR = ROOT / "reports"
FIG_DIR = REPORTS_DIR / "figures"

# None = auto-detect a SQLite file in: data/, the project folder, Downloads, Desktop.
DB_PATH = None

CAT_FEATURES = ["city", "property_type"]
NUM_FEATURES = ["area_m2", "bedrooms", "bathrooms", "living_rooms", "age_years",
                "street_width", "lat", "lng", "listing_year"]
FEATURES = CAT_FEATURES + NUM_FEATURES
TARGET = "price_sar"

RANDOM_STATE = 42
TEST_SIZE = 0.2
CV_FOLDS = 3
MAX_ROWS = 100_000        # training sample size (keeps training fast on a laptop). TODO: raise it later
MIN_CITY_ROWS = 300       # cities with fewer clean listings are dropped
IQR_MULTIPLIER = 1.5      # outlier rule on log(price per m2), per property type

# Sanity limits for sale listings (SAR / m2). Anything outside is treated as a data-entry error.
LIMITS = {"price_sar": (100_000, 50_000_000), "area_m2": (30, 3_000)}
MAX_VALUES = {"bedrooms": 15, "bathrooms": 10, "living_rooms": 8, "street_width": 100}
SAUDI_BOUNDS = {"lat": (16.0, 33.0), "lng": (34.0, 56.0)}
IMPUTE_COLS = ["bedrooms", "bathrooms", "living_rooms", "age_years", "street_width"]
DEDUP_COLS = ["city", "district", "property_type", "area_m2", "price_sar",
              "bedrooms", "bathrooms", "age_years", "street_width"]

# The listing "path" looks like /<segment>-للبيع/<city>/...  The segment tells the property type.
# TODO: if the first run prints unexpected segments, add their keywords here.
PROPERTY_KEYWORDS = [
    ("Apartment", ["شقق", "شقة"]),
    ("Villa", ["فلل", "فيلا"]),
    ("Floor", ["أدوار", "ادوار"]),
    ("House", ["بيوت", "بيت", "منازل"]),
]

# Arabic city name (as written in the data) -> English name used in charts and the app.
# TODO: add more cities; the first run prints the biggest cities that were left out.
CITY_AR_TO_EN = {
    "الرياض": "Riyadh", "جدة": "Jeddah", "مكة المكرمة": "Makkah", "مكة": "Makkah",
    "المدينة المنورة": "Madinah", "الدمام": "Dammam", "الخبر": "Khobar", "الظهران": "Dhahran",
    "الطائف": "Taif", "بريدة": "Buraidah", "تبوك": "Tabuk", "أبها": "Abha",
    "خميس مشيط": "Khamis Mushait", "حائل": "Hail", "الأحساء": "Al Ahsa", "الهفوف": "Hofuf",
    "القطيف": "Qatif", "الجبيل": "Jubail", "نجران": "Najran", "جازان": "Jazan",
    "ينبع": "Yanbu", "عنيزة": "Unaizah", "الخرج": "Al Kharj", "القصيم": "Qassim",
}
