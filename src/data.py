"""Loading the Aqar sale listings from SQLite, and cleaning them."""
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

from . import config as C

SQLITE_MAGIC = b"SQLite format 3\x00"

# Only the columns we need, and only SALE listings. Personal columns (user.*) are never read.
SALE_SQL = '''
SELECT price, area, beds, livings, wc, age, street_width,
       "location.lat" AS lat, "location.lng" AS lng,
       city, district, path, last_update, rent_period
FROM Listings
WHERE path LIKE '%للبيع%'
'''


def norm_ar(s: str) -> str:
    """Light Arabic normalisation so spelling variants of a city match."""
    s = str(s).strip()
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ة", "ه"), ("ى", "ي")):
        s = s.replace(a, b)
    return s


_CITY_MAP = {norm_ar(k): v for k, v in C.CITY_AR_TO_EN.items()}


def property_type_from_segment(seg):
    s = str(seg).replace("-", " ").strip()
    for ptype, words in C.PROPERTY_KEYWORDS:
        if any(w in s for w in words):
            return ptype
    if s.startswith("دور"):
        return "Floor"
    return None


def find_db():
    home = Path.home()
    dirs = [C.DATA_DIR, C.ROOT, home / "Downloads", home / "OneDrive" / "Downloads", home / "Desktop"]
    found = []
    for d in dirs:
        if d.is_dir():
            for p in d.glob("*"):
                try:
                    if p.is_file() and p.stat().st_size > 5_000_000:
                        with open(p, "rb") as f:
                            if f.read(16) == SQLITE_MAGIC:
                                found.append(p)
                except OSError:
                    pass
    return max(found, key=lambda p: p.stat().st_size) if found else None


def load_sale_listings(db_path=None):
    db_path = Path(db_path or C.DB_PATH or find_db() or "")
    if not db_path.is_file():
        raise FileNotFoundError("Database not found. Put it in the data folder or set DB_PATH in src/config.py")
    print("Reading", db_path)
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    df = pd.read_sql_query(SALE_SQL, con)
    con.close()

    rep = {"database": db_path.name, "sale_listings": int(len(df)),
           "sale_with_rent_period_set": int(df["rent_period"].notna().sum())}
    df["segment"] = df["path"].str.split("/").str[1].fillna("")
    rep["top_segments"] = {k: int(v) for k, v in df["segment"].value_counts().head(25).items()}
    df["property_type"] = df["segment"].map(property_type_from_segment)
    df = df.dropna(subset=["property_type"])
    rep["residential_sale_listings"] = int(len(df))
    if len(df) < 1000:
        raise RuntimeError("Too few residential listings recognised. Top segments found:\n"
                           + "\n".join(f"  {k}: {v}" for k, v in rep["top_segments"].items())
                           + "\nAdd the right keywords to PROPERTY_KEYWORDS in src/config.py")

    df["city_en"] = df["city"].map(lambda c: _CITY_MAP.get(norm_ar(c)))
    rep["biggest_cities_left_out"] = {k: int(v) for k, v in df.loc[df["city_en"].isna(), "city"].value_counts().head(10).items()}
    df = df.dropna(subset=["city_en"])
    df["listing_year"] = pd.to_datetime(df["last_update"], unit="s", errors="coerce").dt.year
    df = df.rename(columns={"price": "price_sar", "area": "area_m2", "beds": "bedrooms", "wc": "bathrooms",
                            "livings": "living_rooms", "age": "age_years"})
    df["city"] = df["city_en"]
    cols = ["city", "district", "property_type"] + [c for c in C.NUM_FEATURES] + [C.TARGET]
    return df[cols].reset_index(drop=True), rep


