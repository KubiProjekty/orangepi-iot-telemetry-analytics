-- ============================================================================
-- HURTOWNIA DANYCH GOOGLE BIGQUERY: MODEL GWIAZDY (STAR SCHEMA)
-- Zrodlo: Surowe dane IoT z Orange Pi PC Plus (dataset: iot_raw)
-- Cel: Warstwa analityczna pod Power BI Desktop & DAX (dataset: iot_warehouse)
-- ============================================================================

-- 1. WYMIAR MIAST (dim_miasta)
CREATE OR REPLACE TABLE `orangepi-iot-warehouse.iot_warehouse.dim_miasta` AS
SELECT
  ROW_NUMBER() OVER (ORDER BY Miasto) AS id_miasta,
  Miasto AS nazwa_miasta,
  CASE
    WHEN Miasto LIKE '%Minsk%' THEN 'Mazowieckie (Serwer Orange Pi)'
    WHEN Miasto = 'Annopol' THEN 'Lubelskie (Centrum Radaru)'
    WHEN Miasto = 'Krakow' THEN 'Malopolskie (Punkt Referencyjny)'
    ELSE 'Inne'
  END AS region_rola
FROM (
  SELECT DISTINCT Miasto FROM `orangepi-iot-warehouse.iot_raw.pogoda`
);

-- 2. WYMIAR CZASU (dim_czas - agregacja godzinowa eliminujaca blad fan-out)
CREATE OR REPLACE TABLE `orangepi-iot-warehouse.iot_warehouse.dim_czas` AS
WITH wszystkie_godziny AS (
  SELECT DISTINCT TIMESTAMP_TRUNC(Data, HOUR) AS godzina_klucz FROM `orangepi-iot-warehouse.iot_raw.loty`
  UNION DISTINCT
  SELECT DISTINCT TIMESTAMP_TRUNC(Data, HOUR) AS godzina_klucz FROM `orangepi-iot-warehouse.iot_raw.pogoda`
  UNION DISTINCT
  SELECT DISTINCT TIMESTAMP_TRUNC(Data, HOUR) AS godzina_klucz FROM `orangepi-iot-warehouse.iot_raw.zdrowie`
)
SELECT
  godzina_klucz,
  DATE(godzina_klucz) AS data_dzien,
  EXTRACT(HOUR FROM godzina_klucz) AS godzina,
  CASE
    WHEN EXTRACT(HOUR FROM godzina_klucz) BETWEEN 6 AND 11 THEN '1. Rano (06-11)'
    WHEN EXTRACT(HOUR FROM godzina_klucz) BETWEEN 12 AND 17 THEN '2. Popoludnie (12-17)'
    WHEN EXTRACT(HOUR FROM godzina_klucz) BETWEEN 18 AND 22 THEN '3. Wieczor (18-22)'
    ELSE '4. Noc (23-05)'
  END AS pora_dnia
FROM wszystkie_godziny;

-- 3. TABELA FAKTOW: POGODA I SMOG (fact_pogoda_smog)
CREATE OR REPLACE TABLE `orangepi-iot-warehouse.iot_warehouse.fact_pogoda_smog` AS
WITH pog_h AS (
  SELECT
    TIMESTAMP_TRUNC(Data, HOUR) AS godzina_klucz,
    Miasto,
    ROUND(AVG(Temp_C), 2) AS avg_temp_c,
    ROUND(AVG(Cisnienie_hPa), 1) AS avg_cisnienie_hpa,
    ROUND(AVG(Wiatr_kmh), 1) AS avg_wiatr_kmh
  FROM `orangepi-iot-warehouse.iot_raw.pogoda`
  GROUP BY 1, 2
),
smog_h AS (
  SELECT
    TIMESTAMP_TRUNC(Data, HOUR) AS godzina_klucz,
    Miasto,
    ROUND(AVG(PM2_5), 2) AS avg_pm2_5
  FROM `orangepi-iot-warehouse.iot_raw.smog`
  GROUP BY 1, 2
)
SELECT
  p.godzina_klucz,
  m.id_miasta,
  p.avg_temp_c,
  p.avg_cisnienie_hpa,
  p.avg_wiatr_kmh,
  s.avg_pm2_5
FROM pog_h p
LEFT JOIN smog_h s ON p.godzina_klucz = s.godzina_klucz AND p.Miasto = s.Miasto
LEFT JOIN `orangepi-iot-warehouse.iot_warehouse.dim_miasta` m ON p.Miasto = m.nazwa_miasta;

-- 4. TABELA FAKTOW: RUCH LOTNICZY (fact_loty)
CREATE OR REPLACE TABLE `orangepi-iot-warehouse.iot_warehouse.fact_loty` AS
SELECT
  TIMESTAMP_TRUNC(Data, HOUR) AS godzina_klucz,
  Data AS dokladny_czas,
  ICAO24,
  Numer_Lotu,
  Kraj_Pochodzenia,
  Wysokosc_m,
  Predkosc_kmh,
  CASE WHEN Wysokosc_m >= 9000 THEN 'Tranzyt (>= 9 km)' ELSE 'Wznoszenie/Znizanie (< 9 km)' END AS profil_lotu
FROM `orangepi-iot-warehouse.iot_raw.loty`;
