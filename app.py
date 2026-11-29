import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title="Orange Pi IoT & Radar Dashboard", page_icon="🛰️", layout="wide")
st.title("🛰️ Orange Pi IoT Telemetry & Air Traffic Dashboard")
st.markdown("Interaktywny podgląd danych zbieranych przez **Orange Pi PC Plus** (Mińsk Mazowiecki / Annopol / Kraków).")

base_url = "https://raw" + chr(46) + "githubusercontent" + chr(46) + "com/KubiProjekty/orangepi-iot-telemetry-analytics/main/dane/"

@st.cache_data(ttl=300)
def wczytaj_dane():
    loty = pd.read_csv(base_url + "historia_lotow.csv")
    pogoda = pd.read_csv(base_url + "historia_pogody.csv")
    smog = pd.read_csv(base_url + "historia_smogu.csv")
    zdrowie = pd.read_csv(base_url + "historia_zdrowia.csv")
    for df in [loty, pogoda, smog, zdrowie]:
        df['Data'] = pd.to_datetime(df['Data'])
        if 'Miasto' in df.columns:
            df['Miasto'] = df['Miasto'].astype(str).str.replace('_', ' ')
    return loty[loty['Predkosc_kmh'] <= 1200].copy(), pogoda, smog, zdrowie

df_loty, df_pogoda, df_smog, df_zdrowie = wczytaj_dane()

st.sidebar.header("⏱️ Zakres czasu (wszystkie zakładki)")
zakres = st.sidebar.selectbox("Pokaż dane z okresu:", ["Wszystkie dane", "Ostatnie 3 godziny", "Ostatnie 12 godzin", "Ostatnie 24 godziny", "Ostatnie 3 dni"])

def filtruj_czas(df):
    if zakres == "Wszystkie dane" or len(df) == 0:
        return df
    godz = {"Ostatnie 3 godziny": 3, "Ostatnie 12 godzin": 12, "Ostatnie 24 godziny": 24, "Ostatnie 3 dni": 72}[zakres]
    return df[df['Data'] >= df['Data'].max() - pd.Timedelta(hours=godz)]

df_loty_c, df_pogoda_c, df_smog_c, df_zdrowie_c = filtruj_czas(df_loty), filtruj_czas(df_pogoda), filtruj_czas(df_smog), filtruj_czas(df_zdrowie)

st.sidebar.divider()
st.sidebar.header("✈️ Filtry radaru lotniczego")
wybrane_kraje = st.sidebar.multiselect("Kraj rejestracji:", sorted(df_loty['Kraj_Pochodzenia'].dropna().unique()), default=["Poland", "Turkey", "Hungary", "Malta"])
zakres_wys = st.sidebar.slider("Wysokość lotu [m]:", 0, 14000, (0, 14000), step=500)

st.sidebar.divider()
st.sidebar.header("🌤️ Filtry pogody i smogu")
wybrane_miasta = st.sidebar.multiselect("Miasta:", sorted(df_pogoda['Miasto'].dropna().unique()), default=sorted(df_pogoda['Miasto'].dropna().unique()))

tab1, tab2, tab3 = st.tabs(["✈️ Radar Lotniczy", "🌤️ Pogoda & Smog (3 Miasta)", "🖥️ Telemetria Orange Pi"])
with tab1:
    loty_f = df_loty_c[(df_loty_c['Kraj_Pochodzenia'].isin(wybrane_kraje)) & (df_loty_c['Wysokosc_m'].between(*zakres_wys))]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("✈️ Wybrane przeloty", len(loty_f))
    c2.metric("🛩️ Unikalne maszyny", loty_f['ICAO24'].nunique() if 'ICAO24' in loty_f.columns else 0)
    c3.metric("📏 Średnia wysokość", f"{loty_f['Wysokosc_m'].mean():.0f} m" if len(loty_f) else "0 m")
    c4.metric("⚡ Średnia prędkość", f"{loty_f['Predkosc_kmh'].mean():.0f} km/h" if len(loty_f) else "0 km/h")
    st.divider()
    st.subheader("Profil wysokości i prędkości lotów")
    st.plotly_chart(px.scatter(loty_f, x="Predkosc_kmh", y="Wysokosc_m", color="Kraj_Pochodzenia", hover_data=["Numer_Lotu", "Data"]), use_container_width=True)
    st.subheader("📋 Ostatnie przeloty")
    st.dataframe(loty_f.sort_values("Data", ascending=False).head(15), use_container_width=True)

