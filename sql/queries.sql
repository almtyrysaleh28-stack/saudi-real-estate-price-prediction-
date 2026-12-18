-- Run on the Aqar `Listings` table. Prices are ASKING prices. Sale listings have "للبيع" in the path.
-- Run all of them with:  python -m src.run_sql

-- 1. Sale vs rent listings in the database
SELECT CASE WHEN path LIKE '%للبيع%' THEN 'sale' WHEN path LIKE '%للإيجار%' THEN 'rent' ELSE 'other' END AS listing_type,
       COUNT(*) AS listings
FROM Listings GROUP BY listing_type ORDER BY listings DESC;

-- 2. Sale listings per year (by last update): data coverage over time
SELECT strftime('%Y', last_update, 'unixepoch') AS year, COUNT(*) AS listings
FROM Listings WHERE path LIKE '%للبيع%' GROUP BY year ORDER BY year;

-- 3. Cities with the most sale listings, and their average asking price per m2 (area 50-2000 m2)
SELECT city, COUNT(*) AS listings, ROUND(AVG(price * 1.0 / area)) AS avg_price_per_m2
FROM Listings
WHERE path LIKE '%للبيع%' AND area BETWEEN 50 AND 2000 AND price BETWEEN 100000 AND 50000000
GROUP BY city ORDER BY listings DESC LIMIT 10;

-- 4. Which property types dominate? (first part of the listing path)
SELECT substr(path, 2, instr(substr(path, 2), '/') - 1) AS segment, COUNT(*) AS listings
FROM Listings WHERE path LIKE '%للبيع%' GROUP BY segment ORDER BY listings DESC LIMIT 12;

-- 5. Data quality: how many sale listings have impossible values?
SELECT SUM(price < 100000) AS price_too_low,
       SUM(price > 50000000) AS price_too_high,
       SUM(area < 30) AS area_too_small,
       SUM(area > 3000) AS area_too_big,
       SUM("location.lat" < 16 OR "location.lat" > 33) AS location_outside_saudi
FROM Listings WHERE path LIKE '%للبيع%';
