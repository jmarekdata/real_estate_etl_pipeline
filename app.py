import hashlib
import pandas as pd
import plotly.express as px
import psycopg2
import streamlit as st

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

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', sans-serif;
    background-color: #F5F5F7;
    color: #1D1D1F;
}

.stApp {
    background-color: #F5F5F7;
}

/* ----------------- STYLIZACJA PANELU BOCZNEGO (APPLE UI) ----------------- */
section[data-testid="stSidebar"] {
    background-color: #FFFFFF !important;
    border-right: 1px solid #E5E5EA !important;
    padding-top: 1rem;
}

section[data-testid="stSidebar"] .block-container {
    padding-top: 1.5rem;
    padding-left: 1.25rem;
    padding-right: 1.25rem;
}

.sidebar-brand {
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    color: #86868B;
    margin-bottom: 4px;
}

.sidebar-heading {
    font-size: 20px;
    font-weight: 700;
    color: #1D1D1F;
    letter-spacing: -0.4px;
    margin-bottom: 20px;
    padding-bottom: 16px;
    border-bottom: 1px solid #F0F0F5;
}

.filter-section-label {
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.6px;
    color: #86868B;
    margin-top: 18px;
    margin-bottom: 8px;
}

/* Etykiety pól w panelu bocznym */
section[data-testid="stSidebar"] label p {
    font-size: 12px !important;
    font-weight: 600 !important;
    color: #3A3A3C !important;
    letter-spacing: -0.1px !important;
}

/* Pola wyboru i pola tekstowe */
section[data-testid="stSidebar"] div[data-baseweb="select"] > div,
section[data-testid="stSidebar"] div[data-baseweb="base-input"] {
    background-color: #F5F5F7 !important;
    border: 1px solid #E5E5EA !important;
    border-radius: 10px !important;
    transition: all 0.15s ease;
}

section[data-testid="stSidebar"] div[data-baseweb="select"] > div:focus-within,
section[data-testid="stSidebar"] div[data-baseweb="base-input"]:focus-within {
    background-color: #FFFFFF !important;
    border-color: #0071E3 !important;
    box-shadow: 0 0 0 3px rgba(0, 113, 227, 0.12) !important;
}

/* Pigułki w multiselect - zamiana czerwieni Streamlita na grafit Apple */
section[data-testid="stSidebar"] span[data-baseweb="tag"] {
    background-color: #1D1D1F !important;
    color: #FFFFFF !important;
    border-radius: 7px !important;
    padding: 3px 8px !important;
    font-size: 12px !important;
    font-weight: 500 !important;
}

section[data-testid="stSidebar"] span[data-baseweb="tag"] svg {
    fill: #A1A1A6 !important;
}

/* ----------------- SEKCJA HERO ----------------- */
.hero-box {
    background: linear-gradient(135deg, rgba(17, 24, 39, 0.90) 0%, rgba(31, 41, 55, 0.80) 100%),
                url('https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&fit=crop&w=1800&q=80');
    background-size: cover;
    background-position: center;
    border-radius: 22px;
    padding: 40px 46px;
    margin-bottom: 26px;
    color: #FFFFFF;
    box-shadow: 0 18px 36px rgba(0, 0, 0, 0.07);
}

.hero-tag {
    display: inline-block;
    background: rgba(255, 255, 255, 0.14);
    backdrop-filter: blur(12px);
    padding: 5px 13px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.7px;
    text-transform: uppercase;
    margin-bottom: 14px;
}

.hero-title {
    font-size: 34px;
    font-weight: 800;
    letter-spacing: -0.8px;
    margin: 0 0 8px 0;
    line-height: 1.15;
}

.hero-sub {
    font-size: 15px;
    color: rgba(255, 255, 255, 0.80);
    max-width: 700px;
    margin: 0;
    font-weight: 400;
}

/* ----------------- KAFELKI KPI (BENTO) ----------------- */
.bento-kpi {
    background: #FFFFFF;
    border-radius: 18px;
    padding: 20px 22px;
    border: 1px solid rgba(0, 0, 0, 0.05);
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.025);
}

