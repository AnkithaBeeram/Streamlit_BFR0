import streamlit as st
import pandas as pd
import altair as alt

st.set_page_config(
    page_title="Bigfoot Sightings Dashboard",
    layout="wide",
)

st.title(" BFRO Bigfoot Sightings – Interactive Visualizations")

URL = "https://raw.githubusercontent.com/UIUC-iSchool-DataViz/is445_data/main/bfro_reports_fall2022.csv"
df = pd.read_csv(URL)

# -------------------------------------------------
# CLEANING
# -------------------------------------------------
df['date'] = pd.to_datetime(df['date'], errors='coerce')
df = df.dropna(subset=['date'])

# Create time columns
df['year'] = df['date'].dt.year
df['month'] = df['date'].dt.month

# Keep only years 1970 and later for all visuals
df = df[df['year'] >= 1970]

# -------------------------------------------------
# SIDEBAR FILTERS
# -------------------------------------------------
st.sidebar.header("Filters")

years = sorted(df["year"].unique().tolist())

year_range = st.sidebar.slider(
    "Year range:",
    min(years),
    max(years),
    (min(years), max(years))
)

years_available = years
selected_years = st.sidebar.multiselect(
    "Select year(s) for monthly trend:",
    years_available,
    default=[y for y in [2000, 2010, 2018] if y in years_available]
)

map_years = years
map_selected_years = st.sidebar.multiselect(
    "Select year(s) for hotspot map:",
    map_years,
    default=[y for y in [2004] if y in map_years]
)

# -------------------------------------------------
# DASHBOARD OVERVIEW
# -------------------------------------------------
df_overview = df[(df["year"] >= year_range[0]) & (df["year"] <= year_range[1])]

col_kpi1, col_kpi2, col_kpi3 = st.columns(3)
col_kpi1.metric("Total Sightings", f"{len(df_overview):,}")
col_kpi2.metric("States Reported", df_overview["state"].nunique())
col_kpi3.metric("Years Covered", f"{year_range[0]}–{year_range[1]}")

col_timeline, col_month = st.columns(2)

with col_timeline:
    st.subheader("Timeline of Sightings")

    timeline_chart = (
        alt.Chart(df_overview)
        .mark_bar()
        .encode(
            x=alt.X("year:O", title="Year"),
            y=alt.Y("count():Q", title="Number of Sightings"),
            tooltip=["year", "count()"]
        )
        .properties(height=350)
    )

    st.altair_chart(timeline_chart, use_container_width=True)
    st.caption("Filtered by year range in the sidebar.")

with col_month:
    st.subheader("Sightings by Month for Selected Years")

    if selected_years:
        df_years = df[df['year'].isin(selected_years)]

        monthly_counts = (
            df_years.groupby(['year', 'month'])
                    .size()
                    .reset_index(name='count')
        )

        line_chart = (
            alt.Chart(monthly_counts)
            .mark_line(point=True)
            .encode(
                x=alt.X("month:O", title="Month"),
                y=alt.Y("count:Q", title="Number of Sightings"),
                color=alt.Color("year:N", title="Year"),
                tooltip=["year", "month", "count"]
            )
            .properties(height=350)
        )

        st.altair_chart(line_chart, use_container_width=True)

    else:
        st.info("Select at least one year in the sidebar to see the graph.")


# -------------------------------------------------
# 📌 3. BIGFOOT SIGHTINGS HOTSPOT MAP
# -------------------------------------------------
st.header(" Bigfoot Sightings Hotspot Map")

# Keep only valid coordinates and ensure numeric types
df_map = df.dropna(subset=["latitude", "longitude"]).copy()
df_map["latitude"] = pd.to_numeric(df_map["latitude"], errors="coerce")
df_map["longitude"] = pd.to_numeric(df_map["longitude"], errors="coerce")
df_map = df_map.dropna(subset=["latitude", "longitude"])

df_map_filtered = (
    df_map[df_map["year"].isin(map_selected_years)]
    if map_selected_years
    else df_map
)

st.write("### Sightings Hotspots (Binned Density)")
st.caption("Filtered by hotspot year selection in the sidebar.")

bin_size = 75  # number of bins for both longitude and latitude

states = alt.topo_feature(
    "https://vega.github.io/vega-datasets/data/us-10m.json",
    "states"
)

state_borders = (
    alt.Chart(states)
    .mark_geoshape(fill=None, stroke="#666", strokeWidth=0.7)
    .project(type="albersUsa")
    .properties(width=700, height=450)
)

hex_chart = (
    alt.Chart(df_map_filtered)
    .transform_bin(["lon_bin", "lon_bin_end"], "longitude", bin=alt.Bin(maxbins=bin_size))
    .transform_bin(["lat_bin", "lat_bin_end"], "latitude", bin=alt.Bin(maxbins=bin_size))
    .transform_aggregate(
        count="count()",
        groupby=["lon_bin", "lon_bin_end", "lat_bin", "lat_bin_end"]
    )
    .transform_calculate(
        lon_center="(datum.lon_bin + datum.lon_bin_end) / 2",
        lat_center="(datum.lat_bin + datum.lat_bin_end) / 2"
    )
    .mark_circle(opacity=0.65, size=80)
    .encode(
        longitude="lon_center:Q",
        latitude="lat_center:Q",
        color=alt.Color("count:Q", scale=alt.Scale(scheme="redyellowblue", reverse=True)),
        tooltip=[
            alt.Tooltip("lon_bin:Q", title="Longitude bin start"),
            alt.Tooltip("lat_bin:Q", title="Latitude bin start"),
            alt.Tooltip("count:Q", title="Sightings in bin")
        ]
    )
    .project(type="albersUsa")
    .properties(width=700, height=450)
)

final_map = state_borders + hex_chart

st.altair_chart(final_map, use_container_width=True)

st.write(
    "This map highlights geographic clusters where Bigfoot sightings occur more frequently. "
    "Darker colors = more sightings recorded in that area."
)
