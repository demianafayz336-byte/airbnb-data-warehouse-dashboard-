
import sys
sys.path.insert(0, r"E:\PythonPackages")

import streamlit as st
import pandas as pd
import plotly.express as px
import pyodbc

# =========================================================
# AIRBNB MARKET INTELLIGENCE DASHBOARD
# SQL SERVER - REAL GOLD LAYER DATA
# =========================================================

st.set_page_config(
    page_title="Airbnb Market Intelligence",
    page_icon="🏡",
    layout="wide",
    initial_sidebar_state="expanded"
)

COLORS = {
    "coral": "#FF5A5F",
    "teal": "#00A699",
    "navy": "#263746",
    "text": "#484848",
    "muted": "#767676",
    "background": "#F7F8FA",
    "white": "#FFFFFF"
}

CHART_COLORS = [
    COLORS["coral"],
    COLORS["teal"],
    COLORS["navy"],
    "#7A8FA6",
    "#F4B183",
    "#8A7EB8",
    "#69A9A3",
    "#D98C8C"
]

st.markdown(
    f"""
    <style>
    .stApp {{
        background-color: {COLORS["background"]};
    }}
    [data-testid="stSidebar"] {{
        background-color: {COLORS["navy"]};
    }}
    [data-testid="stSidebar"] * {{
        color: white;
    }}
    .main-title {{
        color: {COLORS["navy"]};
        font-size: 32px;
        font-weight: 800;
        margin-bottom: 4px;
    }}
    .subtitle {{
        color: {COLORS["muted"]};
        font-size: 15px;
        margin-bottom: 24px;
    }}
    div[data-testid="stMetric"] {{
        background: white;
        border: 1px solid #E7EAEE;
        padding: 18px;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(38,55,70,0.04);
    }}
    h2, h3 {{
        color: {COLORS["navy"]};
    }}
    </style>
    """,
    unsafe_allow_html=True
)


# =========================================================
# DATABASE CONNECTION
# =========================================================

@st.cache_data(ttl=300, show_spinner="Loading real Airbnb data...")
def load_data():
    connection_string = (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        "SERVER=DESKTOP-19OMFIN;"
        "DATABASE=AirbnbDW;"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
        "Connection Timeout=10;"
    )

    with pyodbc.connect(connection_string) as connection:

        listings = pd.read_sql_query(
            """
            SELECT
                f.listing_id,
                f.location_id,
                f.host_id,
                f.property_id,
                f.name,
                TRY_CONVERT(float, f.price) AS price,
                TRY_CONVERT(float, f.rating) AS rating,
                TRY_CONVERT(int, f.reviews) AS reviews,
                l.region,
                l.country,
                p.bedrooms,
                p.beds,
                p.bathrooms,
                p.toilets,
                p.guests,
                p.studios
            FROM gold.fact_listings AS f
            LEFT JOIN gold.dim_location AS l
                ON f.location_id = l.location_id
            LEFT JOIN gold.dim_property AS p
                ON f.property_id = p.property_id;
            """,
            connection
        )

        hosts = pd.read_sql_query(
            """
            SELECT COUNT(DISTINCT host_id) AS total_hosts
            FROM gold.fact_listings
            WHERE host_id IS NOT NULL;
            """,
            connection
        )

        amenities = pd.read_sql_query(
            """
            SELECT
                a.amenity_name,
                COUNT(DISTINCT b.listing_id) AS listing_count
            FROM gold.dim_amenities AS a
            LEFT JOIN gold.bridge_listing_amenities AS b
                ON a.amenity_id = b.amenity_id
            GROUP BY a.amenity_name
            ORDER BY listing_count DESC;
            """,
            connection
        )

        wifi = pd.read_sql_query(
            """
            SELECT COUNT(DISTINCT b.listing_id) AS listing_count
            FROM gold.bridge_listing_amenities AS b
            INNER JOIN gold.dim_amenities AS a
                ON b.amenity_id = a.amenity_id
            WHERE LOWER(LTRIM(RTRIM(a.amenity_name))) LIKE '%wifi%'
               OR LOWER(LTRIM(RTRIM(a.amenity_name))) LIKE '%wi-fi%';
            """,
            connection
        )

        pool_listings = pd.read_sql_query(
            """
            SELECT DISTINCT b.listing_id
            FROM gold.bridge_listing_amenities AS b
            INNER JOIN gold.dim_amenities AS a
                ON b.amenity_id = a.amenity_id
            WHERE LOWER(a.amenity_name) LIKE '%pool%';
            """,
            connection
        )

    listings["country"] = listings["country"].fillna("Unknown")
    listings["region"] = listings["region"].fillna("Unknown")
    listings["reviews"] = listings["reviews"].fillna(0)

    return (
        listings,
        int(hosts.iloc[0]["total_hosts"] or 0),
        amenities,
        int(wifi.iloc[0]["listing_count"] or 0),
        pool_listings
    )


