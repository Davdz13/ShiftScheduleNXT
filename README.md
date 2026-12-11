# thank u, NXT – *Free Time Calendar* 🕒

**Hello tired workers.**  
Remember the previous Shift Schedule site? Well it needed an update, and here it is!  
This little Python + Streamlit app helps you **find shared free time** in or across rotating shifts, just like last time!

Whether you're trying to plan a group dinner, some well-earned parties, or just need to vibe out with your crew — this tool still finds when **you’re all actually free**.

---

## 💡 What Does It **STILL** Do?

- ⌛ **Compares shift rotations** (A–F, RIP C) On a rolling 10-Day Shift Rotation
- 🛌 **Considers sleep hours** for Late, Day, and Early shifts
- 🔍 **Highlights only social-friendly hours catered to your tastes** (no 4am nonsense here, unless you're into that)
- 🗑️ **Displays a calendar** of days, showing when you're all available
- 🎨 **Color-coded shifts** so you can read the table at a glance
- 🗓️ **Shows sleepover possibilities** wherever possible

---

## 👀 Schedule

![Shift Schedule Preview](nxt_shift_schedule.png)

Our full 10-Day Rotation, colored as per the Big Boss:

| Code | Name       | Time Range   | Color     |
|------|------------|--------------|-----------|
| E    | Early      | 06:30–15:00  | 🔵 Blue    |
| D    | Day        | 14:30–23:00  | 🟢 Green   |
| L    | Late       | 22:30–07:00* | 🟡 Yellow  |
| O    | Off        | 00:00–24:00  | ⚪ None    |

> *Late shifts actually roll over to the next day!  
> ~~such a f@$%ing headache.~~  
>  The colors don't match... But it's based on this one:  
![Shift Schedule 2](nxt_shift_schedule_2.png)

### 🛋️ Sleep Filters Used

These hours are automatically marked as unavailable ("sleep zones") based on shift type:

| Shift | Sleep Hours (Applied)              |
|-------|------------------------------------|
| L     | 07:00 – 16:00 (Before & After)    |
| E     | 22:00 – 04:00 (night before only) |

**NEW**✨**!!!**: You can now adjust the Sleep filter hours! No longer bound to a default, you may now choose between 3 different presets or a custom one, catered to your own sleep schedule!

---

## ✨ How to Run It

1. 📦 Install dependencies:
   ```bash
   pip install streamlit pandas
   ```

2. ▶️ Launch the app:
   ```bash
   streamlit run shift_free_time_week_restructured.py
   ```

3. 🌐 A browser will open — choose how many people to compare and their shift codes. Done!

Or try it deployed at: [thankunxtagain.streamlit.app](https://thankunxtagain.streamlit.app)

---

## 📈 How It Works

- ⌚ Uses a predefined 10-Day repeating schedule (editable in the code)
- ⏳ Rotates shift weeks based on the selected letter (A-F, No longer C, RIP)
- 🛌 Applies realistic sleep hours so you're not "free" when you should be recovering
- 🔍 Compares everyone's time and finds the shared overlapping free time
- 🗓️ Outputs an easy-to-read, color-coded schedule

---

## 🎨 For You
Cause these shifts are not an excuse to lose contact with your trauma buds

Made with love, sleep deprivation & logic ♥️

And redone in one night, by me.

Special thanks to [Rafi](https://github.com/Rafizqi64) for the original work. Never thought someone would have to redo it again.

---

Want to suggest improvements or add new features? Pull requests are welcome on GitHub!
