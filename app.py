import hashlib
import os
import numpy as np
import pandas as pd
import plotly.express as px
import psycopg2
import streamlit as st

# Konfiguracja motywu pod kolorystykę Otodom (#111E24 / #F4F6F8)
os.makedirs(".streamlit", exist_ok=True)
with open(".streamlit/config.toml", "w", encoding="utf-8") as f:
    f.write(
        '[theme]\nprimaryColor="#111E24"\nbackgroundColor="#F4F6F8"\n'
        'secondaryBackgroundColor="#FFFFFF"\ntextColor="#111E24"\nfont="sans serif"\n'
    )

st.set_page_config(
    page_title="Real Estate Intelligence",
    layout="wide",
    initial_sidebar_state="expanded",
)

APARTMENT_PHOTOS = [
    "https://images.unsplash.com/photo-1502672260266-1c1ef2d93688?auto=format&fit=crop&w=900&q=80",
    "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?auto=format&fit=crop&w=900&q=80",
    "https://images.unsplash.com/photo-1522708323590-d24dbb6b0267?auto=format&fit=crop&w=900&q=80",
    "https://images.unsplash.com/photo-1493809842364-78817add7ffb?auto=format&fit=crop&w=900&q=80",
    "https://images.unsplash.com/photo-1502005229762-cf1b2da7c5d6?auto=format&fit=crop&w=900&q=80",
    "https://images.unsplash.com/photo-1484154218962-a197022b5858?auto=format&fit=crop&w=900&q=80",
    "https://images.unsplash.com/photo-1512917774080-9991f1c4c750?auto=format&fit=crop&w=900&q=80",
    "https://images.unsplash.com/photo-1600585154340-be6161a56a0c?auto=format&fit=crop&w=900&q=80",
    "https://images.unsplash.com/photo-1600596542815-ffad4c1539a9?auto=format&fit=crop&w=900&q=80",
    "https://images.unsplash.com/photo-1600607687939-ce8a6c25118c?auto=format&fit=crop&w=900&q=80",
    "https://images.unsplash.com/photo-1554995207-c18c203602cb?auto=format&fit=crop&w=900&q=80",
    "https://images.unsplash.com/photo-1560185007-cde436f6a4d0?auto=format&fit=crop&w=900&q=80",
    "https://images.unsplash.com/photo-1560185127-6ed189bf02f4?auto=format&fit=crop&w=900&q=80",
    "https://images.unsplash.com/photo-1598928506311-c55ded91a20c?auto=format&fit=crop&w=900&q=80",
    "https://images.unsplash.com/photo-1586023492125-27b2c045efd7?auto=format&fit=crop&w=900&q=80",
    "https://images.unsplash.com/photo-1616486338812-3dadae4b4ace?auto=format&fit=crop&w=900&q=80",
]

SCORE_LABELS_MAP = {
    "OKAZJA INWESTYCYJNA (Poniżej NBP)": "Okazja inwestycyjna",
    "PONIŻEJ ŚREDNIEJ MIASTA": "Poniżej średniej",
    "CENA RYNKOWA": "Cena rynkowa",
    "PRZEPŁACONA / PREMIUM": "Segment premium",
}

REGION_PRESETS = {
    "Wszystkie rynki w bazie": [],
    "Główne metropolie": ["Warszawa", "Kraków", "Wrocław", "Gdańsk", "Poznań", "Łódź"],
    "Pas południowo-zachodni": ["Wrocław", "Opole", "Katowice", "Gliwice", "Bielsko-Biała"],
    "Konurbacja górnośląska": [
        "Katowice", "Gliwice", "Sosnowiec", "Zabrze", "Bytom",
        "Tychy", "Ruda Śląska", "Rybnik", "Dąbrowa Górnicza",
    ],
    "Polska wschodnia i centralna": ["Lublin", "Rzeszów", "Białystok", "Kielce", "Radom", "Płock"],
}

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    background-color: #F4F6F8;
    color: #111E24;
}

.stApp {
    background-color: #F4F6F8;
}

header[data-testid="stHeader"] {
    background: transparent !important;
}
#MainMenu, footer, .stDeployButton {
    visibility: hidden;
}

.block-container {
    padding-top: 2rem !important;
    padding-bottom: 3rem !important;
    max-width: 1440px !important;
}

/* ----------------- PANEL BOCZNY (LIGHT OTODOM FILTER BAR) ----------------- */
section[data-testid="stSidebar"] {
    background-color: #FFFFFF !important;
    border-right: 1px solid #E8ECEF !important;
    width: 315px !important;
}

section[data-testid="stSidebar"] .block-container {
    padding: 1.5rem 1.25rem 2rem 1.25rem !important;
}

.sb-header {
    padding-bottom: 14px;
    margin-bottom: 14px;
    border-bottom: 1px solid #EEF1F4;
}

.sb-eyebrow {
    font-size: 10px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.9px;
    color: #626D75;
    margin-bottom: 3px;
}

.sb-title {
    font-size: 18px;
    font-weight: 800;
    color: #111E24;
    letter-spacing: -0.3px;
    margin: 0;
}