with tab2:
    pog_f = df_pogoda_c[df_pogoda_c['Miasto'].isin(wybrane_miasta)]
    smog_f = df_smog_c[df_smog_c['Miasto'].isin(wybrane_miasta)]
    if len(pog_f) > 0:
        ost_p = pog_f.sort_values("Data").groupby("Miasto").last().reset_index()
        ost_s = smog_f.sort_values("Data").groupby("Miasto").last().reset_index()
        st.subheader("🌡️ Aktualna Temperatura (°C)")
        cols_t = st.columns(len(ost_p))
        for i, r in ost_p.iterrows(): cols_t[i].metric(r['Miasto'], f"{r['Temp_C']:.1f} °C")
        st.divider()
        g1, g2 = st.columns(2)
        with g1:
            st.subheader("Temperatura w czasie [°C]")
            pog_gap = pog_f.set_index("Data").groupby("Miasto")["Temp_C"].resample("1h").mean().reset_index()
            st.plotly_chart(px.line(pog_gap, x="Data", y="Temp_C", color="Miasto", markers=True), use_container_width=True)
        with g2:
            st.subheader("Statystyki: Min / Średnia / Max")
            st_t = pog_f.groupby("Miasto")['Temp_C'].agg(['min', 'mean', 'max']).reset_index().melt(id_vars='Miasto', var_name='Miara', value_name='Temp_C')
            st.plotly_chart(px.bar(st_t, x="Miasto", y="Temp_C", color="Miara", barmode="group"), use_container_width=True)
        if 'PM2_5' in smog_f.columns and len(ost_s) > 0:
            st.divider()
            st.subheader("🌫️ Aktualny Smog PM2.5 (µg/m³)")
            cols_s = st.columns(len(ost_s))
            for i, r in ost_s.iterrows(): cols_s[i].metric(r['Miasto'], f"{r['PM2_5']:.1f} µg/m³")
            smog_gap = smog_f.set_index("Data").groupby("Miasto")["PM2_5"].resample("1h").mean().reset_index()
            st.plotly_chart(px.line(smog_gap, x="Data", y="PM2_5", color="Miasto", markers=True), use_container_width=True)
        st.divider()
        st.subheader("🔽 Aktualne Ciśnienie (hPa)")
        cols_p = st.columns(len(ost_p))
        for i, r in ost_p.iterrows(): cols_p[i].metric(r['Miasto'], f"{r['Cisnienie_hPa']:.0f} hPa")
        st.subheader("💨 Aktualny Wiatr (km/h)")
        cols_w = st.columns(len(ost_p))
        for i, r in ost_p.iterrows(): cols_w[i].metric(r['Miasto'], f"{r['Wiatr_kmh']:.1f} km/h")
        if 'Wilgotnosc_proc' in ost_p.columns:
            st.subheader("💧 Aktualna Wilgotność (%)")
            cols_h = st.columns(len(ost_p))
            for i, r in ost_p.iterrows(): cols_h[i].metric(r['Miasto'], f"{r['Wilgotnosc_proc']:.0f} %")

