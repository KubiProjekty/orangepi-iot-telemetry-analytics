# 🗺️ Mapa Drogowa Projektu: Od Płytki IoT do Hurtowni Danych w Chmurze

Projekt został zrealizowany jako kompletny rurociąg danych (*End-to-End Data Pipeline*), łączący fizyczny sprzęt, programowanie w Pythonie, bazy SQL, uczenie maszynowe oraz chmurowe narzędzia Business Intelligence.

> 💡 **Wskazówka:** Kliknij dowolny przycisk **`▶ Pokaż kod...`** poniżej, aby rozwinąć użyty fragment kodu (Python, SQL, DAX, Bash) oraz przejść bezpośrednio do pełnego pliku w repozytorium.

---

## Moduł 1: Infrastruktura Linux i Zbieranie Danych (Edge & Ingestion)
**Cel:** Zbudowanie własnego, niezależnego mikroserwera zbierającego dane 24/7.

* **Konfiguracja sprzętu (Orange Pi PC Plus):** Instalacja systemu Linux (Armbian), podłączenie zewnętrznej pamięci USB (`/mnt/python_skrypty`) oraz skonfigurowanie dysku sieciowego **Samba**, żeby wygodnie przeglądać pliki z poziomu komputera z Windows.
* **Skrypty pobierające dane (Python + API):**
  * [`skrypty/samoloty.py`](../skrypty/samoloty.py) *(co 8 min)* — łączy się z **OpenSky Network API** i zapisuje samoloty w promieniu 100 km od Annopola.
  * [`skrypty/pogoda.py`](../skrypty/pogoda.py) *(co 10 min)* — pobiera temperaturę, ciśnienie, wiatr oraz poziom smogu (**PM2.5** i **PM10**) z **Open-Meteo API** dla 3 miast: **Mińska Mazowieckiego**, **Annopola** i **Krakowa**.
  * [`skrypty/zdrowie_serwera.py`](../skrypty/zdrowie_serwera.py) *(co 1 godz.)* — odczytuje z czujników systemowych temperaturę procesora CPU oraz zużycie pamięci RAM.
  * [`skrypty/kursy_walut.py`](../skrypty/kursy_walut.py) *(raz dziennie)* — pobiera oficjalne średnie kursy walut z **API NBP**.
* **Automatyzacja (`cron`):** Ustawienie harmonogramu zadań w Linuxie, dzięki czemu wszystkie skrypty odpalają się same w tle, a po zaniku prądu usługi wstają automatycznie (`@reboot`).

<details>
<summary><b>▶ Pokaż kod: Harmonogram zadań Linux (crontab) oraz odczyt temperatury CPU</b></summary>

**Harmonogram `crontab` na Orange Pi:**
```bash
@reboot sleep 15 && mount /dev/sda1 /mnt/python_skrypty && systemctl restart smbd
*/8 * * * * python3 /mnt/python_skrypty/samoloty.py
*/10 * * * * python3 /mnt/python_skrypty/pogoda.py
0 * * * * python3 /mnt/python_skrypty/zdrowie_serwera.py
*/15 * * * * python3 /home/kubi/orangepi-iot-telemetry-analytics/skrypty/alerty_telegram.py
5 * * * * /home/kubi/orangepi-iot-telemetry-analytics/auto_backup.sh
```

**Odczyt temperatury rdzenia CPU w Pythonie ([`skrypty/zdrowie_serwera.py`](../skrypty/zdrowie_serwera.py)):**
```python
with open("/sys/class/thermal/thermal_zone0/temp", "r") as f:
    temp_cpu = round(int(f.read().strip()) / 1000.0, 1)
```
</details>

---

## Moduł 2: Wersjonowanie Kodu i Automatyczny Backup (Git & GitHub)
**Cel:** Zabezpieczenie danych przed awarią i zbudowanie publicznego portfolio.

