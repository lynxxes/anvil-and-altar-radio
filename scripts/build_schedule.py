#!/usr/bin/env python3
"""
Anvil & Altar Radio (AA-2400) — Daily 180-Station 24-Hour Schedule Builder.
Python stdlib only. Deduplicates RSS fetches across 180 SiriusXM-style subgenre
stations (6 banks × 30 stations = STN 001–180), filters off-mission episode
titles, and writes a lean, fast schedule.json for GitHub Pages.
"""

from __future__ import annotations

import concurrent.futures
import datetime as dt
import email.utils
import html
import http.client
import json
import os
import random
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

USER_AGENT = (
    "Mozilla/5.0 (compatible; Google-Agent; "
    "+https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)"
)
SECONDS_PER_DAY = 86400

FLAGSHIP_SHOW_NAME = "Anvil & Altar Podcast"
FLAGSHIP_RSS_URL = "https://anchor.fm/s/11b19c0dc/podcast/rss"

NEW_WINDOW_DAYS = 14
MAX_SLOTS_PER_STATION = 10  # Keep schedule.json lean & fast on mobile

BLOCKED_TITLE_PATTERNS = re.compile(
    r"\b(lgbtq?\+?|pride month|drag queen|transgender ideology|queer theory|"
    r"blasphem\w*|mocking god|mocking jesus|anti-christian|deconstruction of faith)\b",
    flags=re.IGNORECASE,
)

