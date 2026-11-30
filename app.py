import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title="Orange Pi IoT & Radar Dashboard", page_icon="🛰️", layout="wide")
st.markdown("""
<div style="text-align: center; padding: 10px 0 5px 0;">
    <h1 style="margin-bottom: 5px;">🛰️ Orange Pi IoT Telemetry & Air Traffic Dashboard</h1>
    <p style="font-size: 16px; color: #475569;">Interaktywny podgląd danych zbieranych przez <b>Orange Pi PC Plus</b> (Mińsk Mazowiecki / Annopol / Kraków).</p>
</div>
""", unsafe_allow_html=True)

base_url = "https://raw" + chr(46) + "githubusercontent" + chr(46) + "com/KubiProjekty/orangepi-iot-telemetry-analytics/main/dane/"

@st.cache_data(ttl=300)
def wczytaj_dane():
    loty = pd.read_csv(base_url + "historia_lotow.csv")
    pogoda = pd.read_csv(base_url + "historia_pogody.csv")
    smog = pd.read_csv(base_url + "historia_smogu.csv")
    zdrowie = pd.read_csv(base_url + "historia_zdrowia.csv")
    waluty = pd.read_csv(base_url + "historia_walut.csv")
    sdr = pd.read_csv(base_url + "historia_sdr_433.csv")
    sdr1090 = pd.read_csv(base_url + "historia_sdr_1090.csv")
    minsk_loty = pd.read_csv(base_url + "historia_minsk_api_loty.csv")
    zdrowie_sdr = pd.read_csv(base_url + "historia_zdrowia_sdr.csv")
    for df in [loty, pogoda, smog, zdrowie, waluty, sdr, sdr1090, minsk_loty, zdrowie_sdr]:
        df['Data'] = pd.to_datetime(df['Data'], format='mixed', errors='coerce'); df.dropna(subset=['Data'], inplace=True)
        if 'Miasto' in df.columns:
            df['Miasto'] = df['Miasto'].astype(str).str.replace('_', ' ')
    return loty[loty['Predkosc_kmh'] <= 1200].copy(), pogoda, smog, zdrowie, waluty, sdr, sdr1090, minsk_loty, zdrowie_sdr

df_loty, df_pogoda, df_smog, df_zdrowie, df_waluty, df_sdr, df_sdr1090, df_minsk_loty, df_zdrowie_sdr = wczytaj_dane()

st.markdown("""
<style>
div[role='radiogroup'] {
    justify-content: center;
    gap: 18px;
    margin-top: 8px;
}
div[role='radiogroup'] label {
    background-color: #F8FAFC;
    border: 1.5px solid #CBD5E1;
    border-radius: 10px;
    padding: 10px 22px !important;
    transition: all 0.2s ease;
}
div[role='radiogroup'] label:hover {
    border-color: #2563EB;
    background-color: #EFF6FF;
}
div[role='radiogroup'] label p {
    font-size: 18px !important;
    font-weight: 600 !important;
}
</style>
""", unsafe_allow_html=True)
zakladka = st.radio(
    "Wybierz moduł:",
    ["✈️ Radar Lotniczy", "🌫️ Pogoda & Smog (3 Miasta)", "🖥️ Telemetria Orange Pi", "💱 Kursy Walut NBP", "📡 Eter Radiowy 433 MHz", "🛰️ Radar SDR 1090 MHz vs API", "📺 Radar LIVE (1s)"],
    horizontal=True,
    label_visibility="collapsed"
)
st.divider()

st.sidebar.header("⏱️ Zakres czasu (wszystkie zakładki)")
zakres = st.sidebar.selectbox("Pokaż dane z okresu:", ["Wszystkie dane", "Ostatnie 3 godziny", "Ostatnie 12 godzin", "Ostatnie 24 godziny", "Ostatnie 3 dni"])

def filtruj_czas(df):
    if zakres == "Wszystkie dane" or len(df) == 0:
        return df
    godz = {"Ostatnie 3 godziny": 3, "Ostatnie 12 godzin": 12, "Ostatnie 24 godziny": 24, "Ostatnie 3 dni": 72}[zakres]
    return df[df['Data'] >= df['Data'].max() - pd.Timedelta(hours=godz)]

df_loty_c, df_pogoda_c, df_smog_c, df_zdrowie_c, df_waluty_c, df_sdr_c, df_sdr1090_c, df_minsk_loty_c, df_zdrowie_sdr_c = filtruj_czas(df_loty), filtruj_czas(df_pogoda), filtruj_czas(df_smog), filtruj_czas(df_zdrowie), filtruj_czas(df_waluty), filtruj_czas(df_sdr), filtruj_czas(df_sdr1090), filtruj_czas(df_minsk_loty), filtruj_czas(df_zdrowie_sdr)