def format_number(value):
    return f"{value:,.0f}"


def chart_layout(fig, height=380):
    fig.update_layout(
        height=height,
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(
            family="Arial",
            color=COLORS["text"],
            size=12
        ),
        margin=dict(l=20, r=20, t=55, b=30),
        legend_title_text="",
        title_font=dict(
            size=17,
            color=COLORS["navy"]
        ),
        hoverlabel=dict(
            bgcolor="white",
            font_size=12
        )
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="#E9EDF2")
    return fig


# =========================================================
# LOAD DATA AND HANDLE ERRORS
# =========================================================

try:
    listings, total_hosts, amenities, wifi_count, pool_listings = load_data()
except Exception as error:
    st.error("Could not connect to the AirbnbDW database.")
    st.markdown(
        "Check that SQL Server is running, the server name is correct, "
        "and the required Python packages are available."
    )
    with st.expander("Technical error details"):
        st.code(str(error))
    st.stop()

if listings.empty:
    st.warning("No listing records were returned from the database.")
    st.stop()

total_listings = listings["listing_id"].nunique()
valid_ratings = listings["rating"].dropna()
average_rating = valid_ratings.mean() if not valid_ratings.empty else 0
total_reviews = int(listings["reviews"].sum())

wifi_percentage = (
    wifi_count / total_listings * 100 if total_listings else 0
)

pool_ids = set(pool_listings["listing_id"].dropna())
has_pool = listings["listing_id"].isin(pool_ids)

pool_avg_price = listings.loc[has_pool, "price"].mean()
no_pool_avg_price = listings.loc[~has_pool, "price"].mean()

if pd.notna(pool_avg_price) and pd.notna(no_pool_avg_price):
    pool_price_difference = pool_avg_price - no_pool_avg_price
else:
    pool_price_difference = None


# =========================================================
# SIDEBAR NAVIGATION
# =========================================================

st.sidebar.markdown("# 🏡 Airbnb")
st.sidebar.markdown("### MARKET INTELLIGENCE")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "Executive Overview",
        "Country Analysis",
        "Ratings & Bedrooms",
        "Amenities Analysis"
    ]
)

st.sidebar.markdown("---")
st.sidebar.caption("Data source: SQL Server · AirbnbDW · Gold Layer")

if st.sidebar.button("🔄 Refresh Data", width="stretch"):
    load_data.clear()
    st.rerun()


# =========================================================
# PAGE HEADER
# =========================================================

st.markdown(
    '<div class="main-title">Airbnb Market Intelligence</div>',
    unsafe_allow_html=True
)
st.markdown(
    '<div class="subtitle">'
    'Real-data analytics powered by the Airbnb Data Warehouse'
    '</div>',
    unsafe_allow_html=True
)

st.caption(
    f"Database: AirbnbDW | Listings loaded: {total_listings:,}"
)


# =========================================================
# 1. EXECUTIVE OVERVIEW
# =========================================================