def make_demo_data(n: int = 6000, seed: int = 42) -> pd.DataFrame:
    """Synthetic listings with deliberate quality problems. For testing the pipeline only."""
    rng = np.random.default_rng(seed)
    cities = {"Riyadh": (24.71, 46.68, 5200), "Jeddah": (21.54, 39.17, 4300), "Makkah": (21.42, 39.83, 3900),
              "Madinah": (24.47, 39.61, 3300), "Khobar": (26.28, 50.21, 3800), "Dammam": (26.43, 50.10, 2900)}
    city = rng.choice(list(cities), n, p=[.30, .22, .12, .12, .12, .12])
    ptype = rng.choice(["Apartment", "Villa", "Floor", "House"], n, p=[.4, .25, .2, .15])
    mean_area = pd.Series(ptype).map({"Apartment": 130, "Villa": 380, "Floor": 230, "House": 300}).to_numpy()
    area = rng.normal(mean_area, mean_area * 0.25).clip(40, 1500).round()
    bedrooms = np.clip((area / 55 + rng.normal(0, 0.8, n)).round(), 1, 8)
    bathrooms = np.clip(bedrooms + rng.integers(-1, 2, n), 1, 7)
    living = rng.integers(0, 4, n).astype(float)
    age = rng.integers(0, 31, n).astype(float)
    street = rng.choice([10, 15, 20, 30, 40, 60], n).astype(float)
    year = rng.choice([2022, 2023, 2024, 2025, 2026], n, p=[.1, .25, .2, .25, .2])
    lat0 = pd.Series(city).map({k: v[0] for k, v in cities.items()}).to_numpy()
    lng0 = pd.Series(city).map({k: v[1] for k, v in cities.items()}).to_numpy()
    base = pd.Series(city).map({k: v[2] for k, v in cities.items()}).to_numpy()
    typef = pd.Series(ptype).map({"Apartment": 1.0, "Villa": 1.15, "Floor": 1.05, "House": 1.1}).to_numpy()
    dist = rng.integers(1, 31, n)
    dlat = ((dist * 37) % 30 - 15) / 150
    dlng = ((dist * 53) % 30 - 15) / 150
    district_factor = 0.8 + 0.4 * ((dist * 7) % 10) / 10
    price = (area * base * typef * (1 - 0.01 * age) * (1 + 0.004 * (street - 20)) * (1 + 0.05 * (year - 2022))
             * district_factor * rng.lognormal(0, 0.10, n))
    df = pd.DataFrame({"city": city, "district": [f"District {d}" for d in dist], "property_type": ptype,
                       "area_m2": area, "bedrooms": bedrooms, "bathrooms": bathrooms, "living_rooms": living,
                       "age_years": age, "street_width": street,
                       "lat": lat0 + dlat + rng.normal(0, .004, n), "lng": lng0 + dlng + rng.normal(0, .004, n),
                       "listing_year": year, "price_sar": price.round(-3)})
    # deliberate problems
    df.loc[df.sample(80, random_state=1).index, "bedrooms"] = np.nan
    df.loc[df.sample(30, random_state=2).index, "price_sar"] = np.nan
    idx = df.sample(120, random_state=3).index
    df.loc[idx, "city"] = df.loc[idx, "city"].str.upper() + " "
    df.loc[df.sample(15, random_state=4).index, "price_sar"] *= 25
    df.loc[df.sample(5, random_state=5).index, "price_sar"] = 1000
    df.loc[df.sample(10, random_state=7).index, "bedrooms"] = 108
    df.loc[df.sample(10, random_state=8).index, "lat"] = -30.0
    df.loc[df.sample(3, random_state=9).index, "area_m2"] = 86_000_000
    return pd.concat([df, df.sample(60, random_state=6)]).reset_index(drop=True)


def load_data(demo: bool = False, db_path=None):
    if demo:
        return make_demo_data(), {"database": "synthetic demo data"}
    return load_sale_listings(db_path)


def clean(df: pd.DataFrame, iqr_multiplier: float = C.IQR_MULTIPLIER):
    """Return (clean_df, report). Every step is counted so the README can quote real numbers."""
    df = df.copy()
    rep = {"rows_input": int(len(df))}

    for col in ("city", "district", "property_type"):
        df[col] = df[col].astype(str).str.strip()
    df["city"] = df["city"].str.title()
    df["property_type"] = df["property_type"].str.title()

    n = len(df); df = df.drop_duplicates(subset=C.DEDUP_COLS)
    rep["duplicates_removed"] = int(n - len(df))

    n = len(df)
    df = df.dropna(subset=[C.TARGET, "area_m2", "lat", "lng"])
    for col, (lo, hi) in C.LIMITS.items():
        df = df[df[col].between(lo, hi)]
    for col, (lo, hi) in C.SAUDI_BOUNDS.items():
        df = df[df[col].between(lo, hi)]
    rep["invalid_price_area_or_location_removed"] = int(n - len(df))

    bad = 0
    for col, mx in C.MAX_VALUES.items():
        m = df[col] > mx
        if col == "street_width":
            m |= df[col] <= 0
        bad += int(m.sum()); df.loc[m, col] = np.nan
    rep["impossible_values_set_to_missing"] = bad

    filled = 0
    for col in C.IMPUTE_COLS:
        filled += int(df[col].isna().sum())
        df[col] = df[col].fillna(df.groupby("property_type")[col].transform("median"))
        df[col] = df[col].fillna(df[col].median())
    rep["missing_values_imputed_with_median"] = filled

    df["price_per_m2"] = df[C.TARGET] / df["area_m2"]
    lp = np.log(df["price_per_m2"])
    q = lp.groupby(df["property_type"]).quantile([0.25, 0.75]).unstack()
    q1, q3 = df["property_type"].map(q[0.25]), df["property_type"].map(q[0.75])
    iqr = q3 - q1
    n = len(df)
    df = df[(lp >= q1 - iqr_multiplier * iqr) & (lp <= q3 + iqr_multiplier * iqr)]
    rep["price_outliers_removed"] = int(n - len(df))

    counts = df["city"].value_counts()
    small = counts[counts < C.MIN_CITY_ROWS].index
    rep["small_cities_removed"] = [str(c) for c in small]
    df = df[~df["city"].isin(small)]
    rep["rows_clean"] = int(len(df))
    return df.reset_index(drop=True), rep
