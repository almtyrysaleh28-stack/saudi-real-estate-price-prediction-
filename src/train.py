"""Train, evaluate and save models. Usage:
    python -m src.train            # real data (auto-finds the SQLite file)
    python -m src.train --demo     # synthetic data, pipeline test only
"""
import argparse
import json
import time

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from . import config as C
from .data import clean, load_data


def build_pipeline(model) -> Pipeline:
    prep = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), C.CAT_FEATURES),
        ("num", "passthrough", C.NUM_FEATURES),
    ])
    # Prices are very skewed, so models learn log(price) and we convert back to SAR.
    target_model = TransformedTargetRegressor(regressor=model, func=np.log1p, inverse_func=np.expm1)
    return Pipeline([("prep", prep), ("model", target_model)])


def make_models() -> dict:
    # TODO: add / remove / tune models here
    return {
        "Linear Regression": LinearRegression(),
        "Random Forest": RandomForestRegressor(n_estimators=100, min_samples_leaf=10, max_samples=0.5,
                                               random_state=C.RANDOM_STATE, n_jobs=-1),
        "Hist Gradient Boosting": HistGradientBoostingRegressor(max_iter=300, random_state=C.RANDOM_STATE),
    }


def save_eda_figures(df: pd.DataFrame) -> None:
    sns.set_theme(style="whitegrid")
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    sns.histplot(df[C.TARGET] / 1e6, bins=60, ax=ax[0]).set(title="Sale price distribution", xlabel="Price (million SAR)")
    sns.histplot(np.log10(df[C.TARGET]), bins=60, ax=ax[1]).set(title="Sale price distribution (log10)", xlabel="log10(price in SAR)")
    plt.tight_layout(); plt.savefig(C.FIG_DIR / "price_distribution.png", dpi=150); plt.close()

    order = df.groupby("city")["price_per_m2"].median().sort_values(ascending=False).index
    plt.figure(figsize=(10, 4.5))
    sns.boxplot(data=df, x="city", y="price_per_m2", order=order, showfliers=False)
    plt.title("Asking price per m2 by city"); plt.ylabel("SAR / m2"); plt.xticks(rotation=35, ha="right")
    plt.tight_layout(); plt.savefig(C.FIG_DIR / "price_per_m2_by_city.png", dpi=150); plt.close()

    plt.figure(figsize=(6, 4))
    df["listing_year"].value_counts().sort_index().plot(kind="bar", title="Listings per year (last update)")
    plt.xlabel("Year"); plt.ylabel("Listings"); plt.tight_layout()
    plt.savefig(C.FIG_DIR / "listings_per_year.png", dpi=150); plt.close()

    plt.figure(figsize=(8, 6.5))
    sns.heatmap(df[[C.TARGET] + C.NUM_FEATURES].corr(), annot=True, fmt=".2f", cmap="vlag", center=0, annot_kws={"size": 8})
    plt.title("Correlation matrix"); plt.tight_layout()
    plt.savefig(C.FIG_DIR / "correlation.png", dpi=150); plt.close()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=None, help="path to the SQLite file (default: auto-detect)")
    ap.add_argument("--demo", action="store_true", help="use synthetic data (pipeline test only)")
    args = ap.parse_args()
    t0 = time.time()

    for d in (C.FIG_DIR, C.MODEL_PATH.parent):
        d.mkdir(parents=True, exist_ok=True)

    raw, load_report = load_data(demo=args.demo, db_path=args.db)
    print("Load report:", json.dumps(load_report, indent=2, ensure_ascii=False))
    df, report = clean(raw)
    print("Cleaning report:", json.dumps(report, indent=2, ensure_ascii=False))
    save_eda_figures(df)

    if len(df) > C.MAX_ROWS:
        df = df.sample(C.MAX_ROWS, random_state=C.RANDOM_STATE).reset_index(drop=True)
    report["rows_used_for_training"] = int(len(df))
    print(f"Training on {len(df):,} listings...")

    X, y = df[C.FEATURES], df[C.TARGET]
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=C.TEST_SIZE, random_state=C.RANDOM_STATE)

    results, fitted = {}, {}
    for name, model in make_models().items():
        pipe = build_pipeline(model)
        cv_mae = -cross_val_score(pipe, X_tr, y_tr, cv=C.CV_FOLDS, scoring="neg_mean_absolute_error").mean()
        pipe.fit(X_tr, y_tr)
        pred = pipe.predict(X_te)
        fitted[name] = (pipe, pred)
        results[name] = {"mae": float(mean_absolute_error(y_te, pred)),
                         "rmse": float(np.sqrt(mean_squared_error(y_te, pred))),
                         "r2": float(r2_score(y_te, pred)),
                         "mdape": float(np.median(np.abs(pred - y_te) / y_te)),
                         "cv_mae": float(cv_mae)}
        r = results[name]
        print(f"{name:24s} MAE={r['mae']:>10,.0f}  median error={r['mdape']:.1%}  R2={r['r2']:.3f}")

    best = min(results, key=lambda k: results[k]["mdape"])
    pipe, pred = fitted[best]

    plt.figure(figsize=(5.5, 5.5))
    k = min(3000, len(y_te)); idx = np.random.default_rng(0).choice(len(y_te), k, replace=False)
    plt.scatter(y_te.to_numpy()[idx], pred[idx], s=6, alpha=0.4)
    lim = [y_te.min(), y_te.max()]
    plt.plot(lim, lim, "r--", lw=1); plt.xscale("log"); plt.yscale("log")
    plt.xlabel("Actual asking price (SAR)"); plt.ylabel("Predicted price (SAR)"); plt.title(f"{best}: actual vs predicted")
    plt.tight_layout(); plt.savefig(C.FIG_DIR / "actual_vs_predicted.png", dpi=150); plt.close()

    k = min(3000, len(X_te)); Xs, ys = X_te.iloc[:k], y_te.iloc[:k]
    pi = permutation_importance(pipe, Xs, ys, scoring="neg_mean_absolute_error", n_repeats=3,
                                random_state=C.RANDOM_STATE, n_jobs=1)
    imp = pd.Series(pi.importances_mean, index=C.FEATURES).sort_values()
    imp.plot(kind="barh", figsize=(7, 4.5), title=f"Feature importance ({best})")
    plt.xlabel("Increase in MAE (SAR) when the feature is shuffled")
    plt.tight_layout(); plt.savefig(C.FIG_DIR / "feature_importance.png", dpi=150); plt.close()

    districts = {}
    for city, g in df.groupby("city"):
        top = g.groupby("district").agg(n=(C.TARGET, "size"), lat=("lat", "median"), lng=("lng", "median"))
        top = top.sort_values("n", ascending=False).head(60)
        districts[city] = [{"name": d, "lat": float(r.lat), "lng": float(r.lng)} for d, r in top.iterrows()]
    num_inputs = ["area_m2", "bedrooms", "bathrooms", "living_rooms", "age_years", "street_width"]
    meta = {
        "is_demo": bool(args.demo), "best_model": best, "mae": results[best]["mae"], "mdape": results[best]["mdape"],
        "latest_year": int(df["listing_year"].max()), "districts": districts,
        "property_types": sorted(df["property_type"].unique().tolist()),
        "ranges": {c: [float(df[c].quantile(.01)), float(df[c].quantile(.99))] for c in num_inputs},
        "defaults": {c: float(df[c].median()) for c in num_inputs},
    }
    joblib.dump(pipe, C.MODEL_PATH, compress=3)
    C.META_PATH.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    (C.REPORTS_DIR / "metrics.json").write_text(json.dumps(
        {"is_demo": bool(args.demo), "load": load_report, "cleaning": report, "models": results, "best_model": best},
        indent=2, ensure_ascii=False), encoding="utf-8")

    lines = ["| Model | MAE (SAR) | Median error | RMSE (SAR) | R2 | CV MAE (SAR) |", "|---|---|---|---|---|---|"]
    for k_, v in results.items():
        lines.append(f"| {k_}{' (best)' if k_ == best else ''} | {v['mae']:,.0f} | {v['mdape']:.1%} | {v['rmse']:,.0f} | {v['r2']:.3f} | {v['cv_mae']:,.0f} |")
    (C.REPORTS_DIR / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n" + "\n".join(lines))
    print(f"\nBest model: {best}. Done in {(time.time() - t0) / 60:.1f} min. See reports/results.md")


if __name__ == "__main__":
    main()