if page == "Executive Overview":

    st.subheader("Executive Overview")

    k1, k2, k3, k4 = st.columns(4)

    k1.metric("Total Listings", format_number(total_listings))
    k2.metric("Total Hosts", format_number(total_hosts))
    k3.metric(
        "Average Rating",
        f"{average_rating:.2f}" if pd.notna(average_rating) else "N/A"
    )
    k4.metric("Total Reviews", format_number(total_reviews))

    st.markdown("---")

    left, right = st.columns(2)

    country_data = (
        listings.groupby("country", as_index=False)
        .agg(listings=("listing_id", "nunique"))
        .query("country != 'Unknown'")
        .sort_values("listings", ascending=False)
        .head(10)
        .sort_values("listings")
    )

    with left:
        fig = px.bar(
            country_data,
            x="listings",
            y="country",
            orientation="h",
            title="Top 10 Countries by Listings",
            color="listings",
            color_continuous_scale=["#B8DCD7", COLORS["teal"]],
            labels={"listings": "Listings", "country": "Country"}
        )
        fig.update_layout(coloraxis_showscale=False)
        st.plotly_chart(chart_layout(fig), width="stretch")

    with right:
        rating_data = listings.copy()
        rating_data["Rating Group"] = rating_data["rating"].apply(
            lambda x:
                "Unrated" if pd.isna(x)
                else "Below 4.0" if x < 4.0
                else "4.0–4.49" if x < 4.5
                else "4.5–4.79" if x < 4.8
                else "4.8–5.0"
        )

        rating_order = [
            "4.8–5.0",
            "4.5–4.79",
            "4.0–4.49",
            "Below 4.0",
            "Unrated"
        ]

        rating_counts = (
            rating_data["Rating Group"]
            .value_counts()
            .reindex(rating_order, fill_value=0)
            .rename_axis("Rating Group")
            .reset_index(name="Listings")
        )

        fig = px.pie(
            rating_counts,
            names="Rating Group",
            values="Listings",
            title="Listing Rating Distribution",
            color_discrete_sequence=CHART_COLORS,
            hole=0.55
        )
        fig.update_traces(
            textposition="inside",
            textinfo="percent"
        )
        st.plotly_chart(chart_layout(fig), width="stretch")

    st.subheader("Key Market Indicators")

    a, b, c = st.columns(3)
    a.metric("Listings with Wi-Fi", format_number(wifi_count))
    b.metric("Wi-Fi Coverage", f"{wifi_percentage:.1f}%")
    c.metric(
        "Countries Represented",
        format_number(
            listings.loc[listings["country"] != "Unknown", "country"].nunique()
        )
    )


# =========================================================
# 2. COUNTRY ANALYSIS
# =========================================================

elif page == "Country Analysis":

    st.subheader("Country Analysis")

    country_summary = (
        listings.groupby("country", as_index=False)
        .agg(
            Listings=("listing_id", "nunique"),
            Average_Rating=("rating", "mean"),
            Total_Reviews=("reviews", "sum"),
            Average_Price=("price", "mean")
        )
        .query("country != 'Unknown'")
    )

    country_summary["Average_Rating"] = country_summary[
        "Average_Rating"
    ].round(2)
    country_summary["Average_Price"] = country_summary[
        "Average_Price"
    ].round(2)

    countries = sorted(country_summary["country"].dropna().unique())

    selected_countries = st.multiselect(
        "Select countries",
        countries,
        default=country_summary.nlargest(
            min(10, len(country_summary)), "Listings"
        )["country"].tolist()
    )

    filtered = country_summary[
        country_summary["country"].isin(selected_countries)
    ]

    left, right = st.columns(2)

    with left:
        chart_data = filtered.sort_values("Listings")
        fig = px.bar(
            chart_data,
            x="Listings",
            y="country",
            orientation="h",
            title="Listings by Country",
            color="Listings",
            color_continuous_scale=["#B8DCD7", COLORS["teal"]],
            labels={"country": "Country"}
        )
        fig.update_layout(coloraxis_showscale=False)
        st.plotly_chart(chart_layout(fig), width="stretch")

    with right:
        fig = px.scatter(
            filtered,
            x="Listings",
            y="Average_Rating",
            size="Total_Reviews",
            color="country",
            hover_name="country",
            title="Listing Volume vs Average Rating",
            labels={
                "Listings": "Listings",
                "Average_Rating": "Average Rating",
                "Total_Reviews": "Total Reviews"
            },
            color_discrete_sequence=CHART_COLORS
        )
        st.plotly_chart(chart_layout(fig), width="stretch")

    st.subheader("Country Performance Table")
    st.dataframe(
        filtered.sort_values("Listings", ascending=False).rename(
            columns={
                "country": "Country",
                "Average_Rating": "Average Rating",
                "Total_Reviews": "Total Reviews",
                "Average_Price": "Average Price"
            }
        ),
        width="stretch",
        hide_index=True
    )