* **Repozytorium GitHub:** Utworzenie publicznego projektu z podziałem na logiczne foldery (`skrypty/`, `dane/`, `analiza/`, `hurtownia_bi/`, `docs/`).
* **Skrypt [`auto_backup.sh`](../auto_backup.sh):** Automatyczny robot odpalany co godzinę przez `cron`, który pakuje nowe wiersze z plików CSV i wysyła je na GitHuba.

<details>
<summary><b>▶ Pokaż kod: Automatyczny backup na GitHuba (Bash)</b></summary>

Fragment pliku [`auto_backup.sh`](../auto_backup.sh):
```bash
cp /mnt/python_skrypty/*.csv /home/kubi/orangepi-iot-telemetry-analytics/dane/
cd /home/kubi/orangepi-iot-telemetry-analytics
git add dane/*.csv
git commit -m "Auto-update danych CSV: $(date +'%Y-%m-%d %H:%M')"
git push origin main
```
</details>

---

## Moduł 3: Czyszczenie Danych, SQL i Machine Learning (Data Science)
**Cel:** Zamiana surowych logów w konkretne wnioski i wykrycie błędów pomiarowych.

* **Czyszczenie danych (*Data Cleaning* w Pandas):** Wykrycie w surowych danych lotniczych błędnych odczytów transponderów ADS-B (prędkości powyżej `8000 km/h`) i wdrożenie twardego filtra odcinającego wartości powyżej `1200 km/h`.
* **Zaawansowany SQL (SQLite w Google Colab):** Łączenie tabel (`JOIN`), eliminacja błędu mnożenia wierszy (*fan-out*) poprzez agregację godzinową (`GROUP BY`) oraz użycie wyrażeń tablicowych (**CTE** `WITH`) i funkcji okna (**Window Functions**: `RANK()`, `LAG()`).
* **Machine Learning (`Random Forest`):** Wytrenowanie modelu klasyfikacyjnego przewidującego typ lotu (*Tranzytowy* vs *Wznoszenie/Zniżanie*) — skuteczność **90.5% (Accuracy)**.
* 📂 **Pełne notatniki z analizą:** [`01_eksploracja_i_czyszczenie.ipynb`](../analiza/01_eksploracja_i_czyszczenie.ipynb) | [`02_zaawansowany_sql.ipynb`](../analiza/02_zaawansowany_sql.ipynb) | [`03_machine_learning_predykcja.ipynb`](../analiza/03_machine_learning_predykcja.ipynb)

<details>
<summary><b>▶ Pokaż kod: Data Cleaning (Pandas), Zaawansowany SQL oraz Random Forest (Scikit-Learn)</b></summary>

**1. Czyszczenie anomalii prędkości ADS-B (Python / Pandas):**
```python
df_loty = df_loty[df_loty['Predkosc_kmh'] <= 1200].copy()
df_loty['Miasto'] = df_loty['Miasto'].str.replace('_', ' ')
```

**2. Analiza zmian ciśnienia i rankingu lotów (SQL — CTE + Window Functions):**
```sql
WITH pogoda_godzinowa AS (
    SELECT strftime('%Y-%m-%d %H:00', Data) AS Godzina,
           AVG(Cisnienie_hPa) AS Sr_Cisnienie
    FROM pogoda
    WHERE Miasto = 'Annopol'
    GROUP BY 1
)
SELECT Godzina,
       ROUND(Sr_Cisnienie, 1) AS Cisnienie,
       ROUND(Sr_Cisnienie - LAG(Sr_Cisnienie) OVER (ORDER BY Godzina), 2) AS Zmiana_hPa
FROM pogoda_godzinowa;
```

**3. Klasyfikator Machine Learning (Python / Scikit-Learn):**
```python
from sklearn.ensemble import RandomForestClassifier

df_loty['Czy_Tranzyt'] = (df_loty['Wysokosc_m'] >= 9000).astype(int)
model = RandomForestClassifier(n_estimators=100, random_state=42)
model.fit(X_train, y_train)
# Wynik na zbiorze testowym: 90.5% Accuracy
```
</details>

---

