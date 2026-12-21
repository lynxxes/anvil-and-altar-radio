#!/usr/bin/env python3
"""Build update-v20-staging: service worker, SEO bank/station pages, sitemap, robots.
Source of truth: schedule.json (38 stations). Nominative use only on SEO pages.
Run: python3 scripts/build_top_tier_dec20.py
"""
import html, json, re, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "update-v20-staging"
BASE = "https://aa2400.app"
DATE = "2026-12-20"

BANKS = [
    ("faith", "Faith & Spirit", "001–006", range(1, 7),
     "Expository preaching, Reformed theology, verse-by-verse Bible study, church history, devotionals and pastoral roundtable — scheduled like radio, already playing when you turn it on."),
    ("warfare", "Warfare & Truth", "007–012", range(7, 13),
     "Apologetics, spiritual warfare, worldview, biblical manhood and fatherhood, sound doctrine and bold cultural faith commentary."),
    ("grit", "Grit & Outdoors", "013–018", range(13, 19),
     "Leadership and discipline, hunting and fishing, golf, cars and motorsport, woodworking and BBQ, founders and finance."),
    ("history", "History & World", "019–024", range(19, 25),
     "World War II, ancient empires, the American story, Cold War espionage, deep-time civilizations, space and science."),
    ("tech-gaming", "Tech & Gaming", "025–031", range(25, 32),
     "Hardware and tech news, retro arcade, core gaming, cybersecurity, software and AI, tabletop lore — and STN 031 Rooster Teeth."),
    ("news-crime", "News & Crime", "032–037", range(32, 38),
     "Daily news briefings, true crime and cold cases, investigative files, sports, clean comedy and longform commentary."),
]

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

def esc(s):
    return html.escape(str(s), quote=True)

CSS = """
:root{color-scheme:dark}*{box-sizing:border-box}
body{margin:0;background:#141514;color:#e8e4d8;font-family:Inter,system-ui,sans-serif;line-height:1.55}
main{max-width:820px;margin:0 auto;padding:28px 20px 56px}
a{color:#f0a832}.kicker{font-family:ui-monospace,monospace;letter-spacing:.14em;color:#f0a832;font-size:13px}
h1{font-size:clamp(30px,6vw,48px);line-height:1.05;margin:10px 0}
.cta{display:inline-block;background:#f0a832;color:#141514;font-weight:800;padding:14px 22px;border-radius:10px;text-decoration:none;margin:18px 0}
.card{border:1px solid #33352f;border-radius:12px;padding:16px 18px;margin:12px 0;background:#1a1b1a}
ul{columns:2;column-gap:32px;padding-left:18px}@media(max-width:560px){ul{columns:1}}
.small{color:#a9a294;font-size:13px}img.hero{width:100%;height:auto;border-radius:12px;border:1px solid #33352f}
"""

def page(title, desc, canonical, body, jsonld):
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="website"><meta property="og:site_name" content="AA-2400 Radio by Anvil &amp; Altar">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}"><meta property="og:image" content="{BASE}/og-image.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico"><style>{CSS}</style>
<script type="application/ld+json">{json.dumps(jsonld)}</script></head>
<body><main>{body}
<p class="small">AA-2400 Radio by Anvil &amp; Altar is a free podcast radio built by Colin Schwager.
Station and show names are used only to describe what plays on the dial; all shows belong to their
owners and AA-2400 is not affiliated with or endorsed by them. No account needed.</p>
</main></body></html>
"""

def main():
    data = json.loads((ROOT / "schedule.json").read_text())
    stations = data["stations"]
    assert len(stations) == 38, len(stations)
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "banks").mkdir(parents=True)
    (OUT / "stations").mkdir(parents=True)

    urls = [(f"{BASE}/", "1.0")]
    bank_of = {}
    for bid, bname, rng, idxs, blurb in BANKS:
        for i in idxs:
            bank_of[i] = (bid, bname)

    # Station pages (all 38)
    station_links = {}
    for s in stations:
        num = str(s["num"]).zfill(3)
        name, tag = s["name"], s.get("tagline", "")
        shows = sorted({e.get("show", "") for e in s.get("episodes", []) if e.get("show")})
        path = f"stations/{num}-{slug(name)}/"
        station_links[num] = path
        canonical = f"{BASE}/{path}"
        urls.append((canonical, "0.7"))
        title = f"STN {num} {name} — AA-2400 Radio by Anvil & Altar"
        desc = f"Listen to STN {num} {name} ({tag}) on AA-2400: {len(shows)} shows scheduled like real radio, already playing, no account. Turn it on at aa2400.app."
        bank = bank_of.get(int(num))
        bank_html = (f'<p>Bank: <a href="/banks/{bank[0]}/">{esc(bank[1])}</a></p>' if bank
                     else "<p>Flagship home station of AA-2400 Radio by Anvil &amp; Altar.</p>")
        body = f"""
