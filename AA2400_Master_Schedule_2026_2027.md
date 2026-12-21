# Anvil & Altar Radio (AA-2400) - Master Annual Programming Schedule (2026-2027)

Zero manual maintenance required. Every window below activates and expires automatically using `events.json` and built-in dynamic calendar rules (including movable holidays such as Easter, Memorial Day, and Thanksgiving). All stations remain strictly aligned with AA-2400 content standards.

## Dial Allocation Map

| Dial Slot | Role | Active Cadence | LCD / Guide Tag |
| --- | --- | --- | --- |
| `STN 000–037` | Core 38-station lineup (6 banks + flagship `STN 000`) | Year-round, 24/7 | Normal (`NEW` / `ARCHIVE`) |
| `STN 000, 007, 013, 019, 031, 032` | 6 Weekly Recurring Blocks | Automatic weekly ET windows | `[PRIME TIME]` / `[MARATHON]` / `[SPOTLIGHT]` |
| `STN 038` | Seasonal Tentpole Station (8 events/year) | Auto-activates during holiday window, retires automatically | `[EVENT]` |
| `STN 039` | Monthly Rotating Spotlight Station (12 themes/year) | Year-round, rotates automatically on the 1st of every month | `[SPOTLIGHT]` |

## Part 1: 8 Weekly Recurring Blocks (`weeklyBlocks`)

Every block activates automatically in Eastern Time (`America/New_York`), displays its badge on the LCD and `GUIDE`, rolls a quiet `#pulseTicker` heads-up 2 to 3 hours beforehand when Watchfires are quiet, and reverts automatically when the window ends.

| Day | Block Title | Air Window (ET) | Station | Bank | Badge | Ticker Starts (ET) |
| --- | --- | --- | --- | --- | --- | --- |
| **Monday** | **New Episode Drop** | `6:00 AM – 6:00 PM ET` | `STN 000` | Anvil & Altar | `[NEW EP]` | `6:00 AM ET` *(hands off to Mon Watch)* |
| **Thursday** | **New Episode Drop** | `6:00 AM – 4:00 PM ET` | `STN 000` | Anvil & Altar | `[NEW EP]` | `6:00 AM ET` *(hands off to War Room)* |
| **Monday** | **Monday Night Watch** | `9:00 PM – 11:00 PM ET` | `STN 031` | Rooster Teeth / Tech | `[PRIME TIME]` | `6:00 PM ET` |
| **Wednesday** | **Midweek Doctrine** | `8:00 PM – 10:00 PM ET` | `STN 007` | Warfare & Truth | `[SPOTLIGHT]` | `5:00 PM ET` |
| **Thursday** | **War Room Replay** | `7:00 PM – 10:00 PM ET` | `STN 019` | History & World | `[MARATHON]` | `4:00 PM ET` |
| **Friday** | **Friday Night Files** | `8:00 PM – 11:00 PM ET` | `STN 032` | News & Crime | `[MARATHON]` | `5:00 PM ET` |
| **Saturday** | **Saturday Shop Radio** | `10:00 AM – 1:00 PM ET` | `STN 013` | Grit & Outdoors | `[SPOTLIGHT]` | `8:00 AM ET` |
| **Sunday** | **Sunday First Watch** | `7:00 AM – 10:00 AM ET` | `STN 000` | Anvil & Altar / Faith & Spirit | `[PRIME TIME]` | `5:00 AM ET` |

## Part 2: 8 Seasonal Tentpole Stations (`STN 038`)

Collectible hardware Event Stamps unlock automatically in `localStorage` (`aa_event_stamps`, zero tracking) the first time a listener plays `STN 038` while that event is live.

