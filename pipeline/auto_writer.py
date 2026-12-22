#!/usr/bin/env python3
"""Backup script writer. Runs in GitHub Actions every morning after Claude's writing slot and
does nothing if today's scripts are already in queue/. Otherwise it writes them itself, so the
channel keeps posting even if the Claude subscription ends.

    python3 pipeline/auto_writer.py             # write today's scripts if none exist
    python3 pipeline/auto_writer.py --force     # write even if today's queue is not empty
    python3 pipeline/auto_writer.py --dry-run   # write into out/backup/ instead of queue/

Free pieces only: Google Gemini's free API (secret GEMINI_WRITER_KEY), Google Trends and
Wikipedia's most-read lists for topics, and the Wikipedia article as the only source of facts.
Visuals come from the tested 3D worlds in backup_templates.py plus free-licence photos.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import backup_templates as B  # noqa: E402
import validate  # noqa: E402
from common import POSTED, QUEUE, ROOT, load_config, local_tz, now_utc, parse_time, posted_records, read_json  # noqa: E402

UA = "insta-auto-videos-backup-writer/1.0 (https://github.com/johnbosdk/insta-auto-videos)"
GEMINI = "https://generativelanguage.googleapis.com/v1beta"
LANG_CYCLE = ["hinglish", "hi", "hinglish", "hinglish", "hi", "hinglish", "hinglish", "hi", "hinglish", "hi"]  # Hindi-speaking audience
BLOCK = re.compile(r"\b(death|dies|died|dead|killed|murder|shooting|attack|war|terror|bomb|crash|disaster|earthquake|flood|"
                   r"election|minister|party|politic|president|prime minister|parliament|religio|temple|mosque|church|caste|"
                   r"vaccine|disease|cancer|covid|drug|crypto|bitcoin|betting|lottery|stock tip|sex|porn|nude|affair|divorce|"
                   r"arrest|court|lawsuit|scandal|rape|suicide)", re.I)


# ------------------------------------------------------------------ small HTTP helpers
def get(url, headers=None, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def get_json(url, headers=None):
    return json.loads(get(url, headers).decode("utf-8"))


# ------------------------------------------------------------------ topic sources
def google_trends(geo):
    try:
        root = ET.fromstring(get(f"https://trends.google.com/trending/rss?geo={geo}"))
    except Exception as e:  # noqa: BLE001
        print(f"trends {geo}: {e}")
        return []
    ns = {"ht": "https://trends.google.com/trending/rss"}
    out = []
    for it in root.iter("item"):
        news = [n.findtext("ht:news_item_title", default="", namespaces=ns) for n in it.findall("ht:news_item", ns)]
        out.append({"title": it.findtext("title", default=""), "where": geo, "news": [x for x in news if x][:2]})
    return out[:20]


def wiki_most_read():
    day = now_utc() - timedelta(days=1)
    try:
        d = get_json(f"https://api.wikimedia.org/feed/v1/wikipedia/en/featured/{day:%Y/%m/%d}")
    except Exception as e:  # noqa: BLE001
        print(f"wikipedia most-read: {e}")
        return []
    arts = (d.get("mostread") or {}).get("articles") or []
    return [{"title": a.get("normalizedtitle") or a.get("title", ""), "where": "wikipedia",
             "about": (a.get("description") or "")[:80]} for a in arts[:25]]


def wiki_article(title):
    """(title, url, plain text) of an English Wikipedia article, or None."""
    q = urllib.parse.urlencode({"action": "query", "prop": "extracts|info|pageprops", "explaintext": 1,
                                "exsectionformat": "plain", "inprop": "url", "redirects": 1, "titles": title,
                                "format": "json", "formatversion": 2})
    try:
        pages = get_json(f"https://en.wikipedia.org/w/api.php?{q}")["query"]["pages"]
    except Exception as e:  # noqa: BLE001
        print(f"wikipedia {title}: {e}")
        return None
    p = pages[0] if pages else {}
    text = p.get("extract") or ""
    if p.get("missing") or "disambiguation" in (p.get("pageprops") or {}) or len(text) < 1500:
        return None
    text = re.split(r"\n(See also|References|External links|Notes|Further reading)\n", text)[0]
    return p.get("title", title), p.get("fullurl") or f"https://en.wikipedia.org/wiki/{urllib.parse.quote(title)}", text[:9000]


# ------------------------------------------------------------------ Gemini (free tier)
class Gemini:
    def __init__(self, key, model=None):
        self.key, self.last = key, 0.0
        self.models = [model] if model else self.ranked_models()
        self.i = 0
        print(f"gemini models, best first: {self.models[:4]}")

    @property
    def model(self):
        return self.models[self.i % len(self.models)]

    def ranked_models(self):
        data = get_json(f"{GEMINI}/models?pageSize=200", {"x-goog-api-key": self.key})
        names = [m["name"].split("/", 1)[-1] for m in data.get("models", [])
                 if "generateContent" in (m.get("supportedGenerationMethods") or [])]

        def score(n):
            low = n.lower()
            if "gemini" not in low or "flash" not in low:
                return None
            if any(b in low for b in ("image", "tts", "live", "audio", "embedding", "robotics")):
                return None
            m = re.search(r"gemini-(\d+)(?:\.(\d+))?", low)
            ver = (int(m.group(1)), int(m.group(2) or 0)) if m else (0, 0)
            stable = 0 if ("preview" in low or "exp" in low) else 1
            return (stable, 0 if "lite" in low else 1, ver, -len(low))

        ranked = [n for _, n in sorted(((score(n), n) for n in names if score(n) is not None), reverse=True)]
        if not ranked:
            raise RuntimeError("no Gemini Flash model is available to this key")
        return ranked[:6]

    def ask(self, system, prompt, temperature=0.7):
        body = {"systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": temperature}}
        fails = 0
        for attempt in range(8):
            wait = 13 - (time.time() - self.last)          # the free tier allows only a few requests a minute
            if wait > 0:
                time.sleep(wait)
            self.last = time.time()
            req = urllib.request.Request(f"{GEMINI}/models/{self.model}:generateContent",
                                         data=json.dumps(body).encode(), method="POST",
                                         headers={"Content-Type": "application/json", "x-goog-api-key": self.key,
                                                  "User-Agent": UA})
            try:
                with urllib.request.urlopen(req, timeout=240) as r:
                    d = json.loads(r.read().decode("utf-8"))
                parts = d["candidates"][0]["content"]["parts"]
                text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
                return json.loads(re.sub(r"^```(json)?|```$", "", text.strip()).strip())
            except urllib.error.HTTPError as e:
                msg = e.read().decode("utf-8", "replace")[:300]
                if e.code in (403, 404) and len(self.models) > 1:   # listed, but retired or not open to this key
                    gone = self.models.pop(self.i % len(self.models))
                    print(f"gemini {e.code} on {gone} (retired or closed); switching to {self.model}")
                    continue
                if e.code not in (429, 500, 502, 503, 504):
                    raise RuntimeError(f"gemini {e.code}: {msg}") from None
                why = f"busy ({e.code})"
            except (TimeoutError, urllib.error.URLError, ConnectionError) as e:
                why = f"no answer ({e})"
            except (KeyError, IndexError, json.JSONDecodeError) as e:
                why = f"no usable JSON ({e})"
            fails += 1
            if fails % 2 == 0 and len(self.models) > 1:     # this model keeps failing: try the next free one
                self.i += 1
                print(f"gemini {why}; switching to {self.model}")
            else:
                print(f"gemini {why}; waiting")
                time.sleep(20 * fails)
        raise RuntimeError("gemini did not answer")


def lead_image(article):
    """File name of the Wikipedia article's main picture (it must also be a free file on Commons to be used)."""
    q = urllib.parse.urlencode({"action": "query", "prop": "pageimages", "piprop": "name", "redirects": 1,
                                "titles": article, "format": "json", "formatversion": 2})
    try:
        pages = get_json(f"https://en.wikipedia.org/w/api.php?{q}")["query"]["pages"]
        return (pages[0] if pages else {}).get("pageimage")
    except Exception as e:  # noqa: BLE001
        print(f"lead image for {article}: {e}")
        return None


