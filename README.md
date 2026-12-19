# Anvil & Altar Radio — AA-2400

A zero-scroll, installable PWA (**180 live stations**, `STN 001`–`180`, 6 banks × 30 stations) built to look, feel, and behave like a dedicated matte-black handheld hardware receiver on iPhone, Android, and desktop.

## What's Inside
- **Exact Hardware Architecture:** Matte-black enclosure, header strip with inline Anvil emblem + signal/battery (`SYS / LINKS`), recessed smoked-glass amber-orange OLED screen (`LIVE`, `GUIDE`, `FAVORITES`, `SYS / LINKS` — zero scrolling anywhere), 3×2 beveled category banks with glowing LED pips, vertical knurled `SCAN / TUNE` thumbwheel, perfectly circular concentric rotary `STATION TUNER` dial with dead-center coral-orange broadcast button, wide `LIVE PLAY / PAUSE` bar, and footer speaker grille.
- **180 SiriusXM-Style Subgenre Stations (`STN 001–180`):**
  - `FAITH & SPIRIT` (`STN 001–030`) — Iron Pulpit, Reformed Radio, Desert Fathers, Scripture Lab, Quiet Hour, Morning Watch, and 24 more
  - `WARFARE & TRUTH` (`STN 031–060`) — Watchtower, Unseen Realm, The Anvil, The Crucible, Apologia Live, Old Paths, and 24 more
  - `GRIT & OUTDOORS` (`STN 061–090`) — Art of Manliness, Order of Man, Forge & Hearth, Bench & Bar, Field Craft, Golf (`No Laying Up`, `Chasing Scratch`, `Sweet Spot`, `Subpar`, `Fore Play`), Cars & Motorsport (`Past Gas`, `Smoking Tire`, `F1 Beyond the Grid`, `Dale Jr.`), Woodworking, Hunting, Archery, BBQ/Cooking, Business & Stewardship
  - `HISTORY & WORLD` (`STN 091–120`) — Battle Line, Dead Reckoning, Frontier Wire, The Chronicle, Statecraft, Hard Evidence, WW2, Rome, Byzantium, Cold War, SpyCraft, Space & Science
  - `TECH & GAMING` (`STN 121–150`) — Silicon Wire, The Circuit, Pixel Foundry, Retro Arcade, Code & Iron, Game Night, `Morning Somewhere`, `100% Eat`, `Red Web`, `MinnMax`, `Cane & Rinse`, `Frame Trap`, `Digital Foundry`, `Nextlander`, `Sacred Symbols`, Cybersecurity, Linux, Python
  - `NEWS & CRIME` (`STN 151–180`) — Wire Desk, The Briefing, Casefile Zero, Cold Record, Press Box, Late Shift, `Dateline`, `48 Hours`, `Crime Junkie`, `The Herd`, `Bill Simmons`, `Pat McAfee`, `Babylon Bee`, `Dry Bar Comedy`
- **Lock-Screen Controls (`navigator.mediaSession`):** Full `MediaMetadata` (Show, Episode, Station, inline 512×512 *Anvil & Altar* artwork) plus play/pause/prev/next track controls for AirPods, CarPlay, and lock screens.
- **Installable PWA:** Includes `manifest.json`, `icon-192.png`, `icon-512.png`, `apple-touch-icon.png`, and `black-translucent` status bar styling for Add to Home Screen.
- **Seamless Audio Resilience:** Shows `RECONNECTING...` inside the glass display and auto-advances to the next playable slot on CORS/404/timeout errors.
- **Persistent State:** Remembers favorites (`aa_radio_favs`), last tuned station (`aa_radio_station_idx`), volume, and audio SFX toggles via `localStorage`.

## Daily Automation
- `python3 scripts/build_schedule.py` fetches 178 deduplicated verified RSS feeds (stdlib only), filters off-mission episode titles, and outputs a lean 180-station `schedule.json` synced to `America/New_York`.
- GitHub Actions workflow `.github/workflows/update-schedule.yml` refreshes `schedule.json` daily.