.sb-group-title {
    font-size: 10.5px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.7px;
    color: #7A868E;
    margin-top: 18px;
    margin-bottom: 8px;
    padding-top: 14px;
    border-top: 1px solid #F2F4F6;
}

section[data-testid="stSidebar"] label p {
    font-size: 12px !important;
    font-weight: 600 !important;
    color: #111E24 !important;
}

section[data-testid="stSidebar"] div[data-baseweb="select"] > div,
section[data-testid="stSidebar"] div[data-baseweb="base-input"] {
    background-color: #F4F6F8 !important;
    border: 1px solid #E2E7EC !important;
    border-radius: 6px !important;
    min-height: 38px !important;
    font-size: 13px !important;
    transition: all 0.15s ease;
}

section[data-testid="stSidebar"] div[data-baseweb="select"] > div:focus-within,
section[data-testid="stSidebar"] div[data-baseweb="base-input"]:focus-within {
    background-color: #FFFFFF !important;
    border-color: #111E24 !important;
    box-shadow: 0 0 0 2px rgba(17, 30, 36, 0.08) !important;
}

section[data-testid="stSidebar"] span[data-baseweb="tag"] {
    background-color: #111E24 !important;
    color: #FFFFFF !important;
    border-radius: 4px !important;
    padding: 2px 7px !important;
    font-size: 11.5px !important;
    font-weight: 600 !important;
}

section[data-testid="stSidebar"] div[data-baseweb="slider"] div[role="slider"] {
    background-color: #111E24 !important;
    border-color: #111E24 !important;
}

.sb-summary-box {
    background: #F4F6F8;
    border-radius: 8px;
    padding: 12px 14px;
    margin-top: 16px;
    margin-bottom: 10px;
}

.sb-summary-row {
    display: flex;
    justify-content: space-between;
    font-size: 12px;
    color: #626D75;
    margin-bottom: 4px;
}

.sb-summary-val {
    font-weight: 700;
    color: #111E24;
}

section[data-testid="stSidebar"] .stButton > button {
    width: 100%;
    background-color: #FFFFFF !important;
    color: #111E24 !important;
    border: 1px solid #CBD2D9 !important;
    border-radius: 6px !important;
    padding: 8px 14px !important;
    font-size: 12px !important;
    font-weight: 700 !important;
    transition: all 0.15s ease !important;
}

section[data-testid="stSidebar"] .stButton > button:hover {
    background-color: #111E24 !important;
    color: #FFFFFF !important;
    border-color: #111E24 !important;
}

/* ----------------- NAGŁÓWKI SEKCJI W STYLU OTODOM ----------------- */
.otodom-sec-header {
    display: flex;
    align-items: baseline;
    gap: 16px;
    margin-top: 6px;
    margin-bottom: 16px;
}

.otodom-sec-title {
    font-size: 24px;
    font-weight: 800;
    color: #111E24;
    letter-spacing: -0.5px;
    margin: 0;
}

.otodom-sec-link {
    font-size: 13.5px;
    font-weight: 600;
    color: #111E24;
    text-decoration: underline;
    text-underline-offset: 3px;
    opacity: 0.75;
}

/* ----------------- ZAKŁADKI JAK PRZEŁĄCZNIK "NA SPRZEDAŻ / NA WYNAJEM" ----------------- */
div[data-testid="stTabs"] div[data-baseweb="tab-list"] {
    gap: 0px !important;
    background-color: transparent !important;
    border-bottom: none !important;
    margin-bottom: 18px !important;
}

div[data-testid="stTabs"] button[data-baseweb="tab"] {
    background-color: #FFFFFF !important;
    color: #111E24 !important;
    border: 1px solid #E2E7EC !important;
    padding: 9px 20px !important;
    font-size: 13px !important;
    font-weight: 700 !important;
    border-radius: 0px !important;
    margin: 0 !important;
    transition: all 0.15s ease !important;
}

div[data-testid="stTabs"] button[data-baseweb="tab"]:first-child {
    border-top-left-radius: 6px !important;
    border-bottom-left-radius: 6px !important;
}

div[data-testid="stTabs"] button[data-baseweb="tab"]:last-of-type {
    border-top-right-radius: 6px !important;
    border-bottom-right-radius: 6px !important;
}

div[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] {
    background-color: #111E24 !important;
    color: #FFFFFF !important;
    border-color: #111E24 !important;
}

div[data-testid="stTabs"] div[data-baseweb="tab-highlight"] {
    display: none !important;
}

/* ----------------- LEKKIE KAFELKI KPI ----------------- */
.otodom-kpi {
    background: #FFFFFF;
    border-radius: 8px;
    padding: 16px 18px;
    box-shadow: 0 2px 6px rgba(17, 30, 36, 0.03);
    margin-bottom: 20px;
}

.otodom-kpi-val {
    font-size: 22px;
    font-weight: 800;
    color: #111E24;
    letter-spacing: -0.4px;
    margin-bottom: 2px;
}

.otodom-kpi-lbl {
    font-size: 12.5px;
    font-weight: 500;
    color: #626D75;
}

/* ----------------- KARTA OGŁOSZENIA 1:1 OTODOM ----------------- */
a.otodom-card-link {
    text-decoration: none !important;
    color: inherit !important;
    display: block;
    margin-bottom: 20px;
}

