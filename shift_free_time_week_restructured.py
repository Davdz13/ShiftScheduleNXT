from datetime import date, datetime, time, timedelta
import pandas as pd
import streamlit as st

# ============================================================
# 1. FIXED SHIFT ROTATION
# ============================================================

st.set_page_config(page_title="NXT Shift Calendar 2027", page_icon="📅", layout="wide")

# Every team advances one cycle day per calendar day, starting on 01/02/2027.
START_DATE = date(2027, 2, 1)
CYCLE = ("E", "E", "D", "D", "L", "L", "-", "-", "-", "-")
START_DAY = {"A": 5, "B": 7, "D": 1, "E": 9, "F": 3}

# Late is an overnight shift: 22:30 on the listed date to 07:00 NEXT day.
SHIFT_TIMES = {
    "E": (time(6, 30), time(15, 0)),
    "D": (time(14, 30), time(23, 0)),
    "L": (time(22, 30), time(7, 0)),
}
COLORS = {
    "E": "background-color:#ADD8E6;color:#00008B;",
    "D": "background-color:#90EE90;color:#006400;",
    "L": "background-color:#FFFF99;color:#665500;",
}

# ============================================================
# 2. SLEEP PROFILES
# ============================================================

# All times are local wall-clock times, and are editable in Custom mode.
# Early: sleep begins on the PREVIOUS day, waking on the Early workday.
# Day: sleep begins AFTER the Day shift (typically after midnight).
# Late: sleep begins AFTER the Late shift ends the following morning.
# Profile values are examples, not medical or occupational recommendations.
SLEEP_PROFILES = {
    "Default": {
        "early_bed": "22:00", "early_wake": "06:00",
        "day_bed": "00:00", "day_wake": "08:00",
        "late_bed": "08:00", "late_wake": "16:00",
    },
    "Early Bird": {
        "early_bed": "21:00", "early_wake": "05:00",
        "day_bed": "00:00", "day_wake": "07:00",
        "late_bed": "08:00", "late_wake": "14:00",
    },
    "Night Owl": {
        "early_bed": "23:30", "early_wake": "06:00",
        "day_bed": "01:00", "day_wake": "09:00",
        "late_bed": "09:00", "late_wake": "17:00",
    },
}


def parse_clock(text):
    """Convert a preset HH:MM string into a time object."""
    return datetime.strptime(text, "%H:%M").time()


def profile_times(profile_name, person_index):
    """Display a sleep profile selector and return six configurable times."""
    preset = SLEEP_PROFILES["Default"] if profile_name == "Custom" else SLEEP_PROFILES[profile_name]
    if profile_name != "Custom":
        st.caption("Preset rest times are shown below. Choose Custom to edit them.")
        st.write(
            f"Before Early: {preset['early_bed']}–{preset['early_wake']} (next day) | "
            f"After Day: {preset['day_bed']}–{preset['day_wake']} | "
            f"After Late: {preset['late_bed']}–{preset['late_wake']}"
        )
        return {key: parse_clock(value) for key, value in preset.items()}

    # Separate keys per person allow different sleep habits for the same team.
    first, second = st.columns(2)
    with first:
        early_bed = st.time_input("Before Early: bedtime (previous day)", value=parse_clock(preset["early_bed"]), step=1800, key=f"early_bed_{person_index}")
        day_bed = st.time_input("After Day: bedtime", value=parse_clock(preset["day_bed"]), step=1800, key=f"day_bed_{person_index}")
        late_bed = st.time_input("After Late: bedtime (next day)", value=parse_clock(preset["late_bed"]), step=1800, key=f"late_bed_{person_index}")
    with second:
        early_wake = st.time_input("Before Early: wake-up (workday)", value=parse_clock(preset["early_wake"]), step=1800, key=f"early_wake_{person_index}")
        day_wake = st.time_input("After Day: available again", value=parse_clock(preset["day_wake"]), step=1800, key=f"day_wake_{person_index}")
        late_wake = st.time_input("After Late: available again (next day)", value=parse_clock(preset["late_wake"]), step=1800, key=f"late_wake_{person_index}")
    return {
        "early_bed": early_bed, "early_wake": early_wake,
        "day_bed": day_bed, "day_wake": day_wake,
        "late_bed": late_bed, "late_wake": late_wake,
    }


# ============================================================
# 3. SHIFT AND DATETIME CALCULATIONS
# ============================================================