<p class="kicker">AA-2400 · STN {num} · {esc(s.get('bank',''))}</p>
<h1>STN {num}: {esc(name)}</h1>
<p>{esc(tag)}. One of 38 stations and 377 shows on AA-2400 Radio by Anvil &amp; Altar — scheduled like
real radio, fresh dial daily at 4 AM EST. No account, no algorithm homework: turn it on and
it is already playing.</p>
<a class="cta" href="{BASE}/?stn={num}&amp;ref=seo-stn{num}">▶ Play STN {num} now — free, no account</a>
{bank_html}
<div class="card"><h2>Shows on this station</h2>
<ul>{''.join(f'<li>{esc(x)}</li>' for x in shows)}</ul></div>
<p><a href="{BASE}/">Open the full 38-station dial</a> · <a href="/stations/">All stations</a></p>
"""
        jsonld = {"@context": "https://schema.org", "@type": "WebPage", "name": title,
                  "url": canonical, "description": desc,
                  "isPartOf": {"@type": "WebApplication", "name": "AA-2400 Radio by Anvil & Altar", "url": f"{BASE}/"}}
        d = OUT / path
        d.mkdir(parents=True)
        (d / "index.html").write_text(page(title, desc, canonical, body, jsonld))

    # Bank pages (6)
    for bid, bname, rng, idxs, blurb in BANKS:
        path = f"banks/{bid}/"
        canonical = f"{BASE}/{path}"
        urls.append((canonical, "0.8"))
        cards = ""
        for i in idxs:
            s = stations[i]
            num = str(s["num"]).zfill(3)
            cards += (f'<div class="card"><h2><a href="/{station_links[num]}">STN {num} {esc(s["name"])}</a></h2>'
                      f'<p>{esc(s.get("tagline",""))}</p>'
                      f'<p><a href="{BASE}/?stn={num}&amp;ref=seo-bank-{bid}">▶ Play STN {num}</a></p></div>')
        title = f"{bname} stations (STN {rng}) — AA-2400 Radio by Anvil & Altar"
        desc = f"{bname} on AA-2400, STN {rng}: {blurb} Free, no account, already playing."
        body = f"""
<p class="kicker">AA-2400 · BANK · STN {rng}</p><h1>{esc(bname)}</h1>
<p>{esc(blurb)}</p>
<img class="hero" src="/og-image.jpg" alt="AA-2400 Radio by Anvil &amp; Altar receiver" width="1200" height="630">
<a class="cta" href="{BASE}/?stn={rng[:3]}&amp;ref=seo-bank-{bid}">▶ Turn on the radio — free, no account</a>
{cards}
<p><a href="{BASE}/">Full dial</a> · <a href="/stations/">All 38 stations</a></p>
"""
        jsonld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": title,
                  "url": canonical, "description": desc}
        d = OUT / path
        d.mkdir(parents=True)
        (d / "index.html").write_text(page(title, desc, canonical, body, jsonld))

    # Stations index
    canonical = f"{BASE}/stations/"
    urls.append((canonical, "0.8"))
    items = "".join(
        f'<li><a href="/{station_links[str(s["num"]).zfill(3)]}">STN {str(s["num"]).zfill(3)} {esc(s["name"])}</a> — {esc(s.get("tagline",""))}</li>'
        for s in stations)
    bank_items = "".join(f'<li><a href="/banks/{b[0]}/">{esc(b[1])} (STN {b[2]})</a></li>' for b in BANKS)
    body = f"""
<p class="kicker">AA-2400 · 38 STATIONS · 377 SHOWS</p><h1>All 38 stations</h1>
<p>Six banks, one dial. Pick a station and it is already playing — no account.</p>
<a class="cta" href="{BASE}/?ref=seo-stations">▶ Turn on the radio</a>
<div class="card"><h2>Banks</h2><ul>{bank_items}</ul></div>
<div class="card"><h2>Stations 000–037</h2><ul>{items}</ul></div>
"""
    d = OUT / "stations"
    (d / "index.html").write_text(page(
        "All 38 stations — AA-2400 Radio by Anvil & Altar",
        "Every AA-2400 station, STN 000–037 across six banks: faith, warfare, grit, history, tech & gaming, news & crime. Free podcast radio, no account.",
        canonical, body,
        {"@context": "https://schema.org", "@type": "CollectionPage", "name": "AA-2400 stations", "url": canonical}))

    # sitemap + robots
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u, p in urls:
        sm.append(f"  <url><loc>{u}</loc><lastmod>{DATE}</lastmod><priority>{p}</priority></url>")
    sm.append("</urlset>")
    (OUT / "sitemap.xml").write_text("\n".join(sm) + "\n")
    (OUT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nDisallow: /stats.html\n\nSitemap: {BASE}/sitemap.xml\n")
    print(f"stations={len(stations)} urls={len(urls)} out={OUT}")

if __name__ == "__main__":
    main()
