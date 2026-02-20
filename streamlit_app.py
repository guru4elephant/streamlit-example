import streamlit as st
import pandas as pd
import json
import os
import datetime
import plotly.graph_objects as go
import plotly.express as px

# ---------------------------------------------------------------------------
# Constants & Paths
# ---------------------------------------------------------------------------
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
HABITS_FILE = os.path.join(DATA_DIR, "habits.json")
RECORDS_FILE = os.path.join(DATA_DIR, "records.json")

# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------

def _ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def load_habits():
    _ensure_data_dir()
    if os.path.exists(HABITS_FILE):
        with open(HABITS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_habits(habits):
    _ensure_data_dir()
    with open(HABITS_FILE, "w", encoding="utf-8") as f:
        json.dump(habits, f, ensure_ascii=False, indent=2)


def load_records():
    _ensure_data_dir()
    if os.path.exists(RECORDS_FILE):
        with open(RECORDS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_records(records):
    _ensure_data_dir()
    with open(RECORDS_FILE, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)


def get_today_str():
    return datetime.date.today().isoformat()


def get_streak(habit_name, records):
    """Calculate current consecutive streak for a habit."""
    today = datetime.date.today()
    streak = 0
    day = today
    while True:
        day_str = day.isoformat()
        day_records = records.get(day_str, [])
        if habit_name in day_records:
            streak += 1
            day -= datetime.timedelta(days=1)
        else:
            break
    return streak


def get_total_checkins(habit_name, records):
    """Total number of days a habit was checked in."""
    count = 0
    for day_records in records.values():
        if habit_name in day_records:
            count += 1
    return count


def get_completion_rate(habit_name, habits, records):
    """Completion rate since the habit was created."""
    habit = next((h for h in habits if h["name"] == habit_name), None)
    if not habit:
        return 0.0
    created = datetime.date.fromisoformat(habit.get("created", get_today_str()))
    today = datetime.date.today()
    total_days = (today - created).days + 1
    if total_days <= 0:
        return 0.0
    checkins = get_total_checkins(habit_name, records)
    return min(checkins / total_days * 100, 100.0)


# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Habit Tracker",
    page_icon="✅",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Custom CSS
# ---------------------------------------------------------------------------
st.markdown("""
<style>
    .habit-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 12px;
        padding: 20px;
        color: white;
        margin-bottom: 10px;
    }
    .streak-badge {
        background: #ff6b6b;
        border-radius: 20px;
        padding: 4px 12px;
        font-size: 14px;
        font-weight: bold;
        color: white;
        display: inline-block;
    }
    .stat-card {
        background: #f8f9fa;
        border-radius: 10px;
        padding: 15px;
        text-align: center;
        border: 1px solid #e9ecef;
    }
    .reminder-info {
        background: #e3f2fd;
        border-radius: 8px;
        padding: 12px 16px;
        border-left: 4px solid #1976d2;
        margin: 10px 0;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Sidebar navigation
# ---------------------------------------------------------------------------
st.sidebar.title("Habit Tracker")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "Navigation",
    ["Today's Check-in", "Manage Habits", "History", "Statistics", "Reminders"],
    index=0,
)

# Load data
habits = load_habits()
records = load_records()

# ---------------------------------------------------------------------------
# Page: Today's Check-in
# ---------------------------------------------------------------------------
if page == "Today's Check-in":
    st.title("Today's Check-in")
    today_str = get_today_str()
    st.subheader(f"Date: {today_str}")

    if not habits:
        st.info("No habits defined yet. Go to **Manage Habits** to add your first habit!")
    else:
        today_records = records.get(today_str, [])

        # Summary bar
        checked = sum(1 for h in habits if h["name"] in today_records)
        total = len(habits)
        progress = checked / total if total > 0 else 0
        st.progress(progress, text=f"Completed: {checked}/{total}")

        st.markdown("---")

        # Render each habit as a check-in card
        cols_per_row = 2
        for i in range(0, len(habits), cols_per_row):
            cols = st.columns(cols_per_row)
            for j, col in enumerate(cols):
                idx = i + j
                if idx >= len(habits):
                    break
                habit = habits[idx]
                name = habit["name"]
                icon = habit.get("icon", "")
                streak = get_streak(name, records)
                is_checked = name in today_records

                with col:
                    with st.container(border=True):
                        c1, c2 = st.columns([3, 1])
                        with c1:
                            st.markdown(f"### {icon} {name}")
                            if habit.get("description"):
                                st.caption(habit["description"])
                            if streak > 0:
                                st.markdown(f"Streak: **{streak}** day{'s' if streak != 1 else ''}")
                        with c2:
                            if is_checked:
                                st.success("Done!")
                                if st.button("Undo", key=f"undo_{name}"):
                                    today_records.remove(name)
                                    records[today_str] = today_records
                                    save_records(records)
                                    st.rerun()
                            else:
                                if st.button("Check in", key=f"checkin_{name}", type="primary"):
                                    if today_str not in records:
                                        records[today_str] = []
                                    records[today_str].append(name)
                                    save_records(records)
                                    st.rerun()

# ---------------------------------------------------------------------------
# Page: Manage Habits
# ---------------------------------------------------------------------------
elif page == "Manage Habits":
    st.title("Manage Habits")

    # --- Add new habit ---
    st.subheader("Add New Habit")
    with st.form("add_habit_form", clear_on_submit=True):
        col1, col2 = st.columns([3, 1])
        with col1:
            new_name = st.text_input("Habit Name", placeholder="e.g. Morning Run")
        with col2:
            new_icon = st.text_input("Icon", placeholder="e.g. Running emoji", value="")

        new_desc = st.text_input("Description (optional)", placeholder="e.g. Run 3km every morning")

        new_category = st.selectbox("Category", ["Health", "Learning", "Work", "Life", "Fitness", "Other"])

        new_frequency = st.selectbox("Frequency", ["Daily", "Weekdays", "Weekends", "Custom"])

        reminder_time = st.time_input("Reminder Time", value=datetime.time(8, 0))

        submitted = st.form_submit_button("Add Habit", type="primary")
        if submitted:
            if not new_name.strip():
                st.error("Habit name cannot be empty!")
            elif any(h["name"] == new_name.strip() for h in habits):
                st.error("A habit with this name already exists!")
            else:
                habits.append({
                    "name": new_name.strip(),
                    "icon": new_icon.strip(),
                    "description": new_desc.strip(),
                    "category": new_category,
                    "frequency": new_frequency,
                    "reminder_time": reminder_time.strftime("%H:%M"),
                    "created": get_today_str(),
                })
                save_habits(habits)
                st.success(f"Habit **{new_name.strip()}** added!")
                st.rerun()

    # --- Existing habits ---
    st.markdown("---")
    st.subheader("Existing Habits")

    if not habits:
        st.info("No habits defined yet. Add one above!")
    else:
        for i, habit in enumerate(habits):
            with st.expander(f"{habit.get('icon', '')} {habit['name']}  —  {habit.get('category', '')}"):
                st.markdown(f"**Description:** {habit.get('description', 'N/A')}")
                st.markdown(f"**Frequency:** {habit.get('frequency', 'Daily')}")
                st.markdown(f"**Reminder:** {habit.get('reminder_time', '08:00')}")
                st.markdown(f"**Created:** {habit.get('created', 'Unknown')}")

                col_edit, col_del = st.columns(2)
                with col_del:
                    if st.button("Delete", key=f"del_{i}", type="secondary"):
                        habits.pop(i)
                        save_habits(habits)
                        st.rerun()

# ---------------------------------------------------------------------------
# Page: History
# ---------------------------------------------------------------------------
elif page == "History":
    st.title("Check-in History")

    if not habits:
        st.info("No habits defined yet.")
    else:
        # Date range selector
        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input(
                "Start Date",
                value=datetime.date.today() - datetime.timedelta(days=30),
            )
        with col2:
            end_date = st.date_input("End Date", value=datetime.date.today())

        if start_date > end_date:
            st.error("Start date must be before end date.")
        else:
            # Build history dataframe
            dates = []
            d = start_date
            while d <= end_date:
                dates.append(d)
                d += datetime.timedelta(days=1)

            habit_names = [h["name"] for h in habits]

            # Calendar heatmap per habit
            selected_habit = st.selectbox("Select Habit", habit_names)

            # Build data for heatmap
            heatmap_data = []
            for d in dates:
                ds = d.isoformat()
                day_records = records.get(ds, [])
                checked = 1 if selected_habit in day_records else 0
                heatmap_data.append({
                    "date": d,
                    "weekday": d.strftime("%a"),
                    "week": d.isocalendar()[1],
                    "checked": checked,
                    "month": d.strftime("%Y-%m"),
                })

            df = pd.DataFrame(heatmap_data)

            if not df.empty:
                # Contribution-style heatmap
                fig = px.density_heatmap(
                    df,
                    x="week",
                    y="weekday",
                    z="checked",
                    color_continuous_scale=["#ebedf0", "#40c463"],
                    category_orders={"weekday": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]},
                )
                fig.update_layout(
                    title=f"Check-in Heatmap: {selected_habit}",
                    xaxis_title="Week",
                    yaxis_title="",
                    height=300,
                    coloraxis_showscale=False,
                )
                st.plotly_chart(fig, use_container_width=True)

            # Detailed table
            st.subheader("Daily Records")
            table_data = []
            for d in reversed(dates):
                ds = d.isoformat()
                day_records = records.get(ds, [])
                row = {"Date": ds, "Day": d.strftime("%A")}
                for h_name in habit_names:
                    row[h_name] = "Done" if h_name in day_records else "-"
                table_data.append(row)

            st.dataframe(pd.DataFrame(table_data), use_container_width=True, hide_index=True)

# ---------------------------------------------------------------------------
# Page: Statistics
# ---------------------------------------------------------------------------
elif page == "Statistics":
    st.title("Statistics")

    if not habits:
        st.info("No habits defined yet.")
    else:
        # Overview metrics
        st.subheader("Overview")
        metric_cols = st.columns(4)
        with metric_cols[0]:
            st.metric("Total Habits", len(habits))
        with metric_cols[1]:
            today_str = get_today_str()
            today_done = len(records.get(today_str, []))
            st.metric("Today Completed", f"{today_done}/{len(habits)}")
        with metric_cols[2]:
            max_streak = max((get_streak(h["name"], records) for h in habits), default=0)
            st.metric("Best Current Streak", f"{max_streak} days")
        with metric_cols[3]:
            total_all = sum(get_total_checkins(h["name"], records) for h in habits)
            st.metric("Total Check-ins", total_all)

        st.markdown("---")

        # Per-habit stats
        st.subheader("Per-Habit Statistics")
        stats_data = []
        for habit in habits:
            name = habit["name"]
            stats_data.append({
                "Habit": f"{habit.get('icon', '')} {name}",
                "Current Streak": get_streak(name, records),
                "Total Check-ins": get_total_checkins(name, records),
                "Completion Rate": f"{get_completion_rate(name, habits, records):.1f}%",
                "Category": habit.get("category", "Other"),
            })

        st.dataframe(pd.DataFrame(stats_data), use_container_width=True, hide_index=True)

        st.markdown("---")

        # Completion trend chart (last 30 days)
        st.subheader("30-Day Completion Trend")
        today = datetime.date.today()
        trend_dates = [today - datetime.timedelta(days=i) for i in range(29, -1, -1)]
        trend_data = []
        for d in trend_dates:
            ds = d.isoformat()
            day_records = records.get(ds, [])
            count = sum(1 for h in habits if h["name"] in day_records)
            trend_data.append({"Date": d, "Completed": count})

        trend_df = pd.DataFrame(trend_data)
        fig = px.bar(
            trend_df,
            x="Date",
            y="Completed",
            color_discrete_sequence=["#667eea"],
        )
        fig.update_layout(
            yaxis_title="Habits Completed",
            xaxis_title="",
            height=350,
        )
        fig.add_hline(y=len(habits), line_dash="dash", line_color="red",
                      annotation_text=f"Goal: {len(habits)}")
        st.plotly_chart(fig, use_container_width=True)

        # Category breakdown
        if any(h.get("category") for h in habits):
            st.subheader("Habits by Category")
            cat_counts = {}
            for h in habits:
                cat = h.get("category", "Other")
                cat_counts[cat] = cat_counts.get(cat, 0) + 1
            fig_pie = px.pie(
                names=list(cat_counts.keys()),
                values=list(cat_counts.values()),
                color_discrete_sequence=px.colors.qualitative.Pastel,
            )
            fig_pie.update_layout(height=350)
            st.plotly_chart(fig_pie, use_container_width=True)

# ---------------------------------------------------------------------------
# Page: Reminders
# ---------------------------------------------------------------------------
elif page == "Reminders":
    st.title("Multi-Device Reminders")

    st.markdown("""
    <div class="reminder-info">
    <strong>How Multi-Device Reminders Work</strong><br>
    This app is a web-based tool. You can access it from any device (phone, tablet, computer)
    by visiting the same URL. Below are several ways to set up reminders across your devices.
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    # Show configured reminder times
    st.subheader("Configured Reminder Times")
    if not habits:
        st.info("No habits defined yet. Add habits in **Manage Habits** to set reminders.")
    else:
        for habit in habits:
            col1, col2, col3 = st.columns([2, 1, 1])
            with col1:
                st.markdown(f"**{habit.get('icon', '')} {habit['name']}**")
            with col2:
                st.markdown(f"Reminder: `{habit.get('reminder_time', '08:00')}`")
            with col3:
                st.markdown(f"Frequency: `{habit.get('frequency', 'Daily')}`")

    st.markdown("---")

    # Multi-device access guide
    st.subheader("Multi-Device Access Guide")

    with st.expander("Mobile Access (Phone / Tablet)", expanded=True):
        st.markdown("""
        1. Open this app's URL in your mobile browser
        2. **Add to Home Screen** for quick access:
           - **iOS Safari**: Tap the share button → "Add to Home Screen"
           - **Android Chrome**: Tap menu (three dots) → "Add to Home Screen"
        3. It will behave like a native app on your home screen
        """)

    with st.expander("Calendar Reminders"):
        st.markdown("""
        Set up recurring calendar events to remind you to check in:

        1. Open your calendar app (Google Calendar, Apple Calendar, etc.)
        2. Create a recurring event at your desired reminder time
        3. Set the event title to "Habit Check-in" and add the app URL in the notes
        4. The reminder will sync across all your devices automatically
        """)

    with st.expander("Browser Notifications"):
        st.markdown("""
        For desktop browser reminders:

        1. Bookmark this page in your browser
        2. Set it as a startup page so it opens when you launch the browser
        3. Use a browser extension like "Tab Reminder" to get periodic notifications
        """)

    with st.expander("System-level Reminders"):
        st.markdown("""
        - **iOS/macOS**: Use the Reminders or Shortcuts app to open this URL at set times
        - **Android**: Use Tasker or Google Assistant routines
        - **Windows**: Use Task Scheduler to open the URL at set times
        - **Linux**: Use cron jobs with `xdg-open`
        """)

    st.markdown("---")

    # ICS calendar export
    st.subheader("Export Reminder Schedule")
    if habits:
        if st.button("Generate .ics Calendar File Content"):
            ics_lines = [
                "BEGIN:VCALENDAR",
                "VERSION:2.0",
                "PRODID:-//Habit Tracker//EN",
            ]
            for habit in habits:
                reminder_time = habit.get("reminder_time", "08:00")
                h, m = reminder_time.split(":")
                ics_lines += [
                    "BEGIN:VEVENT",
                    f"SUMMARY:Habit Check-in: {habit['name']}",
                    f"DTSTART:{datetime.date.today().strftime('%Y%m%d')}T{h}{m}00",
                    "RRULE:FREQ=DAILY",
                    "BEGIN:VALARM",
                    "TRIGGER:-PT5M",
                    "ACTION:DISPLAY",
                    f"DESCRIPTION:Time to check in: {habit['name']}",
                    "END:VALARM",
                    "END:VEVENT",
                ]
            ics_lines.append("END:VCALENDAR")
            ics_content = "\r\n".join(ics_lines)
            st.code(ics_content, language=None)
            st.download_button(
                label="Download .ics File",
                data=ics_content,
                file_name="habit_reminders.ics",
                mime="text/calendar",
            )
            st.info("Import this .ics file into Google Calendar, Apple Calendar, or Outlook to get reminders on all synced devices.")

# ---------------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------------
st.sidebar.markdown("---")
st.sidebar.caption("Habit Tracker v1.0")
st.sidebar.caption("Access from any device via the same URL")
