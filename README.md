# 🛰️ Orange Pi IoT Telemetry & Air Traffic Analytics

Kompleksowy projekt **End-to-End Data Engineering, Analytics Engineering & BI** oparty na mikrokomputerze **Orange Pi PC Plus** (Armbian / Linux), zbierającym, walidującym i przetwarzającym w czasie rzeczywistym dane środowiskowe, lotnicze, finansowe oraz telemetryczne.

🗺️ **Szczegółowa Mapa Drogowa Projektu (z fragmentami kodu):** [docs/MAPA_PROJEKTU.md](docs/MAPA_PROJEKTU.md)

🔗 **Live Dashboard (Streamlit Cloud):** [orangepi-iot-radar.streamlit.app](https://streamlit.app)

---

## 🏗️ Architektura Systemu i Pełny Pipeline (ELT + CI/CD)

1. **Warstwa Edge & Ingestion (Orange Pi PC Plus + Python + `cron`):**
   * `samoloty.py` *(co 8 min)* — odpytuje **OpenSky Network API** (strefa 100 km wokół Annopola).
   * `pogoda.py` *(co 10 min)* — pobiera pogodę i jakość powietrza (**PM2.5 / PM10**) z **Open-Meteo API** dla 3 lokalizacji: **Mińsk Mazowiecki**, **Annopol** oraz **Kraków**.
   * `zdrowie_serwera.py` *(co 1 godz.)* — monitoruje temperaturę rdzenia CPU (`thermal_zone0`) oraz zużycie RAM.
   * `kursy_walut.py` *(raz dziennie)* — pobiera oficjalne kursy walut z **API NBP**.
2. **Warstwa Data Quality & Alerting (`skrypty/alerty_telegram.py`):**
   * Automatyczny skrypt monitorujący co 15 minut progi alarmowe (**CPU > 65°C**, **Smog PM2.5 > 50 µg/m³**, **Mróz < -5°C**) i wysyłający powiadomienia push na telefon przez **Telegram Bot API** (klucze izolowane lokalnie poza repozytorium).
3. **Warstwa CI/CD & Cloud Data Warehouse (GitHub Actions -> Google BigQuery):**
   * **Automatyczny pipeline ETL (`.github/workflows/sync_bigquery.yml`):** Harmonogram GitHub Actions codziennie synchronizuje pliki CSV z warstwą surową `iot_raw` w **Google BigQuery** oraz uruchamia skrypt transformacji SQL.
   * **Model Gwiazdy (`hurtownia_bi/model_gwiazdy_bigquery.sql`):** Warstwa analityczna `iot_warehouse` podzielona na tabele wymiarów (`dim_czas`, `dim_miasta`) oraz faktów (`fact_loty`, `fact_pogoda_smog`) z agregacją godzinową eliminującą błąd złączeń *fan-out*.
4. **Warstwa Business Intelligence & Prezentacji:**
   * **Power BI Desktop (`hurtownia_bi/orangepi_iot_raport.pbix`):** Interaktywny raport połączony bezpośrednio z Google BigQuery z autorskimi miarami w języku **DAX** (`CALCULATE`, `DIVIDE`, udział lotów tranzytowych, średni pułap lotów wg pory dnia).
   * **Streamlit Cloud (`app.py`):** 4-zakładkowa aplikacja webowa (*Radar Lotniczy* z Mapą Świata i różą kierunków, *Pogoda 3-zakładkowa aplikacja webowa (*Radar Lotniczy*, *Pogoda & Smog*, *Telemetria Orange Pi*) Smog* z Mapą Polski i korelacją wiatru, *Telemetria Orange Pi* z zegarami Gauge oraz *Kursy Walut NBP* z kalkulatorem historycznym) ze średnią kroczącą, korelacją sprzętową i obsługą przerw w zasilaniu.

---

## 🔍 Kluczowe Wnioski z Analizy Danych (Python / SQL / ML)

* **Anomalie transponderów ADS-B (Data Cleaning):** W surowych danych z OpenSky wykryto błędy odczytu prędkości sięgające `8262 km/h` — wdrożono regułę walidacji odfiltrowującą obiekty powyżej `1200 km/h`.
* **Dobowa charakterystyka ruchu lotniczego:** W godzinach dziennych dominują przeloty krajowe i operacje na niższym pułapie, natomiast nocą (`23:00–05:00`) przeważa ruch tranzytowy powyżej `9 000 m` (m.in. kierunki Turcja, Malta, Węgry).
* **Jakość powietrza (weryfikacja z danymi GIOŚ):** W okresie grzewczym nocne stężenia pyłu **PM2.5** w mniejszych miastach z zabudową jednorodzinną (Mińsk Mazowiecki: szczyty do `~54 µg/m³`) przewyższają uśrednione tło miejskie Krakowa (`~45 µg/m³`), co odzwierciedla efekt krakowskiej uchwały antysmogowej.
* **Machine Learning (`Random Forest`):** Klasyfikator przewidujący typ lotu (*Tranzyt* vs *Wznoszenie/Zniżanie*) na podstawie pułapu i prędkości osiągnął **90.5% skuteczności (Accuracy)** na zbiorze testowym.

---

## 📁 Struktura Repozytorium

* `.github/workflows/` — automatyczny pipeline CI/CD ładujący dane do **Google BigQuery** (`sync_bigquery.yml`).
* `hurtownia_bi/` — skrypt SQL budujący **Model Gwiazdy** w **Google BigQuery** (`model_gwiazdy_bigquery.sql`).
* `skrypty/` — skrypty zbierające dane i wysyłające alerty na Telegrama (`samoloty.py`, `pogoda.py`, `zdrowie_serwera.py`, `kursy_walut.py`, `alerty_telegram.py`).
* `dane/` — automatycznie aktualizowane zbiory CSV oraz plik raportu **Power BI** (`orangepi_iot_raport.pbix`).
* `analiza/` — notatniki badawcze z analizą eksploracyjną, zaawansowanym SQL (`CTE`, `RANK`, `LAG`) oraz modelem ML.
* `app.py` — kod aplikacji webowej w **Streamlit**.


### 📡 Rozszerzenie: Multi-Node Edge IoT + RTL-SDR (`orangepi-sdr`)
Projekt został rozbudowany o **drugi niezależny serwer brzegowy Linux (Orange Pi + odbiornik USB RTL-SDR RTL2832U)** pracujący równolegle w sieci:
- **Ciągły nasłuch radiowy 24/7 (`systemd` + `rtl_433`):** Przechwytywanie na żywo transmisji w paśmie **433.92 MHz** (m.in. lokalne stacje pogodowe `Nexus-TH` oraz piloty samochodowe `Ford-CarRemote` ze zmiennym kodem *rolling code*).
- **Fuzja danych fizycznych i chmurowych:** Zestawienie w czasie rzeczywistym temperatury i wilgotności odebranej bezpośrednio z anteny z prognozą z Open-Meteo API (`5. zakładka w Streamlit: Eter Radiowy 433 MHz`).

### Moduł 7: Multi-Node Edge IoT & Odbiornik Radiowy RTL-SDR (`orangepi-sdr`)

Cel: Rozbudowa architektury o drugi niezależny serwer brzegowy Linux odbierający fizyczne sygnały radiowe z powietrza i łączący je z danymi z chmury.

* **Ciągły nasłuch radiowy 24/7 (`systemd` + `rtl_433`):** Usługa systemowa `rtl433-nasluch.service` przechwytująca na żywo transmisje w paśmie `433.92 MHz` (lokalne czujniki pogodowe `Nexus-TH` oraz piloty samochodowe `Ford-CarRemote` ze zmiennym kodem *rolling code*).
* **Fuzja danych fizycznych i API (`app.py`):** Rozbudowa aplikacji Streamlit do **5 zakładek** (dodanie modułu *Kursy Walut NBP* oraz *Eter Radiowy 433 MHz* porównującego temperaturę i wilgotność z anteny z prognozą Open-Meteo).