# =========================================================
# 3. RATINGS & BEDROOMS
# =========================================================

elif page == "Ratings & Bedrooms":

    st.subheader("Ratings & Bedrooms")

    left, right = st.columns(2)

    rating_data = listings.copy()
    rating_data["Rating Group"] = rating_data["rating"].apply(
        lambda x:
            "Unrated" if pd.isna(x)
            else "Below 4.0" if x < 4.0
            else "4.0–4.49" if x < 4.5
            else "4.5–4.79" if x < 4.8
            else "4.8–5.0"
    )

    rating_order = [
        "4.8–5.0",
        "4.5–4.79",
        "4.0–4.49",
        "Below 4.0",
        "Unrated"
    ]

    rating_counts = (
        rating_data["Rating Group"]
        .value_counts()
        .reindex(rating_order, fill_value=0)
        .rename_axis("Rating Group")
        .reset_index(name="Listings")
    )

    with left:
        fig = px.bar(
            rating_counts,
            x="Rating Group",
            y="Listings",
            title="Listings by Rating Group",
            color="Rating Group",
            color_discrete_sequence=CHART_COLORS,
            category_orders={"Rating Group": rating_order}
        )
        fig.update_layout(showlegend=False)
        st.plotly_chart(chart_layout(fig), width="stretch")

    bedroom_data = listings.copy()
    bedroom_data["Bedroom Group"] = bedroom_data["bedrooms"].apply(
        lambda x:
            "Unknown" if pd.isna(x)
            else "6+ bedrooms" if x >= 6
            else f"{int(x)} bedroom" if x == 1
            else f"{int(x)} bedrooms"
    )

    bedroom_counts = (
        bedroom_data.groupby("Bedroom Group", as_index=False)
        .agg(Listings=("listing_id", "nunique"))
    )

    bedroom_order = (
        ["0 bedrooms", "1 bedroom", "2 bedrooms", "3 bedrooms",
         "4 bedrooms", "5 bedrooms", "6+ bedrooms", "Unknown"]
    )
    bedroom_counts["Bedroom Group"] = pd.Categorical(
        bedroom_counts["Bedroom Group"],
        categories=bedroom_order,
        ordered=True
    )
    bedroom_counts = bedroom_counts.sort_values("Bedroom Group")

    with right:
        fig = px.bar(
            bedroom_counts,
            x="Bedroom Group",
            y="Listings",
            title="Listings by Number of Bedrooms",
            color="Listings",
            color_continuous_scale=["#B8DCD7", COLORS["teal"]]
        )
        fig.update_layout(coloraxis_showscale=False)
        fig.update_xaxes(tickangle=-25)
        st.plotly_chart(chart_layout(fig), width="stretch")

    st.subheader("Rating and Property Details")

    st.dataframe(
        listings[
            [
                "listing_id", "country", "region", "rating",
                "bedrooms", "beds", "bathrooms", "guests",
                "price", "reviews"
            ]
        ].sort_values("rating", ascending=False, na_position="last"),
        width="stretch",
        hide_index=True
    )


# =========================================================
# 4. AMENITIES ANALYSIS
# =========================================================

