# Saudi Real Estate Price Prediction

End-to-end data science project on real Saudi property listings: SQL profiling of a large database, data cleaning, exploratory analysis, model comparison, and a Streamlit app that estimates an asking price.

**Notebook:** `notebooks/exploration.ipynb`

## Problem

In Saudi cities it is not always easy to know whether a listed property is fairly priced or overpriced so this project estimates a reasonable asking price based on the property type size location and age.

## Data

- **Source:** "Saudi Arabia Real Estate dataset" by Mohd PH on [Kaggle](https://www.kaggle.com/datasets/mohdph/saudi-arabia-real-estate-dataset): public listings scraped from aqar.fm, one SQLite table with 810,888 listings and 46 columns. License CC BY-NC-SA 4.0.
- **Filtering funnel:** 810,888 listings → 629,013 sale listings → 366,332 residential sale listings (apartments, villas, floors, houses; land, buildings, farms, shops and rentals excluded) → 264,913 after cleaning. Models were trained on a random sample of 100,000 of these.
- **Prices are asking prices** from advertisements, not final transaction prices, so the model predicts what sellers ask.
- **Coverage:** sale listings were last updated mostly in 2022 (191K), 2023 (333K) and 2026 (103K); there are almost none in 2024 and only about 3K in 2025.
- **Privacy:** advertiser columns (name, phone, license id) are never loaded, and the raw database is not in this repository.

## Approach

1. **SQL** (`sql/queries.sql`, output in `reports/sql_results.md`): split sale and rent listings, checked coverage per year, listings and price per m2 by city, and counted impossible values (for example 8,471 sale listings under 100,000 SAR and 4,684 above 50 million SAR).
2. **Cleaning** (`src/data.py`): removed 81,445 duplicate listings (about 23% of rows: identical city, district, type, size, price, rooms, age and street width), 1,525 rows with invalid price, area or coordinates, and 8,841 price-per-m2 outliers (IQR rule on the log scale, per property type). Set 11 impossible values to missing and imputed 104,533 missing values with the median per property type. Cities with fewer than 300 clean listings (Najran, Qatif, Yanbu) were dropped.
3. **Features:** city, property type, area, bedrooms, bathrooms, living rooms, property age, street width, latitude and longitude, and listing year.
4. **Modeling** (`src/train.py`): Linear Regression, Random Forest and Hist Gradient Boosting trained on log(price), evaluated on a held-out 20% split plus 3-fold cross-validation.
5. **App** (`app.py`): choose city, district and property details; it returns an estimated asking price.

## Results

Evaluated on a random 20% hold-out of the 100,000 sampled listings.

| Model | MAE (SAR) | Median error | RMSE (SAR) | R2 | CV MAE (SAR) |
|---|---|---|---|---|---|
| Linear Regression | 517,173 | 18.9% | 2,226,120 | -0.552 | 522,451 |
| Random Forest (best) | 236,723 | 8.9% | 575,355 | 0.896 | 247,939 |
| Hist Gradient Boosting | 238,195 | 9.8% | 540,836 | 0.908 | 244,803 |

Random Forest had the lowest median error: half of its predictions are within 8.9% of the asking price. Hist Gradient Boosting has a slightly higher R2 and lower RMSE, so the two are close. Linear Regression is only a baseline: its R2 is negative, which means a few of its predictions are very far off. The typical error of the estimates is around 9%. The project is useful as an initial reference for the price, but it does not replace a certified real estate appraisal.

![Actual vs predicted](reports/figures/actual_vs_predicted.png)
![Feature importance](reports/figures/feature_importance.png)

### Key findings

- Riyadh alone has 298,347 of the 629,013 sale listings (47%), followed by Jeddah (104,179) and Dammam (33,592).
- Average asking price per m2 across all property types (land included) is highest in Riyadh (5,630 SAR) and Makkah (5,408 SAR), then Jeddah (4,068 SAR).
- Location and size matter most: latitude, area and longitude are the strongest drivers of price, followed by property type and city. Bedrooms, bathrooms and street width add almost nothing.
- Predictions follow the actual asking prices closely, but errors grow for very expensive properties (above about 10 million SAR), where the model tends to predict lower than the asking price.

## Limitations

- Asking prices, not sale prices; sellers often negotiate.
- Years are very uneven: nothing in 2024 and almost nothing in 2025, so the model cannot say much about price trends, and the app uses the latest year in the data (2026).
- The score comes from a random split. Near-identical listings (the same building or reposts that differ slightly) can appear in both train and test, so real-world accuracy on new areas or a later period is probably lower. A time-based test is listed under future work.
- Removing exact duplicates also removes some genuinely different but identical units (for example a developer's repeated villas).
- Location in the app is a district centre, and coordinates are only as accurate as what advertisers entered.
- Only a fixed list of 23 cities is mapped (3 of them were then dropped as too small); other places were left out.

## Run it

```bash
pip install -r requirements.txt
# put the SQLite file from Kaggle in the data/ folder
python -m src.run_sql        # SQL results -> reports/sql_results.md
python -m src.train          # clean, train, save model and figures
python -m streamlit run app.py
python -m pytest
```

`python -m src.train --demo` runs the pipeline on synthetic data to check the setup. Never report demo numbers as results.

## Structure

```
src/config.py    settings (features, limits, city names)
src/data.py      loading from SQLite and cleaning
src/train.py     training, evaluation, figures, saved model
src/run_sql.py   runs sql/queries.sql
app.py           Streamlit app
sql/             analysis queries
notebooks/       exploration
tests/           unit tests
reports/         metrics and figures (generated)
```

## Future work

- Time-based validation: train on 2022-2023 listings and test on 2026 listings.
- Train on all 265K cleaned listings instead of a 100K sample, and tune hyperparameters.
- Add rental prices as a second model.

Data: Mohd PH, Kaggle, CC BY-NC-SA 4.0. Listings originate from aqar.fm.