def get_shift(team, day):
    """Return the team's shift using the continuous 10-day rotation."""
    return CYCLE[(START_DAY[team] - 1 + (day - START_DATE).days) % 10]


def shift_interval(team, day):
    """Return [start, end) datetimes; overnight shifts end the next day."""
    shift = get_shift(team, day)
    if shift == "-":
        return None
    start_clock, end_clock = SHIFT_TIMES[shift]
    start = datetime.combine(day, start_clock)
    end = datetime.combine(day, end_clock)
    if end <= start:
        end += timedelta(days=1)
    return start, end


def shift_label(team, day):
    """Show shift code, working hours and next-day end date for Late."""
    interval = shift_interval(team, day)
    if interval is None:
        return "Off"
    start, end = interval
    label = f"{get_shift(team, day)} {start:%H:%M}-{end:%H:%M}"
    if end.date() != day:
        label += f" of {end:%d/%m}"
    return label


def rest_interval(shift, work_start, work_end, settings):
    """Build one sleep interval for the shift, anchored to its real dates.

    A Day bedtime at 00:00 is interpreted as midnight AFTER the shift.
    A Late rest window is always anchored to the day Late FINISHES.
    """
    if shift == "E":
        start = datetime.combine(work_start.date() - timedelta(days=1), settings["early_bed"])
        end = datetime.combine(work_start.date(), settings["early_wake"])
    else:
        if shift == "D":
            bed, wake = settings["day_bed"], settings["day_wake"]
        else:
            bed, wake = settings["late_bed"], settings["late_wake"]
        # After-work sleep starts on the shift end date or the next date.
        start = datetime.combine(work_end.date(), bed)
        if start < work_end:
            start += timedelta(days=1)
        end = datetime.combine(start.date(), wake)
        if end <= start:
            end += timedelta(days=1)
    # Reject inconsistent settings rather than treating them as a negative interval.
    if end <= start:
        return None
    return start, end