elif page == "Amenities Analysis":

    st.subheader("Amenities Analysis")

    amenity_data = amenities.copy()
    amenity_data["amenity_name"] = (
        amenity_data["amenity_name"].fillna("Unknown")
    )

    amenity_data = amenity_data.sort_values(
        "listing_count", ascending=False
    )

    left, right = st.columns(2)

    with left:
        top_amenities = amenity_data.head(10).sort_values("listing_count")
        fig = px.bar(
            top_amenities,
            x="listing_count",
            y="amenity_name",
            orientation="h",
            title="Top 10 Amenities by Listing Count",
            color="listing_count",
            color_continuous_scale=["#B8DCD7", COLORS["teal"]],
            labels={
                "listing_count": "Listings",
                "amenity_name": "Amenity"
            }
        )
        fig.update_layout(coloraxis_showscale=False)
        st.plotly_chart(chart_layout(fig), width="stretch")

    with right:
        amenity_data["Coverage (%)"] = (
            amenity_data["listing_count"] / total_listings * 100
        ).round(1)

        coverage_data = amenity_data.head(10).sort_values("Coverage (%)")

        fig = px.bar(
            coverage_data,
            x="Coverage (%)",
            y="amenity_name",
            orientation="h",
            title="Amenity Coverage Across Listings",
            color="Coverage (%)",
            color_continuous_scale=["#F6C7C8", COLORS["coral"]],
            labels={
                "amenity_name": "Amenity",
                "Coverage (%)": "Listings with Amenity (%)"
            }
        )
        fig.update_layout(coloraxis_showscale=False)
        st.plotly_chart(chart_layout(fig), width="stretch")

    st.subheader("Pool Price Comparison")

    p1, p2, p3 = st.columns(3)
    p1.metric("Listings with Pool", format_number(int(has_pool.sum())))
    p2.metric(
        "Average Price — Pool",
        f"{pool_avg_price:,.2f}" if pd.notna(pool_avg_price) else "N/A"
    )
    p3.metric(
        "Average Price — No Pool",
        f"{no_pool_avg_price:,.2f}"
        if pd.notna(no_pool_avg_price) else "N/A"
    )

    if pool_price_difference is not None:
        st.info(
            f"Observed average-price difference: {pool_price_difference:,.2f}. "
            "This is an association in the dataset, not proof that a pool "
            "causes a higher price."
        )

    st.subheader("Amenities Data")
    st.dataframe(
        amenity_data.rename(
            columns={
                "amenity_name": "Amenity",
                "listing_count": "Listings",
                "Coverage (%)": "Coverage (%)"
            }
        ),
        width="stretch",
        hide_index=True
    )


# =========================================================
# FOOTER
# =========================================================

st.markdown("---")
st.caption(
    "Airbnb Market Intelligence Dashboard | "
    "Source: AirbnbDW Gold Layer | "
    "Refresh data using the sidebar button."
)
# =========================================================
# LOAD DATA AND HANDLE ERRORS
# =========================================================

try:
    listings, total_hosts, amenities, wifi_count, pool_listings = load_data()

except Exception as error:
    st.error("Could not connect to the AirbnbDW database.")

    st.markdown(
        "Check that SQL Server is running, the server name is correct, "
        "and the required Python packages are available."
    )

    with st.expander("Technical error details"):
        st.code(str(error))

    st.stop()


if listings.empty:
    st.warning("No listing records were returned from the database.")
    st.stop()


total_listings = listings["listing_id"].nunique()

valid_ratings = listings["rating"].dropna()

average_rating = (
    valid_ratings.mean()
    if not valid_ratings.empty
    else 0
)

total_reviews = int(listings["reviews"].sum())

wifi_percentage = (
    wifi_count / total_listings * 100
    if total_listings
    else 0
)

pool_ids = set(pool_listings["listing_id"].dropna())

has_pool = listings["listing_id"].isin(pool_ids)

pool_avg_price = listings.loc[has_pool, "price"].mean()

no_pool_avg_price = listings.loc[~has_pool, "price"].mean()

if pd.notna(pool_avg_price) and pd.notna(no_pool_avg_price):
    pool_price_difference = pool_avg_price - no_pool_avg_price
else:
    pool_price_difference = None


# =========================================================
# SIDEBAR NAVIGATION
# =========================================================

st.sidebar.markdown("# 🏡 Airbnb")
st.sidebar.markdown("### MARKET INTELLIGENCE")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "Executive Overview",
        "Country Analysis",
        "Ratings & Bedrooms",
        "Amenities Analysis"
    ]
)

