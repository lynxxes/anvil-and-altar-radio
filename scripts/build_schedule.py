#!/usr/bin/env python3
"""
AA-2400 Radio — Daily Living Radio 24-Hour Schedule Builder.
Python stdlib only. Deduplicates RSS fetches across the core 38 stations
(flagship + 6 banks, STN 000–037) plus STN 038 seasonal / STN 039 spotlight, filters off-mission episode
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
MAX_SLOTS_PER_STATION = 16  # Keep schedule.json lean & fast on mobile

BLOCKED_TITLE_PATTERNS = re.compile(
    r"\b(lgbtq?\+?|pride month|drag queen|transgender ideology|queer theory|"
    r"blasphem\w*|mocking god|mocking jesus|anti-christian|deconstruction of faith)\b",
    flags=re.IGNORECASE,
)

# ─── Verified Public RSS Feed Catalog (fetched once per URL!) ───────────────
FEEDS: dict[str, tuple[str, str]] = {
    "wildatheart": ("Wild at Heart", "https://feeds.transistor.fm/wildatheart"),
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
      "rt_podcast": ("Rooster Teeth Podcast", "https://feeds.megaphone.fm/roosterteethpodcast"),
    "rt_offtopic": ("Off Topic", "https://feeds.megaphone.fm/offtopic"),
    "rt_regulation": ("Regulation Podcast", "https://feeds.megaphone.fm/fface"),
    "rt_anma": ("Good Morning, Gustavo", "https://feeds.megaphone.fm/anma"),
    "rt_stinkydragon": ("Tales from the Stinky Dragon", "https://feeds.megaphone.fm/stinkydragon"),
    "rt_blackboxdown": ("Black Box Down", "https://feeds.megaphone.fm/blackboxdown"),
    "rt_funhaus": ("Funhaus Podcast", "https://feeds.megaphone.fm/dudesoup"),
    "rt_filmhaus": ("Filmhaus Podcast", "https://feeds.megaphone.fm/filmhaus"),
    "rt_insidegaming": ("Inside Gaming Podcast", "https://feeds.megaphone.fm/insidegamingpodcast"),
    "rt_deathbattle": ("DEATH BATTLE Cast", "https://feeds.megaphone.fm/deathbattlecast"),
    "rt_gmfh": ("Good Morning From Hell", "https://www.spreaker.com/show/6894782/episodes/feed"),
    "rt_onthespot": ("On The Spot", "https://feeds.megaphone.fm/onthespot"),
    "rt_alwaysopen": ("Always Open", "https://feeds.megaphone.fm/alwaysopen"),
    "rt_thepatch": ("The Patch", "https://feeds.megaphone.fm/thepatch"),
    "rt_30morbid": ("30 Morbid Minutes", "https://feeds.megaphone.fm/30morbidminutes"),
    "rt_soalright": ("So... Alright", "https://feeds.megaphone.fm/soalright"),
    "rt_annualpass": ("Annual Pass", "https://feeds.megaphone.fm/annualpass"),
    "rt_shiphits": ("Ship Hits The Fan", "https://feeds.megaphone.fm/shiphitsthefan"),
    "rt_ihavenotes": ("I Have Notes", "https://feeds.megaphone.fm/ihavenotes"),
    "rt_mustbedice": ("Must Be Dice", "https://feeds.megaphone.fm/mustbedice"),
    "rt_nodumbanswers": ("No Dumb Answers with Mark & Brad", "https://feeds.megaphone.fm/nodumbanswerswithmarkandbrad"),
    "rt_unlocked": ("un:LOCKED: gen:LOCK Companion", "https://feeds.megaphone.fm/unlocked"),
    "rt_dndbut": ("D&D, but...", "https://feeds.megaphone.fm/dndbut"),
    "rt_thebungalow": ("The Bungalow: Business of RT", "https://feeds.megaphone.fm/thebungalow"),
  "redweb": ("Red Web", "https://feeds.megaphone.fm/redweb"),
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
    "fa_undaunted_life_a_man_s_p": ("Undaunted.Life: A Man's Podcast by Kyle Thompson", "https://feeds.megaphone.fm/LEW6901658133"),
    "fa_pastors_talk_a_podcast_b": ("Pastors Talk - A podcast by 9Marks", "https://feeds.transistor.fm/pastors-talk-a-podcast-by-9marks"),
    "fa_african_reformed_theolog": ("African Reformed Theology Podcast", "https://anchor.fm/s/af8fc898/podcast/rss"),
    "fa_the_reformed_systematic_": ("The Reformed Systematic Theology Podcast", "https://podcasts.subsplash.com/dj9qc7g/podcast.rss"),
    "fa_theology_on_ice_a_reform": ("Theology on Ice: A Reformed Catholic Podcast", "https://media.rss.com/theology-on-ice-a-reformed-catholic-podcast/feed.xml"),
    "fa_reformed_theology_101": ("Reformed Theology 101", "https://feeds.transistor.fm/reformed-theology-101"),
    "fa_reformed_theology": ("Reformed Theology", "https://feeds.captivate.fm/reformed-theology/"),
    "fa_the_upside_down_kingdom_": ("The Upside-Down Kingdom | Reformed Theology — Exegesis", "https://anchor.fm/s/10ec00b98/podcast/rss"),
    "fa_faber_ministries_reforme": ("Faber Ministries Reformed Theology", "https://anchor.fm/s/de007240/podcast/rss"),
    "fa_studious_for_the_church": ("Studious: For The Church", "https://rss.buzzsprout.com/2401017.rss"),
    "fa_reformed_forum": ("Reformed Forum", "https://feeds.captivate.fm/n/reformedforum/"),
    "fa_life_and_books_and_every": ("Life and Books and Everything", "https://media.rss.com/lbe/feed.xml"),
    "fa_theology_simply_profound": ("Theology Simply Profound", "https://feeds.captivate.fm/theology-simply-profound/"),
    "fa_verse_by_verse_bible_stu": ("Verse by Verse Bible Study Podcast with Randy Duncan", "https://rss.buzzsprout.com/1466443.rss"),
    "fa_verse_by_verse_bible_stu_2": ("Verse by Verse Bible Study with Dr. Wayne Barber", "https://feeds.simplecast.com/XvMvwfst"),
    "fa_until_you_know_a_verse_b": ("Until You Know: A Verse-by-Verse Bible Study", "https://anchor.fm/s/115e14ff4/podcast/rss"),
    "fa_jeff_stevens_verse_by_ve": ("Jeff Stevens - Verse-by-Verse Bible Study", "https://anchor.fm/s/cdde710/podcast/rss"),
    "fa_deep_in_the_word_verse_b": ("Deep in the Word - Verse by Verse Bible Study", "https://anchor.fm/s/10145520c/podcast/rss"),
    "fa_verse_by_verse_bible_stu_3": ("Verse by Verse Bible Study", "https://media.rss.com/versebyversebiblestudy/feed.xml"),
    "fa_thinking_christian_bible": ("Thinking Christian: Bible, Theology, and Culture", "https://www.omnycontent.com/d/playlist/5e27a451-e6e6-4c51-aa03-a7370003783c/6b96b42e-11bd-4892-a0ba-b07b00dc70fe/9b436ce9-f7ce-4557-8219-b07b00dc908d/podcast.rss"),
    "fa_real_talk_christian_podc": ("Real Talk Christian Podcast", "https://feed.podbean.com/realtalkchristian/feed.xml"),
    "fa_the_innovative_church_le": ("The Innovative Church Leaders Podcast", "https://anchor.fm/s/1db3e864/podcast/rss"),
    "fa_the_thinking_christian_p": ("The Thinking Christian Podcast", "https://feeds.transistor.fm/the-thinking-christian-podcast"),
    "fa_the_christian_podcast_co": ("The Christian Podcast Community", "https://feeds.captivate.fm/n/the-christian-podcast-community/"),
    "fa_redeemed_otaku": ("Redeemed Otaku", "https://redeemedotaku.libsyn.com/rss"),
    "fa_logical_christian_podcas": ("Logical Christian Podcast", "https://feed.podbean.com/LCPodcastm/feed.xml"),
    "fa_matter_of_theology": ("Matter of Theology", "https://anchor.fm/s/3c289920/podcast/rss"),
    "fa_my_morning_devotional": ("My Morning Devotional", "https://rss.buzzsprout.com/2322108.rss"),
    "fa_pray_more_novenas_video_": ("Pray More Novenas Video - Catholic Prayers and Devotion", "https://p.praymorenovenas.com/feed/video"),
    "fa_christian_life_podcast_p": ("Christian Life Podcast Prayer And Devotion", "https://anchor.fm/s/67c091dc/podcast/rss"),
    "fa_church_history_matters": ("Church History Matters", "https://anchor.fm/s/1162be938/podcast/rss"),
    "fa_history_of_the_papacy_po": ("History of the Papacy Podcast", "https://www.omnycontent.com/d/playlist/5e27a451-e6e6-4c51-aa03-a7370003783c/43fdcdd5-3930-4c2e-ac55-b1920146063e/f85e358d-796f-479d-8d12-b192014625c2/podcast.rss"),
    "fa_church_history_and_theol": ("Church History and Theology", "https://feed.sermonaudio.com/153474"),
    "fa_catholic_saints": ("Catholic Saints", "https://feeds.simplecast.com/KUwANK1A"),
    "fa_kootenai_church_conferen": ("Kootenai Church Conferences", "https://feeds.transistor.fm/kootenai-church-conferences"),
    "fa_the_living_waters_podcas": ("The Living Waters Podcast", "https://rss.buzzsprout.com/1853108.rss"),
    "fa_room_for_nuance": ("Room for Nuance", "https://feed.podbean.com/roomfornuancepodcast/feed.xml"),
    "fa_for_the_church_podcast": ("For the Church Podcast", "https://feeds.megaphone.fm/TISWI6973038112"),
    "wa_the_orthodox_apologetics": ("The Orthodox Apologetics Podcast", "https://feeds.ancientfaith.com/the-orthodox-apologetics-podcast"),
    "wa_the_apologetics_podcast": ("The Apologetics Podcast", "https://feed.podbean.com/threechordsapologetics/feed.xml"),
    "wa_disabling_apologetics_po": ("Disabling Apologetics Podcast", "https://anchor.fm/s/67eb2e10/podcast/rss"),
    "wa_throughout_all_ages_15_3": ("Throughout All Ages 15/30 Apologetics Podcast", "https://www.omnycontent.com/d/playlist/5e27a451-e6e6-4c51-aa03-a7370003783c/7e8e1a82-f8dc-4f4c-9cec-ac2c00c9a428/f53374ba-38b9-42ab-a480-ac2c00ca06be/podcast.rss"),
    "wa_the_ac_podcast": ("The AC Podcast", "https://anchor.fm/s/10666f0c4/podcast/rss"),
    "wa_apologetics_315_podcast": ("Apologetics 315 Podcast", "https://www.spreaker.com/show/3106422/episodes/feed"),
    "wa_these_are_the_days": ("These Are The Days", "https://rss.libsyn.com/shows/488315/destinations/4164767.xml"),
    "wa_christian_apologetics_re": ("Christian Apologetics Research Ministry", "https://www.sermonaudio.com/rss_source.asp?sourceid=carm"),
    "wa_christian_apologetics": ("Christian Apologetics", "https://podcasts.subsplash.com/m3zjprw/podcast.rss"),
    "wa_rise_radio_christian_per": ("RISE RADIO – Christian Perspective on Social Narratives", "https://rss.buzzsprout.com/2287415.rss"),
    "wa_apologetics_in_teesside_": ("Apologetics In Teesside Podcast", "https://apologeticsinteesside.podomatic.com/rss2.xml"),
    "wa_spiritual_warfare_networ": ("Spiritual Warfare Network Podcast", "https://anchor.fm/s/b8e9fd0/podcast/rss"),
    "wa_spiritual_warfare_podcas": ("Spiritual Warfare Podcast", "https://feed.podbean.com/salvemariapodcast/feed.xml"),
    "wa_strange_encounters_with_": ("Strange Encounters with Rick Burgess", "https://feeds.megaphone.fm/BMDC9746884794"),
    "wa_7_a_few_godly_men_spirit": ("#7 A Few Godly Men - Spiritual Warfare", "https://www.spreaker.com/show/4467750/episodes/feed"),
    "wa_the_screwtape_letters_le": ("The Screwtape Letters: Lessons in Spiritual Warfare", "https://pinecast.com/feed/the-screwtape-letters-lessons-"),
    "wa_rbc_pulpit_podcast": ("RBC Pulpit Podcast", "https://podcasts.subsplash.com/9bwwdfh/podcast.rss"),
    "wa_manly_with_andy_pursuing": ("Manly with Andy: Pursuing Biblical Manhood", "https://rss.libsyn.com/shows/454557/destinations/3822939.xml"),
    "wa_the_family_captain": ("The Family Captain", "https://anchor.fm/s/1836ed0/podcast/rss"),
    "wa_god_country_the_american": ("God, Country & the American Story With Billy Hallowell", "https://feeds.transistor.fm/higher-ground-billy-hallowell"),
    "wa_the_wild_chaos_podcast": ("The Wild Chaos Podcast", "https://feeds.captivate.fm/the-wild-chaos-podcast/"),
    "wa_berean_bible_church_serm": ("Berean Bible Church Sermons", "https://bereanbibleag.com/feed/?post_type=wpfc_sermon"),
    "wa_celebrate_marriagecast": ("Celebrate MarriageCast", "https://anchor.fm/s/e8821fac/podcast/rss"),
    "wa_the_faithful_fatherhood_": ("The Faithful Fatherhood Podcast", "https://app.kajabi.com/podcasts/2147504990/feed"),
    "wa_williamsburg_christian_c": ("Williamsburg Christian Church", "https://williamsburgchristianchurch.org/podcast/fd84e0d3-d71a-473c-8753-d37a62220831.xml"),
    "wa_epiphany_fellowship_chur": ("Epiphany Fellowship Church Podcast", "https://anchor.fm/s/d408201c/podcast/rss"),
    "wa_agape_baptist_church": ("Agape Baptist Church", "https://podcasts.subsplash.com/m6xc5dc/podcast.rss"),
    "wa_fatherhood_foundation": ("Fatherhood Foundation", "https://rss.buzzsprout.com/1602151.rss"),
    "wa_culture_christianity_the": ("Culture & Christianity: The Allen Jackson Podcast", "https://feeds.captivate.fm/culture-christianity-the/"),
    "wa_foundation_worldview_pod": ("Foundation Worldview Podcast", "https://anchor.fm/s/b54ce590/podcast/rss"),
    "wa_youth_culture_matters_a_": ("Youth Culture Matters - A CPYU Podcast", "https://feeds.simplecast.com/5C74FWF4"),
    "wa_ezra_institute_podcast_f": ("Ezra Institute Podcast for Cultural Reformation", "https://feedpress.me/eicc-podcast-for-cultural-reformation"),
    "wa_strask": ("#STRask", "https://strask.podbean.com/feed.xml"),
    "wa_relatable_with_allie_bet": ("Relatable with Allie Beth Stuckey", "https://feeds.megaphone.fm/BMDC9964487814"),
    "wa_fire_fragrance_charlotte": ("Fire & Fragrance Charlotte", "https://anchor.fm/s/113ce0ba8/podcast/rss"),
    "wa_living_on_the_edge_with_": ("Living on the Edge with Chip Ingram Daily Podcast", "https://media.rss.com/livingontheedge-daily/feed.xml"),
    "wa_theotivity_theology_crea": ("THEOTIVITY | Theology, Creativity & Culture", "https://anchor.fm/s/63660d10/podcast/rss"),
    "wa_think_biblically_convers": ("Think Biblically: Conversations on Faith & Culture", "https://rss.buzzsprout.com/1987617.rss"),
    "gr_the_lion_within_us_leade": ("The Lion Within Us - Leadership for Christian Men", "https://rss.buzzsprout.com/1892785.rss"),
    "gr_christian_men2men_marria": ("Christian Men2Men: Marriage and Leadership God's Way", "https://anchor.fm/s/1062cb74c/podcast/rss"),
    "gr_the_men_s_leadership_com": ("The Men's Leadership Community", "https://rss.buzzsprout.com/2379440.rss"),
    "gr_men_who_lead_well": ("Men Who Lead Well", "https://feed.podbean.com/menwholeadwell/feed.xml"),
    "gr_friday_morning_men_s_fel": ("Friday Morning Men's Fellowship", "https://leadmin.org/podcastarchive?format=rss"),
    "gr_the_carey_nieuwhof_leade": ("The Carey Nieuwhof Leadership Podcast", "https://rss.libsyn.com/shows/41469/destinations/125406.xml"),
    "gr_men_in_the_arena_christi": ("Men in the Arena - Christian Men's Podcast", "https://rss.libsyn.com/shows/83718/destinations/394945.xml"),
    "gr_loreseekers_elder_scroll": ("Loreseekers: Elder Scrolls Online Podcast", "https://anchor.fm/s/b56c498/podcast/rss"),
    "gr_cut_the_craft": ("Cut the Craft", "https://rss.buzzsprout.com/971035.rss"),
    "gr_tales_of_tamriel_by_uesp": ("Tales of Tamriel by UESP | An Elder Scrolls Podcast", "https://feeds.megaphone.fm/ROBR8832190733"),
    "gr_the_axe_and_iron_podcast": ("The Axe and Iron Podcast", "https://feed.podbean.com/axeandiron/feed.xml"),
    "gr_two_thirds_focused": ("Two Thirds Focused", "https://anchor.fm/s/fa5b7160/podcast/rss"),
    "gr_american_heritage_and_tr": ("American Heritage and Traditions", "https://anchor.fm/s/180711d4/podcast/rss"),
    "gr_melton_forge_works_podca": ("Melton Forge Works Podcast", "https://anchor.fm/s/14676060/podcast/rss"),
    "gr_the_storyteller_s_tavern": ("The Storyteller's Tavern", "https://anchor.fm/s/bd679004/podcast/rss"),
    "gr_forge_side_chat": ("Forge Side Chat", "https://anchor.fm/s/121f9fc0/podcast/rss"),
    "gr_the_dayz_podcast": ("The DayZ Podcast", "https://anchor.fm/s/10ec9499c/podcast/rss"),
    "gr_tradquest": ("Tradquest", "https://tradquest.com/feed/podcast/"),
    "gr_working_class_bowhunter": ("Working Class Bowhunter", "https://feeds.megaphone.fm/WPCM9031603795"),
    "gr_roam_outdoors_podcast": ("ROAM Outdoors Podcast", "https://feeds.megaphone.fm/WPCM8965366877"),
    "gr_the_bowhunter_podcast": ("The Bowhunter Podcast", "https://rss.libsyn.com/shows/597105/destinations/5192415.xml"),
    "gr_hoyt_bowhunting_podcast": ("Hoyt Bowhunting Podcast", "https://feed.podbean.com/hoytbowhunting/feed.xml"),
    "gr_wet_fly_swing_fly_fishin": ("Wet Fly Swing Fly Fishing Podcast", "https://feeds.captivate.fm/wetflyswingpodcast/"),
    "gr_adam_carolla_show": ("Adam Carolla Show", "https://rss.pdrl.fm/c1114b/rss.art19.com/adam-carolla-show"),
    "gr_the_broken_arrow_traditi": ("The Broken Arrow: Traditional Bowhunting Podcast", "https://rss.buzzsprout.com/1930666.rss"),
    "gr_grindstone_adventures": ("Grindstone Adventures", "https://media.rss.com/grindstoneadventures/feed.xml"),
    "gr_bowhunter_chronicles_pod": ("Bowhunter Chronicles Podcast", "https://feeds.megaphone.fm/WPCM6650519267"),
    "gr_elkshape": ("ElkShape", "https://feeds.megaphone.fm/WPCM8873430144"),
    "gr_the_western_bowhunter_po": ("The Western Bowhunter Podcast", "https://rss.libsyn.com/shows/70035/destinations/293189.xml"),
    "gr_the_black_smoke_barbecue": ("The Black Smoke Barbecue Podcast", "https://anchor.fm/s/7c768ce4/podcast/rss"),
    "gr_the_smoking_hot_confessi": ("The Smoking Hot Confessions BBQ Podcast", "https://rss.libsyn.com/shows/90598/destinations/450625.xml"),
    "hi_ww2_battles_and_military": ("WW2 Battles and Military History", "https://www.spreaker.com/show/7294780/episodes/feed"),
    "hi_ww1_not_so_quiet_on_the_": ("WW1: Not So Quiet On The Western Front!", "https://feeds.megaphone.fm/not-so-quiet-on-the-western-front"),
    "hi_key_battles_of_american_": ("Key Battles of American History", "https://www.omnycontent.com/d/playlist/5e27a451-e6e6-4c51-aa03-a7370003783c/18f8f75d-e4c1-4ad3-b38e-b19201458be3/7b9adb3d-44da-494b-a803-b1920145ab57/podcast.rss"),
    "hi_the_old_front_line": ("The Old Front Line", "https://rss.buzzsprout.com/942766.rss"),
    "hi_gunplot": ("GunPlot", "https://www.omnycontent.com/d/playlist/c7d3b33c-f943-4afb-8665-b0b200e579f7/24b7fb14-eab9-48bf-ae7a-b24800bc121d/e74dcf44-19cc-4c16-b9c0-b24800bc1235/podcast.rss"),
    "hi_reimagining_ancient_gree": ("Reimagining Ancient Greece and Rome: APGRD Podcast", "https://podcasts.ox.ac.uk/feeds/16a158fe-c541-4d4a-b84d-005d3b1c03c1/audio.xml"),
    "hi_myths_and_legends_of_anc": ("Myths and Legends of Ancient Greece and Rome", "https://www.spreaker.com/show/6813444/episodes/feed"),
    "hi_julian_dorey_podcast": ("Julian Dorey Podcast", "https://rss.pdrl.fm/59fdc5/feeds.megaphone.fm/QCD7565826865"),
    "hi_tink_s_medieval_times_cr": ("Tink's Medieval Times - Crusades O'Clock", "https://anchor.fm/s/e698f1fc/podcast/rss"),
    "hi_the_stuarts_kings_civil_": ("The Stuarts: Kings, Civil War & Revolution", "https://podcasts.ai999x.com/feeds/TW-G-06.xml"),
    "hi_the_hillsdale_college_on": ("The Hillsdale College Online Courses Podcast", "https://www.omnycontent.com/d/playlist/0c7e618e-d306-498b-89ea-af55014957fe/1d7d34d3-8828-4090-ae8c-b07d0131af41/7d2973c6-f9b9-4a28-a5cb-b07d0133889b/podcast.rss"),
    "hi_the_culture_war_podcast_": ("The Culture War Podcast with Tim Pool", "https://feeds.megaphone.fm/IDNNW6263767342"),
    "hi_lectures_in_history": ("Lectures in History", "https://feeds.megaphone.fm/cspanlecturesinhistory"),
    "hi_the_pete_qui_ones_show": ("The Pete Quiñones Show", "https://www.spreaker.com/show/6071361/episodes/feed"),
    "hi_the_ww2_podcast": ("The WW2 Podcast", "https://rss.libsyn.com/shows/65366/destinations/260446.xml"),
    "hi_from_the_front_to_the_fi": ("From The Front To The Films: A World War II Podcast", "https://rss.libsyn.com/shows/185960/destinations/1279145.xml"),
    "hi_world_war_ii_history_col": ("World War II History Collection", "https://www.spreaker.com/show/7334299/episodes/feed"),
    "hi_world_war_ii_with_tom_ha": ("World War II with Tom Hanks", "https://rss.amperwave.net/v2/feed/audacynetwork/cc2b59fa44d0151fa8987e1b01e424bc"),
    "hi_potential_history_world_": ("Potential History: World War II History", "https://feeds.megaphone.fm/potential-history"),
    "hi_world_war_ii_podcast": ("World War II Podcast", "https://anchor.fm/s/584d10e0/podcast/rss"),
    "hi_the_monumental_story_of_": ("The Monumental Story of World War II", "https://anchor.fm/s/10238e19c/podcast/rss"),
    "hi_twisted_history": ("Twisted History", "https://mcsorleys.barstoolsports.com/feed/twisted-history"),
    "hi_the_service": ("The Service", "https://www.rnz.co.nz/podcasts/acast/the-service.rss"),
    "hi_dig_a_history_podcast": ("Dig: A History Podcast", "https://feeds.megaphone.fm/ADL4220248200"),
    "hi_cold_war_conversations": ("Cold War Conversations", "https://feeds.megaphone.fm/NSR5326520675"),
    "hi_historyextra_podcast": ("HistoryExtra podcast", "https://feeds.megaphone.fm/GLT5697813216"),
    "te_everyday_ai_podcast_an_a": ("Everyday AI Podcast – An AI and ChatGPT Podcast", "https://rss.buzzsprout.com/2175779.rss"),
    "te_gamestar_podcast": ("GameStar Podcast", "https://cdn.julephosting.de/podcasts/126-gamestar-podcast/feed.rss"),
    "te_the_hardware_unboxed_pod": ("The Hardware Unboxed Podcast", "https://anchor.fm/s/1197a7348/podcast/rss"),
    "te_triple_click": ("Triple Click", "https://feeds.simplecast.com/6WD3bDj7"),
    "te_the_full_nerd_podcast": ("The Full Nerd Podcast", "https://feeds.megaphone.fm/IDG8935300959"),
    "te_casual_shenanigans_gamin": ("Casual Shenanigans Gaming", "https://rss.libsyn.com/shows/40643/destinations/120859.xml"),
    "te_noise_cancelling": ("Noise Cancelling", "https://audioboom.com/channels/5019679.rss"),
    "te_thinkcomputers_weekly_te": ("ThinkComputers Weekly Tech Podcast", "https://audioboom.com/channels/4983334.rss"),
    "te_the_really_useful_podcas": ("The Really Useful Podcast", "https://feeds.transistor.fm/the-really-useful-podcast"),
    "te_bro_tech_gaming_podcast": ("Bro tech gaming podcast", "https://anchor.fm/s/d447d130/podcast/rss"),
    "te_quit_the_build": ("Quit The Build", "https://anchor.fm/s/45398b3c/podcast/rss"),
    "te_eagle_eyes_on_tech": ("Eagle Eyes On Tech", "https://anchor.fm/s/58d77564/podcast/rss"),
    "te_k12_cybersecurity_podcas": ("K12 Cybersecurity Podcast", "https://www.spreaker.com/show/4272783/episodes/feed"),
    "te_razorwire_cyber_security": ("Razorwire Cyber Security & InfoSec Insights", "https://feeds.captivate.fm/razorwire/"),
    "te_remember_the_game_retro_": ("Remember The Game? Retro Gaming Podcast", "https://rss.art19.com/remember-the-game"),
    "te_giraffe_feels_a_retro_vi": ("Giraffe Feels: A Retro Video Game Podcast", "https://rss.libsyn.com/shows/83422/destinations/392817.xml"),
    "te_retro_handhelds_podcast": ("Retro Handhelds Podcast", "https://feeds.simplecast.com/giehDFBk"),
    "te_retro_game_squad_podcast": ("Retro Game Squad Podcast", "https://rss.libsyn.com/shows/39399/destinations/113423.xml"),
    "te_retro_asylum_the_uk_s_no": ("Retro Asylum -  The UK's No.1 Retro Gaming Podcast", "https://rss.libsyn.com/shows/70391/destinations/295987.xml"),
    "te_nerd_cave_retro": ("Nerd Cave Retro", "https://feeds.acast.com/public/shows/6519b599fc8c840012975a4c"),
    "te_boxtrick_a_retro_gaming_": ("BoxTrick: A Retro Gaming Podcast", "https://feeds.redcircle.com/b66323ef-3233-41de-86fb-6eebae6cd656"),
    "te_worth_it_or_worthless_a_": ("Worth it or Worthless: A Retro Game Podcast", "https://feed.podbean.com/worthitorworthless/feed.xml"),
    "te_retro_smashed_video_game": ("Retro Smashed Video Game Podcast", "https://rss.buzzsprout.com/1782834.rss"),
    "te_retro_game_guys_a_retro_": ("Retro Game Guys (A Retro Gaming Podcast)", "https://feed.podbean.com/retrogameguys/feed.xml"),
    "te_geekverse_sidequest": ("GeekVerse Sidequest", "https://www.spreaker.com/show/5409690/episodes/feed"),
    "te_console_gaming_crew": ("Console Gaming Crew", "https://anchor.fm/s/bdff678/podcast/rss"),
    "te_geekverse_retrospective": ("GeekVerse Retrospective", "https://www.spreaker.com/show/4855496/episodes/feed"),
    "te_the_python_podcast_init": ("The Python Podcast.__init__", "https://serve.podhome.fm/rss/0e91aeb8-10b7-54d0-8ded-d832dd2d857b"),
    "te_tech_lead_journal": ("Tech Lead Journal", "https://anchor.fm/s/265d7c64/podcast/rss"),
    "ne_dailyworldnewsbriefing": ("DailyWorldNewsBriefing", "https://media.rss.com/dailyworldnewsbriefing/feed.xml"),
    "ne_world_briefing": ("World Briefing", "https://www.spreaker.com/show/7627291/episodes/feed"),
    "ne_the_world_briefing": ("The World Briefing", "https://anchor.fm/s/115556278/podcast/rss"),
    "ne_world_on_edge_global_bri": ("World on Edge: Global Briefing", "https://anchor.fm/s/107a6ade4/podcast/rss"),
    "ne_it_s_5_05_daily_cybersec": ("It's 5:05! Daily cybersecurity and open source briefing", "https://feeds.captivate.fm/3zozb9fxlbueipjyapmaas/"),
    "ne_this_day_in_world_histor": ("This Day in World History: A Daily Briefing of Events", "https://podcasts.ai999x.com/feeds/TW-T-20.xml"),
    "ne_skeptical_an_investigati": ("Skeptical: An Investigative Podcast", "https://anchor.fm/s/f45ef750/podcast/rss"),
    "ne_big_fish": ("Big Fish", "https://anchor.fm/s/838100a0/podcast/rss"),
    "ne_crumbs_an_investigative_": ("Crumbs: An Investigative Podcast", "https://feeds.redcircle.com/7e5c72dd-5ab8-4b71-92e0-4855a9a06362"),
    "ne_framed_an_investigative_": ("FRAMED: An Investigative Story", "https://rss.libsyn.com/shows/598045/destinations/5202305.xml"),
    "ne_true_crime_investigators": ("True Crime Investigators UK", "https://feeds.transistor.fm/true-crime-investigators-uk"),
    "ne_psychopedia_true_crime_c": ("Psychopedia: True Crime & Criminal Psychology", "https://rss.pdrl.fm/5f92c7/rss.art19.com/psychopedia-true-crime-criminal-psychology"),
    "ne_12_gage_investigative_tr": ("12 gage investigative True crime!", "https://anchor.fm/s/106168b20/podcast/rss"),
    "ne_hot_pursuit_a_fire_inves": ("Hot Pursuit | A Fire Investigations True Crime Podcast", "https://rss.buzzsprout.com/2407162.rss"),
    "ne_standoff_what_happened_a": ("Standoff: What Happened at Ruby Ridge?", "https://feeds.acast.com/public/shows/69a1f706bbda7540f479351b"),
    "ne_what_remains": ("What Remains", "https://feed.cdnstream1.com/zjb/feed/download/58/b2/63/58b263b5-bc0b-4aaf-b550-836b3a230a63.xml"),
    "ne_gone_cold_texas_true_cri": ("Gone Cold - Texas True Crime", "https://www.spreaker.com/show/3203003/episodes/feed"),
    "ne_out_from_the_cold_search": ("Out from the Cold: Searching for Elaine", "https://www.spreaker.com/show/6741299/episodes/feed"),
    "ne_just_for_laughs_all_stan": ("JUST FOR LAUGHS - ALL STAND UP COMEDY PODCAST", "https://anchor.fm/s/1043c819c/podcast/rss"),
    "ne_the_clean_comedy_podcast": ("The Clean Comedy Podcast w/JD Creviston", "https://www.spreaker.com/show/4825680/episodes/feed"),
    "ne_comedy_watchers_stand_up": ("Comedy Watchers: Stand Up Comedy Podcast", "https://www.spreaker.com/show/7217624/episodes/feed"),
    "ne_stand_up_comedy_podcast": ("Stand-Up Comedy Podcast", "https://media.rss.com/stand-up-comedy-podcast/feed.xml"),
    "ne_the_stand_up_comedy_podc": ("The Stand Up Comedy Podcast", "https://www.spreaker.com/show/4582622/episodes/feed"),
    "ne_the_sit_down_comedy_podc": ("The Sit Down Comedy Podcast", "https://anchor.fm/s/4373e2e8/podcast/rss"),
    "ne_the_edinburgh_fringe_com": ("The Edinburgh Fringe Comedy Podcast", "https://feeds.transistor.fm/the-edinburgh-fringe-comedy-podcast"),
    "ne_pint_glass_football_nfl_": ("Pint Glass Football: NFL & College Football Podcast", "https://feeds.redcircle.com/2ba47355-9123-44b8-966f-e3d4a7d7d51d"),
    "ne_wannamakeabet_nfl_previe": ("Wannamakeabet - NFL Preview, Picks, and Analysis", "https://anchor.fm/s/c586bd8c/podcast/rss"),
    "ne_nfl_cfp_analysis_analyti": ("NFL+CFP Analysis: Analytically", "https://anchor.fm/s/10dd23ea4/podcast/rss"),
}

# ─── Stations (flagship + 6 banks, STN 000–037; 038/039 from events.json) ──
# Tuple: (name, shortName, tagline, [feed_keys], slice_mode)
BANKS_DEF = [
  [
    "faith",
    "FAITH & SPIRIT",
    [
      [
        "Iron Pulpit",
        "PULPT",
        "Expository preaching & sermons",
        [
          "tfl",
          "gty",
          "lighttruth",
          "tozer",
          "fa_pastors_talk_a_podcast_b",
          "fa_studious_for_the_church",
          "fa_the_innovative_church_le",
          "fa_church_history_matters",
          "fa_church_history_and_theol",
          "fa_kootenai_church_conferen",
          "fa_the_living_waters_podcas",
          "fa_reformed_forum"
        ],
        "mix"
      ],
      [
        "Reformed Desk",
        "REFMD",
        "Reformed & systematic theology",
        [
          "rym",
          "whi",
          "theocast",
          "credo",
          "simplyput",
          "fa_african_reformed_theolog",
          "fa_the_reformed_systematic_",
          "fa_theology_on_ice_a_reform",
          "fa_reformed_theology_101",
          "fa_reformed_theology",
          "fa_the_upside_down_kingdom_",
          "fa_faber_ministries_reforme",
          "fa_theology_simply_profound"
        ],
        "mix"
      ],
      [
        "Scripture Lab",
        "SCRPT",
        "Verse-by-verse Bible study",
        [
          "bibleproj",
          "knowingf",
          "tmbh",
          "bema",
          "theopolis",
          "fa_verse_by_verse_bible_stu",
          "fa_verse_by_verse_bible_stu_2",
          "fa_until_you_know_a_verse_b",
          "fa_jeff_stevens_verse_by_ve",
          "fa_deep_in_the_word_verse_b",
          "fa_verse_by_verse_bible_stu_3",
          "fa_thinking_christian_bible",
          "fa_for_the_church_podcast"
        ],
        "mix"
      ],
      [
        "Church History",
        "CHIST",
        "Patristics, Reformation & classics",
        [
          "5minch",
          "chhist",
          "revived",
          "chalmanac",
          "fa_church_history_matters",
          "fa_history_of_the_papacy_po",
          "fa_church_history_and_theol",
          "fa_catholic_saints",
          "fa_room_for_nuance"
        ],
        "mix"
      ],
      [
        "Quiet Hour",
        "QUIET",
        "Morning devotionals & prayer",
        [
          "spurgeon",
          "ferguson",
          "crossway",
          "fa_studious_for_the_church",
          "fa_life_and_books_and_every",
          "fa_my_morning_devotional",
          "fa_pray_more_novenas_video_",
          "fa_christian_life_podcast_p"
        ],
        "mix"
      ],
      [
        "Kingdom Forum",
        "KNGDM",
        "Pastoral roundtable & living faith",
        [
          "justthink",
          "remnant",
          "fa_undaunted_life_a_man_s_p",
          "fa_thinking_christian_bible",
          "fa_real_talk_christian_podc",
          "fa_the_thinking_christian_p",
          "fa_the_christian_podcast_co",
          "fa_redeemed_otaku",
          "fa_logical_christian_podcas",
          "fa_matter_of_theology"
        ],
        "mix"
      ]
    ]
  ],
  [
    "warfare",
    "WARFARE & TRUTH",
    [
      [
        "Apologetics Line",
        "APOLG",
        "Defending the faith & reason",
        [
          "turek",
          "str",
          "mcdowell",
          "aomin",
          "wa_the_orthodox_apologetics",
          "wa_the_apologetics_podcast",
          "wa_disabling_apologetics_po",
          "wa_throughout_all_ages_15_3",
          "wa_apologetics_315_podcast",
          "wa_christian_apologetics_re",
          "wa_christian_apologetics",
          "wa_apologetics_in_teesside_"
        ],
        "mix"
      ],
      [
        "Spiritual Forge",
        "SPRTF",
        "Spiritual warfare & discernment",
        [
          "haunted",
          "nakedbible",
          "remnant",
          "wa_spiritual_warfare_networ",
          "wa_spiritual_warfare_podcas",
          "wa_strange_encounters_with_",
          "wa_7_a_few_godly_men_spirit",
          "wa_the_screwtape_letters_le",
          "wa_the_ac_podcast",
          "wa_these_are_the_days",
          "wa_the_wild_chaos_podcast"
        ],
        "mix"
      ],
      [
        "Cultural Watch",
        "CULTW",
        "Worldview, ethics & public square",
        [
          "briefing",
          "worldeii",
          "childers",
          "mortspin",
          "wa_rise_radio_christian_per",
          "wa_culture_christianity_the",
          "wa_foundation_worldview_pod",
          "wa_youth_culture_matters_a_",
          "wa_ezra_institute_podcast_f",
          "wa_theotivity_theology_crea",
          "wa_think_biblically_convers"
        ],
        "mix"
      ],
      [
        "Men's Mandate",
        "MENMD",
        "Biblical manhood & fatherhood",
        ["wildatheart", 
          "oom",
          "dadtired",
          "fierce",
          "stronger",
          "wa_manly_with_andy_pursuing",
          "wa_the_family_captain",
          "wa_god_country_the_american",
          "wa_celebrate_marriagecast",
          "wa_the_faithful_fatherhood_",
          "wa_fatherhood_foundation",
          "wa_strask"
        ],
        "mix"
      ],
      [
        "Sound Doctrine",
        "DOCTR",
        "Creeds, Q&A & theological clarity",
        [
          "corechr",
          "heidel",
          "asklig",
          "apj",
          "wa_rbc_pulpit_podcast",
          "wa_berean_bible_church_serm",
          "wa_williamsburg_christian_c",
          "wa_epiphany_fellowship_chur",
          "wa_agape_baptist_church",
          "wa_living_on_the_edge_with_",
          "wa_relatable_with_allie_bet"
        ],
        "mix"
      ],
      [
        "Frontline Faith",
        "FRNTL",
        "Bold cultural faith commentary",
        [
          "justthink",
          "theopolis",
          "theocast",
          "credo",
          "wa_apologetics_315_podcast",
          "wa_spiritual_warfare_networ",
          "wa_manly_with_andy_pursuing",
          "wa_the_faithful_fatherhood_",
          "wa_foundation_worldview_pod",
          "wa_living_on_the_edge_with_",
          "wa_fire_fragrance_charlotte"
        ],
        "mix"
      ]
    ]
  ],
  [
    "grit",
    "GRIT & OUTDOORS",
    [
      [
        "Iron & Grit",
        "GRIT",
        "Leadership, discipline & strength",
        [
          "aom",
          "jocko",
          "shawnryan",
          "barbell",
          "startstr",
          "attia",
          "richroll",
          "gr_the_lion_within_us_leade",
          "gr_christian_men2men_marria",
          "gr_the_men_s_leadership_com",
          "gr_men_who_lead_well",
          "gr_friday_morning_men_s_fel",
          "gr_the_carey_nieuwhof_leade"
        ],
        "mix"
      ],
      [
        "Timber & Steel",
        "HUNT",
        "Hunting, bowhunting & fishing",
        [
          "meateater",
          "wiredhunt",
          "huntpub",
          "eastman",
          "nockon",
          "gearjunkie",
          "gr_tradquest",
          "gr_working_class_bowhunter",
          "gr_roam_outdoors_podcast",
          "gr_the_bowhunter_podcast",
          "gr_hoyt_bowhunting_podcast",
          "gr_wet_fly_swing_fly_fishin",
          "gr_the_broken_arrow_traditi"
        ],
        "mix"
      ],
      [
        "Fairway Radio",
        "GOLF",
        "Golf talk, strategy & culture",
        [
          "nlu",
          "chasing",
          "sweetspot",
          "subpar",
          "goodgood",
          "foreplay",
          "gr_men_in_the_arena_christi",
          "gr_two_thirds_focused",
          "gr_bowhunter_chronicles_pod",
          "gr_the_smoking_hot_confessi"
        ],
        "mix"
      ],
      [
        "Torque & Track",
        "AUTOS",
        "Cars, racing, F1 & motorsport",
        [
          "pastgas",
          "smokingtire",
          "f1grid",
          "missedapex",
          "dalejr",
          "dinner",
          "carstuff",
          "gr_grindstone_adventures",
          "gr_elkshape"
        ],
        "mix"
      ],
      [
        "Shop & Smoke",
        "CRAFT",
        "Woodworking, forge & BBQ",
        [
          "woodshop",
          "woodtalk",
          "craftsman",
          "bbq",
          "davechang",
          "milkst",
          "sporkful",
          "gr_cut_the_craft",
          "gr_the_axe_and_iron_podcast",
          "gr_american_heritage_and_tr",
          "gr_melton_forge_works_podca",
          "gr_the_storyteller_s_tavern",
          "gr_forge_side_chat",
          "gr_the_black_smoke_barbecue"
        ],
        "mix"
      ],
      [
        "Build & Wealth",
        "BLDWL",
        "Founders, craft & finance",
        [
          "founders",
          "kp",
          "hibt",
          "ramsey",
          "moneyguy",
          "choosefi",
          "gr_the_carey_nieuwhof_leade",
          "gr_adam_carolla_show",
          "gr_the_western_bowhunter_po"
        ],
        "mix"
      ]
    ]
  ],
  [
    "history",
    "HISTORY & WORLD",
    [
      [
        "Battle Line",
        "BTTL",
        "World War II & military campaigns",
        [
          "dancarlin",
          "ww2ray",
          "wehaveways",
          "wotr",
          "hi_ww2_battles_and_military",
          "hi_ww1_not_so_quiet_on_the_",
          "hi_key_battles_of_american_",
          "hi_the_old_front_line",
          "hi_gunplot",
          "hi_the_ww2_podcast",
          "hi_from_the_front_to_the_fi",
          "hi_world_war_ii_history_col"
        ],
        "mix"
      ],
      [
        "Ancient Empires",
        "ANCNT",
        "Rome, Greece & medieval worlds",
        [
          "rome",
          "byzantium",
          "fallciv",
          "resthist",
          "hi_reimagining_ancient_gree",
          "hi_myths_and_legends_of_anc",
          "hi_tink_s_medieval_times_cr",
          "hi_the_stuarts_kings_civil_",
          "hi_world_war_ii_podcast"
        ],
        "mix"
      ],
      [
        "American Story",
        "AMHST",
        "Founding, Civil War & West",
        [
          "aht",
          "htds",
          "civilwar",
          "tides",
          "hi_key_battles_of_american_",
          "hi_the_hillsdale_college_on",
          "hi_lectures_in_history",
          "hi_dig_a_history_podcast",
          "hi_historyextra_podcast"
        ],
        "mix"
      ],
      [
        "Shadow & Wire",
        "INTEL",
        "Cold War, espionage & intel",
        [
          "coldwar",
          "eastern",
          "spycast",
          "classified",
          "dictators",
          "lawfare",
          "hi_the_culture_war_podcast_",
          "hi_the_pete_qui_ones_show",
          "hi_the_service",
          "hi_cold_war_conversations"
        ],
        "mix"
      ],
      [
        "Deep Time",
        "WORLD",
        "Civilizations, maritime & ideas",
        [
          "japan",
          "pirate",
          "maritime",
          "inourtime",
          "hi_julian_dorey_podcast",
          "hi_twisted_history",
          "hi_world_war_ii_with_tom_ha",
          "hi_potential_history_world_",
          "hi_the_monumental_story_of_"
        ],
        "mix"
      ],
      [
        "Orbital & Lab",
        "SPACE",
        "Space, science & macroeconomics",
        [
          "astro",
          "startalk",
          "spacetime",
          "planetary",
          "skeptoid",
          "oddlots",
          "planetm",
          "restmoney",
          "lex"
        ],
        "mix"
      ]
    ]
  ],
  [
    "tech",
    "TECH & GAMING",
    [
      [
        "Silicon Wire",
        "TECH",
        "Hardware, PC builds & tech news",
        [
          "waveform",
          "vergecast",
          "atp",
          "hardfork",
          "dfdirect",
          "te_the_hardware_unboxed_pod",
          "te_the_full_nerd_podcast",
          "te_noise_cancelling",
          "te_thinkcomputers_weekly_te",
          "te_the_really_useful_podcas",
          "te_eagle_eyes_on_tech"
        ],
        "mix"
      ],
      [
        "Retro Arcade",
        "RETRO",
        "Classic gaming & console history",
        [
          "retronauts",
          "retrohour",
          "vghh",
          "te_remember_the_game_retro_",
          "te_giraffe_feels_a_retro_vi",
          "te_retro_handhelds_podcast",
          "te_retro_game_squad_podcast",
          "te_retro_asylum_the_uk_s_no",
          "te_nerd_cave_retro",
          "te_boxtrick_a_retro_gaming_",
          "te_worth_it_or_worthless_a_"
        ],
        "mix"
      ],
      [
        "Core Gaming",
        "GAMES",
        "Reviews, industry & RPGs",
        [
          "gamescoop",
          "kfgd",
          "nvc",
          "minnmax",
          "canerin",
          "frametrap",
          "nextland",
          "gerstmann",
          "rpgfan",
          "sacred",
          "te_gamestar_podcast",
          "te_triple_click",
          "te_casual_shenanigans_gamin",
          "te_quit_the_build"
        ],
        "mix"
      ],
      [
        "Cyber Watch",
        "CYBER",
        "Cybersecurity, infosec & Linux",
        [
          "darknet",
          "malicious",
          "smashing",
          "linuxunp",
          "te_k12_cybersecurity_podcas",
          "te_razorwire_cyber_security",
          "te_retro_smashed_video_game",
          "te_retro_game_guys_a_retro_",
          "te_console_gaming_crew",
          "te_geekverse_retrospective"
        ],
        "mix"
      ],
      [
        "Code & Craft",
        "CODE",
        "Software engineering & AI",
        [
          "changelog",
          "sed",
          "talkpy",
          "corec",
          "syntax",
          "amphour",
          "engcom",
          "te_everyday_ai_podcast_an_a",
          "te_the_python_podcast_init",
          "te_tech_lead_journal"
        ],
        "mix"
      ],
      [
        "Tabletop & Lore",
        "LORE",
        "Board games, design & geek talk",
        [
          "bgg",
          "99pi",
          "morningsw",
          "eat100",
          "redweb",
          "lex",
          "gr_loreseekers_elder_scroll",
          "gr_tales_of_tamriel_by_uesp",
          "gr_the_dayz_podcast",
          "te_bro_tech_gaming_podcast",
          "te_geekverse_sidequest"
        ],
        "mix"
      ],
      [
        "Rooster Teeth",
        "RT",
        "24/7 Rooster Teeth, AH, Funhaus & successor podcasts",
        [
          "rt_podcast",
          "rt_offtopic",
          "rt_regulation",
          "eat100",
          "redweb",
          "morningsw",
          "rt_deathbattle",
          "rt_stinkydragon",
          "rt_funhaus",
          "rt_anma",
          "rt_blackboxdown",
          "rt_gmfh",
          "rt_onthespot",
          "rt_alwaysopen",
          "rt_thepatch",
          "rt_filmhaus",
          "rt_30morbid",
          "rt_soalright",
          "rt_annualpass",
          "rt_shiphits",
          "rt_ihavenotes",
          "rt_insidegaming",
          "rt_mustbedice",
          "rt_nodumbanswers",
          "rt_unlocked",
          "rt_dndbut",
          "rt_thebungalow"
        ],
        "mix"
      ]
    ]
  ],
  [
    "news",
    "NEWS & CRIME",
    [
      [
        "Wire Desk",
        "NEWS",
        "Daily world news & briefings",
        [
          "reuters",
          "mwire",
          "briefing",
          "worldeii",
          "restpol",
          "ne_dailyworldnewsbriefing",
          "ne_world_briefing",
          "ne_the_world_briefing",
          "ne_world_on_edge_global_bri",
          "ne_it_s_5_05_daily_cybersec",
          "ne_this_day_in_world_histor"
        ],
        "mix"
      ],
      [
        "Cold Case",
        "CRIME",
        "True crime & cold case files",
        [
          "casefile",
          "criminal",
          "coldcase",
          "cjunkie",
          "dnaid",
          "amcrim",
          "ne_true_crime_investigators",
          "ne_psychopedia_true_crime_c",
          "ne_12_gage_investigative_tr",
          "ne_hot_pursuit_a_fire_inves",
          "ne_what_remains",
          "ne_gone_cold_texas_true_cri"
        ],
        "mix"
      ],
      [
        "Trial & File",
        "TRIAL",
        "Investigative mysteries & forensics",
        [
          "prosec",
          "dateline",
          "h48",
          "genwhy",
          "wicked",
          "ne_skeptical_an_investigati",
          "ne_crumbs_an_investigative_",
          "ne_framed_an_investigative_",
          "ne_psychopedia_true_crime_c",
          "ne_12_gage_investigative_tr",
          "ne_standoff_what_happened_a"
        ],
        "mix"
      ],
      [
        "Gridiron & Sports",
        "SPRTS",
        "NFL, college football & sports",
        [
          "danp",
          "riche",
          "herd",
          "bsimmons",
          "lowepost",
          "athletic",
          "atnfl",
          "mcafee",
          "fantfb",
          "ne_pint_glass_football_nfl_",
          "ne_wannamakeabet_nfl_previe",
          "ne_nfl_cfp_analysis_analyti"
        ],
        "mix"
      ],
      [
        "Clean Stage",
        "COMDY",
        "Clean comedy & stand-up",
        [
          "babbee",
          "drybar",
          "earbisc",
          "sitdown",
          "ne_just_for_laughs_all_stan",
          "ne_the_clean_comedy_podcast",
          "ne_comedy_watchers_stand_up",
          "ne_stand_up_comedy_podcast",
          "ne_the_stand_up_comedy_podc",
          "ne_the_sit_down_comedy_podc",
          "ne_the_edinburgh_fringe_com"
        ],
        "mix"
      ],
      [
        "Culture Desk",
        "COMM",
        "Commentary & longform stories",
        [
          "bongino",
          "walsh",
          "knowles",
          "heavyw",
          "harbinger",
          "tal",
          "ne_big_fish",
          "ne_out_from_the_cold_search"
        ],
        "mix"
      ]
    ]
  ]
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


def download_feed_bytes(url: str, max_bytes: int = 3_000_000) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/rss+xml, application/xml, text/xml;q=0.9, */*;q=0.8",
            "Accept-Encoding": "gzip",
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

    # Sample across the ENTIRE RSS feed history (recent + mid-archive + earliest / Episode 1 tail!)
    # seeded by the current day so every 4:00 AM ET refresh rotates fresh new + throwback episodes.
    day_rng = random.Random(f"{now_utc.strftime('%Y-%m-%d')}:{key}")
    recent = items[:8]
    rest = items[8:]
    if len(rest) > 20:
        # Guarantee the earliest episodes (all the way back to Ep 1!) are always eligible
        earliest = rest[-6:]
        middle = rest[:-6]
        picked_mid = day_rng.sample(middle, min(14, len(middle)))
        sampled = recent + picked_mid + earliest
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
            age_days = (now_utc - pub_dt).days
            if age_days <= NEW_WINDOW_DAYS:
                tag = "NEW"
            elif age_days >= 365:
                tag = "VAULT"
            else:
                tag = "ARCHIVE"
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
    # Round-robin across distinct shows so every station feels truly multi-show!
    by_show: dict[str, list[dict[str, Any]]] = {}
    for ep in shuffled:
        by_show.setdefault(ep["show"], []).append(ep)
    show_names = list(by_show.keys())
    rng.shuffle(show_names)
    diverse: list[dict[str, Any]] = []
    round_idx = 0
    while len(diverse) < MAX_SLOTS_PER_STATION and by_show:
        added_any = False
        for sn in show_names:
            lst = by_show.get(sn, [])
            if round_idx < len(lst):
                diverse.append(lst[round_idx])
                added_any = True
                if len(diverse) >= MAX_SLOTS_PER_STATION:
                    break
        if not added_any:
            break
        round_idx += 1
    picked = diverse if diverse else [shuffled[i % len(shuffled)] for i in range(MAX_SLOTS_PER_STATION)]
    return pack_episodes_by_real_duration(picked)


def pack_episodes_by_real_duration(picked: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Pack episodes contiguously across 86400s using real episode durations (zero drift/overlap)."""
    if not picked:
        return []
    out: list[dict[str, Any]] = []
    cursor = 0
    idx = 0
    # No slot cap: short-episode stations (e.g. STN 000's ~5-min episodes)
    # need hundreds of slots to fill the day. A 48-slot cap left the final
    # slot stretched to midnight, so every fresh tune-in landed in the same
    # episode. Durations are clamped to >=120s below, so this loop always
    # terminates within 720 iterations.
    while cursor < SECONDS_PER_DAY:
        ep = picked[idx % len(picked)]
        raw_dur = int(ep.get("durationSec") or 1800)
        dur = max(120, min(14400, raw_dur))
        end_sec = min(SECONDS_PER_DAY, cursor + dur)
        out.append({
            "show": ep["show"],
            "title": ep["title"],
            "audioUrl": ep["audioUrl"],
            "durationSec": raw_dur,
            "startSec": cursor,
            "endSec": end_sec,
            "pubDate": ep["pubDate"],
            "tag": ep["tag"],
        })
        cursor = end_sec
        idx += 1
    # The loop packs until cursor reaches SECONDS_PER_DAY, truncating the
    # final slot at midnight — never stretch a slot past its real duration.
    return out