if zakladka == "✈️ Radar Lotniczy":
    st.sidebar.divider()
    st.sidebar.header("✈️ Filtry radaru lotniczego")
    wszystkie_kraje = sorted(df_loty['Kraj_Pochodzenia'].dropna().unique())
    wybrane_kraje = st.sidebar.multiselect("Kraj rejestracji (podświetla na mapie):", wszystkie_kraje, default=wszystkie_kraje)
    zakres_wys = st.sidebar.slider("Wysokość lotu [m]:", 0, 14000, (0, 14000), step=500)

    loty_f = df_loty_c[(df_loty_c['Kraj_Pochodzenia'].isin(wybrane_kraje)) & (df_loty_c['Wysokosc_m'].between(*zakres_wys))].copy()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("✈️ Wybrane przeloty", len(loty_f))
    c2.metric("🛩️ Unikalne maszyny", loty_f['ICAO24'].nunique() if 'ICAO24' in loty_f.columns else 0)
    c3.metric("📏 Średnia wysokość", f"{loty_f['Wysokosc_m'].mean():.0f} m" if len(loty_f) else "0 m")
    c4.metric("⚡ Średnia prędkość", f"{loty_f['Predkosc_kmh'].mean():.0f} km/h" if len(loty_f) else "0 km/h")
    st.divider()

    if len(loty_f) > 0:
        m1, m2 = st.columns([1.4, 1])
        with m1:
            with st.container(border=True):
                st.subheader("🌍 Mapa Świata: Kraje pochodzenia wykrytych samolotów")
                kraje_agg = loty_f.groupby('Kraj_Pochodzenia').agg(
                    Liczba_Lotow=('ICAO24', 'count'),
                    Unikalne_Maszyny=('ICAO24', 'nunique'),
                    Sr_Wysokosc_m=('Wysokosc_m', 'mean')
                ).reset_index()
                kraje_agg['Sr_Wysokosc_m'] = kraje_agg['Sr_Wysokosc_m'].round(0)
                fig_map = px.choropleth(
                    kraje_agg, locations="Kraj_Pochodzenia", locationmode="country names",
                    color="Liczba_Lotow", hover_name="Kraj_Pochodzenia",
                    hover_data={"Liczba_Lotow": True, "Unikalne_Maszyny": True, "Sr_Wysokosc_m": True},
                    color_continuous_scale="YlOrRd",
                    labels={"Liczba_Lotow": "Przeloty", "Unikalne_Maszyny": "Maszyny", "Sr_Wysokosc_m": "Śr. pułap [m]"}
                )
                fig_map.update_geos(showframe=False, showcoastlines=True, projection_type="natural earth", bgcolor="rgba(0,0,0,0)")
                fig_map.update_layout(margin=dict(l=0, r=0, t=10, b=0), height=380)
                st.plotly_chart(fig_map, use_container_width=True)
        with m2:
            with st.container(border=True):
                st.subheader("🧭 Korytarze powietrzne (Kierunek lotu 0°–360°)")
                if 'Kierunek_st' in loty_f.columns:
                    kier_df = loty_f.dropna(subset=['Kierunek_st']).copy()
                    kier_df['Sektor'] = ((kier_df['Kierunek_st'] + 11.25) // 22.5 * 22.5) % 360
                    roza = kier_df.groupby('Sektor').size().reset_index(name='Liczba_Lotow')
                    fig_polar = px.bar_polar(
                        roza, r="Liczba_Lotow", theta="Sektor",
                        color="Liczba_Lotow", color_continuous_scale="Blues",
                        labels={"Liczba_Lotow": "Liczba przelotów", "Sektor": "Kierunek [°]"}
                    )
                    fig_polar.update_layout(margin=dict(l=20, r=20, t=20, b=20), height=380, showlegend=False)
                    st.plotly_chart(fig_polar, use_container_width=True)

        st.divider()
        w1, w2 = st.columns(2)
        with w1:
            with st.container(border=True):
                st.subheader("📈 Profil lotu: Prędkość vs Wysokość (Tranzyt vs Wznoszenie)")
                loty_f['Profil_Lotu'] = np.where(loty_f['Wysokosc_m'] >= 9000, "Tranzyt (>= 9 000 m)", "Wznoszenie / Zniżanie (< 9 000 m)")
                fig_sc = px.scatter(
                    loty_f, x="Predkosc_kmh", y="Wysokosc_m", color="Profil_Lotu",
                    hover_data=["Numer_Lotu", "Kraj_Pochodzenia", "Data"],
                    labels={"Predkosc_kmh": "Prędkość [km/h]", "Wysokosc_m": "Wysokość [m]", "Profil_Lotu": "Faza lotu"}
                )
                fig_sc.update_layout(height=360)
                st.plotly_chart(fig_sc, use_container_width=True)
        with w2:
            with st.container(border=True):
                st.subheader("🔥 Aktywność godzinowa TOP 10 krajów (Mapa ciepła)")
                top10 = loty_f['Kraj_Pochodzenia'].value_counts().head(10).index
                heat_df = loty_f[loty_f['Kraj_Pochodzenia'].isin(top10)].copy()
                heat_df['Godzina'] = heat_df['Data'].dt.hour
                piv = heat_df.pivot_table(index='Kraj_Pochodzenia', columns='Godzina', values='ICAO24', aggfunc='count', fill_value=0)
                fig_heat = px.imshow(piv, aspect="auto", color_continuous_scale="Viridis", labels=dict(x="Godzina doby", y="Kraj pochodzenia", color="Przeloty"))
                fig_heat.update_layout(height=360)
                st.plotly_chart(fig_heat, use_container_width=True)

        with st.container(border=True):
            st.subheader("📋 Ostatnie przeloty (przefiltrowane)")
            tab_df = loty_f.drop(columns=['Profil_Lotu'], errors='ignore').sort_values("Data", ascending=False).head(30)
            st.dataframe(tab_df, use_container_width=True, hide_index=True, column_config={
                "Data": st.column_config.DatetimeColumn("Data i godzina", format="DD.MM.YYYY HH:mm"),
                "ICAO24": st.column_config.TextColumn("Kod maszyny"),
                "Numer_Lotu": st.column_config.TextColumn("Numer lotu"),
                "Kraj_Pochodzenia": st.column_config.TextColumn("Kraj pochodzenia"),
                "Wysokosc_m": st.column_config.ProgressColumn("Wysokość [m]", format="%d m", min_value=0, max_value=13000),
                "Predkosc_kmh": st.column_config.ProgressColumn("Prędkość [km/h]", format="%d km/h", min_value=0, max_value=1100),
                "Kierunek_st": st.column_config.NumberColumn("Kierunek", format="%d°")
            })
            st.download_button("📥 Pobierz przefiltrowane loty (CSV)", data=loty_f.to_csv(index=False).encode('utf-8'), file_name="przefiltrowane_loty.csv", mime="text/csv")
    else:
        st.info("Brak przelotów spełniających wybrane kryteria filtrowania.")

elif zakladka == "🌫️ Pogoda & Smog (3 Miasta)":
    st.sidebar.divider()
    st.sidebar.header("🌫️ Filtry pogody i smogu")
    wybrane_miasta = st.sidebar.multiselect("Miasta:", sorted(df_pogoda['Miasto'].dropna().unique()), default=sorted(df_pogoda['Miasto'].dropna().unique()))

    pog_f = df_pogoda_c[df_pogoda_c['Miasto'].isin(wybrane_miasta)]
    smog_f = df_smog_c[df_smog_c['Miasto'].isin(wybrane_miasta)]
    if len(pog_f) > 0:
        ost_p = pog_f.sort_values("Data").groupby("Miasto").last().reset_index()
        ost_s = smog_f.sort_values("Data").groupby("Miasto").last().reset_index()
        st.subheader("🌡️ Aktualna Temperatura (°C)")
        cols_t = st.columns(len(ost_p))
        for i, r in ost_p.iterrows(): cols_t[i].metric(r['Miasto'], f"{r['Temp_C']:.1f} °C")
        st.divider()

        mp1, mp2 = st.columns([1.15, 1])
        with mp1:
            st.subheader("🗺️ Polska: Średnia Temperatura (kolor) i Smog PM2.5 (wielkość)")
            wsp = pd.DataFrame({
                "Miasto": ["Minsk Mazowiecki", "Annopol", "Krakow"],
                "lat": [52.1794, 50.8842, 50.0647],
                "lon": [21.5725, 21.8617, 19.9450],
                "pozycja": ["top center", "middle left", "bottom center"]
            })
            t_agg = pog_f.groupby("Miasto").agg(Sr_Temp=("Temp_C", "mean"), Sr_Wiatr=("Wiatr_kmh", "mean")).reset_index()
            s_agg = smog_f.groupby("Miasto").agg(Sr_PM25=("PM2_5", "mean")).reset_index()
            mapa_df = wsp.merge(t_agg, on="Miasto", how="inner").merge(s_agg, on="Miasto", how="left")
            mapa_df["Sr_Temp"] = mapa_df["Sr_Temp"].round(1)
            mapa_df["Sr_PM25"] = mapa_df["Sr_PM25"].fillna(10).round(1)
            mapa_df["Sr_Wiatr"] = mapa_df["Sr_Wiatr"].round(1)
            mapa_df["Etykieta"] = "<b>" + mapa_df["Miasto"] + "</b><br><b>" + mapa_df["Sr_Temp"].astype(str) + "°C | PM2.5: " + mapa_df["Sr_PM25"].astype(str) + "</b>"

            fig_pl = go.Figure()
            fig_pl.add_trace(go.Choropleth(
                locations=["Poland"], locationmode="country names", z=[1],
                colorscale=[[0, "#EEF3F8"], [1, "#EEF3F8"]], showscale=False,
                marker_line_color="#5B7083", marker_line_width=1.8, hoverinfo="skip"
            ))
            fig_pl.add_trace(go.Scattergeo(
                lat=mapa_df["lat"], lon=mapa_df["lon"],
                text=mapa_df["Etykieta"], textposition=mapa_df["pozycja"],
                textfont=dict(size=14, color="#000000"),
                mode="markers+text",
                marker=dict(
                    size=mapa_df["Sr_PM25"] * 1.1 + 18,
                    color=mapa_df["Sr_Temp"],
                    colorscale="RdYlBu_r",
                    colorbar=dict(title="Temp [°C]", thickness=14, len=0.75),
                    line=dict(width=1.5, color="#222222"),
                    opacity=0.9
                ),
                customdata=mapa_df[["Miasto", "Sr_Temp", "Sr_PM25", "Sr_Wiatr"]],
                hovertemplate="<b>%{customdata[0]}</b><br>Śr. Temp: %{customdata[1]} °C<br>Śr. Smog PM2.5: %{customdata[2]} µg/m³<br>Śr. Wiatr: %{customdata[3]} km/h<extra></extra>"
            ))
            fig_pl.update_geos(
                projection_type="mercator",
                lataxis_range=[48.8, 55.1], lonaxis_range=[13.8, 24.5],
                visible=False, bgcolor="rgba(0,0,0,0)"
            )
            fig_pl.update_layout(margin=dict(l=0, r=0, t=10, b=10), height=470, showlegend=False)
            st.plotly_chart(fig_pl, use_container_width=True)

        with mp2:
            st.subheader("🌡️ Zakres temperatur: Min — Średnia — Max")
            stat_p = pog_f.groupby("Miasto")["Temp_C"].agg(["min", "mean", "max"]).round(1).reset_index()
            stat_p.columns = ["Miasto", "Min [°C]", "Średnia [°C]", "Max [°C]"]
            fig_rng = go.Figure()
            fig_rng.add_vline(x=0, line_dash="dash", line_color="#888888", annotation_text="0°C", annotation_position="top")
            for _, r in stat_p.iterrows():
                fig_rng.add_trace(go.Scatter(
                    x=[r["Min [°C]"], r["Max [°C]"]], y=[r["Miasto"], r["Miasto"]],
                    mode="lines", line=dict(color="#CBD5E1", width=6), showlegend=False, hoverinfo="skip"
                ))
            fig_rng.add_trace(go.Scatter(
                x=stat_p["Min [°C]"], y=stat_p["Miasto"], mode="markers+text", name="Min [°C]",
                text=stat_p["Min [°C]"].astype(str) + "°", textposition="bottom center",
                textfont=dict(size=14, color="#1E3A8A"), marker=dict(color="#2563EB", size=16)
            ))
            fig_rng.add_trace(go.Scatter(
                x=stat_p["Średnia [°C]"], y=stat_p["Miasto"], mode="markers+text", name="Średnia [°C]",
                text=stat_p["Średnia [°C]"].astype(str) + "°", textposition="top center",
                textfont=dict(size=14, color="#B45309"), marker=dict(color="#F59E0B", size=16, symbol="diamond")
            ))
            fig_rng.add_trace(go.Scatter(
                x=stat_p["Max [°C]"], y=stat_p["Miasto"], mode="markers+text", name="Max [°C]",
                text=stat_p["Max [°C]"].astype(str) + "°", textposition="bottom center",
                textfont=dict(size=14, color="#991B1B"), marker=dict(color="#DC2626", size=16)
            ))
            fig_rng.update_layout(
                height=330, margin=dict(l=10, r=20, t=55, b=20),
                xaxis_title="Temperatura [°C]", yaxis=dict(tickfont=dict(size=16)), xaxis=dict(tickfont=dict(size=14)),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            st.plotly_chart(fig_rng, use_container_width=True)
            st.table(stat_p.set_index("Miasto").style.format("{:.1f} °C"))

        st.divider()
        g1, g2 = st.columns(2)
        with g1:
            with st.container(border=True):
                st.subheader("📈 Przebieg temperatury w czasie [°C]")
                pog_gap = pog_f.set_index("Data").groupby("Miasto")["Temp_C"].resample("1h").mean().reset_index()
                fig_t_line = px.line(
                    pog_gap, x="Data", y="Temp_C", color="Miasto", markers=True, color_discrete_map={"Minsk Mazowiecki": "#DC2626", "Annopol": "#2563EB", "Krakow": "#059669"},
                    labels={"Data": "Czas pomiaru", "Temp_C": "Temperatura [°C]"}
                )
                fig_t_line.add_hline(y=0, line_dash="dash", line_color="#64748B", annotation_text="0°C")
                fig_t_line.update_traces(line=dict(width=3), marker=dict(size=7))
                fig_t_line.update_layout(height=380, legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
                st.plotly_chart(fig_t_line, use_container_width=True)
        with g2:
            with st.container(border=True):
                st.subheader("💨 Średni smog PM2.5 a siła wiatru (Przedziały)")
            p_h = pog_f.set_index("Data").groupby("Miasto")["Wiatr_kmh"].resample("1h").mean().reset_index()
            s_h = smog_f.set_index("Data").groupby("Miasto")["PM2_5"].resample("1h").mean().reset_index()
            kor_df = p_h.merge(s_h, on=["Miasto", "Data"]).dropna()
            if len(kor_df) > 0:
                kor_df["Strefa_Wiatru"] = pd.cut(
                    kor_df["Wiatr_kmh"],
                    bins=[-1, 10, 18, 200],
                    labels=["1. Słaby (< 10 km/h)", "2. Umiarkowany (10–18 km/h)", "3. Silny (> 18 km/h)"]
                )
                wiatr_agg = kor_df.groupby(["Strefa_Wiatru", "Miasto"], observed=True)["PM2_5"].mean().round(1).reset_index()
                fig_kor = px.bar(
                    wiatr_agg, x="Strefa_Wiatru", y="PM2_5", color="Miasto", barmode="group", color_discrete_map={"Minsk Mazowiecki": "#DC2626", "Annopol": "#2563EB", "Krakow": "#059669"}, text_auto=True,
                    labels={"Strefa_Wiatru": "Siła wiatru", "PM2_5": "Średni smog PM2.5 [µg/m³]"}
                )
                fig_kor.update_traces(textfont=dict(size=13), textposition="outside")
                fig_kor.update_layout(height=380, legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
                st.plotly_chart(fig_kor, use_container_width=True)

        st.divider()
        if len(ost_s) > 0:
            with st.container(border=True):
                st.subheader("🌫️ Jakość Powietrza – Pył zawieszony PM2.5 (µg/m³)")
                cols_s = st.columns(len(ost_s))
                for i, r in ost_s.iterrows(): cols_s[i].metric(r['Miasto'], f"{r['PM2_5']:.1f} µg/m³")
                smog_gap = smog_f.set_index("Data").groupby("Miasto")["PM2_5"].resample("1h").mean().reset_index()
                fig_smog = px.line(
                    smog_gap, x="Data", y="PM2_5", color="Miasto", markers=True, color_discrete_map={"Minsk Mazowiecki": "#DC2626", "Annopol": "#2563EB", "Krakow": "#059669"},
                    labels={"Data": "Czas pomiaru", "PM2_5": "Stężenie PM2.5 [µg/m³]"}
                )
                fig_smog.add_hrect(y0=0, y1=15, fillcolor="#22C55E", opacity=0.08, line_width=0, annotation_text="Dobre (0–15)", annotation_position="top left")
                fig_smog.add_hrect(y0=15, y1=35, fillcolor="#EAB308", opacity=0.08, line_width=0, annotation_text="Umiarkowane (15–35)", annotation_position="top left")
                fig_smog.add_hrect(y0=35, y1=max(65, smog_gap["PM2_5"].max() + 5), fillcolor="#EF4444", opacity=0.08, line_width=0, annotation_text="Przekroczenie normy (>35)", annotation_position="top left")
                fig_smog.add_hline(y=50, line_dash="dash", line_color="#DC2626", annotation_text="Próg alertu Telegram (50 µg/m³)")
                fig_smog.update_traces(line=dict(width=3), marker=dict(size=7))
                fig_smog.update_layout(height=400, legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
                st.plotly_chart(fig_smog, use_container_width=True)
        st.divider()
        st.subheader("🧭 Aktualne warunki pogodowe (Karty miast)")
        karty = st.columns(len(ost_p))
        for i, (_, r) in enumerate(ost_p.iterrows()):
            with karty[i]:
                with st.container(border=True):
                    kolory_miast = {"Annopol": "#2563EB", "Krakow": "#059669", "Minsk Mazowiecki": "#DC2626"}
                    kolor_tyt = kolory_miast.get(r['Miasto'], "#111111")
                    st.markdown(f"<h3 style='color: {kolor_tyt}; margin-top: 0;'>📍 {r['Miasto']}</h3>", unsafe_allow_html=True)
                    st.metric("🔽 Ciśnienie", f"{r['Cisnienie_hPa']:.0f} hPa", delta=f"{r['Cisnienie_hPa'] - 1013:+.0f} hPa vs norma")
                    st.metric("💨 Prędkość wiatru", f"{r['Wiatr_kmh']:.1f} km/h")
                    if 'Wilgotnosc_proc' in ost_p.columns and pd.notna(r['Wilgotnosc_proc']):
                        st.metric("💧 Wilgotność", f"{r['Wilgotnosc_proc']:.0f} %")

        st.subheader("🔽 Przebieg ciśnienia atmosferycznego w czasie [hPa]")
        cis_gap = pog_f.set_index("Data").groupby("Miasto")["Cisnienie_hPa"].resample("1h").mean().reset_index()
        fig_cis = px.line(
            cis_gap, x="Data", y="Cisnienie_hPa", color="Miasto", markers=True, color_discrete_map={"Minsk Mazowiecki": "#DC2626", "Annopol": "#2563EB", "Krakow": "#059669"},
            labels={"Data": "Czas pomiaru", "Cisnienie_hPa": "Ciśnienie [hPa]"}
        )
        fig_cis.add_hline(y=1013, line_dash="dash", line_color="#64748B", annotation_text="Ciśnienie normalne (1013 hPa)")
        fig_cis.update_traces(line=dict(width=3), marker=dict(size=6))
        fig_cis.update_layout(height=340, legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
        st.plotly_chart(fig_cis, use_container_width=True)

elif zakladka == "🖥️ Telemetria Orange Pi":
    wezel = st.radio("Wybierz serwer brzegowy (Edge Node):", ["🟢 Węzeł 1: orangepipcplus (API & Harmonogramy)", "🟣 Węzeł 2: orangepi-sdr (Odbiornik Radiowy RTL-SDR)"], horizontal=True)
    poj_usb = float(116) if "Węzeł 2" in wezel else 15.0
    if "Węzeł 2" in wezel:
        df_zdrowie_c = df_zdrowie_sdr_c.copy()
    if len(df_zdrowie_c) > 0:
        df_z = df_zdrowie_c.sort_values("Data").set_index("Data").resample("1h").mean(numeric_only=True).reset_index()
        df_z['Trend_CPU'] = df_z['Temp_CPU_C'].rolling(window=5, min_periods=1).mean()
        akt_cpu = df_z['Temp_CPU_C'].dropna().iloc[-1]
        pop_cpu = df_z['Temp_CPU_C'].dropna().iloc[-2] if len(df_z['Temp_CPU_C'].dropna()) > 1 else akt_cpu
        akt_ram = df_z['RAM_Uzyty_MB'].dropna().iloc[-1] if 'RAM_Uzyty_MB' in df_z.columns else 0
        zajete_usb = max(0.0, round(poj_usb - df_z['Pendrive_Wolne_GB'].dropna().iloc[-1], 2)) if 'Pendrive_Wolne_GB' in df_z.columns else 0

        if akt_cpu < 55.0:
            st.success(f"🟢 STATUS SERWERA: ONLINE | Praca stabilna ({akt_cpu:.1f}°C) | Ostatni odczyt: {df_z['Data'].iloc[-1].strftime('%d.%m.%Y %H:%M')}")
        else:
            st.warning(f"🟠 STATUS SERWERA: PODWYŻSZONA TEMPERATURA ({akt_cpu:.1f}°C)")

        g1, g2, g3 = st.columns(3)
        with g1:
            with st.container(border=True):
                fig_g_cpu = go.Figure(go.Indicator(
                    mode="gauge+number+delta", value=akt_cpu,
                    delta={'reference': pop_cpu, 'valueformat': '.1f', 'increasing': {'color': '#DC2626'}, 'decreasing': {'color': '#16A34A'}},
                    number={'suffix': " °C", 'font': {'size': 36}},
                    title={'text': "🌡️ Temperatura CPU", 'font': {'size': 18}},
                    gauge={
                        'axis': {'range': list((20, 80))},
                        'bar': {'color': "#2563EB"},
                        'steps': [
                            {'range': list((20, 55)), 'color': "#DCFCE7"},
                            {'range': list((55, 65)), 'color': "#FEF3C7"},
                            {'range': list((65, 80)), 'color': "#FEE2E2"}
                        ],
                        'threshold': {'line': {'color': "#DC2626", 'width': 3}, 'thickness': 0.8, 'value': 65}
                    }
                ))
                fig_g_cpu.update_layout(height=240, margin=dict(l=20, r=20, t=45, b=10))
                st.plotly_chart(fig_g_cpu, use_container_width=True)

        with g2:
            with st.container(border=True):
                fig_g_ram = go.Figure(go.Indicator(
                    mode="gauge+number", value=akt_ram,
                    number={'suffix': " MB", 'font': {'size': 36}},
                    title={'text': "💾 Pamięć RAM (z 1024 MB)", 'font': {'size': 18}},
                    gauge={
                        'axis': {'range': list((0, 1024))},
                        'bar': {'color': "#059669"},
                        'steps': [
                            {'range': list((0, 600)), 'color': "#DCFCE7"},
                            {'range': list((600, 850)), 'color': "#FEF3C7"},
                            {'range': list((850, 1024)), 'color': "#FEE2E2"}
                        ]
                    }
                ))
                fig_g_ram.update_layout(height=240, margin=dict(l=20, r=20, t=45, b=10))
                st.plotly_chart(fig_g_ram, use_container_width=True)

        with g3:
            with st.container(border=True):
                fig_g_usb = go.Figure(go.Indicator(
                    mode="gauge+number", value=zajete_usb,
                    number={'suffix': " GB", 'valueformat': '.2f', 'font': {'size': 36}},
                    title={'text': "💽 Zajęte miejsce USB (z {poj_usb:.0f} GB)", 'font': {'size': 18}},
                    gauge={
                        'axis': {'range': list((0, poj_usb))},
                        'bar': {'color': "#7C3AED"},
                        'steps': [
                            {'range': list((0, poj_usb*0.65)), 'color': "#DCFCE7"},
                            {'range': list((poj_usb*0.65, poj_usb*0.85)), 'color': "#FEF3C7"},
                            {'range': list((poj_usb*0.85, poj_usb)), 'color': "#FEE2E2"}
                        ]
                    }
                ))
                fig_g_usb.update_layout(height=240, margin=dict(l=20, r=20, t=45, b=10))
                st.plotly_chart(fig_g_usb, use_container_width=True)

        o1, o2 = st.columns(2)
        with o1:
            with st.container(border=True):
                st.subheader("📈 Telemetria CPU + Trend (Średnia krocząca)")
                fig_cpu = go.Figure()
                fig_cpu.add_trace(go.Scatter(x=df_z['Data'], y=df_z['Temp_CPU_C'], mode='lines+markers', name='Odczyt [°C]', connectgaps=False, line=dict(color='#2563EB', width=2)))
                fig_cpu.add_trace(go.Scatter(x=df_z['Data'], y=df_z['Trend_CPU'], mode='lines', name='Trend (5h)', connectgaps=False, line=dict(color='#F59E0B', width=3)))
                fig_cpu.add_hline(y=65, line_dash="dash", line_color="#DC2626", annotation_text="Próg alarmowy (65°C)")
                fig_cpu.update_layout(height=360, legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
                st.plotly_chart(fig_cpu, use_container_width=True)

        with o2:
            with st.container(border=True):
                st.subheader("💾 Zużycie pamięci RAM w czasie [MB]")
                fig_ram = go.Figure()
                fig_ram.add_trace(go.Scatter(
                    x=df_z['Data'], y=df_z['RAM_Uzyty_MB'], mode='lines+markers',
                    name='Użyty RAM [MB]', fill='tozeroy', connectgaps=False,
                    line=dict(color='#059669', width=2.5), fillcolor='rgba(5, 150, 105, 0.15)'
                ))
                fig_ram.update_layout(height=360, yaxis_title="Pamięć RAM [MB]")
                st.plotly_chart(fig_ram, use_container_width=True)

        o3, o4 = st.columns(2)
        with o3:
            with st.container(border=True):
                st.subheader("🕒 Dobowy cykl obciążenia termicznego (24h)")
                df_z['Godzina'] = df_z['Data'].dt.hour
                prof = df_z.groupby('Godzina')['Temp_CPU_C'].mean().round(1).reset_index()
                fig_g = px.bar(
                    prof, x="Godzina", y="Temp_CPU_C", color="Temp_CPU_C",
                    color_continuous_scale="RdYlBu_r", text_auto=True,
                    labels={"Godzina": "Godzina doby", "Temp_CPU_C": "Śr. Temp [°C]"}
                )
                fig_g.update_yaxes(range=[max(0, prof['Temp_CPU_C'].min() - 4), prof['Temp_CPU_C'].max() + 2])
                fig_g.update_layout(height=350, coloraxis_showscale=False)
                st.plotly_chart(fig_g, use_container_width=True)

        with o4:
            with st.container(border=True):
                st.subheader("🔬 Korelacja: Obciążenie RAM vs Temp. CPU")
                if 'RAM_Uzyty_MB' in df_z.columns and len(df_z.dropna()) > 2:
                    r_corr = df_z['RAM_Uzyty_MB'].corr(df_z['Temp_CPU_C'])
                    fig_sc_cpu = px.scatter(
                        df_z.dropna(subset=['Temp_CPU_C', 'RAM_Uzyty_MB']),
                        x="RAM_Uzyty_MB", y="Temp_CPU_C", hover_data=["Data"],
                        labels={"RAM_Uzyty_MB": "Użyty RAM [MB]", "Temp_CPU_C": "Temperatura CPU [°C]"}
                    )
                    fig_sc_cpu.update_traces(marker=dict(size=9, color="#7C3AED", opacity=0.75))
                    fig_sc_cpu.update_layout(height=350, title=dict(text=f"Współczynnik korelacji Pearsona: r = {r_corr:.2f}", font=dict(size=13, color="#64748B")))
                    st.plotly_chart(fig_sc_cpu, use_container_width=True)

        with st.container(border=True):
            st.subheader("📋 Logi diagnostyczne serwera (ostatnie odczyty)")
            tab_z = df_zdrowie_c.sort_values("Data", ascending=False).head(25).copy()
            if 'Pendrive_Wolne_GB' in tab_z.columns:
                tab_z['Pendrive_Zajete_GB'] = (poj_usb - tab_z['Pendrive_Wolne_GB']).clip(lower=0)
            st.dataframe(tab_z, use_container_width=True, hide_index=True, column_config={
                "Data": st.column_config.DatetimeColumn("Data i godzina", format="DD.MM.YYYY HH:mm"),
                "Temp_CPU_C": st.column_config.ProgressColumn("Temp. CPU [°C]", format="%.1f °C", min_value=20, max_value=80),
                "RAM_Uzyty_MB": st.column_config.ProgressColumn("RAM użyty [MB]", format="%.0f MB", min_value=0, max_value=1024),
                "RAM_Wolny_MB": st.column_config.NumberColumn("RAM wolny [MB]", format="%.0f MB"),
                "Pendrive_Zajete_GB": st.column_config.ProgressColumn("Zajęte USB [GB]", format="%.2f GB", min_value=0, max_value=int(poj_usb)), "Pendrive_Wolne_GB": st.column_config.NumberColumn("Wolne USB [GB]", format="%.2f GB")
            })


elif zakladka == "💱 Kursy Walut NBP":
    df_w = df_waluty_c.sort_values("Data") if len(df_waluty_c) > 0 else df_waluty.sort_values("Data")
    if len(df_w) > 0:
        ost_eur = df_w["EUR"].iloc[-1]
        pop_eur = df_w["EUR"].iloc[-2] if len(df_w) > 1 else ost_eur
        ost_usd = df_w["USD"].iloc[-1]
        pop_usd = df_w["USD"].iloc[-2] if len(df_w) > 1 else ost_usd
        ost_data = df_w["Data"].iloc[-1].strftime("%d.%m.%Y")

        k1, k2, k3 = st.columns(3)
        with k1:
            with st.container(border=True):
                st.metric("🇪🇺 Kurs średni EUR (NBP)", f"{ost_eur:.4f} PLN", delta=f"{ost_eur - pop_eur:+.4f} PLN")
        with k2:
            with st.container(border=True):
                st.metric("🇺🇸 Kurs średni USD (NBP)", f"{ost_usd:.4f} PLN", delta=f"{ost_usd - pop_usd:+.4f} PLN")
        with k3:
            with st.container(border=True):
                st.metric("📅 Ostatnia tabela NBP", ost_data, delta=f"Liczba notowań: {len(df_w)}")

        w1, w2 = st.columns(2)
        with w1:
            with st.container(border=True):
                st.subheader("🇪🇺 Notowania EUR / PLN w czasie")
                fig_eur = px.line(df_w, x="Data", y="EUR", markers=True, labels={"Data": "Data publikacji NBP", "EUR": "Kurs [PLN]"})
                fig_eur.add_hline(y=df_w["EUR"].mean(), line_dash="dash", line_color="#64748B", annotation_text=f"Średnia: {df_w['EUR'].mean():.4f}")
                fig_eur.update_traces(line=dict(color="#2563EB", width=3), marker=dict(size=8))
                fig_eur.update_layout(height=350)
                st.plotly_chart(fig_eur, use_container_width=True)
        with w2:
            with st.container(border=True):
                st.subheader("🇺🇸 Notowania USD / PLN w czasie")
                fig_usd = px.line(df_w, x="Data", y="USD", markers=True, labels={"Data": "Data publikacji NBP", "USD": "Kurs [PLN]"})
                fig_usd.add_hline(y=df_w["USD"].mean(), line_dash="dash", line_color="#64748B", annotation_text=f"Średnia: {df_w['USD'].mean():.4f}")
                fig_usd.update_traces(line=dict(color="#059669", width=3), marker=dict(size=8))
                fig_usd.update_layout(height=350)
                st.plotly_chart(fig_usd, use_container_width=True)

        c_calc, c_tab = st.columns([1.05, 1.35])
        with c_calc:
            with st.container(border=True):
                st.subheader("🧮 Kalkulator walutowy NBP")
                kwota_pln = st.number_input("Podaj kwotę w PLN:", min_value=1.0, value=1000.0, step=100.0)

                st.markdown(f"**1. Po najnowszym kursie NBP ({ost_data}):**")
                m_akt1, m_akt2 = st.columns(2)
                with m_akt1:
                    with st.container(border=True):
                        st.metric("🇪🇺 Euro (EUR)", f"{kwota_pln / ost_eur:,.2f} EUR", delta=f"Kurs: {ost_eur:.4f} zł", delta_color="off")
                with m_akt2:
                    with st.container(border=True):
                        st.metric("🇺🇸 Dolar (USD)", f"{kwota_pln / ost_usd:,.2f} USD", delta=f"Kurs: {ost_usd:.4f} zł", delta_color="off")

                st.markdown("**2. Porównaj z kursem z wybranego dnia:**")
                df_w_sort = df_w.sort_values("Data", ascending=False).reset_index(drop=True)
                df_w_sort["Data_Str"] = df_w_sort["Data"].dt.strftime("%d.%m.%Y")
                wybrana_data = st.selectbox("Wybierz datę tabeli NBP:", df_w_sort["Data_Str"].tolist(), index=min(4, len(df_w_sort)-1))
                wiersz_d = next(iter(df_w_sort[df_w_sort["Data_Str"] == wybrana_data].to_dict("records")))
                eur_d, usd_d = wiersz_d["EUR"], wiersz_d["USD"]

                roznica_eur = (kwota_pln / ost_eur) - (kwota_pln / eur_d)
                roznica_usd = (kwota_pln / ost_usd) - (kwota_pln / usd_d)
                m_hist1, m_hist2 = st.columns(2)
                with m_hist1:
                    with st.container(border=True):
                        st.metric(f"🇪🇺 EUR ({wybrana_data})", f"{kwota_pln / eur_d:,.2f} EUR", delta=f"{roznica_eur:+.2f} EUR vs dziś")
                with m_hist2:
                    with st.container(border=True):
                        st.metric(f"🇺🇸 USD ({wybrana_data})", f"{kwota_pln / usd_d:,.2f} USD", delta=f"{roznica_usd:+.2f} USD vs dziś")

        with c_tab:
            with st.container(border=True):
                st.subheader("📋 Tabela kursów średnich NBP (ze zmianą dzienną)")
                tab_nbp = df_w.sort_values("Data").copy()
                tab_nbp["Zmiana_EUR"] = tab_nbp["EUR"].diff().fillna(0)
                tab_nbp["Zmiana_USD"] = tab_nbp["USD"].diff().fillna(0)
                tab_nbp = tab_nbp.sort_values("Data", ascending=False).reset_index(drop=True)

                wysw_nbp = pd.DataFrame({
                    "Data tabeli": tab_nbp["Data"].dt.strftime("%d.%m.%Y"),
                    "EUR [PLN]": tab_nbp["EUR"].map(lambda x: f"{x:.4f} zł"),
                    "Zmiana EUR": tab_nbp["Zmiana_EUR"].map(lambda x: f"▲ +{x:.4f} zł" if x > 0 else (f"▼ {x:.4f} zł" if x < 0 else "— 0.0000 zł")),
                    "USD [PLN]": tab_nbp["USD"].map(lambda x: f"{x:.4f} zł"),
                    "Zmiana USD": tab_nbp["Zmiana_USD"].map(lambda x: f"▲ +{x:.4f} zł" if x > 0 else (f"▼ {x:.4f} zł" if x < 0 else "— 0.0000 zł"))
                })

                def koloruj_zmiane(val):
                    if isinstance(val, str) and val.startswith("▲"):
                        return "color: #15803D; background-color: #F0FDF4; font-weight: 600;"
                    elif isinstance(val, str) and val.startswith("▼"):
                        return "color: #B91C1C; background-color: #FEF2F2; font-weight: 600;"
                    return "color: #64748B;"

                st.dataframe(
                    wysw_nbp.style.map(koloruj_zmiane, subset=["Zmiana EUR", "Zmiana USD"]),
                    use_container_width=True, hide_index=True, height=390
                )
                st.download_button("📥 Pobierz historię kursów NBP (CSV)", data=df_w.to_csv(index=False).encode("utf-8"), file_name="kursy_nbp.csv", mime="text/csv")

elif zakladka == "📡 Eter Radiowy 433 MHz":
    st.sidebar.divider()
    st.sidebar.header("📡 Filtry eteru 433 MHz")
    modele_sdr = sorted(df_sdr["Model"].dropna().unique())
    wybrane_modele = st.sidebar.multiselect("Wykryte urządzenia radiowe:", modele_sdr, default=modele_sdr)

    sdr_f = df_sdr_c[df_sdr_c["Model"].isin(wybrane_modele)].copy() if len(df_sdr_c) > 0 else df_sdr[df_sdr["Model"].isin(wybrane_modele)].copy()
    sdr_f["Temperatura_C"] = pd.to_numeric(sdr_f["Temperatura_C"], errors="coerce")
    sdr_f["Wilgotnosc_proc"] = pd.to_numeric(sdr_f["Wilgotnosc_proc"], errors="coerce")
    tpms_lista = ["Toyota", "Hyundai-VDO", "Schrader", "Schrader-EGS3MA4", "Schrader-SMD3MA4", "Citroen", "Renault", "Abarth-124Spider", "Truck", "Ford", "Renault-0435R"]; czujniki_temp = sdr_f[(~sdr_f["Model"].isin(tpms_lista)) & (sdr_f["Temperatura_C"] >= -35) & (sdr_f["Temperatura_C"] <= 55)].sort_values("Data")
    minsk_api = df_pogoda_c[df_pogoda_c["Miasto"] == "Minsk Mazowiecki"].sort_values("Data")

    ost_t_sdr = czujniki_temp["Temperatura_C"].iloc[-1] if len(czujniki_temp) > 0 else None
    ost_t_api = minsk_api["Temp_C"].iloc[-1] if len(minsk_api) > 0 else None
    ost_h_sdr = czujniki_temp["Wilgotnosc_proc"].iloc[-1] if len(czujniki_temp) > 0 and pd.notna(czujniki_temp["Wilgotnosc_proc"].iloc[-1]) else None

    s1, s2, s3, s4 = st.columns(4)
    with s1:
        with st.container(border=True):
            st.metric("📻 Odebrane ramki SDR", len(sdr_f), delta=f"Typy urządzeń: {sdr_f['Model'].nunique()}", delta_color="off")
    with s2:
        with st.container(border=True):
            st.metric("🌡️ Czujnik radiowy (433 MHz)", f"{ost_t_sdr:.1f} °C" if ost_t_sdr is not None else "Brak", delta="Nadajnik: Nexus-TH", delta_color="off")
    with s3:
        with st.container(border=True):
            if ost_t_sdr is not None and ost_t_api is not None:
                st.metric("⚖️ Różnica (Antena − API)", f"{ost_t_sdr - ost_t_api:+.1f} °C", delta=f"API Open-Meteo: {ost_t_api:.1f} °C", delta_color="off")
            else:
                st.metric("⚖️ Różnica (Antena − API)", "Brak danych")
    with s4:
        with st.container(border=True):
            st.metric("💧 Wilgotność radiowa", f"{ost_h_sdr:.0f} %" if ost_h_sdr is not None else "Brak", delta="Stan baterii: 🔋 OK", delta_color="off")

    if len(czujniki_temp) > 0:
        min_czas_sdr = czujniki_temp["Data"].min() - pd.Timedelta(minutes=15)
        minsk_api = minsk_api[minsk_api["Data"] >= min_czas_sdr]

    w1, w2 = st.columns([1.6, 1])
    with w1:
        with st.container(border=True):
            st.subheader("🌡️ Fuzja 1: Stacje pogodowe (kolorami) vs API (Zoom SDR)")
            fig_por = go.Figure()
            kolory_stacji = ["#7C3AED", "#2563EB", "#D97706", "#059669", "#DB2777", "#0891B2"]
            for idx, (model_stacji, grupa) in enumerate(czujniki_temp.groupby("Model")):
                grupa_s = grupa.set_index("Data")["Temperatura_C"].resample("5min").mean().dropna().reset_index()
                fig_por.add_trace(go.Scatter(x=grupa_s["Data"], y=grupa_s["Temperatura_C"], mode="lines+markers", name=f"📡 {model_stacji}", line=dict(color=kolory_stacji[idx % len(kolory_stacji)], width=2.5), marker=dict(size=6)))
            if len(minsk_api) > 0:
                fig_por.add_trace(go.Scatter(x=minsk_api["Data"], y=minsk_api["Temp_C"], mode="lines+markers", name="🌐 API Open-Meteo", line=dict(color="#DC2626", width=4, dash="dash"), marker=dict(size=9, symbol="diamond")))
            fig_por.update_layout(height=360, yaxis_title="Temperatura [°C]", legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
            st.plotly_chart(fig_por, use_container_width=True)

    with w2:
        with st.container(border=True):
            st.subheader("📊 Porównanie stacji na osiedlu (Ostatni odczyt)")
            ostatnie_stacje = []
            for model_stacji, grupa in czujniki_temp.groupby("Model"):
                ost = grupa.sort_values("Data").iloc[-1]
                ostatnie_stacje.append({"Zrodlo": f"📡 {model_stacji}", "Temp": ost["Temperatura_C"]})
            if len(minsk_api) > 0:
                ostatnie_stacje.append({"Zrodlo": "🌐 API Open-Meteo", "Temp": minsk_api.iloc[-1]["Temp_C"]})
            if len(ostatnie_stacje) > 0:
                df_ost = pd.DataFrame(ostatnie_stacje).sort_values("Temp")
                fig_por_bar = px.bar(df_ost, x="Temp", y="Zrodlo", orientation="h", color="Zrodlo", text_auto=".1f", labels={"Temp": "Temperatura [°C]", "Zrodlo": ""})
                fig_por_bar.update_layout(height=360, showlegend=False)
                st.plotly_chart(fig_por_bar, use_container_width=True)

    b1, b2 = st.columns([1, 1.8])
    with b1:
        with st.container(border=True):
            st.subheader("📊 Aktywność w eterze 433 MHz")
            rozklad_sdr = sdr_f.assign(Okno=sdr_f["Data"].dt.floor("5min")).drop_duplicates(subset=["Model", "Okno"])["Model"].value_counts().reset_index()
            rozklad_sdr.columns = ["Model", "Liczba_Ramek"]
            fig_bar_sdr = px.bar(rozklad_sdr, x="Model", y="Liczba_Ramek", color="Model", text_auto=True)
            fig_bar_sdr.update_layout(height=360, showlegend=False, yaxis_title="Odebrane pakiety")
            st.plotly_chart(fig_bar_sdr, use_container_width=True)

    with b2:
        with st.container(border=True):
            st.subheader("📋 Logi odebranych transmisji radiowych (433.92 MHz)")
            tab_sdr = sdr_f.sort_values("Data", ascending=False).head(30).copy()
            tab_sdr["Temperatura_Wysw"] = tab_sdr["Temperatura_C"].apply(lambda x: f"{x:.2f} °C" if pd.notna(x) else "—")
            tab_sdr["Wilgotnosc_Wysw"] = tab_sdr["Wilgotnosc_proc"].apply(lambda x: f"{x:.0f} %" if pd.notna(x) else "—")
            tab_sdr["Bateria_Wysw"] = tab_sdr["Bateria_OK"].astype(str).replace({"1": "🔋 OK", "1.0": "🔋 OK", "0": "🪫 Słaba", "0.0": "🪫 Słaba", "": "—", "nan": "—", "None": "—"})
            st.dataframe(tab_sdr[["Data", "Model", "ID_Urzadzenia", "Kanal", "Temperatura_Wysw", "Wilgotnosc_Wysw", "Bateria_Wysw"]], use_container_width=True, hide_index=True, height=360, column_config={"Data": st.column_config.DatetimeColumn("Czas odbioru", format="DD.MM.YYYY HH:mm:ss"), "Model": st.column_config.TextColumn("Typ urządzenia"), "ID_Urzadzenia": st.column_config.TextColumn("ID nadajnika"), "Kanal": st.column_config.TextColumn("Kanał"), "Temperatura_Wysw": st.column_config.TextColumn("Temperatura"), "Wilgotnosc_Wysw": st.column_config.TextColumn("Wilgotność"), "Bateria_Wysw": st.column_config.TextColumn("Bateria")})

    p1, p2 = st.columns([1.4, 1])
    with p1:
        with st.container(border=True):
            st.subheader("⏱️ Puls pasma 433.92 MHz – oś czasu transmisji")
            fig_pulse = px.scatter(sdr_f.sort_values("Data"), x="Data", y="Model", color="Model", hover_data=["ID_Urzadzenia", "Temperatura_C", "Wilgotnosc_proc"], labels={"Data": "Czas transmisji", "Model": "Urządzenie"})
            fig_pulse.update_traces(marker=dict(size=9, symbol="diamond"))
            fig_pulse.update_layout(height=300, showlegend=False)
            st.plotly_chart(fig_pulse, use_container_width=True)

    with p2:
        with st.container(border=True):
            st.subheader("🚗 Radar parkingu (Czujniki opon TPMS)")
            tpms_modele = ["Toyota", "Hyundai-VDO", "Schrader", "Schrader-EGS3MA4", "Schrader-SMD3MA4", "Citroen", "Renault", "Abarth-124Spider", "Truck", "Ford", "Renault-0435R"]
            tpms_df = sdr_f[sdr_f["Model"].isin(tpms_modele)].copy()
            if len(tpms_df) > 0:
                tpms_df["Godzina"] = tpms_df["Data"].dt.floor("15min")
                tpms_ruch = tpms_df.groupby(["Godzina", "Model"])["ID_Urzadzenia"].nunique().reset_index(name="Sygnaly")
                fig_tpms = px.bar(tpms_ruch, x="Godzina", y="Sygnaly", color="Model", labels={"Godzina": "Czas (co 15 min)", "Sygnaly": "Unikalne czujniki aut"})
                fig_tpms.update_layout(height=300, legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
                st.plotly_chart(fig_tpms, use_container_width=True)
            else:
                st.info("Brak sygnałów TPMS w wybranym oknie czasu.")

elif zakladka == "🛰️ Radar SDR 1090 MHz vs API":
    s_ant = df_sdr1090_c.copy() if len(df_sdr1090_c) > 0 else df_sdr1090.copy()
    s_net = df_minsk_loty_c.copy() if len(df_minsk_loty_c) > 0 else df_minsk_loty.copy()

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        with st.container(border=True):
            st.metric("📡 Samoloty z anteny (1090 MHz)", s_ant["ICAO"].nunique() if len(s_ant) > 0 else 0, delta=f"Odebrane ramki: {len(s_ant)}", delta_color="off")
    with k2:
        with st.container(border=True):
            st.metric("🌐 Samoloty z internetu (API)", s_net["ICAO"].nunique() if len(s_net) > 0 else 0, delta="Obszar: Mińsk Maz. (~80 km)", delta_color="off")
    with k3:
        with st.container(border=True):
            max_km = pd.to_numeric(s_ant["Dystans_km"], errors="coerce").max() if len(s_ant) > 0 else None
            st.metric("📏 Maks. zasięg dipola", f"{max_km:.1f} km" if pd.notna(max_km) else "Brak GPS", delta="Od Mińska Mazowieckiego", delta_color="off")
    with k4:
        with st.container(border=True):
            best_rssi = pd.to_numeric(s_ant["RSSI"], errors="coerce").max() if len(s_ant) > 0 else None
            st.metric("📶 Najsilniejszy sygnał", f"{best_rssi:.1f} dBFS" if pd.notna(best_rssi) else "Brak", delta="Tuner RTL2832U / R828D", delta_color="off")

    with st.container(border=True):
        st.subheader("🗺️ Mapa nieba nad Mińskiem Mazowieckim: Antena RTL-SDR (1090 MHz) vs Internet (OpenSky API)")
        punkty = [pd.DataFrame([{"Data": "", "Lot": "🏠 BAZA: Mińsk Mazowiecki (Dipol SDR)", "Szerokosc": 52.18, "Dlugosc": 21.57, "Wysokosc_m": 0, "Predkosc_kmh": 0, "Dystans_km": 0, "Zrodlo": "🏠 Stacja Naziemna (Mińsk Maz.)"}])]
        ant_gps = s_ant.dropna(subset=["Szerokosc", "Dlugosc"]).copy()
        if len(ant_gps) > 0:
            ant_gps["Zrodlo"] = "📡 Antena RTL-SDR (1090 MHz)"
            punkty.append(ant_gps[["Data", "Lot", "Szerokosc", "Dlugosc", "Wysokosc_m", "Predkosc_kmh", "Dystans_km", "Zrodlo"]])
        net_gps = s_net.dropna(subset=["Szerokosc", "Dlugosc"]).copy()
        if len(net_gps) > 0:
            net_gps["Zrodlo"] = "🌐 Internet (OpenSky API)"
            punkty.append(net_gps[["Data", "Lot", "Szerokosc", "Dlugosc", "Wysokosc_m", "Predkosc_kmh", "Dystans_km", "Zrodlo"]])

        df_mapa_m = pd.concat(punkty, ignore_index=True)
        df_mapa_m["Szerokosc"] = pd.to_numeric(df_mapa_m["Szerokosc"], errors="coerce")
        df_mapa_m["Dlugosc"] = pd.to_numeric(df_mapa_m["Dlugosc"], errors="coerce")
        df_mapa_m = df_mapa_m.dropna(subset=["Szerokosc", "Dlugosc"])

        fig_m = px.scatter_map(
            df_mapa_m, lat="Szerokosc", lon="Dlugosc", color="Zrodlo",
            hover_name="Lot",
            custom_data=["Zrodlo", "Wysokosc_m", "Predkosc_kmh", "Dystans_km", "Data"],
            color_discrete_map={
                "📡 Antena RTL-SDR (1090 MHz)": "#7C3AED",
                "🌐 Internet (OpenSky API)": "#2563EB",
                "🏠 Stacja Naziemna (Mińsk Maz.)": "#DC2626"
            },
            zoom=7.2, center={"lat": 52.18, "lon": 21.57}, map_style="open-street-map"
        )
        fig_m.update_traces(
            marker=dict(size=15),
            hovertemplate="<b style='font-size:28px'>✈️ %{hovertext}</b><br><span style='font-size:22px'>Źródło: <b>%{customdata[0]}</b><br>Wysokość: <b>%{customdata[1]} m</b><br>Prędkość: <b>%{customdata[2]} km/h</b><br>Odległość od Mińska: <b>%{customdata[3]} km</b><br>Czas: %{customdata[4]}</span><extra></extra>"
        )
        fig_m.update_layout(
            height=720, margin=dict(l=0, r=0, t=0, b=0),
            hoverlabel=dict(bgcolor="#FFFFFF", bordercolor="#1E293B", font_color="#0F172A", font_size=22, font_family="sans-serif"),
            legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="right", x=1, font=dict(size=14))
        )
        st.plotly_chart(fig_m, use_container_width=True)

    with st.container(border=True):
        st.subheader("📋 Dziennik lotów odebranych bezpośrednio przez antenę RTL-SDR (1090 MHz)")
        if len(s_ant) > 0:
            tab_1090 = s_ant.sort_values("Data", ascending=False).head(50).copy()
            tab_1090["Wys_W"] = pd.to_numeric(tab_1090["Wysokosc_m"], errors="coerce").apply(lambda x: f"{x:,.0f} m".replace(",", " ") if pd.notna(x) else "—")
            tab_1090["Pr_W"] = pd.to_numeric(tab_1090["Predkosc_kmh"], errors="coerce").apply(lambda x: f"{x:.0f} km/h" if pd.notna(x) else "—")
            tab_1090["Dys_W"] = pd.to_numeric(tab_1090["Dystans_km"], errors="coerce").apply(lambda x: f"{x:.1f} km" if pd.notna(x) else "—")
            tab_1090["Sig_W"] = pd.to_numeric(tab_1090["RSSI"], errors="coerce").apply(lambda x: f"{x:.1f} dBFS" if pd.notna(x) else "—")
            tab_1090["GPS_Status"] = tab_1090.apply(lambda r: "📍 Pozycja GPS" if pd.notna(pd.to_numeric(r["Szerokosc"], errors="coerce")) else "📡 Sygnał bez GPS", axis=1)
            st.dataframe(
                tab_1090[["Data", "Lot", "ICAO", "GPS_Status", "Wys_W", "Pr_W", "Dys_W", "Sig_W"]],
                use_container_width=True, hide_index=True, height=380,
                column_config={
                    "Data": st.column_config.DatetimeColumn("Czas odbioru", format="DD.MM.YYYY HH:mm:ss"),
                    "Lot": st.column_config.TextColumn("Numer rejsu"),
                    "ICAO": st.column_config.TextColumn("Kod transpondera"),
                    "GPS_Status": st.column_config.TextColumn("Status ramki"),
                    "Wys_W": st.column_config.TextColumn("Wysokość"),
                    "Pr_W": st.column_config.TextColumn("Prędkość"),
                    "Dys_W": st.column_config.TextColumn("Dystans od bazy"),
                    "Sig_W": st.column_config.TextColumn("Siła sygnału")
                }
            )
        else:
            st.info("Przełącz płytkę na tryb1090, aby zobaczyć odczyty z anteny.")

elif zakladka == "📺 Radar LIVE (1s)":
    st.subheader("📺 Prywatny Radar Lotniczy LIVE (odświeżanie co 1 sekundę prosto z anteny RTL-SDR)")
    domyslny_tunel = "https://universal-lets-connections-reliability.trycloudflare.com/gmap.html"
    adres_live = st.text_input("Adres tunelu HTTPS (Cloudflare Tunnel):", value=domyslny_tunel)
    st.components.v1.iframe(adres_live, height=780, scrolling=True)