st.sidebar.markdown("---")

st.sidebar.caption(
    "Data source: SQL Server · AirbnbDW · Gold Layer"
)

if st.sidebar.button("🔄 Refresh Data", width="stretch"):
    load_data.clear()
    st.rerun()


# =========================================================
# PAGE HEADER
# =========================================================

st.markdown(
    '<div class="main-title">Airbnb Market Intelligence</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Real-data analytics powered by the Airbnb Data Warehouse'
    '</div>',
    unsafe_allow_html=True
)

st.caption(
    f"Database: AirbnbDW | Listings loaded: {total_listings:,}"
)


# =========================================================
# 1. EXECUTIVE OVERVIEW
# =========================================================

if page == "Executive Overview":

    st.subheader("Executive Overview")

    k1, k2, k3, k4 = st.columns(4)

    k1.metric("Total Listings", format_number(total_listings))
    k2.metric("Total Hosts", format_number(total_hosts))

    k3.metric(
        "Average Rating",
        f"{average_rating:.2f}"
        if pd.notna(average_rating)
        else "N/A"
    )

    k4.metric("Total Reviews", format_number(total_reviews))

    st.markdown("---")

    left, right = st.columns(2)

    country_data = (
        listings.groupby("country", as_index=False)
        .agg(listings=("listing_id", "nunique"))
        .query("country != 'Unknown'")
        .sort_values("listings", ascending=False)
        .head(10)
        .sort_values("listings")
    )

    with left:

        fig = px.bar(
            country_data,
            x="listings",
            y="country",
            orientation="h",
            title="Top 10 Countries by Listings",
            color="listings",
            color_continuous_scale=[
                "#B8DCD7",
                COLORS["teal"]
            ],
            labels={
                "listings": "Listings",
                "country": "Country"
            }
        )

        fig.update_layout(coloraxis_showscale=False)

        show_chart(
            chart_layout(fig),
            "executive_top_countries"
        )

    with right:

        rating_data = listings.copy()

        rating_data["Rating Group"] = rating_data["rating"].apply(
            lambda x:
                "Unrated" if pd.isna(x)
                else "Below 4.0" if x < 4.0
                else "4.0–4.49" if x < 4.5
                else "4.5–4.79" if x < 4.8
                else "4.8–5.0"
        )

        rating_order = [
            "4.8–5.0",
            "4.5–4.79",
            "4.0–4.49",
            "Below 4.0",
            "Unrated"
        ]

        rating_counts = (
            rating_data["Rating Group"]
            .value_counts()
            .reindex(rating_order, fill_value=0)
            .rename_axis("Rating Group")
            .reset_index(name="Listings")
        )

        fig = px.pie(
            rating_counts,
            names="Rating Group",
            values="Listings",
            title="Listing Rating Distribution",
            color_discrete_sequence=CHART_COLORS,
            hole=0.55
        )

        fig.update_traces(
            textposition="inside",
            textinfo="percent"
        )

        show_chart(
            chart_layout(fig),
            "executive_rating_distribution"
        )

    st.subheader("Key Market Indicators")

    a, b, c = st.columns(3)

    a.metric(
        "Listings with Wi-Fi",
        format_number(wifi_count)
    )

    b.metric(
        "Wi-Fi Coverage",
        f"{wifi_percentage:.1f}%"
    )

    c.metric(
        "Countries Represented",
        format_number(
            listings.loc[
                listings["country"] != "Unknown",
                "country"
            ].nunique()
        )
    )
# =========================================================
# 2. COUNTRY ANALYSIS
# =========================================================

