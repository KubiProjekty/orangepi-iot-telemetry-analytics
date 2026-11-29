# 🗺️ Mapa Drogowa Projektu: Od Płytki IoT do Hurtowni Danych w Chmurze

Projekt został zrealizowany jako kompletny rurociąg danych (*End-to-End Data Pipeline*), łączący fizyczny sprzęt, programowanie w Pythonie, bazy SQL, uczenie maszynowe oraz chmurowe narzędzia Business Intelligence.

---

## Moduł 1: Infrastruktura Linux i Zbieranie Danych (Edge & Ingestion)
**Cel:** Zbudowanie własnego, niezależnego mikroserwera zbierającego dane 24/7.

* **Konfiguracja sprzętu (Orange Pi PC Plus):** Instalacja systemu Linux (Armbian), podłączenie zewnętrznej pamięci USB (`/mnt/python_skrypty`) oraz skonfigurowanie dysku sieciowego **Samba**, żeby wygodnie przeglądać pliki z poziomu komputera z Windows.
* **Skrypty pobierające dane (Python + API):**
  * `radar_lotniczy.py` *(co 8 min)* — łączy się z **OpenSky Network API** i zapisuje samoloty w promieniu 100 km od Annopola (numer lotu, kraj, wysokość, prędkość).
  * `pogoda.py` *(co 10 min)* — pobiera temperaturę, ciśnienie, wiatr oraz poziom smogu (**PM2.5** i **PM10**) z **Open-Meteo API** dla trzech miast: **Mińska Mazowieckiego**, **Annopola** i **Krakowa**.
  * `zdrowie_serwera.py` *(co 1 godz.)* — odczytuje z czujników systemowych temperaturę procesora CPU oraz zużycie pamięci RAM samej płytki.
  * `waluty_nbp.py` *(raz dziennie)* — pobiera oficjalne średnie kursy walut z **API NBP**.
* **Automatyzacja (`cron`):** Ustawienie harmonogramu zadań w Linuxie, dzięki czemu wszystkie skrypty odpalają się same w tle, a po każdym zaniku prądu dysk i usługi wstają automatycznie (`@reboot`).

---

## Moduł 2: Wersjonowanie Kodu i Automatyczny Backup (Git & GitHub)
**Cel:** Zabezpieczenie danych przed awarią i zbudowanie publicznego portfolio.

* **Repozytorium GitHub:** Utworzenie publicznego projektu `orangepi-iot-telemetry-analytics` z podziałem na logiczne foldery (`skrypty/`, `dane/`, `analiza/`, `hurtownia_bi/`, `docs/`).
* **Skrypt `auto_backup.sh`:** Automatyczny robot odpalany co godzinę przez `cron`, który pakuje nowe wiersze z plików CSV i wysyła je na GitHuba przy użyciu bezpiecznego tokena dostępu (PAT).

---

## Moduł 3: Czyszczenie Danych, SQL i Machine Learning (Data Science)
**Cel:** Zamiana surowych logów w konkretne wnioski i wykrycie błędów pomiarowych.

* **Czyszczenie danych (*Data Cleaning* w Pandas):** Wykrycie w surowych danych lotniczych błędnych odczytów transponderów ADS-B (prędkości powyżej `8000 km/h`) i wdrożenie twardego filtra odcinającego wartości powyżej `1200 km/h`.
* **Zaawansowany SQL (SQLite w Google Colab):**
  * Łączenie tabel (`JOIN`) oraz eliminacja błędu mnożenia wierszy (*fan-out*) poprzez wcześniejsze uśrednianie danych do pełnych godzin (`GROUP BY`).
  * Wykorzystanie wyrażeń tablicowych (**CTE** `WITH`) oraz funkcji okna (**Window Functions**: `RANK()`, `LAG()`) do badania zmian ciśnienia i ruchu lotniczego w czasie.