# ─── Verified Public RSS Feed Catalog (fetched once per URL!) ───────────────
FEEDS: dict[str, tuple[str, str]] = {
    # Faith & Spirit
    "tfl": ("Truth For Life", "https://www.sermonaudio.com/rss_source.rss?sourceid=truthforlife&filter=mp3&sortby=date"),
    "gty": ("Grace to You Radio", "https://ca.gty.org/feeds/RadioPodcast.xml"),
    "rym": ("Renewing Your Mind", "https://renewingyourmind.ligonier.org/rss"),
    "whi": ("White Horse Inn", "https://rss.libsyn.com/shows/18223/destinations/11642.xml"),
    "theocast": ("Theocast", "https://feeds.castos.com/o385k"),
    "5minch": ("5 Minutes in Church History", "https://rss.libsyn.com/shows/116817/destinations/668749.xml"),
    "chhist": ("Church History Podcasts", "https://onhech.podomatic.com/rss2.xml"),
    "bibleproj": ("BibleProject", "https://feeds.simplecast.com/3NVmUWZO"),
    "knowingf": ("Knowing Faith", "https://feeds.simplecast.com/V2lHo6VQ"),
    "tmbh": ("Ten Minute Bible Hour", "https://rss.buzzsprout.com/2544823.rss"),
    "spurgeon": ("Morning & Evening (Spurgeon)", "https://feeds.megaphone.fm/morningandevening"),
    "ferguson": ("Things Unseen (Sinclair Ferguson)", "https://rss.libsyn.com/shows/449418/destinations/3771729.xml"),
    "revived": ("Revived Thoughts", "https://feeds.redcircle.com/ce26e760-4876-41a4-b2f9-f4eac8fea3b8"),
    "tozer": ("A. W. Tozer Classics", "https://www.oneplace.com/ministries/a-w-tozer/subscribe/podcast.xml"),
    "bema": ("The BEMA Podcast", "https://feeds.fireside.fm/bema/rss"),
    "lighttruth": ("Light + Truth (John Piper)", "https://feed.desiringgod.org/light-and-truth.rss"),
    "crossway": ("The Crossway Podcast", "https://feeds.megaphone.fm/CXW4883631318"),
    "credo": ("Credo Podcast", "https://feedpress.me/credopodcast"),
    "theopolis": ("The Theopolis Podcast", "https://feeds.soundcloud.com/users/soundcloud:users:249448602/sounds.rss"),
    "chalmanac": ("Christian History Almanac", "https://rss.libsyn.com/shows/176333/destinations/1192955.xml"),
    "justthink": ("Just Thinking Podcast", "https://anchor.fm/s/3463c2f0/podcast/rss"),
    "remnant": ("The Remnant Radio", "https://rss.buzzsprout.com/181805.rss"),
    "simplyput": ("Simply Put (Ligonier)", "https://simplyput.ligonier.org/rss"),
    # Warfare & Apologetics
    "str": ("Stand to Reason Weekly", "https://feed.podbean.com/strweekly/feed.xml"),
    "turek": ("I Don't Have Enough Faith", "https://feeds.blubrry.com/feeds/cross_examined.xml"),
    "nakedbible": ("The Naked Bible Podcast", "https://nakedbiblepodcast.com/feed/podcast/"),
    "haunted": ("Haunted Cosmos", "https://rss.buzzsprout.com/2148550.rss"),
    "mortspin": ("Mortification of Spin", "https://feed.podbean.com/mortificationofspin/feed.xml"),
    "childers": ("Alisa Childers Podcast", "https://feeds.blubrry.com/feeds/the_alisa_childers.xml"),
    "apj": ("Ask Pastor John", "https://feed.desiringgod.org/ask-pastor-john.rss"),
    "corechr": ("Core Christianity", "https://rss.libsyn.com/shows/128583/destinations/775501.xml"),
    "asklig": ("Ask Ligonier", "https://rss.libsyn.com/shows/236021/destinations/1750889.xml"),
    "aomin": ("Alpha & Omega Ministries", "https://www.sermonaudio.com/rss_source.rss?sourceid=aominorg&filter=mp3&sortby=date"),
    "mcdowell": ("The Sean McDowell Show", "https://www.omnycontent.com/d/playlist/5e27a451-e6e6-4c51-aa03-a7370003783c/4eec2052-b6ad-4161-a40c-b2d0012504b6/13717803-beb3-48b0-a47e-b2d001250a33/podcast.rss"),
    "heidel": ("Heidelcast", "https://rss.libsyn.com/shows/453918/destinations/3816885.xml"),
    # Manliness, Grit, Outdoors, Hobbies, Golf, Cars
    "aom": ("The Art of Manliness", "https://rss.art19.com/the-art-of-manliness"),
    "oom": ("Order of Man", "https://rss.libsyn.com/shows/65536/destinations/261453.xml"),
    "stronger": ("Stronger Man Nation", "https://rss.buzzsprout.com/1896310.rss"),
    "dadtired": ("Dad Tired", "https://feeds.transistor.fm/dad-tired"),
    "fierce": ("Fierce Marriage", "https://feeds.blubrry.com/feeds/fiercemarriage.xml"),
    "jocko": ("Jocko Podcast", "https://feeds.redcircle.com/64a89f88-a245-4098-8d8d-496325ec4f74"),
    "shawnryan": ("The Shawn Ryan Show", "https://rss.pdrl.fm/ac69ac/feeds.megaphone.fm/WWO7410387571"),
    "barbell": ("Barbell Medicine", "https://feeds.redcircle.com/0cc66fc4-ccb8-4c60-8cc6-7367e52c4159"),
    "startstr": ("Starting Strength Radio", "https://feeds.feedburner.com/StartingStrengthRadio"),
    "attia": ("The Peter Attia Drive", "https://rss.libsyn.com/shows/121729/destinations/713489.xml"),
    "richroll": ("The Rich Roll Podcast", "https://feeds.megaphone.fm/the-rich-roll-podcast"),
    "meateater": ("The MeatEater Podcast", "https://www.omnycontent.com/d/playlist/e73c998e-6e60-432f-8610-ae210140c5b1/63aba8bc-2dc8-4f89-807a-ae280065a7cd/3892b9a1-a960-4f9e-bee7-ae280065a7db/podcast.rss"),
    "wiredhunt": ("Wired To Hunt", "https://www.omnycontent.com/d/playlist/e73c998e-6e60-432f-8610-ae210140c5b1/fc712b63-a21e-49e9-a45b-ae280065a8f9/117dc6ca-56a3-4b9e-932e-ae280065a907/podcast.rss"),
    "huntpub": ("The Hunting Public", "https://thehuntingpublic.podbean.com/feed.xml"),
    "nockon": ("Nock On Archery", "https://feed.podbean.com/nockon/feed.xml"),
    "eastman": ("Eastmans' Elevated", "https://feeds.soundcloud.com/users/soundcloud:users:250497998/sounds.rss"),
    "gearjunkie": ("GearJunkie Podcast", "https://gearjunkie.com/podcast/feed"),
    "woodshop": ("Shop Talk Live", "https://rss.libsyn.com/shows/39488/destinations/113998.xml"),
    "woodtalk": ("Wood Talk", "https://feeds.acast.com/public/shows/65a70f971a69290016a72737"),
    "craftsman": ("Modern Craftsman", "https://rss.libsyn.com/shows/97302/destinations/503482.xml"),
    "bbq": ("The BBQ Central Show", "https://feeds.blubrry.com/feeds/bbqcentral.xml"),
    "milkst": ("Milk Street Radio", "https://rss.pdrl.fm/864d83/publicfeeds.net/f/9135/feed-rss.xml"),
    "sporkful": ("The Sporkful", "https://feeds.simplecast.com/n91GPFY5"),
    "davechang": ("The Dave Chang Show", "https://feeds.megaphone.fm/the-dave-chang-show"),
    "founders": ("Founders", "https://feeds.megaphone.fm/DSLLC6297708582"),
    "kp": ("The Knowledge Project", "https://feeds.megaphone.fm/FSMI7575968096"),
    "hibt": ("How I Built This", "https://feeds.megaphone.fm/VMP2035168248"),
    "ramsey": ("The Ramsey Show", "https://feeds.megaphone.fm/RM4031649020"),
    "moneyguy": ("Money Guy Show", "https://feeds.megaphone.fm/moneyguyshow"),
    "choosefi": ("ChooseFI", "https://feeds.choosefi.com/rss/choosefi-podcast"),
    "nlu": ("No Laying Up", "https://feeds.megaphone.fm/nolayingup"),
    "chasing": ("Chasing Scratch", "https://rss.libsyn.com/shows/173837/destinations/1170980.xml"),
    "sweetspot": ("The Sweet Spot", "https://feeds.megaphone.fm/BLU3125919456"),
    "subpar": ("Subpar Golf", "https://rss.podscribe.ai/p/https://anchor.fm/s/ffab4ff0/podcast/rss"),
    "goodgood": ("Good Good Podcast", "https://anchor.fm/s/10ba065d4/podcast/rss"),
    "foreplay": ("Fore Play", "https://mcsorleys.barstoolsports.com/feed/fore-play"),
    "pastgas": ("Past Gas", "https://audioboom.com/channels/5166135.rss"),
    "smokingtire": ("The Smoking Tire", "https://feeds.simplecast.com/c2RzTGta"),
    "f1grid": ("F1 Beyond The Grid", "https://audioboom.com/channels/4964339.rss"),
    "missedapex": ("Missed Apex F1", "https://feeds.acast.com/public/shows/a2cf0237-be94-4c93-9a8e-06f91d039374"),
    "dinner": ("Dinner with Racers", "https://www.dinnerwithracers.com/?feed=podcast"),
    "dalejr": ("The Dale Jr. Download", "https://feeds.simplecast.com/xHwJAwNo"),
    "carstuff": ("CarStuff", "https://www.omnycontent.com/d/playlist/e73c998e-6e60-432f-8610-ae210140c5b1/8790a184-0891-4273-aab8-ae32006cd89d/a51fedf0-9e82-4beb-b73a-ae32006cd8ac/podcast.rss"),
    # History & World & Science
    "dancarlin": ("Hardcore History", "https://feeds.feedburner.com/dancarlin/history?format=xml"),
    "ww2ray": ("History of WWII", "https://rss.pdrl.fm/eb4bb2/feeds.megaphone.fm/history-of-world-war-ii"),
    "wehaveways": ("WW2: We Have Ways", "https://feeds.megaphone.fm/GLT8434431415"),
    "wotr": ("War on the Rocks", "https://rss.libsyn.com/shows/70702/destinations/298196.xml"),
    "resthist": ("The Rest Is History", "https://feeds.megaphone.fm/GLT4787413333"),
    "fallciv": ("Fall of Civilizations", "https://anchor.fm/s/101adcf44/podcast/rss"),
    "aht": ("American History Tellers", "https://rss.art19.com/american-history-tellers"),
    "htds": ("History That Doesn't Suck", "https://rss.amperwave.net/v2/feed/audacynetwork/e69da14a26973f1dc761432876205254"),
    "civilwar": ("Battles of the Civil War", "https://www.spreaker.com/show/5359135/episodes/feed"),
    "dictators": ("Real Dictators", "https://feeds.megaphone.fm/NSR6187882468"),
    "tides": ("Tides of History", "https://rss.art19.com/tides-of-history"),
    "rome": ("The History of Rome", "https://rss.libsyn.com/shows/17332/destinations/5627.xml"),
    "byzantium": ("History of Byzantium", "https://feeds.acast.com/public/shows/b53d3462-8bc8-46b5-875c-99d8b173ed52"),
    "japan": ("History of Japan", "https://rss.libsyn.com/shows/43266/destinations/135800.xml"),
    "pirate": ("Pirate History Podcast", "https://feeds.megaphone.fm/ADV7112872520"),
    "maritime": ("Maritime History Podcast", "https://feeds.castos.com/zp91v"),
    "coldwar": ("The Cold War", "https://feeds.megaphone.fm/BVDWV1828240207"),
    "eastern": ("The Eastern Border", "https://feeds.acast.com/public/shows/cfd8aed5-6d63-4b2f-b325-46e4b5665583"),
    "lawfare": ("The Lawfare Podcast", "https://feeds.acast.com/public/shows/60518a52f69aa815d2dba41c"),
    "spycast": ("SpyCast", "https://feeds.megaphone.fm/spycast"),
    "classified": ("The Rest Is Classified", "https://feeds.megaphone.fm/therestisclassified"),
    "inourtime": ("In Our Time", "https://podcasts.files.bbci.co.uk/b006qykl.rss"),
    "oddlots": ("Odd Lots", "https://www.omnycontent.com/d/playlist/e73c998e-6e60-432f-8610-ae210140c5b1/8a94442e-5a74-4fa2-8b8d-ae27003a8d6b/982f5071-765c-403d-969d-ae27003a8d83/podcast.rss"),
    "planetm": ("Planet Money", "https://feeds.npr.org/510289/podcast.xml"),
    "restmoney": ("The Rest Is Money", "https://feeds.megaphone.fm/therestismoney"),
    "lex": ("Lex Fridman Podcast", "https://lexfridman.com/feed/podcast/"),
    "astro": ("Astronomy Cast", "https://rss.libsyn.com/shows/18112/destinations/11189.xml"),
    "startalk": ("StarTalk Radio", "https://feeds.simplecast.com/4T39_jAj"),
    "spacetime": ("SpaceTime with Stuart Gary", "https://www.spreaker.com/show/2458531/episodes/feed"),
    "planetary": ("Planetary Radio", "https://www.omnycontent.com/d/playlist/d95da206-8ee8-4ba5-ba8d-ad1200b4e5a4/cf13d5f5-6040-458d-ab5a-ad200189747d/b75c9f7f-4a63-438e-b506-ad2001897499/podcast.rss"),
    # Tech, Security, Gaming & Rooster Teeth Alumni
    "waveform": ("Waveform: MKBHD", "https://feeds.megaphone.fm/STU4418364045"),
    "vergecast": ("The Vergecast", "https://feeds.megaphone.fm/vergecast"),
    "atp": ("Accidental Tech Podcast", "https://cdn.atp.fm/rss/public?wtvryzdm"),
    "hardfork": ("Hard Fork", "https://feeds.simplecast.com/6HKOhNgS"),
    "darknet": ("Darknet Diaries", "https://podcast.darknetdiaries.com"),
    "malicious": ("Malicious Life", "https://feeds.redcircle.com/597cfd00-b29a-49c6-9622-03c8decfc35f"),
    "smashing": ("Smashing Security", "https://feeds.redcircle.com/c478d684-038f-4b13-8507-bc32af486a2c"),
    "linuxunp": ("LINUX Unplugged", "https://feeds.jupiterbroadcasting.com/lup"),
    "talkpy": ("Talk Python To Me", "https://talkpython.fm/episodes/rss"),
    "corec": ("CoRecursive", "https://rss.libsyn.com/shows/112428/destinations/628353.xml"),
    "changelog": ("The Changelog", "https://changelog.com/podcast/feed"),
    "sed": ("Software Engineering Daily", "https://softwareengineeringdaily.com/feed/podcast/"),
    "syntax": ("Syntax", "https://feeds.megaphone.fm/FSI1483080183"),
    "amphour": ("The Amp Hour", "https://theamphour.com/feed/podcast"),
    "engcom": ("Engineering Commons", "https://feeds.feedburner.com/TheEngineeringCommonsPodcast"),
    "99pi": ("99% Invisible", "https://feeds.simplecast.com/BqbsxVfO"),
    "skeptoid": ("Skeptoid", "https://rss.pdrl.fm/273feb/feed.skeptoid.com"),
    "gamescoop": ("Game Scoop!", "https://feeds.megaphone.fm/gamescoop"),
    "kfgd": ("Kinda Funny Games Daily", "https://feeds.megaphone.fm/kindafunnygamesdaily"),
    "retronauts": ("Retronauts", "https://audioboom.com/channels/5081747.rss"),
    "retrohour": ("The Retro Hour", "https://audioboom.com/channels/4970769.rss"),
    "nvc": ("Nintendo Voice Chat", "https://feeds.megaphone.fm/nvc"),
    "sacred": ("Sacred Symbols", "https://feeds.megaphone.fm/STU5682506591"),
    "bgg": ("BoardGameGeek Podcast", "https://rss.buzzsprout.com/2049411.rss"),
    "minnmax": ("The MinnMax Show", "https://pinecast.com/feed/the-minnmax-show"),
    "canerin": ("Cane and Rinse", "https://caneandrinse.com/feed/podcast/"),
    "frametrap": ("Frame Trap", "https://anchor.fm/s/fd2c3ff0/podcast/rss"),
    "dfdirect": ("Digital Foundry Direct", "https://feeds.acast.com/public/shows/69f9a6533a143563edc22e7f"),
    "nextland": ("The Nextlander Podcast", "https://audioboom.com/channels/5116059.rss"),
    "gerstmann": ("Jeff Gerstmann Show", "https://feeds.megaphone.fm/QCD5913450294"),
    "rpgfan": ("RPGFan Random Encounter", "https://feeds.transistor.fm/rpgfan-random-encounter"),
    "vghh": ("Video Game History Hour", "https://anchor.fm/s/370d6ccc/podcast/rss"),
    "morningsw": ("Morning Somewhere", "https://anchor.fm/s/fd4a2e70/podcast/rss"),
    "eat100": ("100% Eat", "https://feeds.megaphone.fm/facejam"),
    "redweb": ("Red Web", "https://feeds.megaphone.fm/redweb"),
    # News, Crime, Sports & Comedy
    "reuters": ("Reuters World News", "https://feeds.megaphone.fm/reutersworldnews"),
    "mwire": ("Morning Wire", "https://rss.pdrl.fm/3f8a3d/feeds.megaphone.fm/BVDWV8747925072"),
    "briefing": ("The Briefing", "https://albertmohler.com/category/the-briefing/feed/"),
    "worldeii": ("The World & Everything In It", "https://feeds.blubrry.com/feeds/the_world_and_everything_in_it.xml"),
    "bongino": ("The Dan Bongino Show", "https://feeds.megaphone.fm/WWO3519750118"),
    "walsh": ("The Matt Walsh Show", "https://rss.pdrl.fm/1fc256/feeds.megaphone.fm/BVDWV7762869899"),
    "knowles": ("The Michael Knowles Show", "https://rss.pdrl.fm/34758b/feeds.megaphone.fm/BVDWV5810064903"),
    "restpol": ("The Rest Is Politics", "https://feeds.megaphone.fm/GLT9190936013"),
    "casefile": ("Casefile True Crime", "https://feeds.acast.com/public/shows/679acff465f74095106abfaa"),
    "criminal": ("Criminal", "https://feeds.megaphone.fm/VMP7924981569"),
    "coldcase": ("Cold Case Files", "https://rss.pdrl.fm/ae0c22/rss.art19.com/cold-case-files"),
    "prosec": ("The Prosecutors", "https://rss.art19.com/the-prosecutors"),
    "amcrim": ("American Criminal", "https://rss.art19.com/american-criminal"),
    "dateline": ("Dateline NBC", "https://podcastfeeds.nbcnews.com/HL4TzgYC"),
    "h48": ("48 Hours", "https://rss.amperwave.net/v2/feed/audacynetwork/496099a4061493caac75b71a6c26b8fb"),
    "genwhy": ("Generation Why", "https://rss.art19.com/generation-why-podcast"),
    "cjunkie": ("Crime Junkie", "https://feeds.simplecast.com/qm_9xx0g"),
    "dnaid": ("DNA: ID", "https://feeds.simplecast.com/39pxF87z"),
    "wicked": ("Wicked Words", "https://www.omnycontent.com/d/playlist/e73c998e-6e60-432f-8610-ae210140c5b1/fdf29e64-8856-472d-b2cd-b24c011a225c/d35298b0-c12a-44ed-956a-b24c011a22e0/podcast.rss"),
    "danp": ("The Dan Patrick Show", "https://www.omnycontent.com/d/playlist/e73c998e-6e60-432f-8610-ae210140c5b1/2c906e2b-2518-466c-a457-ae320005bafb/4818243e-950b-4fc4-8a22-ae320005bb09/podcast.rss"),
    "riche": ("The Rich Eisen Show", "https://feeds.megaphone.fm/WWO9698947413"),
    "herd": ("The Herd", "https://www.omnycontent.com/d/playlist/e73c998e-6e60-432f-8610-ae210140c5b1/1508ddb2-0c9a-42f6-aafe-ae3300346aa9/bf391792-153e-41b3-9d3d-ae3300346ad8/podcast.rss"),
    "bsimmons": ("The Bill Simmons Podcast", "https://feeds.megaphone.fm/the-bill-simmons-podcast"),
    "lowepost": ("The Lowe Post", "https://feeds.megaphone.fm/ESP3625084333"),
    "athletic": ("The Athletic Football Show", "https://feeds.acast.com/public/shows/681cc905bdc60241406b737f"),
    "atnfl": ("Around the NFL", "https://www.omnycontent.com/d/playlist/eea6f6e8-242e-442d-826d-a59b004c5ec9/d9104cfb-83ab-401f-a1b4-b15b0127d5a8/d948d95a-dfae-4489-abe8-b15b012a1dd5/podcast.rss"),
    "mcafee": ("The Pat McAfee Show", "https://feeds.megaphone.fm/ESP7297553965"),
    "fantfb": ("Fantasy Footballers", "https://feeds.simplecast.com/sw7PGWfw"),
    "babbee": ("The Babylon Bee", "https://rss.libsyn.com/shows/186422/destinations/1283171.xml"),
    "drybar": ("The Dry Bar Comedy Podcast", "https://media.rss.com/drybarcomedypodcast/feed.xml"),
    "sitdown": ("Sunday Sitdown", "https://podcastfeeds.nbcnews.com/hPbHkaRH"),
    "earbisc": ("Ear Biscuits", "https://rss.amperwave.net/v2/feed/audacynetwork/ear-biscuits"),
    "heavyw": ("Heavyweight", "https://www.omnycontent.com/d/playlist/e73c998e-6e60-432f-8610-ae210140c5b1/afbd76b8-eff2-442a-b938-b28e0126edad/d08826cd-f888-4cd3-b700-b28e0126edbb/podcast.rss"),
    "harbinger": ("The Jordan Harbinger Show", "https://rss.introcast.io:443/1344999619/www.podcastone.com/podcast?categoryID2=1237"),
    "tal": ("This American Life", "https://www.thisamericanlife.org/podcast/rss.xml"),
}

