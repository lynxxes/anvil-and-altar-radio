# Anvil & Altar Radio — AA-2400

A zero-scroll, installable PWA (**37 live stations**, `STN 000`–`036`, flagship plus 6 banks × 6 stations) built to look, feel, and behave like a dedicated matte-black handheld hardware receiver on iPhone, Android, and desktop.

## What's Inside
- **Flagship:** `STN 000` — Anvil & Altar, broadcasting the flagship feed around the clock.
- **Exact Hardware Architecture:** Matte-black enclosure, header strip with inline Anvil emblem + signal/battery (`SYS / LINKS`), recessed smoked-glass amber-orange OLED screen (`LIVE`, `GUIDE`, `FAVORITES`, `SYS / LINKS` — zero scrolling anywhere), 3×2 beveled category banks with glowing LED pips, vertical knurled `SCAN / TUNE` thumbwheel, perfectly circular concentric rotary `STATION TUNER` dial with dead-center coral-orange broadcast button, wide `LIVE PLAY / PAUSE` bar, and footer speaker grille.
- **36 SiriusXM-Style Subgenre Stations (`STN 001–036`):**
  - `FAITH & SPIRIT` (`STN 001–006`) — Iron Pulpit, Reformed Desk, Scripture Lab, Church History, Quiet Hour, Kingdom Forum
  - `WARFARE & TRUTH` (`STN 007–012`) — Apologetics Line, Spiritual Forge, Cultural Watch, Men's Mandate, Sound Doctrine, Frontline Faith
  - `GRIT & OUTDOORS` (`STN 013–018`) — Iron & Grit, Timber & Steel, Fairway Radio, Torque & Track, Shop & Smoke, Build & Wealth
  - `HISTORY & WORLD` (`STN 019–024`) — Battle Line, Ancient Empires, American Story, Shadow & Wire, Deep Time, Orbital & Lab
  - `TECH & GAMING` (`STN 025–030`) — Silicon Wire, Retro Arcade, Core Gaming, Cyber Watch, Code & Craft, Tabletop & Lore
  - `NEWS & CRIME` (`STN 031–036`) — Wire Desk, Cold Case, Trial & File, Gridiron & Sports, Clean Stage, Culture Desk
- **Lock-Screen Controls (`navigator.mediaSession`):** Full `MediaMetadata` (Show, Episode, Station, inline 512×512 *Anvil & Altar* artwork) plus play/pause/prev/next track controls for AirPods, CarPlay, and lock screens.
- **Installable PWA:** Includes `manifest.json`, `icon-192.png`, `icon-512.png`, `apple-touch-icon.png`, and `black-translucent` status bar styling for Add to Home Screen.
- **Seamless Audio Resilience:** Shows `RECONNECTING...` inside the glass display and auto-advances to the next playable slot on CORS/404/timeout errors.
- **Persistent State:** Remembers favorites (`aa_radio_favs`), last tuned station (`aa_radio_station_idx`), volume, and audio SFX toggles via `localStorage`.

## Daily Automation
- `python3 scripts/build_schedule.py` fetches deduplicated verified RSS feeds (stdlib only), filters off-mission episode titles, and outputs a lean 37-station `schedule.json` synced to `America/New_York`.
- GitHub Actions workflow `.github/workflows/update-schedule.yml` refreshes `schedule.json` daily.