def compute_easter_date(year: int) -> dt.date:
    """Anonymous Gregorian algorithm (Meeus/Jones/Butcher) for Easter Sunday."""
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return dt.date(year, month, day)


def compute_memorial_day(year: int) -> dt.date:
    d = dt.date(year, 5, 31)
    while d.weekday() != 0:
        d -= dt.timedelta(days=1)
    return d


def compute_thanksgiving_day(year: int) -> dt.date:
    d = dt.date(year, 11, 1)
    while d.weekday() != 3:
        d += dt.timedelta(days=1)
    return d + dt.timedelta(days=21)


def is_event_active(event: dict[str, Any], target_date: dt.date) -> bool:
    rule = event.get("rule") or {}
    rtype = rule.get("type")
    y = target_date.year
    if rtype == "fixed":
        start = dt.date(y, int(rule["startMonth"]), int(rule["startDay"]))
        end = dt.date(y, int(rule["endMonth"]), int(rule["endDay"]))
        return start <= target_date <= end
    if rtype == "fixed_wrap":
        sm, sd = int(rule["startMonth"]), int(rule["startDay"])
        em, ed = int(rule["endMonth"]), int(rule["endDay"])
        if (sm, sd) <= (em, ed):
            return dt.date(y, sm, sd) <= target_date <= dt.date(y, em, ed)
        return target_date >= dt.date(y, sm, sd) or target_date <= dt.date(y, em, ed)
    if rtype == "easter_relative":
        base = compute_easter_date(y)
        return (base + dt.timedelta(days=int(rule["startOffsetDays"]))) <= target_date <= (base + dt.timedelta(days=int(rule["endOffsetDays"])))
    if rtype == "memorial_day_relative":
        base = compute_memorial_day(y)
        return (base + dt.timedelta(days=int(rule["startOffsetDays"]))) <= target_date <= (base + dt.timedelta(days=int(rule["endOffsetDays"])))
    if rtype == "thanksgiving_relative":
        base = compute_thanksgiving_day(y)
        return (base + dt.timedelta(days=int(rule["startOffsetDays"]))) <= target_date <= (base + dt.timedelta(days=int(rule["endOffsetDays"])))
    return False


