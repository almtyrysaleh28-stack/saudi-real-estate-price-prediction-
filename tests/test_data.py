from src import config as C
from src.data import clean, make_demo_data, norm_ar, property_type_from_segment


def test_clean_fixes_known_problems():
    out, rep = clean(make_demo_data())
    assert out.duplicated(subset=C.DEDUP_COLS).sum() == 0
    assert out["price_sar"].between(*C.LIMITS["price_sar"]).all()
    assert out["area_m2"].between(*C.LIMITS["area_m2"]).all()
    assert out["lat"].between(*C.SAUDI_BOUNDS["lat"]).all()
    assert out["bedrooms"].max() <= C.MAX_VALUES["bedrooms"]
    assert out["city"].str.istitle().all() and out["city"].eq(out["city"].str.strip()).all()
    assert out[C.FEATURES].isna().sum().sum() == 0
    assert rep["rows_clean"] == len(out) < rep["rows_input"]


def test_property_type_from_segment():
    assert property_type_from_segment("شقق-للبيع") == "Apartment"
    assert property_type_from_segment("فلل-للبيع") == "Villa"
    assert property_type_from_segment("أدوار-للبيع") == "Floor"
    assert property_type_from_segment("دور-للبيع") == "Floor"
    assert property_type_from_segment("أراضي-للبيع") is None


def test_city_normalisation():
    assert norm_ar("أبها ") == norm_ar("ابها")