## Moduł 4: Monitoring Jakości Danych i Alerty na Żywo (Data Quality)
**Cel:** Natychmiastowe powiadamianie na telefon o awariach sprzętu lub przekroczeniu norm.

* **Bot Telegram ([`skrypty/alerty_telegram.py`](../skrypty/alerty_telegram.py)):** Skrypt sprawdzający co 15 minut najnowsze odczyty z dysku i wysyłający powiadomienia push na telefon przez **Telegram Bot API** przy przekroczeniu progów (**CPU > 65°C**, **Smog PM2.5 > 50 µg/m³**, **Mróz < -5°C**).
* **Bezpieczeństwo sekretów:** Oddzielenie kluczy API (`TOKEN`, `CHAT_ID`) do lokalnego pliku `/home/kubi/.telegram_klucze` poza repozytorium Git.

<details>
<summary><b>▶ Pokaż kod: System alertów push na Telegrama (Python)</b></summary>

Fragment pliku [`skrypty/alerty_telegram.py`](../skrypty/alerty_telegram.py):
```python
alerty = []
if temp_minsk is not None and temp_minsk < -5.0:
    alerty.append(f"🥶 Silny mróz w Mińsku Mazowieckim: {temp_minsk:.1f}°C")
if pm25_minsk is not None and pm25_minsk > 50.0:
    alerty.append(f"🌫️ Wysoki smog PM2.5 w Mińsku Maz.: {pm25_minsk:.1f} µg/m³")
if temp_cpu is not None and temp_cpu > 65.0:
    alerty.append(f"🔥 Przegrzanie CPU Orange Pi: {temp_cpu:.1f}°C")

if alerty:
    wyslij_telegram("🚨 ALERT MONITORINGU ORANGE PI:\n\n" + "\n".join(alerty))
```
</details>

---

## Moduł 5: Hurtownia Danych w Chmurze i Automatyzacja CI/CD (Cloud & Analytics Engineering)
**Cel:** Przeniesienie danych do chmury i ułożenie ich w profesjonalny model analityczny.

* **Google BigQuery & Model Gwiazdy ([`hurtownia_bi/model_gwiazdy_bigquery.sql`](../hurtownia_bi/model_gwiazdy_bigquery.sql)):** Rozdzielenie surowych tabel (`iot_raw`) na wymiary (`dim_czas`, `dim_miasta`) oraz fakty (`fact_loty`, `fact_pogoda_smog`) połączone relacjami `1-do-wielu`.
* **Automatyczny rurociąg CI/CD ([`.github/workflows/sync_bigquery.yml`](../.github/workflows/sync_bigquery.yml)):** Darmowy robot GitHub Actions codziennie synchronizuje pliki CSV z BigQuery i przebudowuje tabele Modelu Gwiazdy.

<details>
<summary><b>▶ Pokaż kod: Tworzenie wymiaru czasu i tabeli faktów (BigQuery SQL)</b></summary>

Fragment pliku [`hurtownia_bi/model_gwiazdy_bigquery.sql`](../hurtownia_bi/model_gwiazdy_bigquery.sql):
```sql
CREATE OR REPLACE TABLE `orangepi-iot-warehouse.iot_warehouse.dim_czas` AS
SELECT DISTINCT
  TIMESTAMP_TRUNC(Data, HOUR) AS godzina_klucz,
  DATE(TIMESTAMP_TRUNC(Data, HOUR)) AS data_dzien,
  EXTRACT(HOUR FROM TIMESTAMP_TRUNC(Data, HOUR)) AS godzina,
  CASE
    WHEN EXTRACT(HOUR FROM TIMESTAMP_TRUNC(Data, HOUR)) BETWEEN 6 AND 11 THEN '1. Rano (06-11)'
    WHEN EXTRACT(HOUR FROM TIMESTAMP_TRUNC(Data, HOUR)) BETWEEN 12 AND 17 THEN '2. Popoludnie (12-17)'
    WHEN EXTRACT(HOUR FROM TIMESTAMP_TRUNC(Data, HOUR)) BETWEEN 18 AND 22 THEN '3. Wieczor (18-22)'
    ELSE '4. Noc (23-05)'
  END AS pora_dnia
FROM `orangepi-iot-warehouse.iot_raw.loty`;
```
</details>