def subject_photos(article, queries, used=None):
    """For each photo scene, one exact free Commons photo of the subject (different for every scene).

    queries: one list of search words per photo scene (best first). The article's own main picture
    goes first, then each scene's words, then the article title. Returns File: titles or None."""
    import images
    used = set(used or [])
    out = []
    lead = lead_image(article)
    words = {w for w in re.findall(r"[a-z]{4,}", article.lower())}
    if lead and not words & set(re.findall(r"[a-z]{4,}", lead.lower())):   # main picture about something else
        print(f"skipping the article's main picture (not about '{article}'): {lead[:60]}")
        lead = None
    for k, qs in enumerate(queries):
        pick = None
        tries = ([{"title": lead}] if lead and k == 0 else []) + [{"query": q} for q in qs if q] + [{"query": article}]
        for t in tries:
            try:
                pages = images._candidates(**t)
            except Exception as e:  # noqa: BLE001
                print(f"photo search failed for {t}: {e}")
                continue
            for pg in pages:
                title = pg.get("title")
                if title and title not in used and images.check(pg)[0]:
                    pick = title
                    break
            if pick:
                break
        if pick:
            used.add(pick)
        out.append(pick)
    return out


def photo_available(query):
    """True if Wikimedia Commons has a photo for this query that the renderer may use."""
    try:
        import images
        return any(images.check(p)[0] for p in images._candidates(query=query))
    except Exception as e:  # noqa: BLE001
        print(f"photo check failed for '{query}': {e}")
        return False