* **Weryfikacja domenowa (*Domain Knowledge*):** Porównanie nocnych skoków smogu PM2.5 w Mińsku Mazowieckim (`~54 µg/m³`) z Krakowem (`~45 µg/m³`) i potwierdzenie wyników z oficjalnymi stacjami pomiarowymi **GIOŚ**.
* **Machine Learning (`Random Forest`):** Wytrenowanie modelu klasyfikacyjnego przewidującego typ lotu (*Tranzytowy* vs *Wznoszenie/Zniżanie*) na podstawie wysokości i prędkości — osiągnięta skuteczność: **90.5% (Accuracy)**.

---

## Moduł 4: Monitoring Jakości Danych i Alerty na Żywo (Data Quality)
**Cel:** Natychmiastowe powiadamianie na telefon o awariach sprzętu lub przekroczeniu norm.

* **Bot Telegram (`alerty_telegram.py`):** Skrypt sprawdzający co 15 minut najnowsze odczyty z dysku i wysyłający powiadomienia push na telefon przez **Telegram Bot API** przy przekroczeniu progów (przegrzanie CPU `> 65°C`, wysoki smog `PM2.5 > 50 µg/m³`, silny mróz `< -5°C`).
* **Bezpieczeństwo sekretów:** Oddzielenie tajnych kluczy API (`TOKEN`, `CHAT_ID`) do ukrytego pliku lokalnego `/home/kubi/.telegram_klucze`, dzięki czemu hasła nigdy nie trafiają na publiczny GitHub.

---

## Moduł 5: Hurtownia Danych w Chmurze i Automatyzacja CI/CD (Cloud & Analytics Engineering)
**Cel:** Przeniesienie danych do chmury i ułożenie ich w profesjonalny model analityczny.

* **Google BigQuery:** Utworzenie darmowej hurtowni w chmurze Google z podziałem na warstwę surową (`iot_raw`) oraz warstwę analityczną (`iot_warehouse`).
* **Model Gwiazdy (*Star Schema* — `model_gwiazdy_bigquery.sql`):** Przekształcenie płaskich plików CSV w architekturę hurtowni:
  * **Wymiary (`dim_czas`, `dim_miasta`):** Słowniki opisowe (pora dnia, region, rola miasta) służące do filtrowania.
  * **Fakty (`fact_loty`, `fact_pogoda_smog`):** Tabele z czystymi pomiarami liczbowymi połączone relacjami `1-do-wielu`, co całkowicie eliminuje duplikaty danych.
* **Automatyczny rurociąg CI/CD (GitHub Actions):** Skonfigurowanie darmowego robota (`.github/workflows/sync_bigquery.yml`), który raz dziennie sam pobiera najnowsze pliki CSV z GitHuba, wrzuca je do BigQuery i przebudowuje tabele Modelu Gwiazdy.

---

## Moduł 6: Wizualizacja i Raportowanie Biznesowe (BI & Web App)
**Cel:** Udostępnienie wyników w formie interaktywnych pulpitów dla odbiorcy końcowego.

* **Power BI Desktop (`orangepi_iot_raport.pbix`):**
  * Podłączenie raportu bezpośrednio do **Google BigQuery** i spięcie relacji Modelu Gwiazdy (`1:*`).
  * Napisanie własnych miar analitycznych w języku **DAX** (`CALCULATE`, `DIVIDE`, udział lotów tranzytowych, średni pułap lotu wg pory dnia, średni smog dla Mińska Mazowieckiego).
  * Zbudowanie interaktywnego dashboardu z kartami KPI, wykresem trendu smogu i filtrem pory dnia.
* **Aplikacja Webowa na żywo (Streamlit Cloud — `app.py`):**
  * Stworzenie publicznej, 3-zakładkowej strony internetowej (*Radar Lotniczy*, *Pogoda & Smog*, *Telemetria Orange Pi*) połączonej na żywo z danymi na GitHubie.
  * Dodanie wygładzania wykresów (średnia krocząca), korelacji sprzętowej oraz inteligentnego przerywania linii wykresów podczas przerw w zasilaniu płytki.
