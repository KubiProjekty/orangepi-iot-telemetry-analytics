import csv
import urllib.request
import urllib.parse

# Wczytanie kluczy z bezpiecznego pliku lokalnego (nie trafia na GitHub!)
konfig = {}
with open("/home/kubi/.telegram_klucze", "r") as f:
    for line in f:
        if "=" in line:
            k, v = line.strip().split("=", 1)
            konfig[k] = v.strip('"')

TOKEN = konfig["TOKEN"]
CHAT_ID = konfig["CHAT_ID"]

def wyslij_telegram(wiadomosc):
    url = "https://api" + chr(46) + "telegram" + chr(46) + "org/bot" + TOKEN + "/sendMessage"
    dane = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": wiadomosc}).encode("utf-8")
    urllib.request.urlopen(url, data=dane)

# 1. Ostatnia temperatura w Mińsku Mazowieckim
temp_minsk = None
with open("/mnt/python_skrypty/historia_pogody.csv", "r", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        if "Minsk" in row["Miasto"].replace("_", " "):
            temp_minsk = float(row["Temp_C"])

# 2. Ostatni smog PM2.5 w Mińsku Mazowieckim
pm25_minsk = None
with open("/mnt/python_skrypty/historia_smogu.csv", "r", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        if "Minsk" in row["Miasto"].replace("_", " "):
            pm25_minsk = float(row["PM2_5"])

# 3. Ostatnia temperatura CPU Orange Pi
temp_cpu = None
with open("/mnt/python_skrypty/historia_zdrowia.csv", "r", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        temp_cpu = float(row["Temp_CPU_C"])

# 4. Docelowe progi alarmowe
alerty = []
if temp_minsk is not None and temp_minsk < -5.0:
    alerty.append(f"🥶 Silny mróz w Mińsku Mazowieckim: {temp_minsk:.1f}°C (próg < -5°C)")

if pm25_minsk is not None and pm25_minsk > 50.0:
    alerty.append(f"🌫️ Wysoki smog PM2.5 w Mińsku Maz.: {pm25_minsk:.1f} µg/m³ (próg > 50 µg/m³)")

if temp_cpu is not None and temp_cpu > 30.0:
    alerty.append(f"🧪 TEST CRON: CPU Orange Pi = {temp_cpu:.1f}°C (próg testowy > 30°C)")

if temp_cpu is not None and temp_cpu > 65.0:
    alerty.append(f"🔥 Przegrzanie CPU Orange Pi: {temp_cpu:.1f}°C (próg > 65°C)")

if alerty:
    tekst = "🚨 ALERT MONITORINGU ORANGE PI:\n\n" + "\n".join(alerty)
    wyslij_telegram(tekst)
    print("Wysłano alert na Telegrama!")
else:
    print(f"Wszystko w normie (Mińsk: {temp_minsk}°C, PM2.5: {pm25_minsk} µg/m³, CPU: {temp_cpu}°C).")
