"""Streamlit app: python -m streamlit run app.py"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import joblib
import pandas as pd
import streamlit as st

from src.config import META_PATH, MODEL_PATH

st.set_page_config(page_title="Saudi Property Price Estimator", page_icon="🏠")

st.markdown("""
<style>
.stApp { background: linear-gradient(180deg, #1f6b0a 0%, #0e1a0c 26%, #0b0d0b 100%); }
.block-container { max-width: 520px; padding-top: 2rem; }
#MainMenu, footer { visibility: hidden; }
.hero { text-align: center; margin-bottom: 1.5rem; }
.hero .icon { font-size: 2.6rem; }
.hero .brand { color: #76ff03; font-weight: 800; font-size: 1.5rem; }
.hero .title { color: #fff; font-weight: 800; font-size: 1.7rem; margin-top: .2rem; }
.hero .sub { color: #cfd6cf; font-size: .9rem; margin-top: .3rem; }
label, .stMarkdown p { color: #cfd6cf; }
div[data-baseweb="select"] > div, div[data-baseweb="input"] > div {
    background: #1b1e1b; border: 1px solid #2a2f2a; border-radius: 14px; }
.stButton > button { width: 100%; height: 3.2rem; border: none; border-radius: 14px;
    background: #76ff03; color: #0b0d0b; font-weight: 800; font-size: 1.05rem; }
.stButton > button:hover { filter: brightness(1.1); color: #0b0d0b; }
.result { background: #141714; border: 1px solid #2a2f2a; border-radius: 18px;
    padding: 1.2rem; text-align: center; margin-top: 1rem; }
.result .label { color: #cfd6cf; font-size: .9rem; }
.result .price { color: #76ff03; font-size: 2.2rem; font-weight: 800; }
.result .sqm { color: #cfd6cf; font-size: .9rem; }
</style>
<div class="hero">
  <div class="icon">🏠</div>
  <div class="brand">Saudi Property</div>
  <div class="title">Estimate a fair price</div>
  <div class="sub">Pick a city, district and the property details</div>
</div>
""", unsafe_allow_html=True)

if not MODEL_PATH.exists():
    st.error("No trained model found. Run `python -m src.train` first.")
    st.stop()


@st.cache_resource
def load():
    return joblib.load(MODEL_PATH), json.loads(META_PATH.read_text(encoding="utf-8"))


model, meta = load()
if meta.get("is_demo"):
    st.warning("This model was trained on synthetic demo data. Prices are not real.")
else:
    st.caption("Estimates are based on ASKING prices from online listings, not final sale prices.")

r, dflt = meta["ranges"], meta["defaults"]
c1, c2 = st.columns(2)
city = c1.selectbox("City", sorted(meta["districts"]))
ptype = c2.selectbox("Property type", meta["property_types"])
district = st.selectbox("District", [d["name"] for d in meta["districts"][city]])
loc = next(d for d in meta["districts"][city] if d["name"] == district)


def num(label, key, col):
    lo, hi = int(r[key][0]), int(r[key][1])
    return col.number_input(label, lo, hi, min(max(int(dflt[key]), lo), hi))


area = num("Area (m2)", "area_m2", st)
c3, c4, c5 = st.columns(3)
beds, baths, livings = num("Bedrooms", "bedrooms", c3), num("Bathrooms", "bathrooms", c4), num("Living rooms", "living_rooms", c5)
c6, c7 = st.columns(2)
age, street = num("Age (years)", "age_years", c6), num("Street width (m)", "street_width", c7)

if st.button("Estimate price"):
    row = pd.DataFrame([{"city": city, "property_type": ptype, "area_m2": area, "bedrooms": beds,
                         "bathrooms": baths, "living_rooms": livings, "age_years": age,
                         "street_width": street, "lat": loc["lat"], "lng": loc["lng"],
                         "listing_year": meta["latest_year"]}])
    price = float(model.predict(row)[0])
    st.markdown(
        '<div class="result"><div class="label">Estimated asking price</div>'
        f'<div class="price">{price:,.0f} SAR</div>'
        f'<div class="sqm">about {price / area:,.0f} SAR per m2</div></div>',
        unsafe_allow_html=True)
    st.caption(f"Model: {meta['best_model']}. Typical error on held-out listings: about {meta['mdape']:.0%} "
               f"(average {meta['mae']:,.0f} SAR). Location is the district centre, so exact streets are not captured.")
