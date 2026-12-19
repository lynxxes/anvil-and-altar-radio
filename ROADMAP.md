# Anvil & Altar Radio (AA-2400): 2027 Public Roadmap

**Forge the Spirit. Guard the Home.**

AA-2400 is a live, zero-scroll, pocket-instrument podcast radio. It runs on GitHub Pages as an installable PWA and turns vetted public RSS feeds into continuous 24-hour broadcasts synced to the wall clock (`America/New_York`).

This roadmap lays out what we are shipping in 2027 and what we refuse to build.

## Mission & Core Product Rule: The Anti-Choice-Paralysis Oath

Podcast apps turned listening into homework. You open a queue of 47 unplayed episodes, scroll for five minutes, pick nothing, and shut your phone.

AA-2400 breaks that habit. **There are no scrubbers, no backlog queues, and no algorithm feeds. Just turn the dial and listen.**

### Current Baseline (Heading into 2027)

- **Flagship Channel:** `STN 000 • ANVIL & ALTAR` broadcasting the flagship feed around the clock.
- **Station Directory:** 36 subgenre stations across 6 banks (`STN 001` to `STN 036`), plus the `STN 000` flagship: Faith & Spirit, Warfare & Truth, Grit & Outdoors, History & World, Tech & Gaming, and News & Crime.
- **Hardware & Screen Matrix:** 10x10 independent chassis and monochrome screen themes stored locally in-device, shipping with the `YEL-LCD` default display.
- **Daily Rotation:** Automated daily 4:00 AM ET RSS schedule rebuild via GitHub Actions using a zero-dependency Python stdlib script (`scripts/build_schedule.py`).

## 2027 Quarterly Roadmap

| **Quarter** | **Focus** | **Shipped Outcomes** |
| --- | --- | --- |
| **Q1 (Jan-Mar)** | Reliability & Daily Habit | GitHub Pages launch, 30-day RSS streak, feed pruning, PWA push, feedback loop |
| **Q2 (Apr-Jun)** | Radio Polish & Station Identity | Sleep timer, CarPlay/Bluetooth fixes, privacy-safe tuning telemetry, 10s station IDs |
| **Q3 (Jul-Sep)** | Community & Curation | Weekly themed takeovers, vetted "Suggest a Show" queue, single-episode bookmark export |
| **Q4 (Oct-Dec)** | Ecosystem & Scale | Native wrapper evaluation, Watchfire Map pings in `SYS`, 24-hour `STN 000` year-end marathon |

### Q1 (Jan-Mar 2027): Reliability & Daily Habit

Make the dial rock solid so listeners can trust it every morning.

- **Public GitHub Pages Launch:** Stabilize the production release at [lynxxes.github.io/anvil-and-altar-radio](https://lynxxes.github.io/anvil-and-altar-radio/).
- **30-Day Verified Daily RSS Refresh Streak:** Confirm 30 consecutive clean 4:00 AM ET automated schedule builds with zero manual intervention.
- **Dead & Slow Feed Pruning:** Audit every source URL across `STN 000` through `STN 036`. Cut broken, redirecting, or chronically slow feeds so station switches snap instantly.
- **Add-to-Home-Screen PWA Adoption Push:** Guide iPhone and Android listeners to install AA-2400 full-screen with crisp icons and standalone window behavior.
- **Community Feedback Loop:** Open a direct channel for listeners to report dead audio links, volume spikes, or display quirks on specific devices.

### Q2 (Apr-Jun 2027): Radio Polish & Station Identity

Tighten the hardware feel and give the receiver an unmistakable voice.

- **Sleep Timer:** Built-in shutoff timer inside the recessed glass display for late-night listening (15, 30, 60 minutes, or end of current show).
- **CarPlay, Bluetooth & MediaSession Refinements:** Harden lock-screen metadata, steering-wheel prev/next station stepping, and auto-resume behavior after calls or route changes.
- **Privacy-Safe Aggregate Tuning Telemetry:** Measure only anonymous, aggregate bank and station tuning counts to spot which channels pull listeners and which need sharper programming. Zero personal profiles. Zero tracking cookies.
- **Voiced** ***Anvil & Altar*** **Station ID Bumpers:** Produce short 10-second drops between shows on flagship rotation, pointing listeners straight to the [Watchfire Map](https://lynxxes.github.io/anvil-and-altar/fires/) and [*Iron & Ether*](https://a.co/d/032hqhOu).

### Q3 (Jul-Sep 2027): Community & Curation

Bring listeners into the rotation without handing the keys to chaos.

- **Weekly Themed Station Takeovers:** Dedicated broadcast blocks across the dial, including Sunday Classic Sermons, Friday Warfare Watch, and rotating deep-dive specials.
- **Lightweight "Suggest a Show" Intake Queue:** Simple submission path for listener recommendations. Every feed is manually reviewed against the *Anvil & Altar* content standard before it touches a station.
- **Single-Episode Bookmark Export:** One-tap export for the exact episode currently on air (share link or personal note) when a talk hits hard. No saved queues. No backlog sprawl.

### Q4 (Oct-Dec 2027): Ecosystem & Scale

Connect the radio to the wider *Anvil & Altar* network and close the year loud.

- **Thin iOS & Android Wrapper Evaluation:** Review listener retention and PWA friction. Decide whether wrapping AA-2400 in Capacitor or a lean native shell solves real background-audio or CarPlay gaps.
- **Subtle Watchfire Map Live Pings Inside `SYS`:** Surface quiet, non-intrusive status pings from the Watchfire Map inside the `SYS` panel so men see active beacons without leaving the receiver.
- **Flagship Year-End 24-Hour Marathon Broadcast:** A continuous 24-hour *Anvil & Altar* year-end broadcast event on `STN 000` closing out 2027 with the strongest messages, sermons, and conversations of the year.

## Non-Goals: What We Will Never Build

If a feature breaks the radio feel or compromises the standard, it stays off the board.

- **Accounts or Logins Required to Listen:** Open the radio and press play. No signup walls, no passwords, no onboarding funnels.
- **Episode Scrubbers or Skip Queues:** Live radio moves forward. If a segment is not for you, turn the dial to another station.
- **Algorithmic Recommendations:** No engagement loops, no "For You" feeds, no behavioral profiling.
- **Bloated Ad-Tech Trackers:** No retargeting pixels, no third-party data brokers, no pop-up banners choking the glass display.
- **Off-Mission or Blasphemous Feeds:** General-interest stations covering grit, history, tech, gaming, sports, and crime stay welcome. Anti-Christian, mocking, blasphemous, or off-mission feeds never make the dial.

## Links & How to Contribute / Follow

- **Live Radio:** [lynxxes.github.io/anvil-and-altar-radio](https://lynxxes.github.io/anvil-and-altar-radio/)
- **Anvil & Altar:** [lynxxes.github.io/anvil-and-altar](https://lynxxes.github.io/anvil-and-altar/)
- **Watchfire Map:** [lynxxes.github.io/anvil-and-altar/fires](https://lynxxes.github.io/anvil-and-altar/fires/)
- **Iron & Ether (Book):** [a.co/d/032hqhOu](https://a.co/d/032hqhOu)
- **Public Repository:** [github.com/lynxxes/anvil-and-altar-radio](https://github.com/lynxxes/anvil-and-altar-radio)

Found a dead stream, a busted layout, or a show that belongs on the dial? Open an issue or pull request in the GitHub repository.