# ------------------------------------------------------------------ prompts
RULES = """You write scripts for short vertical explainer videos (Instagram Reels) for an Indian channel.
Hard rules:
- Use ONLY facts from the FACTS text you are given. Never invent numbers, dates, names or claims.
- The hook (scene 1) is 16 words or fewer and spoken in under 3 seconds: a surprising fact, a bold
  number or a question. No greetings, no "in this video".
- Write a STORY a friend would tell, not slide headlines: hook (scene 1) -> start the answer at once
  (scene 2) -> the explanation step by step, cause then effect, each scene following from the last with
  linking words (because, so, now imagine, that means / क्योंकि, इसलिए, अब सोचिए, यानी) -> one everyday
  comparison for the hardest part -> the payoff that answers the hook -> one line to remember that leads
  back into the hook.
- 6 to 8 scenes, 55 to 75 spoken words in total (22-30 seconds; longer reels were abandoned before the answer). Start answering in scene 2, explain ONE mechanism only, and save the most surprising detail for the second-last scene. Each scene is ONE short COMPLETE spoken
  sentence with a verb (5 to 14 words, 2 to 4 seconds) about ONE thing that can be shown: whenever the words
  move to a new place, time of day or object, start a new scene, so the picture changes exactly when the
  words change. Never headline fragments or lists of noun phrases.
- Everyday spoken language, as people really talk; address the viewer as "aap". Explain every technical
  word in plain words the first time, or replace it.
- Never use these stock lines: "asli kamaal aakhir mein", "aur aakhir mein ek badi galti", "aaiye jaante
  hain", "janiye", "doston", "kya aap jaante hain".
- Honest hook: the video must fully answer it. No exaggeration, no clickbait.
- The LAST scene asks the viewer ONE genuine question about their own life, city or guess, answerable in a
  few words, and ends with ? (e.g. "आपके शहर में आज सूरज कितने बजे ढला?", "आपको क्या लगता है, ये कैसे होता है?").
- Never say like, share, send, comment, tag, save or follow anywhere: the question alone invites answers.
- You may use [short pause], [pause] and <breath> (1-2 per scene) and the character … for suspense.
- Every sentence ends with . ? ! or ।
- No braces, no backslashes, no quotes from songs, films, books or articles.
- "show" is the on-screen headline: 2 to 6 words, with exactly one key word wrapped in *stars*.
- "emoji": one common emoji for the scene.
- "visual": ONE English sentence (12 to 30 words) for a realistic, cinematic 3D-rendered MOVING shot that
  shows exactly what THIS scene's words say. Name the place, object and time of day the words mention:
  words say Delhi -> a recognisable Delhi landmark or street; words say early morning -> dawn light, mist,
  the sun just rising; words say the Earth's tilted axis -> the Earth tilted on its axis in space. Say what
  moves (the sun sinking, mist drifting, clouds rolling, the camera slowly flying over the city).
  Never people, faces, hands, text, letters, numbers, logos, brands or flags, and never clocks, watches,
  calendars, screens, signs or maps: AI pictures can't draw their numbers correctly.
- "big": only when the scene says one exact number, time or date: that figure, at most 18 characters
  ("5:27 PM", "22 Dec", "23.4°", "24 h 30 s"). It appears large on screen while it is said. Otherwise leave it out.
- "clip": 2 to 5 plain English words for real stock footage of what should be moving on screen in this
  scene (e.g. "storm clouds lightning", "ocean waves rocks", "car engine pistons"). No people.
- "image_query": 2 to 5 plain English words for a real photo of what the scene talks about (an object,
  place, machine, animal or landscape; never a person, logo, poster or screenshot).
- caption: first line a keyword-rich title, second line one plain sentence with the key fact, last line the
  same closing question as the last scene.
- hashtags: 3 to 5 specific hashtags (not #viral or #fyp).
- label: one short tag such as Explained, Science, Tech, Space, Money, Jaano Kyun.
"""