def _norm_url(u: str) -> str:
    return (u or "").strip().lower().rstrip("/")


def _norm_show(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def assert_spotlight_dedup(events_cfg: dict[str, Any]) -> None:
    """Assert ZERO STN 039 dedicatedFeeds URLs or show names collide with STN 000-037."""
    core_urls: set[str] = {_norm_url(FLAGSHIP_RSS_URL)}
    core_shows: set[str] = {_norm_show(FLAGSHIP_SHOW_NAME)}
    for val in FEEDS.values():
        if isinstance(val, (list, tuple)) and len(val) >= 2:
            core_shows.add(_norm_show(val[0]))
            core_urls.add(_norm_url(val[1]))
    seen_urls: set[str] = set()
    collisions: list[str] = []
    for sp in events_cfg.get("monthlySpotlights", []):
        sid = sp.get("id", "?")
        for feed in sp.get("dedicatedFeeds", []):
            fu = _norm_url(feed.get("url", ""))
            fs = _norm_show(feed.get("show", ""))
            if fu in core_urls or fs in core_shows:
                collisions.append(f"{sid}: '{feed.get('show')}' ({feed.get('url')}) collides with STN 000-037")
            if fu in seen_urls:
                collisions.append(f"{sid}: duplicate spotlight URL {feed.get('url')}")
            seen_urls.add(fu)
    if collisions:
        raise ValueError("STN 039 de-duplication check FAILED: " + "; ".join(collisions))


def fetch_dedicated_feeds(feeds: list[dict[str, Any]], now_utc: dt.datetime, prefix: str) -> list[dict[str, Any]]:
    """Fetch dedicated RSS feeds in parallel and return clean playable episode dicts."""
    if not feeds:
        return []
    out: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    def _job(idx_feed: tuple[int, dict[str, Any]]) -> list[dict[str, Any]]:
        idx, f = idx_feed
        show = str(f.get("show") or "").strip()
        url = str(f.get("url") or "").strip()
        if not show or not url:
            return []
        _, eps = fetch_one_feed(f"{prefix}_{idx}", now_utc, override_show=show, override_url=url)
        return eps[:6]

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for eps in ex.map(_job, enumerate(feeds)):
            for ep in eps:
                au = ep.get("audioUrl", "")
                if not au or au in seen_urls:
                    continue
                if BLOCKED_TITLE_PATTERNS.search(ep.get("title", "")):
                    continue
                seen_urls.add(au)
                out.append(ep)
    return out


def build_curated_station(
    num: str,
    st_id: str,
    bank_id: str,
    bank_name: str,
    freq: str,
    name: str,
    short_name: str,
    tagline: str,
    source_nums: list[str],
    keywords: list[str],
    stations_by_num: dict[str, dict[str, Any]],
    date_str: str,
    dedicated_eps: list[dict[str, Any]] | None = None,
    exclude_keywords: list[str] | None = None,
    strict_keyword_only: bool = False,
    scan_all_core: bool = False,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    ded = list(dedicated_eps or [])
    seen_urls: set[str] = {ep.get("audioUrl", "") for ep in ded if ep.get("audioUrl")}
    kws = [k.lower() for k in keywords if k]
    ex_kws = [k.lower() for k in (exclude_keywords or []) if k]

    if ex_kws:
        ded = [
            ep for ep in ded
            if not any(xk in (ep.get("title", "") + " " + ep.get("description", "")).lower() for xk in ex_kws)
        ]

    # Collect core station candidates (all STN 000-037 including STN 031 when scan_all_core=True)
    scan_keys = sorted(stations_by_num.keys()) if scan_all_core else source_nums
    pool: list[dict[str, Any]] = []
    for snum in scan_keys:
        if snum in ("038", "039"):
            continue
        st = stations_by_num.get(snum)
        if not st:
            continue
        for ep in st.get("episodes", []):
            title = ep.get("title", "")
            if BLOCKED_TITLE_PATTERNS.search(title):
                continue
            url = ep.get("audioUrl", "")
            if not url or url in seen_urls:
                continue
            hay = (title + " " + ep.get("show", "") + " " + ep.get("description", "")).lower()
            if ex_kws and any(xk in hay for xk in ex_kws):
                continue
            seen_urls.add(url)
            pool.append(ep)

    if kws:
        matched_core = [
            ep for ep in pool
            if any(k in (ep.get("title", "") + " " + ep.get("show", "") + " " + ep.get("description", "")).lower() for k in kws)
        ]
        others = [ep for ep in pool if ep not in matched_core]
    else:
        matched_core, others = [], pool

    rng = random.Random(f"aa2400:{st_id}:{date_str}")
    rng.shuffle(ded)
    rng.shuffle(matched_core)
    rng.shuffle(others)

    if strict_keyword_only:
        # Interleave dedicated on-theme episodes + strictly keyword-matched core episodes ONLY
        combined = ded + matched_core
        ordered = combined[:MAX_SLOTS_PER_STATION]
    elif ded:
        ordered = (ded + matched_core)[:MAX_SLOTS_PER_STATION]
    else:
        ordered = (matched_core + others)[:MAX_SLOTS_PER_STATION]

    if not ordered and not strict_keyword_only:
        for st in stations_by_num.values():
            for ep in st.get("episodes", []):
                if not BLOCKED_TITLE_PATTERNS.search(ep.get("title", "")):
                    ordered.append(ep)
                    if len(ordered) >= 8:
                        break
            if len(ordered) >= 8:
                break

    out: dict[str, Any] = {
        "num": num,
        "id": st_id,
        "bankId": bank_id,
        "bank": bank_name,
        "freq": freq,
        "name": name,
        "shortName": short_name,
        "tagline": tagline,
        "episodes": pack_episodes_by_real_duration(ordered),
    }
    if extra:
        out.update(extra)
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

    print(f"Fetching {len(FEEDS)} unique verified RSS feeds for 36 stations ({date_str})...")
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
        picked_f = [flagship_eps[i % len(flagship_eps)] for i in range(MAX_SLOTS_PER_STATION)]
        flagship_slots = pack_episodes_by_real_duration(picked_f)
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

    # Attach Living Radio seasonal event (STN 038) & monthly spotlight (STN 039)
    events_path = Path(os.environ.get("EVENTS_CONFIG", "events.json"))
    if not events_path.exists():
        events_path = Path(__file__).resolve().parent.parent / "events.json"
    if events_path.exists():
        try:
            events_cfg = json.loads(events_path.read_text(encoding="utf-8"))
            assert_spotlight_dedup(events_cfg)
            print("  STN 039 de-duplication check PASSED (0 overlap with STN 000-037).")
            stations_by_num = {s["num"]: s for s in stations_out}
            target_date = et_now.date()
            active_ev = next((ev for ev in events_cfg.get("seasonalEvents", []) if is_event_active(ev, target_date)), None)
            if active_ev:
                sl = events_cfg.get("seasonalSlot", {"num": "038", "freq": "91.7", "bankId": "faith", "bank": "SPECIAL"})
                ev_ded_eps = fetch_dedicated_feeds(active_ev.get("dedicatedFeeds", []), now_utc, f"ev_{active_ev['id']}")
                ev_st = build_curated_station(
                    num=sl["num"],
                    st_id=f"event_{active_ev['id']}_{sl['num']}",
                    bank_id=sl.get("bankId", "faith"),
                    bank_name=sl.get("bank", "SPECIAL"),
                    freq=sl.get("freq", "91.7"),
                    name=active_ev["name"],
                    short_name=active_ev["shortName"],
                    tagline=active_ev["tagline"],
                    source_nums=active_ev.get("sourceStations", ["000", "001", "005"]),
                    keywords=active_ev.get("keywords", []),
                    stations_by_num=stations_by_num,
                    date_str=date_str,
                    dedicated_eps=ev_ded_eps,
                    exclude_keywords=active_ev.get("excludeKeywords", []),
                    strict_keyword_only=bool(active_ev.get("strictKeywordOnly", False)),
                    scan_all_core=bool(active_ev.get("scanAllCoreStations", False)),
                    extra={"isEvent": True, "eventId": active_ev["id"], "eventBadge": "EVENT"},
                )
                stations_out.append(ev_st)
                print(f"  STN {sl['num']} active seasonal event: {active_ev['name']} ({len(ev_ded_eps)} dedicated eps, {len(ev_st['episodes'])} packed slots)")
            month_sp = next((m for m in events_cfg.get("monthlySpotlights", []) if int(m.get("month", 0)) == target_date.month), None)
            if month_sp:
                sp_slot = events_cfg.get("spotlightSlot", {"num": "039", "freq": "91.9", "bankId": "grit", "bank": "SPOTLIGHT"})
                sp_ded_eps = fetch_dedicated_feeds(month_sp.get("dedicatedFeeds", []), now_utc, f"sp_{month_sp['id']}")
                sp_st = build_curated_station(
                    num=sp_slot["num"],
                    st_id=f"spotlight_{month_sp['id']}_{sp_slot['num']}",
                    bank_id=month_sp.get("bankId", sp_slot.get("bankId", "grit")),
                    bank_name=sp_slot.get("bank", "SPOTLIGHT"),
                    freq=sp_slot.get("freq", "91.9"),
                    name=month_sp["name"],
                    short_name=month_sp["shortName"],
                    tagline=month_sp["tagline"],
                    source_nums=month_sp.get("sourceStations", ["000", "012", "013"]),
                    keywords=[],
                    stations_by_num=stations_by_num,
                    date_str=date_str,
                    dedicated_eps=sp_ded_eps,
                    extra={"isSpotlight": True, "spotlightId": month_sp["id"], "eventBadge": "SPOTLIGHT"},
                )
                stations_out.append(sp_st)
                print(f"  STN {sp_slot['num']} monthly spotlight: {month_sp['name']} ({len(sp_ded_eps)} brand-new eps, {len(sp_st['episodes'])} packed slots)")
        except Exception as exc:
            print(f"  [WARN] events.json processing skipped: {exc}", file=sys.stderr)

    # Exact ET broadcast-day midnight converted to UTC ISO epoch
    et_midnight = et_now.replace(hour=0, minute=0, second=0, microsecond=0)
    broadcast_epoch_utc = et_midnight.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    weekly_blocks_meta: list[dict[str, Any]] = []
    if events_path.exists():
        try:
            _ec = json.loads(events_path.read_text(encoding="utf-8"))
            weekly_blocks_meta = list(_ec.get("weeklyBlocks") or [])
        except Exception:
            weekly_blocks_meta = []

    payload = {
        "brand": "AA-2400 Radio",
        "model": "AA-2400",
        "stationCount": len(stations_out),
        "generatedAt": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "broadcastEpochUtc": broadcast_epoch_utc,
        "date": date_str,
        "timezone": "America/New_York",
        "totalDurationSec": SECONDS_PER_DAY,
        "weeklyBlocksCount": len(weekly_blocks_meta),
        "weeklyBlocks": weekly_blocks_meta,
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