.otodom-card {
    background: #FFFFFF;
    border-radius: 8px;
    overflow: hidden;
    box-shadow: 0 2px 8px rgba(17, 30, 36, 0.04);
    transition: transform 0.2s ease, box-shadow 0.2s ease;
    height: 332px;
    display: flex;
    flex-direction: column;
}

.otodom-card:hover {
    transform: translateY(-3px);
    box-shadow: 0 10px 22px rgba(17, 30, 36, 0.09);
}

.otodom-img-wrap {
    width: 100%;
    height: 175px;
    overflow: hidden;
    background-color: #E8ECEF;
    flex-shrink: 0;
}

.otodom-img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    transition: transform 0.35s ease;
}

.otodom-card:hover .otodom-img {
    transform: scale(1.03);
}

.otodom-body {
    padding: 14px 16px 14px 16px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    flex-grow: 1;
}

.otodom-price-line {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    margin-bottom: 4px;
}

.otodom-price {
    font-size: 17px;
    font-weight: 800;
    color: #111E24;
    letter-spacing: -0.3px;
}

.otodom-sqm {
    font-size: 12px;
    font-weight: 600;
    color: #7A868E;
}

.otodom-location {
    font-size: 13px;
    font-weight: 400;
    color: #5F6B73;
    line-height: 1.35;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}

.otodom-footer {
    margin-top: auto;
    padding-top: 12px;
}

.otodom-agency-caps {
    font-size: 10px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.4px;
    color: #111E24;
    line-height: 1.25;
    margin-bottom: 2px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}

.otodom-sub-meta {
    font-size: 11.5px;
    font-weight: 400;
    color: #7A868E;
    display: flex;
    justify-content: space-between;
    align-items: center;
}
</style>
""",
    unsafe_allow_html=True,
)


def get_fallback_photo(fingerprint: str) -> str:
    if not fingerprint:
        return APARTMENT_PHOTOS[0]
    idx = int(hashlib.md5(str(fingerprint).encode()).hexdigest(), 16) % len(APARTMENT_PHOTOS)
    return APARTMENT_PHOTOS[idx]


@st.cache_data(ttl=300)
def load_data():
    conn = psycopg2.connect(
        host="localhost",
        port="5432",
        dbname="real_estate",
        user="admin",
        password="adminpassword",
    )
    query = "SELECT * FROM analytical.fct_listings_scored ORDER BY vs_nbp_benchmark_pct ASC"
    df = pd.read_sql(query, conn)
    conn.close()

    if "image_url" not in df.columns:
        df["image_url"] = None

    df["clean_score"] = df["investment_score"].map(SCORE_LABELS_MAP).fillna("Cena rynkowa")

    nbp_component = np.clip(60 - (df["vs_nbp_benchmark_pct"].fillna(0) * 1.8), 0, 100)
    city_component = np.clip(55 - (df["vs_city_avg_pct"].fillna(0) * 1.6), 0, 100)
    liquidity_component = np.where(
        df["area_sqm"].between(35, 62) & df["rooms_count"].isin([2, 3]),
        95,
        np.where(df["area_sqm"].between(25, 80), 80, 60),
    )
    drop_bonus = np.where(df["price_change_pln"].fillna(0) < 0, 10, 0)

    raw_rating = (0.45 * nbp_component) + (0.35 * city_component) + (0.20 * liquidity_component) + drop_bonus
    df["investment_rating"] = np.clip(np.round(raw_rating), 1, 99).astype(int)
    df["nbp_arbitrage_pln"] = np.round((df["nbp_benchmark_sqm"] - df["price_per_sqm"]) * df["area_sqm"], 0)

    est_rent_sqm = np.clip(df["nbp_benchmark_sqm"] * 0.0058, 38, 95)
    df["est_gross_yield_pct"] = np.round(((est_rent_sqm * df["area_sqm"] * 12) / df["price_pln"]) * 100, 2)

    return df


df = load_data()


def reset_filters():
    st.session_state["f_search"] = ""
    st.session_state["f_region"] = "Wszystkie rynki w bazie"
    st.session_state["f_cities"] = []
    st.session_state["f_segment"] = "Wszystkie klasy cenowe"
    st.session_state["f_area"] = (25, 120)
    st.session_state["f_price"] = (150_000, 1_500_000)
    st.session_state["f_sqm"] = (3_000, 25_000)
    st.session_state["f_rooms"] = []
    st.session_state["f_min_score"] = 1
    st.session_state["f_sort"] = "Indeks inwestycyjny (od najwyższego)"


# ----------------- PANEL BOCZNY -----------------
with st.sidebar:
    st.markdown(
        """
        <div class="sb-header">
            <div class="sb-eyebrow">Hurtownia Danych ELT</div>
            <div class="sb-title">Kryteria wyszukiwania</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    search_query = st.text_input(
        "Lokalizacja lub słowo kluczowe",
        placeholder="Dzielnica, ulica, opis...",
        key="f_search",
    )

    st.markdown('<div class="sb-group-title">Obszar geograficzny</div>', unsafe_allow_html=True)

    region_choice = st.selectbox(
        "Makroregion",
        options=list(REGION_PRESETS.keys()),
        key="f_region",
    )

    all_cities = sorted(df["city"].dropna().unique().tolist())
    selected_cities = st.multiselect(
        "Miasta",
        options=all_cities,
        default=[],
        placeholder="Wszystkie miasta w regionie",
        key="f_cities",
    )

    st.markdown('<div class="sb-group-title">Ocena inwestycyjna</div>', unsafe_allow_html=True)

    segment_choice = st.selectbox(
        "Segment wyceny",
        options=[
            "Wszystkie klasy cenowe",
            "Tylko okazje inwestycyjne (< NBP)",
            "Okazje oraz poniżej średniej miasta",
            "Cena rynkowa",
            "Segment premium",
        ],
        key="f_segment",
    )

    min_rating = st.slider(
        "Minimalny Indeks Score",
        min_value=1,
        max_value=95,
        value=1,
        step=5,
        key="f_min_score",
    )

    st.markdown('<div class="sb-group-title">Parametry nieruchomości</div>', unsafe_allow_html=True)

    area_range = st.slider(
        "Powierzchnia (m²)",
        min_value=15,
        max_value=200,
        value=(25, 120),
        step=5,
        format="%d m²",
        key="f_area",
    )

    price_range = st.slider(
        "Cena całkowita (PLN)",
        min_value=100_000,
        max_value=2_500_000,
        value=(150_000, 1_500_000),
        step=25_000,
        format="%d zł",
        key="f_price",
    )

    sqm_range = st.slider(
        "Cena za m² (PLN)",
        min_value=2_000,
        max_value=30_000,
        value=(3_000, 25_000),
        step=500,
        format="%d zł",
        key="f_sqm",
    )

    rooms_options = sorted([int(r) for r in df["rooms_count"].dropna().unique() if 1 <= r <= 6])
    selected_rooms = st.multiselect(
        "Liczba pokoi",
        options=rooms_options,
        default=[],
        placeholder="Dowolna liczba pokoi",
        key="f_rooms",
    )

    st.markdown('<div class="sb-group-title">Kolejność wyników</div>', unsafe_allow_html=True)

    sort_option = st.selectbox(
        "Sortuj według",
        [
            "Indeks inwestycyjny (od najwyższego)",
            "Największe dyskonto względem NBP (%)",
            "Największy arbitraż kwotowy (PLN)",
            "Najniższa cena za m²",
            "Najniższa cena całkowita",
        ],
        key="f_sort",
    )