LANG_RULES = {
    "en": "Language: simple, natural English. Each scene has 'say' (the narration).",
    "hinglish": ("Language: Hinglish, the way young Indians talk. Each scene has 'say' = the narration in "
                 "Devanagari script (English words written in Devanagari too, e.g. लाइट, सिस्टम), and 'say_roman' = "
                 "exactly the same sentence in Roman-script Hinglish for the captions. 'show', caption and "
                 "hashtags are in Roman Hinglish. Write numbers as digits (3, 50)."),
    "hi": ("Language: simple everyday Hindi in Devanagari for 'say', 'show' and the caption. English loanwords "
           "that people really use are fine."),
}

SCHEMA = """Answer with JSON only:
{"title": "...", "label": "...", "scenes": [{"show": "...", "say": "...", "say_roman": "(Hinglish only)",
"pace": "fast|slow (optional)", "emoji": "...", "image_query": "...", "clip": "...", "visual": "...", "big": "..."}], "caption": "...", "hashtags": ["#..."],
"pronounce": {"UnusualName": "how to say it"}}
If the FACTS are not enough for an accurate, interesting video, answer {"skip": true, "reason": "..."}."""


def choose_topics(gm, candidates, recent, prev_cats, want):
    import competitors
    hooks = competitors.top_hooks(10, block=BLOCK)
    inspiration = ("Hooks doing best right now on similar Indian explainer channels (for the STYLE of hook and "
                   "kind of topic only: never copy their wording, never remake their exact video):\n"
                   + json.dumps(hooks, ensure_ascii=False)) if hooks else ""
    system = ("You pick topics for a curiosity explainer channel whose bio says 'Science • Tech • Duniya ke raaz': "
              "science, space, tech and engineering, nature, wonders of the world, and everyday 'why' and 'how' "
              "questions. Answer with JSON only.")
    prompt = f"""Today's trending searches and most-read articles:
{json.dumps(candidates, ensure_ascii=False)}

Recently posted (do not repeat these topics): {json.dumps(recent, ensure_ascii=False)}
{inspiration}
Categories of the last two posts, in order: {json.dumps(prev_cats)}

Pick {want + 4} topics, in posting order, and say each one's niche. For each give an existing English Wikipedia article that explains it.
- TREND FIRST (20 Dec 2026, from this channel's own numbers): every reel that reached ~1,000 people rode
  something India was talking about that day (fog delaying flights, the IPL auction, dew in a night match,
  first snow in Srinagar, the first flight's anniversary); every evergreen topic stopped at ~120-160. So
  about half of the {want} topics must hook onto one of today's trends, cricket matches, weather in the news
  (fog, cold wave, smog), viral tech or science news or a famous anniversary, and explain the science, tech
  or "how" behind it. The hook names the trend in its first words ("आज के India vs Zimbabwe मैच में…",
  "दिल्ली के कोहरे में…"). The other half: an everyday thing the viewer sees or uses, one 'how is it built / why is it there / what if it failed' question, with a mechanism that can be shown moving. Only when no trend fits, an evergreen topic.
- Every topic belongs to one of these 12 niches; the {want} topics for today use different niches:
1. Ye kaise banta hai? (engineering marvels): how huge things are built or work: bridges in deep rivers, tunnels, dams, giant girders, ships, rockets, skyscrapers.
2. Roz dekhte ho, matlab pata hai? (everyday things decoded): things people see daily without knowing why: road markings, plates on power towers, train wire zigzag, petrol nozzle click, holes in things.
3. Ghar aur sadak ki safety ka science: practical, calm safety science: why not to leave the gas regulator on, why a closed room with an angithi or heater is dangerous in winter, lift and electricity safety; accurate, no medical advice, no fear-mongering, no news of deaths.
4. Plane aur train ke raaz: aviation and Indian Railways curiosities: fog landings, tower lights, why rails have gaps, how pilots see at night.
5. Agar aisa ho jaaye toh? (science what-ifs): science thought experiments: what if the Moon disappeared, what if Earth stopped spinning, what if all ice melted.
6. Jaanwaron ki superpowers: animal abilities explained: how owls see at night, why cats land on their feet, how bats fly in the dark, how a krait hunts.
7. Brahmand ke raaz (space wonders): black holes, life on the ISS, why the night sky is dark, why the Moon always shows one face.
8. Phone aur gadgets ke andar: how everyday tech works: phone night mode, why phones heat up, how UPI moves money, how to spot a hidden camera in a hotel room.
9. Mausam ka science: weather people feel right now: fog and smog, why winter mornings are coldest, lightning, rainbows, monsoon.
10. Duniya ki ajeeb jagah: strange real places and how science explains them: pink lakes, moving rocks, glowing beaches, a fire that never stops.
11. Insaani shareer ki curiosities: harmless body curiosities only: why we yawn, why fingers wrinkle in water, why we get goosebumps; never illness, symptoms, treatment, diet or medicine.
12. Inventions ki kahani: how everyday inventions began and how they work: the first flight, the zip, the microwave, the lift.
- Only science, space, tech and engineering, nature, animals, weather, wonders of the world, inventions and everyday "why/how" topics.
  A trend about sport, money, prices, films or news may only be used for its science (why a cricket ball
  swings, why fog delays flights), never for the event itself.
- Never pick: deaths, disasters, crime, violence, wars, elections, politicians, parties, religion, caste,
  health or medical claims, vaccines, drugs, investment or crypto or betting tips, adult content, private
  people, celebrity gossip, sports results, auctions, prices or business news.
- category is one of {sorted(validate.CATEGORIES)}. Each topic's category must differ from the two before
  it (the last two posts count). Use as many different categories as you can.
JSON: {{"topics": [{{"niche": 1, "category": "...", "wikipedia_title": "...", "angle": "one line"}}]}}"""
    return gm.ask(system, prompt, temperature=0.8).get("topics") or []