with tab3:
    if len(df_zdrowie_c) > 0:
        df_z = df_zdrowie_c.sort_values("Data").set_index("Data").resample("1h").mean(numeric_only=True).reset_index()
        df_z['Trend_CPU'] = df_z['Temp_CPU_C'].rolling(window=5, min_periods=1).mean()
        akt_cpu = df_z['Temp_CPU_C'].iloc[-1]
        pop_cpu = df_z['Temp_CPU_C'].iloc[-2] if len(df_z) > 1 else akt_cpu
        if akt_cpu < 55.0: st.success(f"✅ Status systemu: PRAWIDŁOWY ({akt_cpu:.1f}°C)")
        else: st.warning(f"⚠️ Status systemu: PODWYŻSZONA TEMP. ({akt_cpu:.1f}°C)")
        z1, z2, z3, z4 = st.columns(4)
        z1.metric("🌡️ Aktualna temp. CPU", f"{akt_cpu:.1f} °C", delta=f"{akt_cpu - pop_cpu:+.1f} °C", delta_color="inverse")
        z2.metric("🔥 Zakres CPU (Min / Max)", f"{df_z['Temp_CPU_C'].min():.1f}° / {df_z['Temp_CPU_C'].max():.1f}°C")
        if 'RAM_Uzyty_MB' in df_z.columns:
            akt_ram = df_z['RAM_Uzyty_MB'].iloc[-1]
            pop_ram = df_z['RAM_Uzyty_MB'].iloc[-2] if len(df_z) > 1 else akt_ram
            z3.metric("🧠 Zużycie RAM (z 1024 MB)", f"{akt_ram:.0f} MB ({akt_ram/10.24:.0f}%)", delta=f"{akt_ram - pop_ram:+.0f} MB", delta_color="inverse")
        z4.metric("⏱️ Ostatni odczyt", df_z['Data'].iloc[-1].strftime("%H:%M (%d.%m)"))
        st.divider()
        o1, o2 = st.columns(2)
        with o1:
            st.subheader("Temperatura CPU + Średnia krocząca (5 pomiarów)")
            fig_cpu = go.Figure()
            fig_cpu.add_trace(go.Scatter(x=df_z['Data'], y=df_z['Temp_CPU_C'], mode='lines+markers', name='Odczyt [°C]', connectgaps=False))
            fig_cpu.add_trace(go.Scatter(x=df_z['Data'], y=df_z['Trend_CPU'], mode='lines', name='Trend (średnia krocząca)', connectgaps=False, line=dict(width=3)))
            st.plotly_chart(fig_cpu, use_container_width=True)
        with o2:
            if 'RAM_Uzyty_MB' in df_z.columns and len(df_z) > 2:
                r_corr = df_z['RAM_Uzyty_MB'].corr(df_z['Temp_CPU_C'])
                st.subheader(f"Korelacja: RAM vs Temp. CPU (r = {r_corr:.2f})")
                st.plotly_chart(px.scatter(df_z, x="RAM_Uzyty_MB", y="Temp_CPU_C", hover_data=["Data"]), use_container_width=True)
        o3, o4 = st.columns(2)
        with o3:
            if 'RAM_Uzyty_MB' in df_z.columns:
                st.subheader("Stabilność pamięci RAM w czasie [MB]")
                st.plotly_chart(px.area(df_z, x="Data", y="RAM_Uzyty_MB", markers=True), use_container_width=True)
        with o4:
            st.subheader("Dobowy profil temperatury CPU (wg godziny)")
            df_z['Godzina'] = df_z['Data'].dt.hour
            prof = df_z.groupby('Godzina')['Temp_CPU_C'].mean().reset_index()
            fig_g = px.bar(prof, x="Godzina", y="Temp_CPU_C")
            fig_g.update_yaxes(range=[max(0, prof['Temp_CPU_C'].min() - 5), prof['Temp_CPU_C'].max() + 2])
            st.plotly_chart(fig_g, use_container_width=True)
        st.subheader("📋 Ostatnie pomiary serwera")
        st.dataframe(df_z.drop(columns=['Trend_CPU', 'Godzina'], errors='ignore').sort_values("Data", ascending=False).head(15), use_container_width=True)