# ----------------- FILTROWANIE -----------------
filtered = df.copy()

if selected_cities:
    filtered = filtered[filtered["city"].isin(selected_cities)]
elif REGION_PRESETS[region_choice]:
    filtered = filtered[filtered["city"].isin(REGION_PRESETS[region_choice])]

if segment_choice == "Tylko okazje inwestycyjne (< NBP)":
    filtered = filtered[filtered["clean_score"] == "Okazja inwestycyjna"]
elif segment_choice == "Okazje oraz poniżej średniej miasta":
    filtered = filtered[filtered["clean_score"].isin(["Okazja inwestycyjna", "Poniżej średniej"])]
elif segment_choice == "Cena rynkowa":
    filtered = filtered[filtered["clean_score"] == "Cena rynkowa"]
elif segment_choice == "Segment premium":
    filtered = filtered[filtered["clean_score"] == "Segment premium"]

if selected_rooms:
    filtered = filtered[filtered["rooms_count"].isin(selected_rooms)]

filtered = filtered[
    (filtered["investment_rating"] >= min_rating)
    & (filtered["area_sqm"] >= area_range[0])
    & (filtered["area_sqm"] <= area_range[1])
    & (filtered["price_pln"] >= price_range[0])
    & (filtered["price_pln"] <= price_range[1])
    & (filtered["price_per_sqm"] >= sqm_range[0])
    & (filtered["price_per_sqm"] <= sqm_range[1])
]

if search_query:
    q = search_query.lower()
    filtered = filtered[
        filtered["title"].fillna("").str.lower().str.contains(q)
        | filtered["district"].fillna("").str.lower().str.contains(q)
        | filtered["city"].fillna("").str.lower().str.contains(q)
    ]

if sort_option == "Indeks inwestycyjny (od najwyższego)":
    filtered = filtered.sort_values(["investment_rating", "vs_nbp_benchmark_pct"], ascending=[False, True])
elif sort_option == "Największe dyskonto względem NBP (%)":
    filtered = filtered.sort_values("vs_nbp_benchmark_pct", ascending=True)
elif sort_option == "Największy arbitraż kwotowy (PLN)":
    filtered = filtered.sort_values("nbp_arbitrage_pln", ascending=False)
elif sort_option == "Najniższa cena za m²":
    filtered = filtered.sort_values("price_per_sqm", ascending=True)
else:
    filtered = filtered.sort_values("price_pln", ascending=True)

with st.sidebar:
    st.markdown(
        f"""
        <div class="sb-summary-box">
            <div class="sb-summary-row">
                <span>Znalezione ogłoszenia</span>
                <span class="sb-summary-val">{len(filtered):,}</span>
            </div>
            <div class="sb-summary-row">
                <span>Objęte rynki miejskie</span>
                <span class="sb-summary-val">{filtered['city'].nunique()} z {df['city'].nunique()}</span>
            </div>
        </div>
        """.replace(",", " "),
        unsafe_allow_html=True,
    )
    st.button("Wyczyść filtry", on_click=reset_filters)