def get_unavailable(team, first_day, last_day, sleep_settings):
    """Return occupied 30-minute slot starts over an inclusive date range.

    A slot is unavailable if ANY part overlaps work or optional rest.
    Generate surrounding days to capture previous-day Late and sleep spillover.
    """
    window_start = datetime.combine(first_day, time.min)
    window_end = datetime.combine(last_day + timedelta(days=1), time.min)
    intervals = []
    for n in range(-3, (last_day - first_day).days + 4):
        work_day = first_day + timedelta(days=n)
        work = shift_interval(team, work_day)
        if work is None:
            continue
        start, end = work
        intervals.append((start, end))
        if sleep_settings is not None:
            rest = rest_interval(get_shift(team, work_day), start, end, sleep_settings)
            if rest is not None:
                intervals.append(rest)

    # Half-hour blocks: 00:00, 00:30, ... 23:30.
    busy = set()
    for start, end in intervals:
        left, right = max(start, window_start), min(end, window_end)
        if left >= right:
            continue
        slot = window_start + timedelta(minutes=30 * max(0, int((left - window_start).total_seconds() // 1800)))
        while slot < right:
            if slot + timedelta(minutes=30) > left:
                busy.add(slot)
            slot += timedelta(minutes=30)
    return busy


def format_ranges(slots):
    """Combine adjacent half-hour slots into readable HH:MM-HH:MM ranges."""
    if not slots:
        return "No shared free hours"
    ordered = sorted(slots)
    ranges = []
    first = previous = ordered[0]
    for current in ordered[1:]:
        if current != previous + timedelta(minutes=30):
            ranges.append((first, previous + timedelta(minutes=30)))
            first = current
        previous = current
    ranges.append((first, previous + timedelta(minutes=30)))
    return ", ".join(f"{start:%H:%M}-{end:%H:%M}" for start, end in ranges)


def build_calendar(people, first_day, num_days, social_start, social_end, show_sleepover):
    """Compare people individually, including their own sleep profile."""
    last_day = first_day + timedelta(days=num_days - 1)
    # Include tomorrow so the sleepover test sees the next morning.
    busy_maps = [get_unavailable(p["team"], first_day, last_day + timedelta(days=1), p["sleep"]) for p in people]
    records = []
    for offset in range(num_days):
        day = first_day + timedelta(days=offset)
        row = {"Date": day.strftime("%a (%d-%b-%Y)")}
        for index, person in enumerate(people, start=1):
            row[f"Person {index} ({person['team']})"] = shift_label(person["team"], day)

        # A social window can cross midnight, e.g. 18:00 to 02:00.
        # Slots after midnight are shown under the calendar date they occur on.
        free = []
        for halfhour in range(48):
            slot = datetime.combine(day, time.min) + timedelta(minutes=30 * halfhour)
            minute = halfhour * 30
            if social_start == social_end:
                allowed = True  # Equal boundaries mean a full 24-hour window.
            elif social_start < social_end:
                allowed = social_start <= minute < social_end
            else:
                allowed = minute >= social_start or minute < social_end
            if allowed and all(slot not in busy for busy in busy_maps):
                free.append(slot)
        row["Shared Free Hours"] = format_ranges(free)

        if show_sleepover:
            # Conservative heuristic: 20:00-08:00 uninterrupted availability.
            # This is independent of the selected social-hours display window.
            night = datetime.combine(day, time(20))
            overnight_slots = [night + timedelta(minutes=30 * i) for i in range(24)]
            row["Sleepover?"] = "✅" if all(all(s not in busy for s in overnight_slots) for busy in busy_maps) else "❌"
        records.append(row)
    return pd.DataFrame(records)


def highlight(value):
    """Apply the requested shift colors to each team's calendar cells."""
    return COLORS.get(value[:1], "") if isinstance(value, str) else ""


# ============================================================
# 4. STREAMLIT USER INTERFACE
# ============================================================

st.title("NXT Shift Calendar | 2027 Rotation")
st.caption("From 01/02/2027 · 2 Early → 2 Day → 2 Late → 4 Off · 10-day continuous cycle")
st.write("🔵 Early 06:30-15:00 | 🟢 Day 14:30-23:00 | 🟡 Late 22:30-07:00 next day")

num_people = st.number_input("How many people?", min_value=1, max_value=6, value=2)
teams = [st.selectbox(f"Shift code for Person {i + 1}", list(START_DAY), key=f"team_{i}") for i in range(num_people)]
left, right = st.columns(2)
with left:
    selected_date = st.date_input("Start from date", value=max(date.today(), START_DATE), min_value=START_DATE, format="DD-MM-YYYY")
with right:
    num_days = st.number_input("Number of days to display", min_value=1, max_value=365, value=42)

people = [{"team": team, "sleep": None} for team in teams]
with st.expander("Availability settings", expanded=True):
    apply_sleep = st.checkbox("Apply sleep/rest filters", value=True)
    if apply_sleep:
        st.caption("Choose a separate sleep profile for each person. Custom lets you edit bedtime and availability times.")
        for index, person in enumerate(people):
            with st.expander(f"Person {index + 1} ({person['team']}) sleep profile", expanded=(index == 0)):
                profile = st.selectbox("Sleep Profile", ["Default", "Early Bird", "Night Owl", "Custom"], key=f"profile_{index}")
                person["sleep"] = profile_times(profile, index)

    st.markdown("**Social hours (30-minute precision)**")
    # Use minutes since midnight; 24:00 is supported as an end boundary.
    starts = list(range(0, 1440, 30))
    ends = list(range(0, 1441, 30))
    social_left, social_right = st.columns(2)
    with social_left:
        social_start = st.selectbox("Social hours start", starts, index=20, format_func=lambda m: f"{m // 60:02d}:{m % 60:02d}")
    with social_right:
        social_end = st.selectbox("Social hours end (exclusive)", ends, index=48, format_func=lambda m: f"{m // 60:02d}:{m % 60:02d}")
    show_sleepover = st.checkbox("Show Sleepover Column", value=False)

# Keep the action and download together so changing a setting does not erase
# the results when Streamlit reruns after clicking the download button.
if st.button("Show Shared Calendar", type="primary"):
    st.session_state["calendar_request"] = {
        "people": people, "first_day": selected_date, "num_days": int(num_days),
        "social_start": social_start, "social_end": social_end,
        "show_sleepover": show_sleepover,
    }

if "calendar_request" in st.session_state:
    request = st.session_state["calendar_request"]
    df = build_calendar(**request)
    shift_columns = [col for col in df.columns if col.startswith("Person ")]
    st.dataframe(df.style.map(highlight, subset=shift_columns), use_container_width=True, hide_index=True)
    st.download_button(
        "Download CSV", df.to_csv(index=False).encode("utf-8-sig"),
        "nxt_shift_calendar_2027.csv", mime="text/csv",
    )
    st.caption("Availability uses 30-minute blocks. Overnight Late shifts occupy the next morning. Sleepover checks 20:00-08:00.")