.kpi-label {
    font-size: 12px;
    font-weight: 600;
    color: #86868B;
    text-transform: uppercase;
    letter-spacing: 0.4px;
    margin-bottom: 6px;
}

.kpi-value {
    font-size: 28px;
    font-weight: 800;
    color: #1D1D1F;
    letter-spacing: -0.6px;
}

.kpi-sub {
    font-size: 12px;
    font-weight: 500;
    color: #6E6E73;
    margin-top: 4px;
}

/* ----------------- KARTA NIERUCHOMOŚCI ----------------- */
.prop-card {
    background: #FFFFFF;
    border-radius: 20px;
    overflow: hidden;
    border: 1px solid rgba(0, 0, 0, 0.06);
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.035);
    transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
    margin-bottom: 24px;
    display: flex;
    flex-direction: column;
}

.prop-card:hover {
    transform: translateY(-5px);
    box-shadow: 0 16px 34px rgba(0, 0, 0, 0.09);
}

.prop-img-wrap {
    position: relative;
    height: 205px;
    width: 100%;
    overflow: hidden;
}

.prop-img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    transition: transform 0.4s ease;
}

.prop-card:hover .prop-img {
    transform: scale(1.04);
}

.badge-score {
    position: absolute;
    top: 14px;
    left: 14px;
    padding: 5px 11px;
    border-radius: 8px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.3px;
    text-transform: uppercase;
    backdrop-filter: blur(10px);
}

.badge-city {
    position: absolute;
    bottom: 12px;
    left: 14px;
    background: rgba(29, 29, 31, 0.82);
    backdrop-filter: blur(8px);
    color: #FFFFFF;
    padding: 5px 11px;
    border-radius: 8px;
    font-size: 12px;
    font-weight: 600;
}

.prop-body {
    padding: 20px 22px 22px 22px;
}

.prop-title {
    font-size: 15px;
    font-weight: 600;
    color: #1D1D1F;
    margin: 0 0 12px 0;
    line-height: 1.4;
    height: 42px;
    overflow: hidden;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
}

.prop-price-row {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    margin-bottom: 14px;
}

.prop-price-main {
    font-size: 23px;
    font-weight: 800;
    color: #1D1D1F;
    letter-spacing: -0.5px;
}

.prop-price-sqm {
    font-size: 13px;
    font-weight: 600;
    color: #6E6E73;
}

.prop-specs {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    margin-bottom: 16px;
    padding-bottom: 14px;
    border-bottom: 1px solid #F0F0F5;
}

.spec-pill {
    background: #F5F5F7;
    color: #3A3A3C;
    padding: 5px 10px;
    border-radius: 8px;
    font-size: 12px;
    font-weight: 600;
}

.nbp-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 12px;
    font-weight: 600;
    margin-bottom: 16px;
}

.prop-btn {
    display: block;
    width: 100%;
    text-align: center;
    background: #1D1D1F;
    color: #FFFFFF !important;
    text-decoration: none !important;
    padding: 11px 0;
    border-radius: 10px;
    font-weight: 600;
    font-size: 13px;
    transition: background 0.2s ease;
}