# ----------------- GÓRNE PODSUMOWANIE (LEKKI STYL OTODOM) -----------------
total_offers = len(filtered)
avg_sqm = filtered["price_per_sqm"].mean() if not filtered.empty else 0
median_price = filtered["price_pln"].median() if not filtered.empty else 0
bargains_count = len(filtered[filtered["clean_score"] == "Okazja inwestycyjna"])
avg_score = filtered["investment_rating"].mean() if not filtered.empty else 0

st.markdown(
    f"""
    <div class="otodom-sec-header">
        <h1 class="otodom-sec-title">Monitor Rynku Nieruchomości</h1>
        <span class="otodom-sec-link">Aktywna pula: {total_offers:,} z {len(df):,} ofert</span>
    </div>
    """.replace(",", " "),
    unsafe_allow_html=True,
)

k1, k2, k3, k4 = st.columns(4)
with k1:
    st.markdown(
        f"""<div class="otodom-kpi">
        <div class="otodom-kpi-val">{avg_sqm:,.0f} zł/m²</div>
        <div class="otodom-kpi-lbl">Średnia cena ofertowa w filtrze</div>
        </div>""".replace(",", " "),
        unsafe_allow_html=True,
    )
with k2:
    st.markdown(
        f"""<div class="otodom-kpi">
        <div class="otodom-kpi-val">{median_price:,.0f} zł</div>
        <div class="otodom-kpi-lbl">Mediana ceny całkowitej lokalu</div>
        </div>""".replace(",", " "),
        unsafe_allow_html=True,
    )
with k3:
    st.markdown(
        f"""<div class="otodom-kpi">
        <div class="otodom-kpi-val" style="color: #008A5E;">{bargains_count:,} ofert</div>
        <div class="otodom-kpi-lbl">Okazje inwestycyjne poniżej NBP</div>
        </div>""".replace(",", " "),
        unsafe_allow_html=True,
    )
with k4:
    st.markdown(
        f"""<div class="otodom-kpi">
        <div class="otodom-kpi-val">{avg_score:.0f} / 100 pkt</div>
        <div class="otodom-kpi-lbl">Średni Indeks Inwestycyjny</div>
        </div>""",
        unsafe_allow_html=True,
    )

# ----------------- PRZEŁĄCZNIK WIDOKÓW (STYL "NA SPRZEDAŻ / NA WYNAJEM") -----------------
tab_cards, tab_ranking, tab_analytics, tab_roi = st.tabs(
    [
        "Promowane okazje",
        "Ranking inwestycji",
        "Analityka rynkowa",
        "Symulator ROI",
    ]
)

