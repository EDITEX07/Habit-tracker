import os
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st


st.set_page_config(
    page_title="HabitFlow",
    page_icon="✦",
    layout="wide",
)

DATA_FILE = "habitflow_entries.csv"
COLORS = ["#8b9cff", "#5ad7c4", "#ffbd75", "#d98cff", "#ff8297", "#75b8ff"]


# ---------- Styling ----------
st.markdown(
    """
    <style>
    .stApp {
        background: #0a1020;
        color: #eef3ff;
    }
    [data-testid="stHeader"] {
        background: rgba(10, 16, 32, 0.8);
    }
    [data-testid="stMetric"] {
        background: #111a2d;
        border: 1px solid rgba(157, 185, 255, .12);
        padding: 18px;
        border-radius: 15px;
    }
    [data-testid="stMetricLabel"] {
        color: #99a8c7;
    }
    [data-testid="stMetricValue"] {
        color: #eef3ff;
    }
    h1, h2, h3 {
        color: #eef3ff;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------- Data helpers ----------
def load_entries():
    """Load saved entries from CSV, or return an empty dataframe."""
    if os.path.exists(DATA_FILE):
        try:
            df = pd.read_csv(DATA_FILE)
            if {"Action", "Date"}.issubset(df.columns):
                df["Action"] = df["Action"].fillna("").astype(str)
                df["Date"] = pd.to_datetime(df["Date"], errors="coerce").dt.date
                return df.dropna(subset=["Date"]).reset_index(drop=True)
        except Exception:
            pass

    return pd.DataFrame(columns=["Action", "Date"])


def save_entries():
    """Save the current entries to CSV."""
    st.session_state.entries.to_csv(DATA_FILE, index=False)


def import_file(uploaded_file):
    """Read a CSV or Excel file and convert it to Action/Date entries."""
    filename = uploaded_file.name.lower()

    try:
        if filename.endswith(".csv"):
            imported = pd.read_csv(uploaded_file)
        else:
            imported = pd.read_excel(uploaded_file)
    except Exception as error:
        st.error(f"Could not read the file: {error}")
        return

    if imported.empty:
        st.warning("The uploaded file has no rows.")
        return

    # Match common column names, ignoring capitalization.
    normalized_columns = {str(col).strip().lower(): col for col in imported.columns}
    action_column = next(
        (normalized_columns[name] for name in ("action", "habit", "activity") if name in normalized_columns),
        imported.columns[0],
    )
    date_column = next(
        (normalized_columns[name] for name in ("date", "day") if name in normalized_columns),
        None,
    )

    if date_column is None:
        st.error("The spreadsheet needs a Date column. An Action column is recommended.")
        return

    new_entries = pd.DataFrame({
        "Action": imported[action_column].astype(str).str.strip(),
        "Date": pd.to_datetime(imported[date_column], errors="coerce").dt.date,
    })

    new_entries = new_entries[
        new_entries["Action"].ne("")
        & new_entries["Date"].notna()
    ]

    if new_entries.empty:
        st.warning("No valid actions and dates were found in the uploaded file.")
        return

    st.session_state.entries = pd.concat(
        [st.session_state.entries, new_entries],
        ignore_index=True,
    )
    save_entries()
    st.success(f"Imported {len(new_entries)} action(s).")


# ---------- Initialize app state ----------
if "entries" not in st.session_state:
    st.session_state.entries = load_entries()


# ---------- Header ----------
today = date.today()

left, right = st.columns([4, 1])
with left:
    st.title("✦ HabitFlow")
    st.caption("Your progress, in focus")
with right:
    st.markdown(f"**{today.strftime('%A, %B %d, %Y')}**")

st.markdown("## Small actions. Real progress.")
st.write("Track what you do and see your habits take shape over time.")


# ---------- Summary metrics ----------
entries = st.session_state.entries.copy()

if not entries.empty:
    entries["Date"] = pd.to_datetime(entries["Date"]).dt.date
    total_actions = len(entries)
    different_habits = entries["Action"].str.strip().nunique()
    actions_today = int((entries["Date"] == today).sum())
else:
    total_actions = 0
    different_habits = 0
    actions_today = 0

metric1, metric2, metric3 = st.columns(3)
metric1.metric("Total actions", total_actions)
metric2.metric("Different habits", different_habits)
metric3.metric("Actions today", actions_today)


# ---------- Charts ----------
st.markdown("---")
chart_left, chart_right = st.columns(2)

with chart_left:
    st.subheader("Habit breakdown")
    st.caption("Actions by habit")

    if entries.empty:
        st.info("Add an action to see your habit breakdown.")
    else:
        habit_counts = (
            entries["Action"]
            .value_counts()
            .rename_axis("Habit")
            .reset_index(name="Actions")
        )
        pie = px.pie(
            habit_counts,
            names="Habit",
            values="Actions",
            hole=0.48,
            color_discrete_sequence=COLORS,
        )
        pie.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#dce5f8",
            margin=dict(t=10, b=10, l=10, r=10),
            legend_title_text="",
        )
        st.plotly_chart(pie, use_container_width=True)

with chart_right:
    st.subheader("Activity over time")
    st.caption("Daily actions")

    if entries.empty:
        st.info("Add an action to see your activity over time.")
    else:
        daily_counts = (
            entries.groupby("Date")
            .size()
            .reset_index(name="Actions")
            .sort_values("Date")
        )
        daily_counts["Date"] = pd.to_datetime(daily_counts["Date"])

        line = px.line(
            daily_counts,
            x="Date",
            y="Actions",
            markers=True,
            color_discrete_sequence=["#8b9cff"],
        )
        line.update_traces(line_width=3, marker_size=7)
        line.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#dce5f8",
            margin=dict(t=10, b=10, l=10, r=10),
            xaxis_title="Date",
            yaxis_title="Actions",
        )
        line.update_xaxes(showgrid=False)
        line.update_yaxes(gridcolor="rgba(157,185,255,.1)", dtick=1)
        st.plotly_chart(line, use_container_width=True)


# ---------- Add actions and upload spreadsheet ----------
st.markdown("---")
st.subheader("Add to your tracker")
st.caption("Log an action or import a spreadsheet.")

with st.form("add_action_form", clear_on_submit=True):
    form_col1, form_col2, form_col3 = st.columns([2, 1, 1])

    with form_col1:
        action_name = st.text_input(
            "Action",
            placeholder="What did you do? e.g. Read",
        )
    with form_col2:
        action_date = st.date_input("Date", value=today)
    with form_col3:
        st.write("")
        st.write("")
        add_action = st.form_submit_button("Add action +", use_container_width=True)

    if add_action:
        if not action_name.strip():
            st.error("Enter an action before adding it.")
        else:
            new_entry = pd.DataFrame([{
                "Action": action_name.strip(),
                "Date": action_date,
            }])
            st.session_state.entries = pd.concat(
                [st.session_state.entries, new_entry],
                ignore_index=True,
            )
            save_entries()
            st.success("Action added.")

uploaded_file = st.file_uploader(
    "Upload a CSV or Excel sheet",
    type=["csv", "xlsx", "xls"],
    help="Your spreadsheet should include Action and Date columns.",
)

if uploaded_file is not None:
    if st.button("Import uploaded sheet"):
        import_file(uploaded_file)


# ---------- Recent actions ----------
st.markdown("---")
st.subheader("Recent actions")
st.caption("Your logged activity")

search = st.text_input("Search actions", placeholder="Search actions...")

entries = st.session_state.entries.copy()

if not entries.empty:
    entries["Date"] = pd.to_datetime(entries["Date"]).dt.date

    if search.strip():
        entries = entries[
            entries["Action"].str.contains(search.strip(), case=False, na=False)
        ]

    entries = entries.sort_values("Date", ascending=False)

    if entries.empty:
        st.info("No matching actions found.")
    else:
        for index, row in entries.iterrows():
            action_col, date_col, delete_col = st.columns([4, 2, 1])

            action_col.write(f"**{row['Action']}**")
            date_col.write(row["Date"].strftime("%b %d, %Y"))

            if delete_col.button("Delete", key=f"delete_{index}"):
                st.session_state.entries = (
                    st.session_state.entries.drop(index)
                    .reset_index(drop=True)
                )
                save_entries()
                st.rerun()
else:
    st.info("No actions yet. Add one above to get started.")
