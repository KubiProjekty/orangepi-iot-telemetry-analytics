import requests
import sqlite3
import os
import statistics
from datetime import datetime

miasta = {
    "Annopol": (50.8842, 21.8594),
    "Krakow": (50.0647, 19.9450),
    "Minsk Mazowiecki": (52.1794, 21.5725)
}

teraz = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
conn = sqlite3.connect("/mnt/python_skrypty/moje_dane.db")
conn.execute("CREATE TABLE IF NOT EXISTS smog (data TEXT, miasto TEXT, pm2_5 REAL, pm10 REAL)")

h_pog = ".".join(["api", "open-meteo", "com"])
h_smog = ".".join(["air-quality-api", "open-meteo", "com"])
h_sc = ".".join(["data", "sensor", "community"])

url_pogoda = f"https://{h_pog}/v1/forecast"
url_smog_fallback = f"https://{h_smog}/v1/air-quality"

plik_smog = "/mnt/python_skrypty/historia_smogu.csv"
czy_nowy_smog = not os.path.exists(plik_smog)

def pobierz_realny_smog(lat, lon):
    if abs(lat - 50.0647) < 0.05:
        try:
            g = ".".join(["api", "gios", "gov", "pl"])
            r25 = requests.get(f"https://{g}/pjp-api/rest/data/getData/2750", timeout=10).json()
            r10 = requests.get(f"https://{g}/pjp-api/rest/data/getData/2747", timeout=10).json()
            v25 = next(x["value"] for x in r25.get("values", []) if x.get("value") is not None)
            v10 = next(x["value"] for x in r10.get("values", []) if x.get("value") is not None)
            return round(float(v25), 1), round(float(v10), 1), "GIOS Krakow (Al. Krasinskiego)"
        except Exception:
            pass
    for promien in (15, 35):
        try:
            u = f"https://{h_sc}/airrohr/v1/filter/area={lat},{lon},{promien}"
            r = requests.get(u, headers={"User-Agent": "OrangePi-IoT/1.0"}, timeout=12).json()
            pm25_lista, pm10_lista = [], []
            for stacja in r:
                for val in stacja.get("sensordatavalues", []):
                    typ = val.get("value_type")
                    try:
                        v = float(val.get("value"))
                        if typ == "P2" and 0 <= v <= 250:
                            pm25_lista.append(v)
                        elif typ == "P1" and 0 <= v <= 400:
                            pm10_lista.append(v)
                    except Exception:
                        pass
            if len(pm25_lista) > 0 and len(pm10_lista) > 0:
                return round(statistics.median(pm25_lista), 1), round(statistics.median(pm10_lista), 1), f"Sensor.Community ({len(pm25_lista)} stacji, {promien}km)"
        except Exception:
            pass
    s = requests.get(url_smog_fallback, params={"latitude": lat, "longitude": lon, "current": "pm2_5,pm10"}, timeout=15).json()["current"]
    return s["pm2_5"], s["pm10"], "Open-Meteo fallback"

with open("/mnt/python_skrypty/historia_pogody.csv", "a", encoding="utf-8") as fp, \
     open(plik_smog, "a", encoding="utf-8") as fs:

    if czy_nowy_smog:
        fs.write("Data,Miasto,PM2_5,PM10\n")

    for nazwa, (lat, lon) in miasta.items():
        p_pogoda = {
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,apparent_temperature,relative_humidity_2m,surface_pressure,precipitation,wind_speed_10m"
        }
        d = requests.get(url_pogoda, params=p_pogoda, timeout=15).json()["current"]
        w_pogoda = (teraz, nazwa, d["temperature_2m"], d["apparent_temperature"], d["relative_humidity_2m"], d["surface_pressure"], d["precipitation"], d["wind_speed_10m"])
        fp.write(",".join(map(str, w_pogoda)) + "\n")
        conn.execute("INSERT INTO pogoda VALUES (?,?,?,?,?,?,?,?)", w_pogoda)

        pm25, pm10, zrodlo = pobierz_realny_smog(lat, lon)
        w_smog = (teraz, nazwa, pm25, pm10)
        fs.write(",".join(map(str, w_smog)) + "\n")
        conn.execute("INSERT INTO smog VALUES (?,?,?,?)", w_smog)
        print(f"{nazwa}: PM2.5={pm25}, PM10={pm10} [{zrodlo}]")

conn.commit()
conn.close()