# ==================== TAB 1: SIATKA 4 KART W STYLU OTODOM ====================
with tab_cards:
    if filtered.empty:
        st.warning("Brak ofert spełniających wybrane kryteria. Poszerz zakresy w panelu bocznym.")
    else:
        hdr_c1, hdr_c2 = st.columns([4, 1])
        with hdr_c1:
            st.markdown(
                f"""
                <div class="otodom-sec-header" style="margin-top: 4px; margin-bottom: 12px;">
                    <h2 class="otodom-sec-title" style="font-size: 21px;">Wyróżnione ogłoszenia</h2>
                    <span class="otodom-sec-link">Wyświetlono najlepsze {min(len(filtered), 40)} ofert</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with hdr_c2:
            cards_limit = st.selectbox("Liczba ogłoszeń", [16, 28, 40, 64], index=1, label_visibility="collapsed")

        subset = filtered.head(cards_limit)
        cols = st.columns(4)

        for idx, (_, row) in enumerate(subset.iterrows()):
            fallback_url = get_fallback_photo(row["property_fingerprint"])
            raw_img = row.get("image_url")
            photo_url = (
                str(raw_img).strip()
                if pd.notna(raw_img) and str(raw_img).strip().startswith("http")
                else fallback_url
            )

            price_fmt = f"{int(row['price_pln']):,}".replace(",", " ")
            sqm_fmt = f"{int(row['price_per_sqm']):,}".replace(",", " ")

            vs_nbp = float(row["vs_nbp_benchmark_pct"] or 0)
            nbp_sign = "" if vs_nbp < 0 else "+"
            nbp_color = "#008A5E" if vs_nbp < 0 else "#626D75"

            score_caps = f"{row['clean_score'].upper()} • SCORE {int(row['investment_rating'])}/100"
            location_line = f"{row['city']}, {row['district']} — {row['title']}"

            card_html = f"""<a href="{row['primary_offer_url']}" target="_blank" class="otodom-card-link">
<div class="otodom-card">
<div class="otodom-img-wrap">
<img src="{photo_url}" onerror="this.onerror=null;this.src='{fallback_url}';" class="otodom-img" loading="lazy" />
</div>
<div class="otodom-body">
<div>
<div class="otodom-price-line">
<span class="otodom-price">{price_fmt} zł</span>
<span class="otodom-sqm">{sqm_fmt} zł/m²</span>
</div>
<div class="otodom-location">{location_line}</div>
</div>
<div class="otodom-footer">
<div class="otodom-agency-caps">{score_caps}</div>
<div class="otodom-sub-meta">
<span>{row['area_sqm']:.1f} m² • {int(row['rooms_count'])} pok.</span>
<span style="color: {nbp_color}; font-weight: 600;">{nbp_sign}{vs_nbp:.1f}% vs NBP</span>
</div>
</div>
</div>
</div>
</a>"""
            with cols[idx % 4]:
                st.markdown(card_html, unsafe_allow_html=True)

# ==================== TAB 2: RANKING INWESTYCJI ====================
with tab_ranking:
    st.markdown(
        """
        <div class="otodom-sec-header">
            <h2 class="otodom-sec-title" style="font-size: 21px;">Ranking TOP 100 okazji inwestycyjnych</h2>
            <span class="otodom-sec-link">Szeregowanie według wielokryterialnego Indeksu Score (0–100 pkt)</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not filtered.empty:
        top_deals = filtered.sort_values(
            ["investment_rating", "nbp_arbitrage_pln"], ascending=[False, False]
        ).head(100).copy()
        top_deals["rank"] = range(1, len(top_deals) + 1)

        st.dataframe(
            top_deals[
                [
                    "rank",
                    "investment_rating",
                    "city",
                    "district",
                    "title",
                    "area_sqm",
                    "rooms_count",
                    "price_pln",
                    "price_per_sqm",
                    "nbp_benchmark_sqm",
                    "vs_nbp_benchmark_pct",
                    "nbp_arbitrage_pln",
                    "est_gross_yield_pct",
                    "primary_offer_url",
                ]
            ],
            column_config={
                "rank": st.column_config.NumberColumn("Poz.", format="#%d", width="small"),
                "investment_rating": st.column_config.ProgressColumn(
                    "Indeks Score", min_value=0, max_value=100, format="%d pkt"
                ),
                "city": "Miasto",
                "district": "Dzielnica",
                "title": st.column_config.TextColumn("Tytuł oferty", width="medium"),
                "area_sqm": st.column_config.NumberColumn("Metraż", format="%.1f m²"),
                "rooms_count": st.column_config.NumberColumn("Pokoje", format="%d"),
                "price_pln": st.column_config.NumberColumn("Cena całkowita", format="%d zł"),
                "price_per_sqm": st.column_config.NumberColumn("Cena za m²", format="%d zł"),
                "nbp_benchmark_sqm": st.column_config.NumberColumn("Próg NBP", format="%d zł"),
                "vs_nbp_benchmark_pct": st.column_config.NumberColumn("Odchylenie NBP", format="%.1f%%"),
                "nbp_arbitrage_pln": st.column_config.NumberColumn("Dyskonto PLN", format="%d zł"),
                "est_gross_yield_pct": st.column_config.NumberColumn("Szac. ROI najmu", format="%.2f%%"),
                "primary_offer_url": st.column_config.LinkColumn("Ogłoszenie", display_text="Otwórz ofertę"),
            },
            hide_index=True,
            use_container_width=True,
            height=450,
        )

    st.write("")
    r_col1, r_col2 = st.columns(2)

    with r_col1:
        st.markdown("##### Ranking miast według udziału okazji poniżej progu NBP")
        city_rank = (
            df.groupby("city", as_index=False)
            .agg(
                liczba_ofert=("property_fingerprint", "count"),
                okazje_nbp=("clean_score", lambda x: (x == "Okazja inwestycyjna").sum()),
                mediana_m2=("price_per_sqm", "median"),
                prog_nbp=("nbp_benchmark_sqm", "first"),
                sredni_yield=("est_gross_yield_pct", "mean"),
            )
        )
        city_rank["udzial_okazji_pct"] = np.round((city_rank["okazje_nbp"] / city_rank["liczba_ofert"]) * 100, 1)
        city_rank = city_rank.sort_values("udzial_okazji_pct", ascending=False)

        st.dataframe(
            city_rank[
                ["city", "liczba_ofert", "okazje_nbp", "udzial_okazji_pct", "mediana_m2", "prog_nbp", "sredni_yield"]
            ],
            column_config={
                "city": "Miasto",
                "liczba_ofert": st.column_config.NumberColumn("Pula ofert", format="%d"),
                "okazje_nbp": st.column_config.NumberColumn("Liczba okazji", format="%d"),
                "udzial_okazji_pct": st.column_config.ProgressColumn(
                    "Udział okazji", min_value=0, max_value=100, format="%.1f%%"
                ),
                "mediana_m2": st.column_config.NumberColumn("Mediana m²", format="%d zł"),
                "prog_nbp": st.column_config.NumberColumn("Benchmark NBP", format="%d zł"),
                "sredni_yield": st.column_config.NumberColumn("Śr. Yield", format="%.2f%%"),
            },
            hide_index=True,
            use_container_width=True,
            height=390,
        )

    with r_col2:
        st.markdown("##### Ranking dzielnic o najwyższym potencjale (min. 5 ofert)")
        if not filtered.empty:
            dist_rank = (
                filtered.groupby(["city", "district"], as_index=False)
                .agg(
                    liczba_ofert=("property_fingerprint", "count"),
                    min_m2=("price_per_sqm", "min"),
                    mediana_m2=("price_per_sqm", "median"),
                    sredni_score=("investment_rating", "mean"),
                )
            )
            dist_rank = dist_rank[dist_rank["liczba_ofert"] >= 5].sort_values("sredni_score", ascending=False).head(30)
            st.dataframe(
                dist_rank,
                column_config={
                    "city": "Miasto",
                    "district": "Dzielnica",
                    "liczba_ofert": st.column_config.NumberColumn("Oferty", format="%d"),
                    "min_m2": st.column_config.NumberColumn("Najtańszy m²", format="%d zł"),
                    "mediana_m2": st.column_config.NumberColumn("Mediana m²", format="%d zł"),
                    "sredni_score": st.column_config.ProgressColumn(
                        "Średni Score", min_value=0, max_value=100, format="%.0f pkt"
                    ),
                },
                hide_index=True,
                use_container_width=True,
                height=390,
            )

# ==================== TAB 3: ANALITYKA RYNKOWA ====================
with tab_analytics:
    if filtered.empty:
        st.info("Brak danych do wygenerowania rozkładów statystycznych.")
    else:
        st.markdown(
            """
            <div class="otodom-sec-header">
                <h2 class="otodom-sec-title" style="font-size: 21px;">Struktura cenowa i rozkład percentylowy</h2>
            </div>
            """,
            unsafe_allow_html=True,
        )
        p10, p25, p50, p75, p90 = np.percentile(filtered["price_per_sqm"], [10, 25, 50, 75, 90])

        pc1, pc2, pc3, pc4, pc5 = st.columns(5)
        for col_obj, p_lbl, p_val in [
            (pc1, "10. Percentyl (Najtańsze 10%)", p10),
            (pc2, "25. Percentyl (Dolny kwartyl)", p25),
            (pc3, "50. Percentyl (Mediana rynku)", p50),
            (pc4, "75. Percentyl (Górny kwartyl)", p75),
            (pc5, "90. Percentyl (Segment top 10%)", p90),
        ]:
            with col_obj:
                st.markdown(
                    f"""<div class="otodom-kpi">
                    <div class="otodom-kpi-val" style="font-size: 19px;">{p_val:,.0f} zł/m²</div>
                    <div class="otodom-kpi-lbl">{p_lbl}</div>
                    </div>""".replace(",", " "),
                    unsafe_allow_html=True,
                )

        ch_row1_1, ch_row1_2 = st.columns(2)

        with ch_row1_1:
            st.markdown("##### Rozkład stawek m² względem średniego progu NBP")
            fig_hist = px.histogram(
                filtered,
                x="price_per_sqm",
                nbins=45,
                color_discrete_sequence=["#111E24"],
                labels={"price_per_sqm": "Cena za m² (PLN)", "count": "Liczba ofert"},
                height=370,
            )
            mean_nbp_filtered = filtered["nbp_benchmark_sqm"].mean()
            fig_hist.add_vline(
                x=mean_nbp_filtered,
                line_dash="dash",
                line_color="#008A5E",
                annotation_text=f"Próg NBP ({mean_nbp_filtered:.0f} zł)",
                annotation_position="top right",
            )
            fig_hist.update_layout(
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                margin=dict(l=20, r=20, t=20, b=20),
            )
            st.plotly_chart(fig_hist, use_container_width=True)

        with ch_row1_2:
            st.markdown("##### Mediana zł/m² według liczby pokoi i powierzchni")
            heat_df = filtered.copy()
            heat_df["area_bucket"] = pd.cut(
                heat_df["area_sqm"],
                bins=[0, 35, 50, 65, 85, 500],
                labels=["do 35 m²", "35–50 m²", "50–65 m²", "65–85 m²", "powyżej 85 m²"],
            )
            heat_df["rooms_clipped"] = heat_df["rooms_count"].clip(1, 5)
            pivot_table = heat_df.pivot_table(
                index="rooms_clipped",
                columns="area_bucket",
                values="price_per_sqm",
                aggfunc="median",
                observed=False,
            )
            fig_heat = px.imshow(
                pivot_table,
                text_auto=".0f",
                aspect="auto",
                color_continuous_scale="Greys",
                labels=dict(x="Przedział metrażu", y="Liczba pokoi", color="Mediana zł/m²"),
                height=370,
            )
            fig_heat.update_layout(
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                margin=dict(l=20, r=20, t=20, b=20),
            )
            st.plotly_chart(fig_heat, use_container_width=True)

        st.markdown("##### Zestawienie średnich stawek ofertowych z benchmarkiem NBP (30 miast)")
        city_summary = (
            df.groupby("city", as_index=False)
            .agg(
                srednia_ofertowa=("price_per_sqm", "mean"),
                benchmark_nbp=("nbp_benchmark_sqm", "first"),
            )
            .sort_values("srednia_ofertowa", ascending=False)
        )
        fig_bar = px.bar(
            city_summary,
            x="city",
            y=["srednia_ofertowa", "benchmark_nbp"],
            barmode="group",
            labels={"value": "Stawka za m² (PLN)", "city": "Miasto", "variable": "Kategoria"},
            color_discrete_map={"srednia_ofertowa": "#111E24", "benchmark_nbp": "#008A5E"},
            height=420,
        )
        fig_bar.update_layout(
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            margin=dict(l=20, r=20, t=20, b=20),
        )
        st.plotly_chart(fig_bar, use_container_width=True)

# ==================== TAB 4: SYMULATOR ROI & HISTORIA CEN ====================
with tab_roi:
    st.markdown(
        """
        <div class="otodom-sec-header">
            <h2 class="otodom-sec-title" style="font-size: 21px;">Kalkulator rentowności inwestycji</h2>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if not filtered.empty:
        sim_options = filtered.head(50).copy()
        sim_options["label"] = (
            sim_options["city"]
            + ", "
            + sim_options["district"]
            + " — "
            + sim_options["area_sqm"].astype(str)
            + " m² — "
            + sim_options["price_pln"].astype(int).astype(str)
            + " zł (Score: "
            + sim_options["investment_rating"].astype(str)
            + "/100)"
        )

        selected_label = st.selectbox("Wybierz nieruchomość do symulacji:", sim_options["label"])
        chosen_row = sim_options[sim_options["label"] == selected_label].iloc[0]

        s_col1, s_col2, s_col3, s_col4 = st.columns(4)
        reno_per_sqm = s_col1.slider("Remont i wykończenie (zł/m²)", 0, 5000, 1200, step=100)
        rent_per_sqm = s_col2.slider("Stawka najmu (zł/m²/mies.)", 30, 120, 55, step=5)
        downpayment_pct = s_col3.slider("Wkład własny (%)", 10, 100, 20, step=5)
        interest_rate = s_col4.slider("Oprocentowanie kredytu (%)", 4.0, 10.0, 7.2, step=0.1)

        purchase_price = float(chosen_row["price_pln"])
        area_val = float(chosen_row["area_sqm"])
        city_avg_valuation = float(chosen_row["city_avg_sqm"]) * area_val

        pcc_notary_cost = purchase_price * 0.03
        reno_total = area_val * reno_per_sqm
        total_invested_capital = purchase_price + pcc_notary_cost + reno_total

        monthly_gross_rent = area_val * rent_per_sqm
        annual_net_rent = (monthly_gross_rent * 11) * 0.915
        net_roi_pct = (annual_net_rent / total_invested_capital) * 100

        loan_amount = purchase_price * (1 - downpayment_pct / 100.0)
        if loan_amount > 0:
            r_m = (interest_rate / 100.0) / 12.0
            monthly_installment = loan_amount * (r_m * (1 + r_m) ** 300) / (((1 + r_m) ** 300) - 1)
        else:
            monthly_installment = 0.0

        monthly_cashflow = (annual_net_rent / 12.0) - monthly_installment
        flip_potential_pln = city_avg_valuation - total_invested_capital

        res1, res2, res3, res4 = st.columns(4)
        with res1:
            st.markdown(
                f"""<div class="otodom-kpi">
                <div class="otodom-kpi-val">{total_invested_capital:,.0f} zł</div>
                <div class="otodom-kpi-lbl">Kapitał całkowity (Zakup + PCC + Remont)</div>
                </div>""".replace(",", " "),
                unsafe_allow_html=True,
            )
        with res2:
            st.markdown(
                f"""<div class="otodom-kpi">
                <div class="otodom-kpi-val" style="color: #008A5E;">{net_roi_pct:.2f}%</div>
                <div class="otodom-kpi-lbl">ROI netto z najmu ({monthly_gross_rent:,.0f} zł/mies.)</div>
                </div>""".replace(",", " "),
                unsafe_allow_html=True,
            )
        with res3:
            cf_color = "#008A5E" if monthly_cashflow >= 0 else "#D9381E"
            st.markdown(
                f"""<div class="otodom-kpi">
                <div class="otodom-kpi-val" style="color: {cf_color};">{monthly_cashflow:,.0f} zł/m-c</div>
                <div class="otodom-kpi-lbl">Cashflow netto (Rata: {monthly_installment:,.0f} zł)</div>
                </div>""".replace(",", " "),
                unsafe_allow_html=True,
            )
        with res4:
            fl_color = "#008A5E" if flip_potential_pln >= 0 else "#D9381E"
            st.markdown(
                f"""<div class="otodom-kpi">
                <div class="otodom-kpi-val" style="color: {fl_color};">{flip_potential_pln:,.0f} zł</div>
                <div class="otodom-kpi-lbl">Potencjał flipu do średniej rynkowej</div>
                </div>""".replace(",", " "),
                unsafe_allow_html=True,
            )

    st.markdown("##### Historia zmian cen (SCD Type 2)")
    drops_df = df[df["price_change_pln"].notna() & (df["price_change_pln"] != 0)].copy()
    if drops_df.empty:
        st.info("Wszystkie oferty w bazie posiadają pierwszy odczyt bazowy.")
    else:
        st.dataframe(
            drops_df[
                ["city", "district", "title", "price_pln", "price_change_pln", "price_change_pct", "primary_offer_url"]
            ],
            use_container_width=True,
            hide_index=True,
        )