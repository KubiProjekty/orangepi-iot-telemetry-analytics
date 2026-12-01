# 🛰️ Orange Pi Edge IoT & SDR Telemetry Analytics

Dwuwęzłowy, w pełni autonomiczny system **Edge Computing, IoT oraz nasłuchu radiowego RTL-SDR** oparty na dwóch komputerach jednopłytkowych **Orange Pi**, lokalnej bazie **SQLite**, repozytorium **GitHub**, hurtowni **Google BigQuery** oraz chmurowym dashboardzie **Streamlit** i **Power BI**.

---

## 🏗️ Architektura Systemu (2 Węzły Brzegowe / Edge Nodes)

### 🟢 Węzeł 1: `orangepipcplus` (API, Dane Środowiskowe & ETL)
* **Pogoda i klimat (IMGW-PIB):** Automatyczny pobór oficjalnych pomiarów synoptycznych ze stacji państwowych IMGW (Kraków, Siedlce / Mińsk Mazowiecki, Sandomierz / Annopol) z zapasowym mechanizmem Open-Meteo.
* **Jakość powietrza (GIOŚ & Sensor.Community):** Referencyjne odczyty pyłów zawieszonych **PM2.5 i PM10** ze stacji państwowej GIOŚ w Krakowie oraz mediana z fizycznych czujników laserowych Sensor.Community dla mniejszych miejscowości.
* **Ruch lotniczy i finanse:** Monitorowanie przestrzeni powietrznej nad Warszawą i Mińskiem Mazowieckim oraz kursów walut (NBP).
* **Telemetria sprzętowa:** Ciągły monitoring temperatury CPU, użycia RAM i wolnego miejsca na nośniku USB.

### 🟣 Węzeł 2: `orangepi-sdr` (Odbiornik Radiowy RTL-SDR & Radar LIVE)
* **Dwupasmowy nasłuch radiowy (`tryb433` / `tryb1090`):** Przełączane usługi `systemd` obsługujące odbiornik RTL-SDR z anteną dipolową w Mińsku Mazowieckim:
  * **433,92 MHz (`rtl_433`):** Dekodowanie ramek radiowych z lokalnych stacji pogodowych, czujników temperatury i wilgotności w eterze.
  * **1090 MHz ADS-B (`dump1090-mutability`):** Odbiór na żywo depesz transponderów lotniczych (pozycja GPS, wysokość, prędkość, kurs, numer rejsu).
* **Radar LIVE (odświeżanie co 1s) w chmurze:** Lokalny serwer mapy HTTP (`:8088`) wystawiony bezpiecznie przez szyfrowany tunel **Cloudflare Tunnel (`HTTPS`)** z automatyczną aktualizacją adresu po restarcie płytki (`radar-live.service`) bezpośrednio wewnątrz aplikacji Streamlit.
* **Telemetria węzła SDR:** Niezależne zbieranie parametrów pracy (CPU, RAM, pamięć USB 116 GB) z przełącznikiem węzłów w dashboardzie.

---

## 📊 Dashboard Analityczny (7 Zakładek w Streamlit)

1. **🌤️ Pogoda i Klimat** — porównanie temperatur, wilgotności, ciśnienia i wiatru ze stacji IMGW.
2. **🌫️ Jakość Powietrza (Smog)** — analiza stężeń PM2.5 i PM10 z podziałem na strefy norm jakości powietrza.
3. **✈️ Ruch Lotniczy (Warszawa)** — statystyki przelotów, prędkości i wysokości maszyn.
4. **💱 Kursy Walut** — notowania walutowe NBP.
5. **🖥️ Telemetria Orange Pi** — wspólny widok zdrowia obu serwerów brzegowych (`orangepipcplus` oraz `orangepi-sdr`).
6. **📻 Eter Radiowy 433 MHz** — analiza odebranych czujników radiowych z okolicy.
7. **🛰️ Radar SDR 1090 MHz vs API** + **📺 Radar LIVE (1s)** — zestawienie własnego zasięgu anteny z danymi sieciowymi oraz podgląd radaru na żywo co 1 sekundę.

---

## 🗺️ Roadmapa Projektu

- [x] **Etap 1:** Budowa pierwszego węzła `orangepipcplus`, lokalnej bazy SQLite i automatycznej synchronizacji z GitHub.
- [x] **Etap 2:** Wdrożenie 7-zakładkowego dashboardu w Streamlit Cloud oraz integracja z Google BigQuery i Power BI.
- [x] **Etap 3:** Przełączenie danych pogodowych i smogowych na oficjalne stacje państwowe **IMGW-PIB** oraz **GIOŚ**.
- [x] **Etap 4:** Uruchomienie drugiego węzła `orangepi-sdr` z odbiornikiem RTL-SDR, przełącznikiem pasm `433 MHz / 1090 MHz`, wspólną telemetrią sprzętową oraz streamingiem **Radar LIVE (1s)** przez tunel HTTPS Cloudflare z autostartem `systemd`.
- [ ] **Etap 5 (W toku):** Rozszerzenie hurtowni **Google BigQuery** o tabele radiowe (`historia_sdr_433`, `historia_sdr_1090`, `historia_minsk_api_loty`) i dodanie strony raportowej SDR w **Power BI**.
- [ ] **Etap 6 (Planowane):** Alerty progowe (Telegram / e-mail) przy przekroczeniu norm smogu lub pojawieniu się rzadkich statków powietrznych w zasięgu anteny.
