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
st.title("Saudi Property Price Estimator")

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


area = st.slider("Area (m2)", int(r["area_m2"][0]), int(r["area_m2"][1]),
                 min(max(int(dflt["area_m2"]), int(r["area_m2"][0])), int(r["area_m2"][1])))
c3, c4, c5 = st.columns(3)
beds, baths, livings = num("Bedrooms", "bedrooms", c3), num("Bathrooms", "bathrooms", c4), num("Living rooms", "living_rooms", c5)
c6, c7 = st.columns(2)
age, street = num("Age (years)", "age_years", c6), num("Street width (m)", "street_width", c7)

if st.button("Estimate price", type="primary"):
    row = pd.DataFrame([{"city": city, "property_type": ptype, "area_m2": area, "bedrooms": beds,
                         "bathrooms": baths, "living_rooms": livings, "age_years": age,
                         "street_width": street, "lat": loc["lat"], "lng": loc["lng"],
                         "listing_year": meta["latest_year"]}])
    price = float(model.predict(row)[0])
    st.metric("Estimated asking price", f"{price:,.0f} SAR")
    st.caption(f"Model: {meta['best_model']}. Typical error on held-out listings: about {meta['mdape']:.0%} "
               f"(average {meta['mae']:,.0f} SAR). Location is the district centre, so exact streets are not captured.")