| # | Event Station | Annual Rule | 2026-2027 Active Dates (ET) | Bumper Set (`./bumpers/seasonal/`) | Collectible Stamp Seal |
| --- | --- | --- | --- | --- | --- |
| 1 | **Christmas Watchfire** | Fixed: `Dec 18 – Dec 26` | **Dec 18 – Dec 26, 2026** *(Active now)* | `christmas/bumper_xmas_01..05.mp3` (5 files) | `CHRISTMAS WATCHFIRE` |
| 2 | **New Year's Reset** | Fixed: `Dec 29 – Jan 3` | **Dec 29, 2026 – Jan 3, 2027** | `new_years/bumper_ny_01..02.mp3` (2 files) | `NEW YEAR'S RESET` |
| 3 | **Holy Week & Easter** | Dynamic: `Palm Sunday – Easter Monday` | **Mar 21 – Mar 29, 2027** | `easter/bumper_easter_01..02.mp3` (2 files) | `HOLY WEEK & EASTER` |
| 4 | **Memorial Day Roll Call** | Dynamic: `Fri before Memorial Day – Tue after` | **May 28 – Jun 1, 2027** | `memorial_day/bumper_memorial_01..02.mp3` (2 files) | `MEMORIAL DAY ROLL CALL` |
| 5 | **July 4th Americana** | Fixed: `Jul 1 – Jul 6` | **Jul 1 – Jul 6, 2027** | `july_4th/bumper_july4_01..02.mp3` (2 files) | `JULY 4TH AMERICANA` |
| 6 | **Iron & Study** | Fixed: `Aug 25 – Sep 2` | **Aug 25 – Sep 2, 2027** | `iron_study/bumper_study_01..02.mp3` (2 files) | `IRON & STUDY` |
| 7 | **October Campfire** | Fixed: `Oct 20 – Nov 2` | **Oct 20 – Nov 2, 2027** | `october_campfire/bumper_oct_01..02.mp3` (2 files) | `OCTOBER CAMPFIRE` |
| 8 | **Thanksgiving Watch** | Dynamic: `Mon before Thanksgiving – Sun after` | **Nov 22 – Nov 28, 2027** | `thanksgiving/bumper_thanks_01..02.mp3` (2 files) | `THANKSGIVING WATCH` |

2028 movable dates (auto-computed in JS & Python):
- **Holy Week & Easter 2028:** Apr 9 – Apr 17, 2028
- **Memorial Day Roll Call 2028:** May 26 – May 30, 2028
- **Thanksgiving Watch 2028:** Nov 20 – Nov 26, 2028

## Part 3: 12 Monthly Rotating Spotlight Stations (`STN 039`)

Always active on `STN 039` (`91.9`), rotating automatically at `12:00 AM ET` on the 1st of each month with `[SPOTLIGHT]` displayed on the LCD and `GUIDE`.

| Month | Spotlight Name | Focus & Theme | Primary Source Stations |
| --- | --- | --- | --- |
| **Jan** | `IRON & HABIT` | Discipline, fitness, routines, fresh start | `012, 013, 014, 000` |
| **Feb** | `HOME & HEARTH` | Marriage, fatherhood, brotherhood | `013, 014, 005, 000` |
| **Mar** | `APOLOGETICS LAB` | Theology, defense of faith, deep Q&A | `006, 007, 008, 002` |
| **Apr** | `MAKERS & CRAFT` | Woodworking, building, tools, grit | `016, 017, 012, 015` |
| **May** | `VALOR & HISTORY` | Military history, battles, leadership | `018, 019, 020, 012` |
| **Jun** | `BACKCOUNTRY` | Outdoors, hunting, fishing, survival | `015, 016, 012, 020` |
| **Jul** | `FRONTIER & REPUBLIC` | Founding history, American classics | `018, 019, 020, 037` |
| **Aug** | `SIGNAL & TECH` | Tech, cybersecurity, deep work, gaming | `024, 025, 026, 031` |
| **Sep** | `LOCKER ROOM` | Sports talk, athletics, grit | `034, 035, 012, 014` |
| **Oct** | `LATE NIGHT LORE` | Mystery, true crime, unexplained history | `021, 022, 023, 018` |
| **Nov** | `STEWARDSHIP` | Gratitude, wisdom, classic literature, finance | `017, 005, 004, 013` |
| **Dec** | `WINTER WATCH` | Faith, tradition, quiet reflection, family | `000, 001, 004, 005` |

## Testing & Preview Query Parameters

For visual QA without waiting for a specific date or hour:
- `?preview_event=easter` (or `new_years`, `memorial_day`, `july_4th`, `iron_study`, `october_campfire`, `thanksgiving`, `christmas`)
- `?preview_date=2027-07-04` (previews full calendar state for that date)
- `?preview_date=2026-12-21T21:15:00-05:00` (Monday Night Watch on `STN 031`)
- `?preview_date=2026-12-23T20:15:00-05:00` (Midweek Doctrine on `STN 007`)
- `?preview_date=2026-12-24T19:30:00-05:00` (War Room Replay on `STN 019`)
- `?preview_date=2026-12-25T20:30:00-05:00` (Friday Night Files on `STN 032`)
- `?preview_date=2026-12-26T10:30:00-05:00` (Saturday Shop Radio on `STN 013`)
- `?preview_date=2026-12-27T07:30:00-05:00` (Sunday First Watch on `STN 000`)
- `?preview_stamp=christmas` (opens the Event Stamp popup card directly)

*Designed for Anvil & Altar Radio (AA-2400).*
