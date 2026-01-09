#----- Import library ------
import streamlit as st
import pandas as pd
import numpy as np
import altair as alt

#------ Streamlit Layout ----
st.set_page_config(page_title="Advanced Interactive Dashboard", layout= "wide")

# ---------- Mock data (self-contained) ----------
@st.cache_data
def make_data(seed=42, days=120):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2024-01-01", periods=days, freq="D")
    categories = ["A", "B", "C"]
    regions = ["North", "South", "East", "West"]

    rows = []
    for d in dates:
        for c in categories:
            for r in regions:
                base = {"A": 80, "B": 110, "C": 150}[c]
                season = 1 + 0.25*np.sin(2*np.pi*(d.dayofyear/365))
                noise = rng.normal(0, 10)
                bias = {"North": 8, "South": 0, "East": -5, "West": 3}[r]
                sales = max(0, base * season + bias + noise)
                rows.append({"date": d, "category": c, "region": r, "sales": sales})
    return pd.DataFrame(rows)

df = make_data()

#-------- Multipage ---
page = st.sidebar.radio("Navigation", ["Home", "Analysis", "Report"], index = 2)
st.sidebar.markdown("---")
st.sidebar.markdown("""**Tips**...""")

#------------ HOME PAGE ---------
if page == "Home":
    st.title("Lesson: Advanced Interactivity with Altair & Streamlit")
    st.write("Cross-filtering; Multi-page app; Select rows in a table to update charts")
    st.divider()
    st.subheader("What you will learn")
    st.markdown(
        """
    - **Cross-filtering**: Click directy on a chart to filter another chart.
    - **Multi-page app**: organize a dashboard into multiple pages (Home/Analysis/Report).
    - **st.data_editor**: select one item in a table and display a detailed chart
"""
    )
    st.success("Go to ** Analysis ** to start practicing")

#----------- Analysis Page ---------
if page == "Analysis":
    st.header("Cross-filtering between charts")
    st.markdown(
        """
    **Core idea**
    - Chart **A** (total sales by *region*) creates a **selection** when you click a bar.
    - Chart **B** (sales over *time*) will **automatically filter** to that selection
    > If nothing is selected, chart B shows **all regions**
"""
    )

    select_region = alt.selection_point(fields=["region"], empty="all")

    #------- Chart A-------
    bars = (
        alt.Chart(df)
        .mark_bar()
        .encode(
            x = alt.X("region:N", title="Region"),
            y = alt.Y("sum(sales):Q", title = "Total Sales"),
            color = alt.condition(
                select_region,
                alt.Color("region:N", legend=None),
                alt.value("lightgray")
            ),
            tooltip=[
                alt.Tooltip("region:N", title="Region"),
                alt.Tooltip("sum(sales):Q", title="Total Sales", format = ",.0f")
            ],
        )
        .add_params(select_region)
        .properties(height=320, title= "A) Click a region to filter the chart on the right")
    )

    #----- Chart B----
    lines = (
        alt.Chart(df)
        .mark_line(point = True)
        .encode(
            x=alt.X("date:T", title = "Date"),
            y = alt.Y("sum(sales):Q", title = "Total Sales"),
            color=alt.Color("region:N", title = "Region"),
            tooltip=[
                alt.Tooltip("date:T", title = "Date"),
                alt.Tooltip("region:N", title = "Region"),
                alt.Tooltip("sum(sales):Q", title = "Sales", format = ",.0f"),
            ],
        )
        .transform_filter(select_region)
        .properties(height = 320, title = "B) Sales over time (auto-filtered by selected region)")
    )

    st.altair_chart(
        (bars|lines),
        use_container_width=True
    )

    st.divider()
    st.subheader("Select one region in the table to view category-level details")

    #- Table of regions ---
    regions = df[["region"]].drop_duplicates().sort_values("region")
    regions["Select"] = False

    edited = st.data_editor(
        regions,
        hide_index= True,
        use_container_width=True,
        column_config={
            "Select": st.column_config.CheckboxColumn(
                "Select",
                help = "Select excatly one region to view details"
            )
        }
    )

    selected = edited[edited["Select"]]

    if len(selected) == 1:
        region_name = selected["region"].iloc[0]
        st.success(f"Showing details for region : {region_name}")

        sub = df[df["region"] == region_name].copy()

        #KPI
        total_sales = float(sub["sales"].sum())
        avg_sales = float(sub["sales"].mean())

        st.metric("Total Sales: ", f"{total_sales:,.0f}")
        st.metric("Avegrae Sales:", f"{avg_sales:,.1f}")

        #--------- Show chart -------
        detail = (
            alt.Chart(sub)
            .mark_line(point=True)
            .encode(
                x = alt.X("date:T", title = "Date"),
                y = alt.Y("sum(sales):Q", title = "Sales"),
                color = alt.Color("category:N", title = "Category"),
                tooltip=[
                    alt.Tooltip("date:T", title = "Date"),
                    alt.Tooltip("category:N", title="Category"),
                    alt.Tooltip("sum(sales):Q", title = "Sales", format=",.0f"),
                ],
            )
            .properties(height = 360, title = f"Daily sales - Region {region_name} (by category)")
        )

        st.altair_chart(detail, use_container_width=True)

    if len(selected) > 1:
        st.warning("Please select only **one region** to view details ")
    else:
        st.info("Select **one region** in the table to display detailed chart")


#----------- REPORT PAGE -------
elif page == "Report":
    st.header("Summary Report")
    st.write("The table below shows **total sales** grouped by *region* and *category*")

    #---- Create a summary table ---

    summary = (
        df.groupby(["region", "category"], as_index=False)["sales"]
        .sum()
        .rename(columns = {"sales": "total_sales"})
        .sort_values("total_sales", ascending = False)
    )

    st.dataframe(summary, use_container_width=True)

    #- Summary table by regions --
    st.subheader("Total sales by region (all categories)")

    total_by_region = (
        df.groupby("region", as_index= False)["sales"]
        .sum()
        .rename(columns = {"sales": "total_sales"})
        .sort_values("total_sales", ascending = False)
    )

    chart = (
        alt.Chart(total_by_region)
        .mark_bar()
        .encode(
            x=alt.X("region:N", title = "Region"),
            y = alt.Y("total_sales:Q", title = "Total Sales"),
            tooltip=[
                alt.Tooltip("region:N", title="Region"),
                alt.Tooltip("total_sales:Q", title = "Total Sales", format=",.0f")
            ],
        )
        .properties(height = 360)
    )

    st.altair_chart(chart, use_container_width=True)