def write_script(gm, topic, facts, lang, feedback=None, previous=None):
    prompt = (f"{LANG_RULES[lang]}\n\nTopic: {topic['angle']}\nCategory: {topic['category']}\n\n"
              f"FACTS (from Wikipedia, '{facts[0]}'):\n{facts[2]}\n\n{SCHEMA}")
    if feedback:
        prompt += ("\n\nYour previous answer had these problems. Fix all of them and answer with the full JSON "
                   f"again:\n- " + "\n- ".join(feedback) + f"\n\nPrevious answer:\n{json.dumps(previous, ensure_ascii=False)}")
    return gm.ask(RULES, prompt, temperature=0.6 if not feedback else 0.3)


def hook_pass(gm, script, lang):
    """Hook Writer Agent: 10 hook options for scene 1, scored; the best one replaces the first draft's hook."""
    import competitors
    import hooks
    sc = script["scenes"]
    lines = "\n".join(f"{i + 1}. {x.get('say_roman') or x['say']}" for i, x in enumerate(sc))
    examples = competitors.top_hooks(8, block=BLOCK)
    roman = lang == "hinglish"
    prompt = f"""{LANG_RULES[lang]}

The video, scene by scene (what the voice says):
{lines}

Its last line loops back into the first line when the reel replays.
Hook styles that work right now on similar channels: {hooks.STYLES}
Real examples (for style only, never copy them): {json.dumps(examples, ensure_ascii=False)}

Write 10 different hooks for scene 1. Each has:
- "say": the spoken first line, 14 words or fewer (under 3 seconds){', in Devanagari' if lang != 'en' else ''}
{'- "say_roman": the same line in Roman letters' + chr(10) if roman else ''}- "show": 2-6 words on screen{' in Roman letters' if roman else ''}, with the key word in *asterisks*
- "style": which style it uses
Rules: the video must answer it fully and honestly, using only facts in the scenes above. No clickbait, no
exaggeration, no emoji, and never ask viewers to like, comment, share or follow. A concrete number, place or
everyday object beats a vague claim.
Then give "best": the index of the option most likely to keep viewers watching. If the last line no longer
leads back into that hook, also give "loop_line"{' and "loop_line_roman"' if roman else ''}: the last scene rewritten (same facts) so it does.
JSON: {{"options": [{{"say": "...", {'"say_roman": "...", ' if roman else ''}"show": "...", "style": "..."}}], "best": 0, "loop_line": ""}}"""
    res = gm.ask("You are the hook writer for an Indian curiosity explainer Reels channel. Answer with JSON only.",
                 prompt, temperature=0.8)
    opts = [o for o in (res.get("options") or []) if isinstance(o, dict) and o.get("say") and o.get("show")]
    orig = {"say": sc[0]["say"], "say_roman": sc[0].get("say_roman"), "show": sc[0].get("show", ""), "style": "first draft"}
    best_i = res.get("best") if isinstance(res.get("best"), int) else -1
    scored = []
    for i, o in enumerate([orig] + opts):
        pts, why = hooks.score(o["say"], o["show"])
        if roman and i > 0 and not o.get("say_roman"):
            pts = 0
        scored.append((pts + (1 if i - 1 == best_i and pts else 0), pts, i, o, why))
    scored.sort(key=lambda t: (t[0], -t[2]), reverse=True)
    script["hook_options"] = [{"say": o["say"], "show": o["show"], "score": pts, "style": o.get("style", "")}
                              for _, pts, _, o, _ in scored[:10]]
    top = scored[0]
    if top[2] == 0:
        print(f"hook writer: kept the first draft's hook ({top[1]}/10)")
        return script
    new = json.loads(json.dumps(script))
    first = new["scenes"][0]
    first.update(say=top[3]["say"], show=top[3]["show"])
    if roman:
        first["say_roman"] = top[3]["say_roman"]
    trial = [new]
    if res.get("loop_line") and (not roman or res.get("loop_line_roman")):
        looped = json.loads(json.dumps(new))
        looped["scenes"][-1]["say"] = res["loop_line"]
        if roman:
            looped["scenes"][-1]["say_roman"] = res["loop_line_roman"]
        trial.insert(0, looped)
    for cand in trial:
        if not validate.problems(cand):
            print(f"hook writer: {top[1]}/10 '{top[3]['show']}' replaces the draft's {scored[[t[2] for t in scored].index(0)][1]}/10")
            return cand
    print("hook writer: best option didn't pass the checks, kept the first draft's hook")
    return script