elif page == "Country Analysis":

    st.subheader("Country Analysis")

    country_summary = (
        listings.groupby("country", as_index=False)
        .agg(
            Listings=("listing_id", "nunique"),
            Average_Rating=("rating", "mean"),
            Total_Reviews=("reviews", "sum"),
            Average_Price=("price", "mean")
        )
        .query("country != 'Unknown'")
    )

    country_summary["Average_Rating"] = country_summary[
        "Average_Rating"
    ].round(2)

    country_summary["Average_Price"] = country_summary[
        "Average_Price"
    ].round(2)

    countries = sorted(
        country_summary["country"].dropna().unique()
    )

    selected_countries = st.multiselect(
        "Select countries",
        countries,
        default=country_summary.nlargest(
            min(10, len(country_summary)),
            "Listings"
        )["country"].tolist()
    )

    filtered = country_summary[
        country_summary["country"].isin(selected_countries)
    ]

    left, right = st.columns(2)

    with left:

        chart_data = filtered.sort_values("Listings")

        fig = px.bar(
            chart_data,
            x="Listings",
            y="country",
            orientation="h",
            title="Listings by Country",
            color="Listings",
            color_continuous_scale=[
                "#B8DCD7",
                COLORS["teal"]
            ],
            labels={
                "country": "Country"
            }
        )

        fig.update_layout(coloraxis_showscale=False)

        show_chart(
            chart_layout(fig),
            "country_listings"
        )

    with right:

        fig = px.scatter(
            filtered,
            x="Listings",
            y="Average_Rating",
            size="Total_Reviews",
            color="country",
            hover_name="country",
            title="Listing Volume vs Average Rating",
            labels={
                "Listings": "Listings",
                "Average_Rating": "Average Rating",
                "Total_Reviews": "Total Reviews"
            },
            color_discrete_sequence=CHART_COLORS
        )

        show_chart(
            chart_layout(fig),
            "country_volume_vs_rating"
        )

    st.subheader("Country Performance Table")

    st.dataframe(
        filtered.sort_values(
            "Listings",
            ascending=False
        ).rename(
            columns={
                "country": "Country",
                "Average_Rating": "Average Rating",
                "Total_Reviews": "Total Reviews",
                "Average_Price": "Average Price"
            }
        ),
        width="stretch",
        hide_index=True
    )
# =========================================================
# 3. RATINGS & BEDROOMS
# =========================================================

elif page == "Ratings & Bedrooms":

    st.subheader("Ratings & Bedrooms")

    left, right = st.columns(2)

    rating_data = listings.copy()

    rating_data["Rating Group"] = rating_data["rating"].apply(
        lambda x:
            "Unrated" if pd.isna(x)
            else "Below 4.0" if x < 4.0
            else "4.0–4.49" if x < 4.5
            else "4.5–4.79" if x < 4.8
            else "4.8–5.0"
    )

    rating_order = [
        "4.8–5.0",
        "4.5–4.79",
        "4.0–4.49",
        "Below 4.0",
        "Unrated"
    ]

    rating_counts = (
        rating_data["Rating Group"]
        .value_counts()
        .reindex(rating_order, fill_value=0)
        .rename_axis("Rating Group")
        .reset_index(name="Listings")
    )

    with left:

        fig = px.bar(
            rating_counts,
            x="Rating Group",
            y="Listings",
            title="Listings by Rating Group",
            color="Rating Group",
            color_discrete_sequence=CHART_COLORS,
            category_orders={
                "Rating Group": rating_order
            }
        )

        fig.update_layout(showlegend=False)

        show_chart(
            chart_layout(fig),
            "rating_groups"
        )

    bedroom_data = listings.copy()

    bedroom_data["Bedroom Group"] = bedroom_data["bedrooms"].apply(
        lambda x:
            "Unknown" if pd.isna(x)
            else "6+ bedrooms" if x >= 6
            else f"{int(x)} bedroom" if x == 1
            else f"{int(x)} bedrooms"
    )

    bedroom_counts = (
        bedroom_data.groupby("Bedroom Group", as_index=False)
        .agg(Listings=("listing_id", "nunique"))
    )

    bedroom_order = [
        "0 bedrooms",
        "1 bedroom",
        "2 bedrooms",
        "3 bedrooms",
        "4 bedrooms",
        "5 bedrooms",
        "6+ bedrooms",
        "Unknown"
    ]

    bedroom_counts["Bedroom Group"] = pd.Categorical(
        bedroom_counts["Bedroom Group"],
        categories=bedroom_order,
        ordered=True
    )

    bedroom_counts = bedroom_counts.sort_values("Bedroom Group")

    with right:

        fig = px.bar(
            bedroom_counts,
            x="Bedroom Group",
            y="Listings",
            title="Listings by Number of Bedrooms",
            color="Listings",
            color_continuous_scale=[
                "#B8DCD7",
                COLORS["teal"]
            ]
        )

        fig.update_layout(coloraxis_showscale=False)
        fig.update_xaxes(tickangle=-25)

        show_chart(
            chart_layout(fig),
            "bedroom_distribution"
        )

    st.subheader("Rating and Property Details")

    st.dataframe(
        listings[
            [
                "listing_id",
                "country",
                "region",
                "rating",
                "bedrooms",
                "beds",
                "bathrooms",
                "guests",
                "price",
                "reviews"
            ]
        ].sort_values(
            "rating",
            ascending=False,
            na_position="last"
        ),
        width="stretch",
        hide_index=True
    )
