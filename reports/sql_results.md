# SQL results (sale listings, asking prices)

## 1. Sale vs rent listings in the database

| listing_type | listings |
|---|---|
| sale | 629013 |
| rent | 179662 |
| other | 2213 |

## 2. Sale listings per year (by last update): data coverage over time

| year | listings |
|---|---|
| 2022 | 190833 |
| 2023 | 332570 |
| 2025 | 3026 |
| 2026 | 102584 |

## 3. Cities with the most sale listings, and their average asking price per m2 (area 50-2000 m2)

| city | listings | avg_price_per_m2 |
|---|---|---|
| الرياض | 298347 | 5,630 |
| جدة | 104179 | 4,068 |
| الدمام | 33592 | 3,519 |
| الخبر | 28448 | 3,266 |
| المدينة المنورة | 15022 | 3,473 |
| مكة المكرمة | 14122 | 5,408 |
| بريدة | 10390 | 1,634 |
| خميس مشيط | 7575 | 2,690 |
| الهفوف | 6852 | 2,570 |
| الطائف | 5778 | 2,727 |

## 4. Which property types dominate? (first part of the listing path)

| segment | listings |
|---|---|
| أراضي-للبيع | 219766 |
| فلل-للبيع | 219198 |
| شقق-للبيع | 121442 |
| عمائر-للبيع | 30412 |
| دور-للبيع | 21428 |
| استراحة-للبيع | 6379 |
| بيت-للبيع | 4264 |
| مزرعة-للبيع | 4070 |
| محلات-للبيع | 2054 |

## 5. Data quality: how many sale listings have impossible values?

| price_too_low | price_too_high | area_too_small | area_too_big | location_outside_saudi |
|---|---|---|---|---|
| 8471 | 4684 | 306 | 27029 | 8 |