def assemble(draft, topic, facts, lang, sid, post_at, seed):
    scenes_in = [s for s in draft.get("scenes") or [] if isinstance(s, dict)][:14]   # 8-14 short scenes now
    plan, photo_slots = B.visuals(topic["category"], max(len(scenes_in), 1), seed=seed)
    real = load_config().get("real_images", True) is not False     # off: realistic 3D only, no photos or clips
    slots_in = [i for i in photo_slots if i < len(scenes_in)] if real else []
    picks = subject_photos(facts[0], [[str(scenes_in[i].get("image_query") or "")[:60]] for i in slots_in])
    photos = {i: t for i, t in zip(slots_in, picks) if t}
    print(f"{sid}: {len(photos)} photo scenes of '{facts[0]}': {list(photos.values())}")
    scenes = []
    for i, (s, vis) in enumerate(zip(scenes_in, plan)):
        sc = {k: str(s[k]) for k in ("show", "say", "say_roman", "emoji") if s.get(k)}
        if s.get("pace") in ("fast", "slow"):
            sc["pace"] = s["pace"]
        if lang != "hinglish":
            sc.pop("say_roman", None)
        if i in photo_slots and photos.get(i):
            sc["image"] = photos[i]                       # an exact, licence-checked photo of the subject
            if s.get("image_query"):
                sc["image_query"] = str(s["image_query"])[:60]
        else:
            sc.update(vis)
            if real and 0 < i < len(scenes_in) - 1 and s.get("clip"):   # real footage first; 3D shot as fallback
                sc["video_query"] = str(s["clip"])[:60]
        if s.get("visual"):                                  # realistic 3D picture made on Kaggle (render.py)
            sc["visual"] = str(s["visual"])[:300]
        if s.get("big") and len(str(s["big"])) <= 18:      # exact figure shown large while it is said
            sc["big"] = str(s["big"])
        scenes.append(sc)
    # the 3D world must be defined by scene 1 (index 0); photo scenes never sit at index 0
    tags = [t if str(t).startswith("#") else "#" + str(t) for t in (draft.get("hashtags") or [])][:5]
    tags = [re.sub(r"[^\w#]", "", t) for t in tags if re.sub(r"[^\w]", "", t)]
    pron = {str(k): str(v) for k, v in (draft.get("pronounce") or {}).items() if str(k).strip() and str(v).strip()}
    return {"id": sid, "post_at": post_at, "lang": lang, "category": topic["category"], "style": "3d",
            "writer": "backup", "pronounce": pron, "label": str(draft.get("label") or "Explained")[:24],
            "title": str(draft.get("title") or topic["angle"])[:120], "scenes": scenes,
            "caption": str(draft.get("caption") or "")[:1800], "hashtags": tags or ["#explained"],
            "sources": [facts[1]]}