.prop-btn:hover {
    background: #0071E3;
}
</style>
""",
    unsafe_allow_html=True,
)


def get_photo_for_offer(fingerprint: str) -> str:
    if not fingerprint:
        return APARTMENT_PHOTOS[0]
    idx = int(hashlib.md5(str(fingerprint).encode()).hexdigest(), 16) % len(APARTMENT_PHOTOS)
    return APARTMENT_PHOTOS[idx]


def get_badge_style(clean_score: str):
    if clean_score == "Okazja inwestycyjna":
        return "#10B981", "#FFFFFF", "Okazja inwestycyjna"
    if clean_score == "Poniżej średniej":
        return "#0071E3", "#FFFFFF", "Poniżej średniej"
    if clean_score == "Cena rynkowa":
        return "#3A3A3C", "#FFFFFF", "Cena rynkowa"
    return "#86868B", "#FFFFFF", "Segment premium"


@st.cache_data(ttl=300)
def load_data():
    conn = psycopg2.connect(
        host="localhost",
        port="5432",
        dbname="real_estate",
        user="admin",
        password="adminpassword",
    )
    query = """
        SELECT
            property_fingerprint,
            city,
            district,
            title,
            price_pln,
            area_sqm,
            rooms_count,
            price_per_sqm,
            city_avg_sqm,
            nbp_benchmark_sqm,
            vs_city_avg_pct,
            vs_nbp_benchmark_pct,
            price_change_pln,
            price_change_pct,
            investment_score,
            primary_offer_url,
            listed_on_portals,
            last_scraped_at
        FROM analytical.fct_listings_scored
        ORDER BY vs_nbp_benchmark_pct ASC
    """
    df = pd.read_sql(query, conn)
    conn.close()
    df["clean_score"] = df["investment_score"].map(SCORE_LABELS_MAP).fillna("Cena rynkowa")
    return df


df = load_data()

# ----------------- PANEL BOCZNY (FILTRY) -----------------
with st.sidebar:
    st.markdown('<div class="sidebar-brand">Panel analityczny</div>', unsafe_allow_html=True)
    st.markdown('<div class="sidebar-heading">Parametry rynku</div>', unsafe_allow_html=True)

    search_query = st.text_input(
        "Wyszukiwanie tekstowe",
        placeholder="Dzielnica, ulica lub fraza...",
    )

    st.markdown('<div class="filter-section-label">Lokalizacja i segment</div>', unsafe_allow_html=True)

    all_cities = sorted(df["city"].dropna().unique().tolist())
    default_cities = [c for c in ["Wrocław", "Opole", "Kraków", "Warszawa", "Katowice"] if c in all_cities]
    selected_cities = st.multiselect(
        "Miasta",
        options=all_cities,
        default=default_cities if default_cities else all_cities[:3],
    )

    score_order = ["Okazja inwestycyjna", "Poniżej średniej", "Cena rynkowa", "Segment premium"]
    available_scores = [s for s in score_order if s in df["clean_score"].unique()]
    selected_scores = st.multiselect(
        "Klasyfikacja cenowa",
        options=available_scores,
        default=available_scores,
    )

    st.markdown('<div class="filter-section-label">Parametry lokalu</div>', unsafe_allow_html=True)

    col_a1, col_a2 = st.columns(2)
    min_area = col_a1.number_input("Metraż od", min_value=10, max_value=300, value=25, step=5)
    max_area = col_a2.number_input("Metraż do", min_value=15, max_value=500, value=120, step=5)

    max_price_slider = st.slider(
        "Maksymalny budżet całkowity",
        min_value=100_000,
        max_value=2_500_000,
        value=1_200_000,
        step=25_000,
        format="%d zł",
    )

    rooms_options = sorted([int(r) for r in df["rooms_count"].dropna().unique() if 1 <= r <= 8])
    selected_rooms = st.multiselect("Liczba pokoi", options=rooms_options, default=rooms_options)

    st.markdown('<div class="filter-section-label">Kolejność prezentacji</div>', unsafe_allow_html=True)

    sort_option = st.selectbox(
        "Sortuj wyniki według",
        [
            "Największe odchylenie od NBP",
            "Najniższa cena za metr",
            "Najniższa cena całkowita",
            "Największa powierzchnia",
        ],
    )

# Filtrowanie zbioru
filtered = df.copy()
if selected_cities:
    filtered = filtered[filtered["city"].isin(selected_cities)]
if selected_scores:
    filtered = filtered[filtered["clean_score"].isin(selected_scores)]
if selected_rooms:
    filtered = filtered[filtered["rooms_count"].isin(selected_rooms)]

filtered = filtered[
    (filtered["area_sqm"] >= min_area)
    & (filtered["area_sqm"] <= max_area)
    & (filtered["price_pln"] <= max_price_slider)
]

if search_query:
    q = search_query.lower()
    filtered = filtered[
        filtered["title"].fillna("").str.lower().str.contains(q)
        | filtered["district"].fillna("").str.lower().str.contains(q)
    ]

if sort_option == "Największe odchylenie od NBP":
    filtered = filtered.sort_values("vs_nbp_benchmark_pct", ascending=True)
elif sort_option == "Najniższa cena za metr":
    filtered = filtered.sort_values("price_per_sqm", ascending=True)
elif sort_option == "Najniższa cena całkowita":
    filtered = filtered.sort_values("price_pln", ascending=True)
else:
    filtered = filtered.sort_values("area_sqm", ascending=False)

# ----------------- SEKCJA HERO -----------------
st.markdown(
    """