# ─── 180 SiriusXM-Style Subgenre Stations (6 Banks × 30 Stations) ────────────
# Tuple: (name, shortName, tagline, [feed_keys], slice_mode)
BANKS_DEF: list[tuple[str, str, list[tuple[str, str, str, list[str], str]]]] = [
    # BANK 1: FAITH & SPIRIT (STN 001–030)
    ("faith", "FAITH & SPIRIT", [
        ("Iron Pulpit", "PULPT", "Hard-hitting expository sermons", ["tfl", "gty"], "mix"),
        ("Reformed Radio", "REFMD", "Doctrine & systematic theology", ["rym", "whi"], "mix"),
        ("Desert Fathers", "PATRS", "Church history & patristics", ["5minch", "chhist"], "mix"),
        ("Scripture Lab", "SCRPT", "Verse-by-verse Bible study", ["bibleproj", "knowingf"], "mix"),
        ("Quiet Hour", "QUIET", "Devotional & morning prayer", ["spurgeon", "ferguson"], "mix"),
        ("Morning Watch", "WATCH", "Classic sermon archives", ["revived", "tozer"], "mix"),
        ("Gospel Foundry", "GOSPL", "Exposition from Truth For Life", ["tfl"], "new"),
        ("Grace Dispatch", "GRACE", "Classic John MacArthur preaching", ["gty"], "arch"),
        ("Covenant Desk", "COVN", "Confessional theology talk", ["theocast", "credo"], "mix"),
        ("Light & Truth", "LIGHT", "John Piper sermon classics", ["lighttruth"], "mix"),
        ("BEMA Walk", "BEMA", "Ancient context Bible study", ["bema"], "mix"),
        ("Theopolis Wire", "THEOP", "Biblical typology & liturgy", ["theopolis"], "mix"),
        ("Crossway Study", "CRSWY", "Authors, doctrine & Christian life", ["crossway"], "mix"),
        ("Just Thinking", "JTHNK", "Deep theological clarity", ["justthink"], "mix"),
        ("Remnant Hour", "REMNT", "Historic Christian practice", ["remnant"], "mix"),
        ("Almanac Faith", "ALMN", "Daily church history moments", ["chalmanac"], "mix"),
        ("Simply Put", "SIMPL", "Bite-sized theological truths", ["simplyput"], "mix"),
        ("Ten Min Bible", "TMBH", "Fast verse-by-verse deep dives", ["tmbh"], "mix"),
        ("Ligonier Prime", "LIGNR", "Renewing Your Mind archive", ["rym"], "arch"),
        ("White Horse", "WHITE", "Reformation heritage roundtable", ["whi"], "new"),
        ("Spurgeon AM/PM", "SPURG", "Morning & evening devotions", ["spurgeon"], "arch"),
        ("Sinclair Daily", "SINCL", "Quiet pastoral wisdom", ["ferguson"], "new"),
        ("Revived Voices", "REVVD", "Historic sermons reborn", ["revived"], "arch"),
        ("Tozer Vault", "TOZER", "A. W. Tozer timeless fire", ["tozer"], "arch"),
        ("Knowing Faith", "KNOWF", "Scripture literacy & doctrine", ["knowingf"], "new"),
        ("BibleProject", "BPROJ", "Biblical themes & story arcs", ["bibleproj"], "arch"),
        ("Credo Corner", "CREDO", "Trinitarian & classical theology", ["credo"], "new"),
        ("Pulpit Classics", "PULTC", "All-time expository hours", ["tfl", "lighttruth"], "arch"),
        ("Evening Vespers", "VESPR", "Calm evening devotional audio", ["spurgeon", "ferguson"], "mix"),
        ("Saints & Reform", "SAINT", "Heroes of church history", ["5minch", "chalmanac"], "mix"),
    ]),
    # BANK 2: WARFARE & TRUTH (STN 031–060)
    ("warfare", "WARFARE & TRUTH", [
        ("Watchtower", "WTCHR", "Apologetics & skepticism", ["turek", "str"], "mix"),
        ("Unseen Realm", "REALM", "Spiritual warfare & worldview", ["nakedbible", "haunted"], "mix"),
        ("The Anvil", "ANVIL", "Cultural critique & discernment", ["mortspin", "childers"], "mix"),
        ("The Crucible", "CRUCL", "Hard questions & ethics", ["apj", "corechr"], "mix"),
        ("Apologia Live", "APOLG", "Debates & defense of the faith", ["aomin", "mcdowell"], "mix"),
        ("Old Paths", "PATHS", "Orthodox confessions & classics", ["heidel", "simplyput"], "mix"),
        ("Cross Examined", "XEXAM", "Frank Turek Q&A defense", ["turek"], "new"),
        ("Stand Reason", "STRWK", "Tactics for faithful engagement", ["str"], "mix"),
        ("Naked Bible", "NBIBL", "Scholarly unseen-realm study", ["nakedbible"], "arch"),
        ("Haunted Cosmos", "HCSMS", "Biblical worldview on the unseen", ["haunted"], "mix"),
        ("Mortify Spin", "MSPIN", "Culture & church discernment", ["mortspin"], "arch"),
        ("Alisa Live", "ALISA", "Discernment & apologetics", ["childers"], "new"),
        ("Ask John", "ASKJP", "Pastor John hard ethics Q&A", ["apj"], "new"),
        ("Core Answers", "COREA", "Direct listener Bible Q&A", ["corechr"], "mix"),
        ("Ask Ligonier", "ASKLG", "Instant theology questions", ["asklig"], "mix"),
        ("Dividing Line", "DVLIN", "James White apologetics archive", ["aomin"], "arch"),
        ("McDowell Desk", "MCDWL", "Worldview & evidence talks", ["mcdowell"], "new"),
        ("Heidelcast", "HEIDL", "Confessional Reformed defense", ["heidel"], "mix"),
        ("Iron Defense", "IRNDF", "Evidence for the resurrection", ["turek", "mcdowell"], "arch"),
        ("Discernment", "DISCR", "Testing modern ideas", ["childers", "mortspin"], "arch"),
        ("Spiritual Ops", "SPOPS", "Principalities & armor of God", ["nakedbible", "haunted"], "new"),
        ("Worldview AM", "WVAM", "Morning cultural analysis", ["briefing", "childers"], "mix"),
        ("Truth Line", "TRTHL", "Q&A vault for tough doubts", ["apj", "asklig"], "arch"),
        ("Confession", "CONFN", "Creeds, councils & orthodoxy", ["heidel", "credo"], "arch"),
        ("First Things", "FIRST", "Foundational Christian truth", ["justthink", "corechr"], "mix"),
        ("Watchman Brief", "WMBRF", "Daily discernment briefing", ["briefing", "worldeii"], "new"),
        ("Apologetics 101", "AP101", "Clear answers for skeptics", ["str", "turek"], "arch"),
        ("Logos Logic", "LOGOS", "Reason, logic & Scripture", ["aomin", "asklig"], "new"),
        ("Remnant Truth", "REMTR", "Bold historic conviction", ["remnant", "theopolis"], "mix"),
        ("Hammer & Truth", "HAMMR", "No-compromise theology talk", ["theocast", "mortspin"], "mix"),
    ]),
    # BANK 3: MANLINESS, OUTDOORS, GOLF & CARS (STN 061–090)
    ("grit", "GRIT & OUTDOORS", [
        ("Art of Manliness", "AOMAN", "Virtue, craft & classic manhood", ["aom"], "mix"),
        ("Order of Man", "ORDOM", "Brotherhood, resolve & action", ["oom"], "mix"),
        ("Forge & Hearth", "FORGE", "Husbandhood & fatherhood", ["dadtired", "fierce"], "mix"),
        ("Iron Sharpens", "SHARP", "Men's leadership & brotherhood", ["oom", "stronger"], "mix"),
        ("Bench & Bar", "BENCH", "Strength, training & grit", ["barbell", "startstr"], "mix"),
        ("Field Craft", "FIELD", "Outdoors, hunting & bushcraft", ["meateater", "wiredhunt"], "mix"),
        ("Captains Table", "CAPTN", "Discipline & extreme ownership", ["jocko"], "mix"),
        ("Vigilance Wire", "VIGIL", "Long-form operator interviews", ["shawnryan"], "mix"),
        ("Backcountry", "BCNTY", "Public land hunting stories", ["huntpub", "eastman"], "mix"),
        ("Full Draw", "ARCHR", "Bowhunting & precision archery", ["nockon"], "mix"),
        ("Fairway One", "GOLF1", "Tour talk & golf culture", ["nlu"], "mix"),
        ("Chasing Scratch", "SCRTC", "Two friends chasing scratch", ["chasing"], "mix"),
        ("Sweet Spot", "SWTSP", "Data-driven golf improvement", ["sweetspot"], "mix"),
        ("Clubhouse", "CLUBH", "Pro interviews & golf banter", ["subpar", "goodgood"], "mix"),
        ("Fore Play", "FOREP", "Golf stories, trips & laughs", ["foreplay"], "mix"),
        ("Past Gas", "PASTG", "Classic car stories & history", ["pastgas"], "mix"),
        ("Smoking Tire", "SMKTR", "Enthusiast cars & garage talk", ["smokingtire"], "mix"),
        ("Grid Walk", "F1GRD", "Formula 1 inside the paddock", ["f1grid", "missedapex"], "mix"),
        ("Pit Wall", "PITWL", "NASCAR & racing legends", ["dalejr", "dinner"], "mix"),
        ("Grease & Gears", "GEARS", "Automotive engineering & lore", ["carstuff"], "mix"),
        ("Shop Floor", "SHOPF", "Fine woodworking & hand tools", ["woodshop", "woodtalk"], "mix"),
        ("Craftsman Co.", "CRFTM", "Building, trades & mastery", ["craftsman"], "mix"),
        ("Smoke & Pit", "SMOKE", "BBQ, fire cooking & grilling", ["bbq", "davechang"], "mix"),
        ("Test Kitchen", "KITCH", "Everyday cooking & flavor craft", ["milkst", "sporkful"], "mix"),
        ("Trail Gear", "TRAIL", "EDC, packs & outdoor kit", ["gearjunkie"], "mix"),
        ("Longevity Lab", "LONGL", "Metabolic health & endurance", ["attia", "richroll"], "mix"),
        ("Builders Bench", "BUILD", "Founders & business biographies", ["founders", "kp"], "mix"),
        ("How I Built It", "HIBT", "Entrepreneurship & hustle", ["hibt"], "mix"),
        ("Stewardship", "STEWD", "Debt-free wealth & discipline", ["ramsey", "moneyguy"], "mix"),
        ("FIRE Ledger", "FIREL", "Financial independence craft", ["choosefi", "moneyguy"], "mix"),
    ]),
    # BANK 4: HISTORY, WORLD & SCIENCE (STN 091–120)
    ("history", "HISTORY & WORLD", [
        ("Battle Line", "BATTL", "Epic military history", ["dancarlin", "ww2ray"], "mix"),
        ("Dead Reckoning", "RECKN", "Deep archival world history", ["resthist", "fallciv"], "mix"),
        ("Frontier Wire", "FRONT", "American & pioneer history", ["aht", "htds"], "mix"),
        ("The Chronicle", "CHRNL", "Biographies & pivotal eras", ["dictators", "tides"], "mix"),
        ("Statecraft", "STATE", "Geopolitics, intel & defense", ["lawfare", "wotr"], "mix"),
        ("Hard Evidence", "EVIDN", "Long-form science & minds", ["lex", "astro"], "mix"),
        ("WW2 Dispatch", "WW2DS", "World War II deep dives", ["ww2ray", "wehaveways"], "mix"),
        ("Civil War Line", "CVLWR", "Campaigns of 1861–1865", ["civilwar"], "mix"),
        ("Roman Road", "ROMAN", "Rise & fall of ancient Rome", ["rome"], "mix"),
        ("Byzantine Gold", "BYZNT", "Eastern Roman Empire epics", ["byzantium"], "mix"),
        ("Shogun Wire", "JAPAN", "Samurai & Japanese history", ["japan"], "mix"),
        ("Black Flag", "PIRAT", "Golden age of piracy", ["pirate"], "mix"),
        ("High Seas", "SEAS", "Naval & maritime history", ["maritime"], "mix"),
        ("Iron Curtain", "COLDW", "Cold War espionage & tension", ["coldwar", "eastern"], "mix"),
        ("Spy Desk", "SPYDS", "Real intelligence operations", ["spycast", "classified"], "mix"),
        ("Empires Fall", "FALLC", "Vanished ancient civilizations", ["fallciv"], "arch"),
        ("Rest Is Hist.", "RIHST", "Witty global history series", ["resthist"], "new"),
        ("Tyrant Files", "TYRNT", "Portraits of power & ruin", ["dictators"], "arch"),
        ("Tides Era", "TIDES", "How history turned on daily life", ["tides"], "new"),
        ("Founding Wire", "FOUND", "Early American republic", ["aht"], "new"),
        ("History Live", "HTDSL", "American history narrative", ["htds"], "arch"),
        ("In Our Time", "INOUR", "BBC scholarly history panels", ["inourtime"], "mix"),
        ("Macro Wire", "MACRO", "Global markets & systems", ["oddlots"], "mix"),
        ("Money History", "MONYH", "Economics behind world events", ["planetm", "restmoney"], "mix"),
        ("Cosmic Horizon", "COSMC", "Astrophysics & deep space", ["astro", "startalk"], "mix"),
        ("SpaceTime", "SPCTM", "Rocketry & astronomy bulletins", ["spacetime", "planetary"], "mix"),
        ("Lex Deep Dive", "LEXDD", "AI, physics & big questions", ["lex"], "arch"),
        ("Skeptoid Lab", "SKEPT", "Critical thinking & mysteries", ["skeptoid"], "mix"),
        ("War Room", "WARRM", "Strategy & modern conflict", ["wotr"], "new"),
        ("Classified", "CLASS", "Declassified cold war dossiers", ["classified"], "new"),
    ]),
    # BANK 5: TECH, GAMING & RT ALUMNI (STN 121–150)
    ("tech", "TECH & GAMING", [
        ("Silicon Wire", "SILCN", "Tech news & hardware reviews", ["waveform", "vergecast"], "mix"),
        ("The Circuit", "CIRCT", "Apple, systems & big tech", ["atp", "hardfork"], "mix"),
        ("Pixel Foundry", "PIXEL", "Gaming industry & news", ["gamescoop", "kfgd"], "mix"),
        ("Retro Arcade", "RETRO", "Classic gaming & nostalgia", ["retronauts", "retrohour"], "mix"),
        ("Code & Iron", "CODEX", "Open source & engineering", ["changelog", "sed"], "mix"),
        ("Game Night", "GMNGT", "Console, PC & tabletop talk", ["nvc", "bgg"], "mix"),
        ("Morning Sw.", "MRNSW", "Daily comedy & gaming banter", ["morningsw"], "mix"),
        ("100% Eat", "EAT10", "Fast food reviews & chaos", ["eat100"], "mix"),
        ("Red Web", "REDWB", "Internet mysteries & lore", ["redweb"], "mix"),
        ("MinnMax Hub", "MNMAX", "Smart video game discussions", ["minnmax"], "mix"),
        ("Cane & Rinse", "CANER", "Deep-dive game retrospectives", ["canerin"], "mix"),
        ("Frame Trap", "FRMT", "Honest console & PC reviews", ["frametrap"], "mix"),
        ("Digital Found.", "DFDIR", "Graphics, FPS & tech analysis", ["dfdirect"], "mix"),
        ("Nextlander", "NXTLN", "Veteran gaming crew talk", ["nextland"], "mix"),
        ("Gerstmann Live", "GERST", "Raw industry commentary", ["gerstmann"], "mix"),
        ("RPG Tavern", "RPGTV", "Classic & modern RPG talk", ["rpgfan"], "mix"),
        ("Game History", "VGHST", "Preservation & dev archives", ["vghh"], "mix"),
        ("PlayStation", "PSWRD", "Sacred Symbols PS roundup", ["sacred"], "mix"),
        ("Nintendo Desk", "NINTD", "Switch & classic Nintendo", ["nvc"], "new"),
        ("Tabletop Hall", "TBLTP", "Board games & strategy nights", ["bgg"], "arch"),
        ("Darknet Wire", "DRKNT", "True cybersecurity stories", ["darknet"], "mix"),
        ("Cyber Threat", "CYBER", "Hacking history & infosec", ["malicious", "smashing"], "mix"),
        ("Linux Box", "LINUX", "Open source & self-hosting", ["linuxunp"], "mix"),
        ("Python Foundry", "PYTHN", "Backend, AI & Python craft", ["talkpy"], "mix"),
        ("Corecursive", "COREC", "Real software war stories", ["corec"], "mix"),
        ("Web Forge", "WEBFR", "Frontend & modern web dev", ["syntax"], "mix"),
        ("Hardware Lab", "HWLAB", "Electronics & PCB engineering", ["amphour", "engcom"], "mix"),
        ("Design Grid", "DESGN", "Invisible architecture & design", ["99pi"], "mix"),
        ("MKBHD Studio", "MKBHD", "Consumer tech flagship talk", ["waveform"], "arch"),
        ("AI Frontier", "AIFRN", "AI models, labs & future tech", ["hardfork", "lex"], "new"),
    ]),
    # BANK 6: NEWS, CRIME, SPORTS & COMEDY (STN 151–180)
    ("news", "NEWS & CRIME", [
        ("Wire Desk", "WIRED", "Breaking daily headlines", ["reuters", "mwire"], "mix"),
        ("The Briefing", "BRIEF", "Morning worldview news", ["briefing", "worldeii"], "mix"),
        ("Casefile Zero", "CASE0", "Investigative true crime", ["casefile", "criminal"], "mix"),
        ("Cold Record", "COLDR", "Historical mysteries & forensics", ["coldcase", "prosec"], "mix"),
        ("Press Box", "PRESS", "Sports talk & commentary", ["danp", "riche"], "mix"),
        ("Late Shift", "LATES", "Clean sharp comedy & satire", ["babbee", "drybar"], "mix"),
        ("Morning Wire", "MWIRE", "Fast daily conservative news", ["mwire"], "new"),
        ("Bongino Live", "BONGN", "Political commentary & news", ["bongino"], "mix"),
        ("Walsh Desk", "WALSH", "Cultural & political analysis", ["walsh"], "mix"),
        ("Knowles Hour", "KNOWL", "History, politics & culture", ["knowles"], "mix"),
        ("Global Pol.", "GLPOL", "International politics talk", ["restpol"], "mix"),
        ("Dateline Vault", "DATLN", "Classic NBC true crime", ["dateline"], "mix"),
        ("48 Hours Wire", "H48HR", "CBS investigative cases", ["h48"], "mix"),
        ("Gen Why Crime", "GENWY", "Analytical case breakdowns", ["genwhy"], "mix"),
        ("Crime Junkie", "CJUNK", "Weekly missing & cold cases", ["cjunkie"], "mix"),
        ("DNA Forensic", "DNAID", "Genetic genealogy breakthroughs", ["dnaid"], "mix"),
        ("Wicked Words", "WICKD", "Authors on real investigations", ["wicked"], "mix"),
        ("Amer. Criminal", "AMCRM", "Notorious American cases", ["amcrim"], "mix"),
        ("Prosecutors", "PROSC", "Legal angle on cold cases", ["prosec"], "new"),
        ("Criminal Mind", "CRIMN", "Stories of people & the law", ["criminal"], "new"),
        ("The Herd", "HERDS", "Daily NFL & hoops takes", ["herd"], "mix"),
        ("Simmons Prime", "BSIMM", "Sports & pop culture epics", ["bsimmons"], "mix"),
        ("Hoops Desk", "HOOPS", "NBA breakdowns & trades", ["lowepost"], "mix"),
        ("Sunday Grid", "NFLSH", "Pro football Xs & Os", ["athletic", "atnfl"], "mix"),
        ("McAfee Hour", "MCAF", "High-energy sports radio", ["mcafee"], "mix"),
        ("Fantasy Hub", "FANTF", "Waiver wire & draft talk", ["fantfb"], "mix"),
        ("Babylon Bee", "BABBE", "Sharp Christian satire & banter", ["babbee"], "new"),
        ("Dry Bar Stand", "DRYBR", "Clean stand-up comedy clips", ["drybar"], "new"),
        ("Ear Biscuits", "EARBS", "Clean duo comedy & life talk", ["earbisc", "sitdown"], "mix"),
        ("Deep Stories", "DEEPS", "Human narratives & interviews", ["heavyw", "harbinger", "tal"], "mix"),
    ]),
]


