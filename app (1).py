"""Streamlit app: python -m streamlit run app.py"""
import base64
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import joblib
import pandas as pd
import streamlit as st

from src.config import META_PATH, MODEL_PATH

st.set_page_config(page_title="Saudi Property Price Estimator", page_icon="🏠")

# ---- Waving Saudi flag background -------------------------------------------
# To use the official artwork, replace FLAG_SVG with the official flag SVG.
FLAG_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 600" preserveAspectRatio="xMidYMid meet">
<rect x="-5000" y="-5000" width="10000" height="10000" fill="#006c35"/>
<text x="450" y="285" font-size="64" font-weight="700" fill="#fff" text-anchor="middle" direction="rtl" textLength="640" lengthAdjust="spacingAndGlyphs" font-family="Amiri,'Traditional Arabic','Noto Naskh Arabic','Segoe UI',Tahoma,serif">لا إله إلا الله محمد رسول الله</text>
<path d="M230 410 Q430 385 640 397 L640 419 Q430 413 230 410Z" fill="#fff"/>
<rect x="640" y="385" width="14" height="46" rx="5" fill="#fff"/>
<rect x="654" y="401" width="60" height="14" rx="7" fill="#fff"/>
<circle cx="722" cy="408" r="12" fill="#fff"/>
</svg>"""
FLAG_URI = "data:image/svg+xml;base64," + base64.b64encode(FLAG_SVG.encode("utf-8")).decode()
STRIPS = 30

CSS = """
<style>
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stHeader"] { background: transparent !important; }
.block-container { max-width: 520px; padding-top: 2rem; position: relative; z-index: 1; }
#MainMenu, footer { visibility: hidden; }
.flag { position: fixed; inset: 0; overflow: hidden; z-index: -1; pointer-events: none; background: #006c35; }
.flag .s { position: absolute; top: -24px; height: calc(100vh + 48px);
  left: calc(var(--i) * 100vw / __N__); width: calc(100vw / __N__ + 1px);
  background-image: url("__FLAG__"); background-repeat: no-repeat;
  background-size: 100vw calc(100vh + 48px);
  background-position: calc(var(--i) * -100vw / __N__) 0;
  animation: wave 3.2s ease-in-out infinite; animation-delay: calc(var(--i) * -0.2s); }
@keyframes wave { 0%, 100% { transform: translateY(-14px); } 50% { transform: translateY(14px); } }
.flag .shade { position: absolute; inset: 0;
  background: repeating-linear-gradient(90deg, rgba(0,0,0,.28) 0, rgba(255,255,255,.10) 9vw, rgba(0,0,0,.28) 18vw), rgba(0,0,0,.45);
  background-size: 36vw 100%, 100% 100%; animation: fold 6.4s linear infinite; }
@keyframes fold { from { background-position: 0 0, 0 0; } to { background-position: -36vw 0, 0 0; } }
@media (prefers-reduced-motion: reduce) { .flag .s, .flag .shade { animation: none; } }
.hero { text-align: center; margin-bottom: 1.5rem; }
.hero .icon { font-size: 2.6rem; }
.hero .brand { color: #76ff03; font-weight: 800; font-size: 1.5rem; }
.hero .title { color: #fff; font-weight: 800; font-size: 1.7rem; margin-top: .2rem; }
.hero .sub { color: #e3eae3; font-size: .9rem; margin-top: .3rem; }
label, .stMarkdown p { color: #e3eae3; }
div[data-baseweb="select"] > div, div[data-baseweb="input"] > div {
    background: rgba(20,23,20,.85); border: 1px solid #2a2f2a; border-radius: 14px; }
.stButton > button { width: 100%; height: 3.2rem; border: none; border-radius: 14px;
    background: #76ff03; color: #0b0d0b; font-weight: 800; font-size: 1.05rem; }
.stButton > button:hover { filter: brightness(1.1); color: #0b0d0b; }
.result { background: rgba(20,23,20,.9); border: 1px solid #2a2f2a; border-radius: 18px;
    padding: 1.2rem; text-align: center; margin-top: 1rem; }
.result .label { color: #cfd6cf; font-size: .9rem; }
.result .price { color: #76ff03; font-size: 2.2rem; font-weight: 800; }
.result .sqm { color: #cfd6cf; font-size: .9rem; }
</style>
""".replace("__N__", str(STRIPS)).replace("__FLAG__", FLAG_URI)

STRIP_HTML = "".join(f'<div class="s" style="--i:{i}"></div>' for i in range(STRIPS))
HERO = """<div class="hero"><div class="icon">🏠</div><div class="brand">Saudi Property</div>
<div class="title">Estimate a fair price</div>
<div class="sub">Pick a city, district and the property details</div></div>"""
st.markdown(CSS + f'<div class="flag">{STRIP_HTML}<div class="shade"></div></div>' + HERO,
            unsafe_allow_html=True)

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