# =========================================================
# 4. AMENITIES ANALYSIS
# =========================================================

elif page == "Amenities Analysis":

    st.subheader("Amenities Analysis")

    amenity_data = amenities.copy()

    amenity_data["amenity_name"] = (
        amenity_data["amenity_name"].fillna("Unknown")
    )

    amenity_data = amenity_data.sort_values(
        "listing_count",
        ascending=False
    )

    left, right = st.columns(2)

    with left:

        top_amenities = amenity_data.head(10).sort_values(
            "listing_count"
        )

        fig = px.bar(
            top_amenities,
            x="listing_count",
            y="amenity_name",
            orientation="h",
            title="Top 10 Amenities by Listing Count",
            color="listing_count",
            color_continuous_scale=[
                "#B8DCD7",
                COLORS["teal"]
            ],
            labels={
                "listing_count": "Listings",
                "amenity_name": "Amenity"
            }
        )

        fig.update_layout(coloraxis_showscale=False)

        show_chart(
            chart_layout(fig),
            "top_amenities"
        )

    with right:

        amenity_data["Coverage (%)"] = (
            amenity_data["listing_count"]
            / total_listings * 100
        ).round(1)

        coverage_data = amenity_data.head(10).sort_values(
            "Coverage (%)"
        )

        fig = px.bar(
            coverage_data,
            x="Coverage (%)",
            y="amenity_name",
            orientation="h",
            title="Amenity Coverage Across Listings",
            color="Coverage (%)",
            color_continuous_scale=[
                "#F6C7C8",
                COLORS["coral"]
            ],
            labels={
                "amenity_name": "Amenity",
                "Coverage (%)": "Listings with Amenity (%)"
            }
        )

        fig.update_layout(coloraxis_showscale=False)

        show_chart(
            chart_layout(fig),
            "amenity_coverage"
        )

    st.subheader("Pool Price Comparison")

    p1, p2, p3 = st.columns(3)

    p1.metric(
        "Listings with Pool",
        format_number(int(has_pool.sum()))
    )

    p2.metric(
        "Average Price — Pool",
        f"{pool_avg_price:,.2f}"
        if pd.notna(pool_avg_price)
        else "N/A"
    )

    p3.metric(
        "Average Price — No Pool",
        f"{no_pool_avg_price:,.2f}"
        if pd.notna(no_pool_avg_price)
        else "N/A"
    )

    if pool_price_difference is not None:

        st.info(
            f"Observed average-price difference: "
            f"{pool_price_difference:,.2f}. "
            "This is an association in the dataset, not proof "
            "that a pool causes a higher price."
        )

    st.subheader("Amenities Data")

    st.dataframe(
        amenity_data.rename(
            columns={
                "amenity_name": "Amenity",
                "listing_count": "Listings",
                "Coverage (%)": "Coverage (%)"
            }
        ),
        width="stretch",
        hide_index=True
    )


# =========================================================
# FOOTER
# =========================================================

st.markdown("---")

st.caption(
    "Airbnb Market Intelligence Dashboard | "
    "Source: AirbnbDW Gold Layer | "
    "Refresh data using the sidebar button."
)