<div class="hero-box">
<div class="hero-tag">Hurtownia Danych ELT • 30 Rynków Miejskich</div>
<h1 class="hero-title">Polish Real Estate Intelligence</h1>
<p class="hero-sub">System analizy ofert sprzedaży nieruchomości mieszkaniowych. Automatyczna weryfikacja odchyleń cen ofertowych względem transakcyjnych benchmarków Narodowego Banku Polskiego.</p>
</div>
""",
    unsafe_allow_html=True,
)

# ----------------- BENTO KPI GRID -----------------
k1, k2, k3, k4 = st.columns(4)

total_offers = len(filtered)
avg_sqm = filtered["price_per_sqm"].mean() if not filtered.empty else 0
median_price = filtered["price_pln"].median() if not filtered.empty else 0
bargains_count = len(filtered[filtered["clean_score"] == "Okazja inwestycyjna"])

with k1:
    st.markdown(
        f"""<div class="bento-kpi">
<div class="kpi-label">Aktywne oferty</div>
<div class="kpi-value">{total_offers:,}</div>
<div class="kpi-sub">Z puli {len(df):,} ogłoszeń w bazie</div>
</div>""".replace(",", " "),
        unsafe_allow_html=True,
    )

with k2:
    st.markdown(
        f"""<div class="bento-kpi">
<div class="kpi-label">Średnia cena za m²</div>
<div class="kpi-value">{avg_sqm:,.0f} zł</div>
<div class="kpi-sub">Dla wybranych kryteriów</div>
</div>""".replace(",", " "),
        unsafe_allow_html=True,
    )

with k3:
    st.markdown(
        f"""<div class="bento-kpi">
<div class="kpi-label">Mediana ceny całkowitej</div>
<div class="kpi-value">{median_price:,.0f} zł</div>
<div class="kpi-sub">Wartość środkowa zbioru</div>
</div>""".replace(",", " "),
        unsafe_allow_html=True,
    )

with k4:
    st.markdown(
        f"""<div class="bento-kpi">
<div class="kpi-label">Okazje inwestycyjne</div>
<div class="kpi-value" style="color: #10B981;">{bargains_count:,}</div>
<div class="kpi-sub">Oferty poniżej progu NBP</div>
</div>""".replace(",", " "),
        unsafe_allow_html=True,
    )

st.write("")

# ----------------- ZAKŁADKI WIDOKU -----------------
tab_cards, tab_charts, tab_drops = st.tabs(
    ["Katalog ofert", "Analityka rynkowa", "Historia zmian cen"]
)

with tab_cards:
    if filtered.empty:
        st.warning("Brak ofert spełniających wybrane kryteria. Zmodyfikuj parametry w panelu bocznym.")
    else:
        col_top1, col_top2 = st.columns([3, 1])
        col_top1.markdown(f"#### Wyświetlanie {min(len(filtered), 36)} z {len(filtered)} ofert")
        cards_limit = col_top2.selectbox("Liczba kart na stronie", [12, 24, 36, 60], index=1)

        subset = filtered.head(cards_limit)
        cols = st.columns(3)

        for idx, (_, row) in enumerate(subset.iterrows()):
            photo_url = get_photo_for_offer(row["property_fingerprint"])
            bg_color, txt_color, badge_label = get_badge_style(row["clean_score"])

            price_fmt = f"{int(row['price_pln']):,}".replace(",", " ")
            sqm_fmt = f"{int(row['price_per_sqm']):,}".replace(",", " ")
            nbp_fmt = f"{int(row['nbp_benchmark_sqm']):,}".replace(",", " ")

            vs_nbp = float(row["vs_nbp_benchmark_pct"] or 0)
            nbp_color = "#10B981" if vs_nbp < 0 else "#EF4444"
            nbp_sign = "" if vs_nbp < 0 else "+"

            card_html = f"""<div class="prop-card">