# ------------------------------------------------------------------ the day's plan
def todays_slots(cfg, now, day=None):
    tz = local_tz(cfg)
    today = day or now.astimezone(tz).date()
    n = int(cfg.get("posts_per_day", 3))
    times = sorted(cfg.get("default_post_times_ist", ["09:00", "14:00", "20:00"])[:n])
    slots = []
    for hm in times:
        h, m = map(int, hm.split(":"))
        t = datetime(today.year, today.month, today.day, h, m, tzinfo=tz)
        if t < now + timedelta(minutes=20):             # too late for this slot: use the next free hour instead
            t = (now + timedelta(minutes=40)).astimezone(tz).replace(second=0, microsecond=0)
        slots.append(t)
    out, last = [], None                                 # keep posts at least 2 hours apart
    for t in sorted(slots):
        if last and t < last + timedelta(hours=2):
            t = last + timedelta(hours=2)
        if t.date() == today:
            out.append(t)
        last = t
    return today, out


def queued_for(day, tz):
    out = []
    for f in QUEUE.glob("*.json"):
        try:
            if parse_time(read_json(f)["post_at"]).astimezone(tz).date() == day:
                out.append(f)
        except Exception:  # noqa: BLE001
            continue
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--date", help="plan this day (YYYY-MM-DD) instead of today, for tests")
    ap.add_argument("--check-sources", action="store_true", help="only test the topic and fact sources")
    ap.add_argument("--morning", action="store_true",
                    help="run the evening before: write tomorrow's early reel(s) (slots before 12:00 IST) only")
    a = ap.parse_args()
    if a.check_sources:
        c = google_trends("IN") + google_trends("US") + wiki_most_read()
        ok = [x for x in c if not BLOCK.search(json.dumps(x))]
        print(f"{len(c)} candidates, {len(ok)} after the safety filter; sample: {[x['title'] for x in ok[:8]]}")
        art = wiki_article("Rayleigh scattering")
        print("wikipedia article:", (art[0], art[1], len(art[2])) if art else None)
        for subject, words in (("Snowflake", "snow crystal macro"), ("Runaway truck ramp", "gravel escape ramp"),
                               ("Weather radar", "doppler radar dome")):
            print(f"photos of {subject}: {subject_photos(subject, [[words], [''], ['']])}")
        return 0 if ok and art else 1
    cfg = load_config()
    bw = cfg.get("backup_writer") or {}
    if cfg.get("paused") or not cfg.get("instagram_connected") or bw.get("enabled") is False:
        print("backup writer: nothing to do (paused, not connected or switched off)")
        return 0
    tz, now = local_tz(cfg), now_utc()
    local = now.astimezone(tz)
    if not a.date and not a.force and not a.morning and (local.hour, local.minute) < (7, 30):
        print(f"backup writer: {local:%H:%M} is too early: Claude's writer runs at 06:38, "
              "so today's backup scripts are only written from 07:30")
        return 0
    day = datetime.strptime(a.date, "%Y-%m-%d").date() if a.date else None
    if a.morning and not day:
        day = local.date() + timedelta(days=1)
    today, slots = todays_slots(cfg, now, day)
    if a.morning:                     # 19 Dec 2026: the 06:00 reel is written the evening before
        slots = [s for s in slots if s.hour < 12]
    have = queued_for(today, tz)
    done_today = [r for r in posted_records() if parse_time(r["posted_at"]).astimezone(tz).date() == today]
    taken = []
    for f in have:
        try:
            taken.append(parse_time(read_json(f)["post_at"]))
        except Exception:  # noqa: BLE001
            pass
    taken += [parse_time(r.get("post_at") or r["posted_at"]) for r in done_today]
    if not a.force:
        # 19 Dec 2026 fix: count first. Past slots get moved to later hours by todays_slots, so matching times
        # alone made a 5th reel at 23:10 when the day's 4 were already queued or posted.
        free = len(slots) - len(have) - len(done_today)
        slots = [s for s in slots if all(abs((s - x).total_seconds()) > 45 * 60 for x in taken)]
        slots = [s for s in slots if s.astimezone(tz).hour < 23][:max(free, 0)]   # never a late-night extra
    if not slots and not a.force:
        print(f"backup writer: the day's scripts already exist ({len(have)} queued, {len(done_today)} posted), nothing to do")
        return 0
    if not slots:
        print("backup writer: no posting slots left today")
        return 0
    key = os.environ.get("GEMINI_WRITER_KEY")
    if not key:
        print("backup writer: needed today, but the GEMINI_WRITER_KEY secret is not set")
        return 1
    gm = Gemini(key, bw.get("model"))

    recs = posted_records()
    recent = [r.get("title", "") for r in recs[-30:]]
    prev_cats = [r["category"] for r in recs if r.get("category")][-2:]
    candidates = google_trends("IN") + google_trends("US") + wiki_most_read()
    candidates = [c for c in candidates if not BLOCK.search(json.dumps(c))][:50]
    print(f"{len(candidates)} trending candidates")
    topics = choose_topics(gm, candidates, recent, prev_cats, len(slots))

    out_dir = ROOT / "out" / "backup" if a.dry_run else QUEUE
    out_dir.mkdir(parents=True, exist_ok=True)
    written, seq, used = [], list(prev_cats), set()
    doy = today.timetuple().tm_yday
    langs = LANG_CYCLE[:len(slots)]
    for topic in topics:
        if len(written) >= len(slots):
            break
        cat = topic.get("category")
        if cat not in validate.CATEGORIES or cat in seq[-2:] or BLOCK.search(json.dumps(topic)):
            continue
        if any(topic.get("wikipedia_title", "").lower() in t.lower() for t in recent if t):
            continue
        facts = wiki_article(topic.get("wikipedia_title", ""))
        if facts and facts[0] in used:
            continue
        if not facts:
            print(f"skip {topic.get('wikipedia_title')}: no usable Wikipedia article")
            continue
        k = len(written)
        lang, slot = langs[k], slots[k]
        slug = re.sub(r"[^a-z0-9]+", "-", facts[0].lower()).strip("-")[:40] or "topic"
        sid = f"{today:%Y-%m-%d}-{k + 1:02d}-{slug}"
        draft, script, issues = None, None, None
        for attempt in range(3):
            try:
                draft = write_script(gm, topic, facts, lang, issues, draft)
            except Exception as e:  # noqa: BLE001
                print(f"skip {facts[0]}: {e}")
                draft = None
                break
            if not isinstance(draft, dict):
                draft = {"scenes": []}
            if draft.get("skip"):
                print(f"skip {facts[0]}: {draft.get('reason')}")
                draft = None
                break
            script = assemble(draft, topic, facts, lang, sid, slot.isoformat(), seed=doy + k)
            issues = validate.problems(script)
            if not issues:
                break
            print(f"{sid}: fixing {len(issues)} problems")
        if not draft or issues:
            if issues:
                print(f"skip {facts[0]}: still invalid: {issues[:3]}")
            continue
        for go in (1, 2):                         # one retry: a busy or retired model shouldn't cost the hook
            try:
                script = hook_pass(gm, script, lang)
                break
            except Exception as e:  # noqa: BLE001
                print(f"{sid}: hook writer {'failed, trying again' if go == 1 else 'skipped'}: {str(e)[:160]}")
        (out_dir / f"{sid}.json").write_text(json.dumps(script, ensure_ascii=False, indent=1), encoding="utf-8")
        written.append(sid)
        seq.append(cat)
        used.add(facts[0])
        print(f"wrote {sid}: {slot:%H:%M} IST, {lang}, {cat}, {script['title']}")
    print(f"backup writer: {len(written)} of {len(slots)} scripts written")
    return 0 if written else 1


if __name__ == "__main__":
    sys.exit(main())