---

## Moduł 6: Wizualizacja i Raportowanie Biznesowe (BI & Web App)
**Cel:** Udostępnienie wyników w formie interaktywnych pulpitów dla odbiorcy końcowego.

* **Power BI Desktop ([`hurtownia_bi/orangepi_iot_raport.pbix`](../hurtownia_bi/orangepi_iot_raport.pbix)):** Interaktywny raport połączony bezpośrednio z **Google BigQuery** z własnymi miarami w języku **DAX**.
* **Aplikacja Webowa na żywo ([`app.py`](../app.py)):** Publiczny dashboard w **Streamlit Cloud** ([orangepi-iot-radar.streamlit.app](https://streamlit.app)) z obsługą przerw w zasilaniu (`connectgaps=False`) oraz średnią kroczącą.

<details>
<summary><b>▶ Pokaż kod: Miary analityczne DAX (Power BI) oraz wykres ze średnią kroczącą (Streamlit)</b></summary>

**1. Miary w języku DAX ([`hurtownia_bi/orangepi_iot_raport.pbix`](../hurtownia_bi/orangepi_iot_raport.pbix)):**
```dax
Liczba Przelotów = COUNTROWS(fact_loty)

% Lotów Tranzytowych = 
DIVIDE(


    CALCULATE(COUNTROWS(fact_loty), fact_loty[profil_lotu] = "Tranzyt (>= 9 km)"),
    COUNTROWS(fact_loty),
    0
)

Średni Smog PM2.5 Mińsk = 
CALCULATE(
    AVERAGE(fact_pogoda_smog[avg_pm2_5]),
    CONTAINSSTRING(dim_miasta[nazwa_miasta], "Minsk")
)

</details>

---

</details>

---

### Moduł 7: Multi-Node Edge IoT & Odbiornik Radiowy RTL-SDR (`orangepi-sdr`)

Cel: Rozbudowa architektury o drugi niezależny serwer brzegowy Linux odbierający fizyczne sygnały radiowe z powietrza i łączący je z danymi z chmury.

* **Ciągły nasłuch radiowy 24/7 (`systemd` + `rtl_433`):** Usługa systemowa `rtl433-nasluch.service` przechwytująca na żywo transmisje w paśmie `433.92 MHz` (lokalne czujniki pogodowe `Nexus-TH` oraz piloty samochodowe `Ford-CarRemote` ze zmiennym kodem *rolling code*).
* **Fuzja danych fizycznych i API (`app.py`):** Rozbudowa aplikacji Streamlit do **5 zakładek** (dodanie modułu *Kursy Walut NBP* oraz *Eter Radiowy 433 MHz* porównującego temperaturę i wilgotność z anteny z prognozą Open-Meteo).
</details>

---

### Moduł 7: Multi-Node Edge IoT & Odbiornik Radiowy RTL-SDR (`orangepi-sdr`)

Cel: Rozbudowa architektury o drugi niezależny serwer brzegowy Linux odbierający fizyczne sygnały radiowe z powietrza i łączący je z danymi z chmury.

* **Ciągły nasłuch radiowy 24/7 (`systemd` + `rtl_433`):** Usługa systemowa `rtl433-nasluch.service` przechwytująca na żywo transmisje w paśmie `433.92 MHz` (lokalne czujniki pogodowe `Nexus-TH` oraz piloty samochodowe `Ford-CarRemote` ze zmiennym kodem *rolling code*).
* **Fuzja danych fizycznych i API (`app.py`):** Rozbudowa aplikacji Streamlit do **5 zakładek** (dodanie modułu *Kursy Walut NBP* oraz *Eter Radiowy 433 MHz* porównującego temperaturę i wilgotność z anteny z prognozą Open-Meteo).