<div class="prop-img-wrap">
<img src="{photo_url}" class="prop-img" loading="lazy" />
<div class="badge-score" style="background: {bg_color}; color: {txt_color};">{badge_label}</div>
<div class="badge-city">{row['city']} • {row['district']}</div>
</div>
<div class="prop-body">
<div class="prop-title">{row['title']}</div>
<div class="prop-price-row">
<div class="prop-price-main">{price_fmt} zł</div>
<div class="prop-price-sqm">{sqm_fmt} zł/m²</div>
</div>
<div class="prop-specs">
<span class="spec-pill">{row['area_sqm']:.1f} m²</span>
<span class="spec-pill">{int(row['rooms_count'])} pok.</span>
<span class="spec-pill">Źródło: {row['listed_on_portals']}</span>
</div>
<div class="nbp-row">
<span style="color: #6E6E73;">Benchmark NBP: {nbp_fmt} zł/m²</span>
<span style="color: {nbp_color}; font-weight: 700;">{nbp_sign}{vs_nbp:.1f}% względem NBP</span>
</div>
<a href="{row['primary_offer_url']}" target="_blank" class="prop-btn">Przejdź do oferty</a>
</div>
</div>"""
            with cols[idx % 3]:
                st.markdown(card_html, unsafe_allow_html=True)

with tab_charts:
    st.markdown("#### Zestawienie średnich cen ofertowych za m² z benchmarkiem NBP")
    city_summary = (
        df.groupby("city", as_index=False)
        .agg(
            liczba_ofert=("property_fingerprint", "count"),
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
        labels={"value": "Cena za m² w PLN", "city": "Miasto", "variable": "Wskaźnik"},
        color_discrete_map={"srednia_ofertowa": "#1D1D1F", "benchmark_nbp": "#0071E3"},
        height=460,
    )
    fig_bar.update_layout(
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        font=dict(family="Inter, sans-serif", size=12, color="#1D1D1F"),
        margin=dict(l=20, r=20, t=30, b=20),
    )
    st.plotly_chart(fig_bar, use_container_width=True)

    c_ch1, c_ch2 = st.columns(2)
    with c_ch1:
        st.markdown("##### Udział poszczególnych klas cenowych")
        fig_pie = px.pie(
            filtered,
            names="clean_score",
            hole=0.55,
            color_discrete_sequence=["#10B981", "#0071E3", "#3A3A3C", "#86868B"],
        )
        fig_pie.update_layout(paper_bgcolor="#FFFFFF", margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig_pie, use_container_width=True)

    with c_ch2:
        st.markdown("##### Rozkład ceny za m² względem powierzchni")
        sample_scatter = filtered.head(800)
        fig_scatter = px.scatter(
            sample_scatter,
            x="area_sqm",
            y="price_per_sqm",
            color="city",
            hover_data=["title", "price_pln", "district"],
            labels={"area_sqm": "Powierzchnia w m²", "price_per_sqm": "Cena za m² w PLN"},
        )
        fig_scatter.update_layout(
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            margin=dict(l=20, r=20, t=20, b=20),
        )
        st.plotly_chart(fig_scatter, use_container_width=True)

with tab_drops:
    st.markdown("#### Zarejestrowane korekty cenowe w modelu SCD Type 2")
    drops_df = df[df["price_change_pln"].notna() & (df["price_change_pln"] != 0)].copy()
    if drops_df.empty:
        st.info("W bieżącym zrzucie wszystkie oferty posiadają pierwszy odczyt bazowy. Kolejne uruchomienia ekstraktora wykażą różnice cenowe.")
    else:
        st.dataframe(
            drops_df[
                ["city", "district", "title", "price_pln", "price_change_pln", "price_change_pct", "primary_offer_url"]
            ],
            use_container_width=True,
            hide_index=True,
        )