def clean_text(raw: str | None) -> str:
    if not raw:
        return ""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw))).strip()


def parse_duration(raw: str | None) -> int | None:
    if not raw:
        return None
    s = raw.strip()
    if s.isdigit():
        v = int(s)
        return v if v > 0 else None
    parts = s.split(":")
    if all(p.isdigit() for p in parts):
        if len(parts) == 3:
            return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
        if len(parts) == 2:
            return int(parts[0]) * 60 + int(parts[1])
    return None


def parse_pub_date(raw: str | None) -> dt.datetime | None:
    if not raw:
        return None
    try:
        parsed = email.utils.parsedate_to_datetime(raw.strip())
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.astimezone(dt.timezone.utc)
    except Exception:
        return None


def download_feed_bytes(url: str, max_bytes: int = 1_500_000) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/rss+xml, application/xml, text/xml;q=0.9, */*;q=0.8",
        },
    )
    with urllib.request.urlopen(req, timeout=16) as resp:
        chunks: list[bytes] = []
        total = 0
        try:
            while total < max_bytes:
                c = resp.read(65536)
                if not c:
                    break
                chunks.append(c)
                total += len(c)
        except http.client.IncompleteRead as inc:
            if inc.partial:
                chunks.append(inc.partial)
        raw = b"".join(chunks)
        if raw[:2] == b"\x1f\x8b":
            import zlib
            try:
                raw = zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(raw)
            except Exception:
                pass
        return raw


def _regex_extract_tag(block: str, tag: str) -> str | None:
    m = re.search(rf"<{tag}\b[^>]*>(.*?)</{tag}>", block, flags=re.DOTALL | re.IGNORECASE)
    if not m:
        return None
    val = m.group(1).strip()
    cdata = re.match(r"^<!\[CDATA\[(.*)\]\]>$", val, flags=re.DOTALL)
    return cdata.group(1).strip() if cdata else val


def extract_items(raw_xml: bytes) -> list[ET.Element]:
    try:
        root = ET.fromstring(raw_xml)
        return root.findall("./channel/item")
    except ET.ParseError:
        text = raw_xml.decode("utf-8", errors="ignore")
        recovered: list[ET.Element] = []
        for m in re.finditer(r"<item\b[^>]*>(.*?)</item>", text, flags=re.DOTALL | re.IGNORECASE):
            blk = m.group(1)
            enc_m = re.search(r"<enclosure\b([^>]*)/?>", blk, flags=re.DOTALL | re.IGNORECASE)
            if not enc_m:
                continue
            attrs = enc_m.group(1)
            url_m = re.search(r'url\s*=\s*["\']([^"\']+)["\']', attrs, flags=re.IGNORECASE)
            if not url_m:
                continue
            type_m = re.search(r'type\s*=\s*["\']([^"\']+)["\']', attrs, flags=re.IGNORECASE)
            item_el = ET.Element("item")
            ET.SubElement(item_el, "title").text = _regex_extract_tag(blk, "title") or ""
            e_el = ET.SubElement(item_el, "enclosure")
            e_el.attrib["url"] = html.unescape(url_m.group(1).strip())
            if type_m:
                e_el.attrib["type"] = type_m.group(1).strip()
            dur_val = _regex_extract_tag(blk, "itunes:duration")
            if dur_val:
                ET.SubElement(item_el, "{http://www.itunes.com/dtds/podcast-1.0.dtd}duration").text = dur_val
            pub_val = _regex_extract_tag(blk, "pubDate")
            if pub_val:
                ET.SubElement(item_el, "pubDate").text = pub_val
            recovered.append(item_el)
        return recovered


NS = {"itunes": "http://www.itunes.com/dtds/podcast-1.0.dtd"}


def fetch_one_feed(
    key: str,
    now_utc: dt.datetime,
    override_show: str | None = None,
    override_url: str | None = None,
    exempt_filter: bool = False,
) -> tuple[str, list[dict[str, Any]]]:
    show_name, url = (override_show, override_url) if override_url else FEEDS[key]
    try:
        raw_xml = download_feed_bytes(url)
    except Exception as exc:
        print(f"  [WARN] {key} ({show_name}): {exc}", file=sys.stderr)
        return key, []

    items = extract_items(raw_xml)
    if not items:
        print(f"  [WARN] {key} ({show_name}): 0 items", file=sys.stderr)
        return key, []

    # Sample up to 24 episodes across recent + archive so split stations stay distinct
    recent = items[:12]
    rest = items[12:]
    if len(rest) > 12:
        step = max(1, len(rest) // 12)
        sampled = recent + rest[::step][:12]
    else:
        sampled = recent + rest

    eps: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in sampled:
        enc = item.find("enclosure")
        if enc is None:
            continue
        audio_url = (enc.attrib.get("url") or "").strip()
        enc_type = (enc.attrib.get("type") or "").lower()
        if not audio_url.startswith("https://"):
            continue
        if enc_type and not enc_type.startswith("audio/"):
            continue
        if audio_url in seen:
            continue
        title = clean_text(item.findtext("title"))
        if not title or (not exempt_filter and BLOCKED_TITLE_PATTERNS.search(title)):
            continue
        dur = parse_duration(item.findtext("itunes:duration", namespaces=NS)) or 1800
        if dur < 120 or dur > 18000:
            continue
        pub_dt = parse_pub_date(item.findtext("pubDate"))
        if pub_dt is not None:
            tag = "NEW" if (now_utc - pub_dt).days <= NEW_WINDOW_DAYS else "ARCHIVE"
            pub_str = pub_dt.strftime("%Y-%m-%d")
        else:
            tag = "ARCHIVE"
            pub_str = ""
        seen.add(audio_url)
        eps.append({
            "show": show_name,
            "title": title,
            "audioUrl": audio_url,
            "durationSec": dur,
            "pubDate": pub_str,
            "tag": tag,
        })
    return key, eps


def build_station_slots(
    station_id: str,
    pool: list[dict[str, Any]],
    mode: str,
    date_str: str,
) -> list[dict[str, Any]]:
    if not pool:
        return []
    rng = random.Random(f"{date_str}:{station_id}")
    if mode == "new":
        preferred = [e for e in pool if e["tag"] == "NEW"]
        chosen_pool = preferred if len(preferred) >= 3 else pool
    elif mode == "arch":
        preferred = [e for e in pool if e["tag"] != "NEW"]
        chosen_pool = preferred if len(preferred) >= 3 else pool
    else:
        chosen_pool = list(pool)

    shuffled = list(chosen_pool)
    rng.shuffle(shuffled)
    # Build MAX_SLOTS_PER_STATION slots spanning cleanly across 86400s
    picked = [shuffled[i % len(shuffled)] for i in range(MAX_SLOTS_PER_STATION)]
    slot_len = SECONDS_PER_DAY // len(picked)
    out: list[dict[str, Any]] = []
    cursor = 0
    for i, ep in enumerate(picked):
        end_sec = SECONDS_PER_DAY if i == len(picked) - 1 else cursor + slot_len
        out.append({
            "show": ep["show"],
            "title": ep["title"],
            "audioUrl": ep["audioUrl"],
            "durationSec": ep["durationSec"],
            "startSec": cursor,
            "endSec": end_sec,
            "pubDate": ep["pubDate"],
            "tag": ep["tag"],
        })
        cursor = end_sec
    return out


def main() -> int:
    output_path = Path(os.environ.get("SCHEDULE_OUTPUT", "schedule.json"))
    now_utc = dt.datetime.now(dt.timezone.utc)
    try:
        from zoneinfo import ZoneInfo
        et_now = now_utc.astimezone(ZoneInfo("America/New_York"))
    except Exception:
        et_now = now_utc.astimezone(dt.timezone(dt.timedelta(hours=-5)))
    date_str = et_now.strftime("%Y-%m-%d")

    print(f"Fetching {len(FEEDS)} unique verified RSS feeds for 180 stations ({date_str})...")
    cache: dict[str, list[dict[str, Any]]] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
        for k, eps in ex.map(lambda key: fetch_one_feed(key, now_utc), list(FEEDS.keys())):
            cache[k] = eps

    ok_feeds = sum(1 for v in cache.values() if v)
    print(f"Feed cache ready: {ok_feeds}/{len(FEEDS)} feeds active.")

    # Build bank fallback pools in case a niche feed temporarily times out
    bank_fallbacks: dict[str, list[dict[str, Any]]] = {}
    for bank_id, _bank_name, st_list in BANKS_DEF:
        all_bank_eps: list[dict[str, Any]] = []
        for _n, _s, _t, fkeys, _m in st_list:
            for fk in fkeys:
                all_bank_eps.extend(cache.get(fk, []))
        bank_fallbacks[bank_id] = all_bank_eps

    stations_out: list[dict[str, Any]] = []
    print(f"Fetching flagship STN 000 feed ({FLAGSHIP_RSS_URL})...")
    _, flagship_eps = fetch_one_feed(
        "anvil_altar_flagship",
        now_utc,
        override_show=FLAGSHIP_SHOW_NAME,
        override_url=FLAGSHIP_RSS_URL,
        exempt_filter=True,
    )
    if flagship_eps:
        # Rotate cleanly across the 24-hour schedule preserving newest order
        flagship_slots: list[dict[str, Any]] = []
        picked_f = [flagship_eps[i % len(flagship_eps)] for i in range(MAX_SLOTS_PER_STATION)]
        slot_len_f = SECONDS_PER_DAY // len(picked_f)
        cursor_f = 0
        for i, ep in enumerate(picked_f):
            end_sec_f = SECONDS_PER_DAY if i == len(picked_f) - 1 else cursor_f + slot_len_f
            flagship_slots.append({
                "show": ep["show"],
                "title": ep["title"],
                "audioUrl": ep["audioUrl"],
                "durationSec": ep["durationSec"],
                "startSec": cursor_f,
                "endSec": end_sec_f,
                "pubDate": ep["pubDate"],
                "tag": ep["tag"],
            })
            cursor_f = end_sec_f
        stations_out.append({
            "num": "000",
            "id": "anvil_altar_000",
            "bankId": "flagship",
            "bank": "ANVIL & ALTAR",
            "freq": "87.7",
            "name": "Anvil & Altar",
            "shortName": "ALTAR",
            "tagline": "Flagship home station",
            "episodes": flagship_slots,
        })
        print(f"  STN 000 ready: {len(flagship_eps)} episode(s) rotated across {len(flagship_slots)} slots.")
    else:
        print("  [WARN] STN 000 flagship feed returned 0 episodes.", file=sys.stderr)
    stn_num = 1
    for bank_id, bank_name, st_list in BANKS_DEF:
        for name, short_name, tagline, fkeys, mode in st_list:
            st_id = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") + f"_{stn_num:03d}"
            pool: list[dict[str, Any]] = []
            for fk in fkeys:
                pool.extend(cache.get(fk, []))
            if not pool:
                pool = bank_fallbacks[bank_id]
            episodes = build_station_slots(st_id, pool, mode, date_str)
            freq = f"{87.9 + ((stn_num - 1) * 0.1):.1f}"
            stations_out.append({
                "num": f"{stn_num:03d}",
                "id": st_id,
                "bankId": bank_id,
                "bank": bank_name,
                "freq": freq,
                "name": name,
                "shortName": short_name,
                "tagline": tagline,
                "episodes": episodes,
            })
            stn_num += 1

    payload = {
        "brand": "Anvil & Altar Radio",
        "model": "AA-2400",
        "stationCount": len(stations_out),
        "generatedAt": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "date": date_str,
        "timezone": "America/New_York",
        "totalDurationSec": SECONDS_PER_DAY,
        "stations": stations_out,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))

    active = sum(1 for s in stations_out if s["episodes"])
    total_slots = sum(len(s["episodes"]) for s in stations_out)
    sz = output_path.stat().st_size
    print(f"Done! {active}/{len(stations_out)} stations active, {total_slots} total slots, {sz:,} bytes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
