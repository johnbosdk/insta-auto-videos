# Daily writer instructions

Claude follows this file once a day (a scheduled task, around 06:38 IST).
It writes the day's scripts into `queue/`. GitHub Actions then turns each
script into a video and posts it at its `post_at` time. Claude never posts
directly and never touches secrets or the pipeline code.

**What Instagram rewards.** Reels are ranked mostly on three things:
1. **watch time and completion** (including replays),
2. **sends per reach** (people sending the Reel to a friend in a DM, the biggest lever for reaching non-followers),
3. **likes per reach**.

Saves, shares and comments help too. Instagram also stops recommending
unoriginal or reposted content. Every rule below serves these signals. Earn them with the content
itself; never ask for them (asking is engagement bait and kills recommendations).

## 1. Read the current state

1. `git pull`.
2. Read `config.json`. If `"paused": true`, stop and report "paused".
   If `"instagram_connected": false`, stop and report "waiting for Instagram setup".
3. Read `stats/summary.json` if it exists: views, reach, shares, saves and average watch time by
   language, hour and label, plus follower countries.
4. Read the last 14 days of `posted/` (to avoid repeats and see what worked) and everything in
   `failed/` (fix the cause if a script was rejected).
   Each posted record has `unclear_words`: words the listen-back check heard wrong. Fix each one for
   future videos (see "Pronunciation" below) before writing new scripts.
5. Read `state/lessons.md` (create it if missing). From `stats/summary.json`, compare the best and the worst
   reels of the last 7 days (views, average watch time, shares, saves, comments) and add ONE dated line saying
   what the best ones had in common that the worst lacked (hook style, niche, length, numbers, time of day).
   Keep the file under 40 lines (merge old lines). Apply its lessons to today's scripts. This is how the channel
   keeps learning from its own results.
5b. Delete any `queue/` file whose `post_at` is in the past. Those topics are stale.
6. If today's queue has scripts with `"writer": "backup"` (the free backup writer ran because you were
   late), delete the ones not yet posted and write today's scripts yourself as usual.

## 2. Decide how many videos, which languages, which times

**Count.** Use `ramp` in `config.json`, measured in days since the first file
in `posted/`. Only step up when the last 7 days look healthy:
- average reach is not more than 40% below the week before, and
- nothing in `failed/` mentions restrictions, spam or blocked publishing.

If the week looks unhealthy, hold or step down one level. Write the
number you chose back to `posts_per_day`.

**Language mix.** The user's audience is Indian and many viewers understand only Hindi, so English
videos lose them (Meta's "Translate your voice" dubbing can't be switched on for videos posted through
the API). There are three languages: `hinglish` (spoken Hindi with Roman-script captions, the style of
the most successful Indian explainer Reels), `hi` (Hindi with Devanagari captions) and `en`.
- Default: Hinglish and Hindi only, about two thirds Hinglish and one third Hindi. At 3 a day that's
  2 Hinglish + 1 Hindi.
- Use English only if `follower_countries` shows more than 40% of followers outside India, and then for
  at most one video in three.
- After 14 days, compare `by_language` average watch time, shares and reach between Hinglish and Hindi
  and shift toward the stronger one, keeping at least one video a day in the other.

**Times.** Start from `default_post_times_ist`. The user chose 4 reels a day from 19 Dec 2026 and asked for
the times that reach the most people: 14:00, 17:00, 19:30 and 21:30 IST (morning reels got the fewest views).
From 21 Dec 2026 the user's goal is 500 followers and 50,000 views by 31 Dec, so it is 6 reels a day, now that
reels no longer need the GPU: 12:30, 14:30, 16:30, 18:30, 20:30 and 22:30 IST.
Never post before 12:00 IST. Count any reel already queued for today among the 6 and write only the remaining slots. Once `by_hour_ist` has 3 or more
videos per slot, move posts to the hours with the best average views. Keep posts at least 2 hours apart.

**Learn from winners.** Look at the top 3 and bottom 3 videos of the last 14 days by
`views` and `shares`. Make more of what the winners had in common (topic area, hook style,
length) and less of what the losers had in common. Mention this in your report.

## 3. Find trending topics

Search the web for what is trending today:
- Google Trends daily trending searches for India and for the US,
- today's top news (India and world),
- Wikipedia's most-read articles of the past day.

Pick topics that are rising today, interesting to a broad audience, and explainable
in 30 seconds. Good angles: "what is it / why is everyone talking about it / why it matters",
"the surprising reason behind X", and "3 things you didn't know about X".

**Learn from competitors (stats/competitors.json).** The Competitor Agent saves the reels that are doing
best for similar Indian explainer channels (views against each channel's usual), with their hooks.
Use them to see which *kinds* of topics and hook styles work right now: "what if X?", "how is X built?",
"is X dangerous?", a striking number, an everyday thing people never noticed. Then pick your own topic
and write your own hook. Never copy their wording, and never remake a competitor's specific video
(same topic and same angle) from the last 30 days. The "Never pick" list below still applies, even
when a competitor's reel on such a topic did well.

**Shareability test:** would someone send this to a friend? Pick topics where the answer is
clearly yes: a surprising fact, something useful, a "wait, really?" moment, or something
tied to a shared experience (travel, phones, food, money basics, exams, cricket rules, space).

**Stay on the channel's theme (the user chose this, 18 Dec 2026).** The bio says "Science • Tech • Duniya ke
raaz", so every reel is science, space, tech and engineering, nature, wonders of the world or an everyday
"why/how" question. No sport, money, prices, food trivia or news; a trend about those may only be used for
its science (why a cricket ball swings), never for the event itself.

**22 Dec 2026 only:** the 21:30 Ramanujan 1729 reel (queue/2026-12-22-07-ramanujan-1729.json, National
Mathematics Day) is fixed: don't move, replace or edit it. Its category is "everyday", so give the 18:30 and 20:30
reels other categories. Write the usual 6 slots around it.

**Don't replace a reel that is already made (21 Dec 2026).** Each made reel uses one of the day's limited GPU
runs; on 20 Dec three made reels were replaced, the GPU cap ran out and the 21:30 reel came out in the old look.
Replace a made reel (listed in state/rendered.json) only for a much stronger trend, at most one a day, and
never less than 3 hours before its post time.

**Half competitor-style (22 Dec 2026; this overrides the "at least 3 of the day's 4" count below).** Of the 6 daily
reels, 3 follow a trend (rule below, Parts 1 and 2 included) and 3 follow what competitors' biggest reels share:
a thing the viewer sees or uses every day, one "how is it built / why is it there / what if it failed" question,
and a mechanism that can be SHOWN moving (bridge pillar in a river, plates on a power tower, petrol nozzle,
brake-fail gravel bed). Address the viewer's own life in the hook. Show the object itself, large, in the first
frame. No news peg needed. Pick your own topic and wording; never remake their reel.

**Trend first (20 Dec 2026, from this channel's own numbers).** Every reel that reached about 1,000 people
rode something India was talking about that day (fog delaying flights, the IPL auction, dew in a night match,
first snow in Srinagar, the first flight's anniversary); every evergreen topic stopped at about 120–160 people,
however good it looked. So at least 3 of the day's 4 reels must hook onto one of that day's trends, cricket
matches, weather in the news (fog, cold wave, smog), viral tech or science news or a famous anniversary, and
explain the science, tech or "how" behind it, naming the trend in the hook's first words ("आज के India vs
Zimbabwe मैच में…", "दिल्ली के कोहरे में…"). The niches below are the angles; the trend is the reason to watch.

**Part 1 / Part 2 (20 Dec 2026, to give viewers a reason to follow).** Each day, take the day's strongest
trend topic that has enough in it for two reels and split it: Part 1 at 16:30, Part 2 at 20:30. Part 1 stops
on an unanswered question (the hook's answer comes in Part 2) and its last scene says
"जवाब Part 2 में, आज रात 8:30 बजे। आपका अंदाज़ा क्या है?" (never say follow, like, share or comment: the closing follow line is added by the editor, and asking breaks the engagement-bait rule). Part 2 opens with one
line recapping Part 1, then answers it and ends with the usual closing question. Both captions start with
"Part 1/2" or "Part 2/2". Each part must still make sense to someone who sees only that part.

**Niches (chosen 18 Dec 2026 from what works for this account and for big Hindi explainer accounts).**
Every reel belongs to one of these twelve. Over a day's 4 reels use 4 different niches, rotating so each one
comes up every day or two; the plane/train and engineering reels have done best so far.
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

**Change the subject on every post (the user asked for this).** Each script has a `category`, one of:
`space`, `science`, `tech`, `transport`, `nature`, `places`, `everyday`.
- A script's category must differ from the categories of the **2 posts before it**: the last posted
  videos (in `posted/`) and the earlier scripts in today's queue. The validator rejects repeats.
- Within a week, use at least 6 different categories, so no single subject takes over the channel.
- Even inside different categories, avoid near-repeats (two plane videos in a row, even if one is
  "transport" and one is "tech", is still a repeat).
- Never two scripts on the same topic in one day, or on a topic posted in the last 14 days unless
  there is real new news.

**Never pick:** deaths, disasters with casualties, crime or violence, wars,
elections, politicians or parties, religion or caste, health, medical or
vaccine claims, drugs, investment, crypto or betting tips, adult content,
private individuals, celebrity gossip or rumours, or anything not confirmed
by at least two reliable sources.

## 4. Research and write each script

- Open at least two reliable sources per topic and state only facts they
  support. Put their URLs in `sources`.
- Write everything in your own words. Never copy sentences from a source.
- Hindi scripts: natural, conversational Hindi in Devanagari, simple
  everyday words (English loanwords are fine where people actually use them).

### Honest hooks (no clickbait)

The hook may create curiosity, but the video must answer it fully and accurately. Never exaggerate,
never promise something the video doesn't deliver, and never state a guess as fact. Instagram and
Facebook demote clickbait and engagement bait, and an account that keeps posting it stops being
recommended at all.

### Hook Writer (do this for every script)

The first 2-3 seconds decide whether people keep watching. After drafting a script:
1. Write **10 different hooks** for scene 1, using these styles: "what if...?", "how is ... built/done?",
   "is it dangerous if...?", a striking number, something everyone sees but nobody notices, "why does...?",
   myth vs fact. Look at the top hooks in `stats/competitors.json` for style (never copy wording).
2. Each option has a spoken `say` (14 words or fewer, under 3 seconds; Devanagari for Hindi and Hinglish), a
   `show` (2-6 words on screen, one key word in *asterisks*; Roman letters for Hinglish) and, for Hinglish,
   `say_roman`.
3. Score each with `python3 -c "import sys; sys.path.insert(0,'pipeline'); import hooks; print(hooks.score('SAY', 'SHOW'))"`
   and your own judgement: a question or curiosity gap, a concrete number or place, short, and fully and
   honestly answered by the video. Score 0 means clickbait or engagement bait: never use it.
4. Put the best one in scene 1. If the last line no longer leads back into it (the loop ending), rewrite
   the last line too.
5. Save the options in the script as `"hook_options": [{"say": "...", "show": "...", "score": 8,
   "style": "what if"}, ...]` (at least 5). `validate.py` checks the hook and that the options are there.

### How to write the script (the most important part)

Write it the way a friend explains something amazing over chai, not like slide headlines. People keep
watching a *story* that makes sense line by line. They scroll away from a list of facts.

1. **Hook, scene 1 (16 words or fewer).** A question or a surprise about something in the viewer's own
   life. No greetings, no "in this video".
2. **Why should I care, scene 2.** Connect it to their day: what they've seen, felt or wondered.
3. **The explanation, 3–4 scenes.** Go step by step, cause then effect. Each scene follows from the one
   before, joined with linking words: क्योंकि, इसलिए, अब सोचिए, यानी, पर यहीं पर… Someone who misses one
   line should still follow.
4. **One everyday comparison** for the hardest part, e.g. a day is like a train whose length stays the
   same while the whole train moves later.
5. **Payoff.** Answer the hook clearly, with the most surprising detail.
6. **Ending.** One line the viewer could repeat to a friend, which leads back into the hook.
7. **A real question, the last scene.** One genuine question about the viewer's own life, city or guess,
   answerable in a few words, ending with ? ("आपके शहर में आज सूरज कितने बजे ढला?"). The caption's last line
   repeats it. The follow line is added automatically; never ask for likes, comments or shares.

**Length (22 Dec 2026, from this channel's numbers):** 6–8 scenes, **55–75 spoken words** (about 22–30 seconds).
Reels of 110–120 words were watched for only 10–18 seconds, so most viewers never reached the answer. This
replaces every longer length or scene count mentioned elsewhere. Each scene is ONE short *complete* spoken
sentence with a verb (5–12 words, 2–4 seconds) about ONE thing that can be shown. Whenever the words move to a
new place, time of day or object, start a new scene.

**Short and sharp (these override the 7-step outline above where they differ):**
- Scene 1: a concrete Indian contrast or number people can feel today, 12 words or fewer, and the picture
  shows that contrast at once (two cities, two clocks, big against small), already moving.
- Scene 2: start the answer straight away. No "why should I care" setup line.
- Scenes 3–5: one mechanism only. Cut every second fact, date and side story.
- Scene 6: the most surprising detail, saved for late, so there is a reason to stay.
- Then one line a viewer would want to send to a friend, leading back into the hook, and the short question.
- The same theme (fog, cricket ball, snow) at most twice in 7 days, counting each Part as one.

**Language:** everyday spoken Hindi or Hinglish, as people really talk (बोलचाल, not textbook Hindi).
Speak to the viewer as "आप". Explain every technical word in plain words the first time, or replace it
("ऑर्बिट" → "धरती का सूरज के चारों ओर घूमने का रास्ता").

**Never:** headline fragments ("दिन छोटा, फिर भी शाम देर से!"), lists of noun phrases, or these overused
lines: "असली कमाल आख़िर में", "और आख़िर में एक बड़ी ग़लती", "आइए जानते हैं", "जानिए", "दोस्तों",
"क्या आप जानते हैं". A tease about what's coming is fine once, only if it's specific to the topic.

**Read-aloud test:** read every line aloud in your head. If it sounds like a news headline or a list,
rewrite it as something a person would actually say.

Example of the difference (same facts):
- Bad: "आज सूरज 5 बजकर 27 पर ढलेगा। दिन छोटा, फिर भी शाम देर से! धरती की ऑर्बिट गोल नहीं, और धुरी झुकी हुई है।"
- Good: "इसका राज़ है दोपहर। जिस वक़्त सूरज आसमान में सबसे ऊपर होता है, वो वक़्त दिसंबर में हर दिन लगभग आधा
  मिनट आगे खिसक जाता है। सोचिए एक ट्रेन, जिसकी लंबाई वही रहे पर पूरी ट्रेन रोज़ थोड़ा आगे चली जाए…"

### Visual style: 3D animation by default

Make every video as a low-poly **3D animation**, the style of the most successful explainer
Reels: a stylised 3D world, soft moonlit lighting, glowing lights, smooth camera moves and
labelled callouts. The scenes are code using the 3D kit. Read `web/KIT.md` for the full kit
reference; `samples/make_tower_3d_sample.py` is a complete example.

- **One world, many shots.**
  - Write ONE `build()` in scene 0's `"three"`, with `"params": {"shot": "hook"}`.
  - Every later scene reuses it with `"same_as": 0`, its own `"params": {"shot": "..."}`
    and `"cut": true`.
  - In `update(t)`, branch on `params.shot` to set the camera and what moves.
- **Something must move in every shot**: a vehicle, the camera, a light blinking, water, a rocket.
  Time the motion to the narration. Use `params.start + t` for motion that continues across cuts.
- **Camera:** use `kit.shots`, `kit.orbit` or `kit.look`.
  - Frame the subject in the centre, lower-middle of the portrait frame.
  - Keep the camera clear of buildings (use `city({clear: ...})`).
- **Callouts** in 3D scenes use `"anchor": "<name>"` (a name in the `anchors` returned by
  `build()`) instead of x/y. They follow the object automatically.
- **Check before saving (required):** run `python3 pipeline/preview.py queue/<id>.json`.
  - Open the image it writes (`out/<id>-preview.jpg`): start, middle and end of every scene, with anchors marked.
  - Fix anything that's empty, too dark, blown out by glow, badly framed or broken, and preview again.
  - Fix every reported error.
- **No outside assets.** Draw everything from the kit and three.js primitives: no imports,
  loaders, textures from files, or URLs.
- Use the 2D illustrated style (next section) only for things 3D can't show well, like charts and
  diagrams. Use photos only for specific real places.

### Visual style: 2D illustrated (for diagrams)

Draw every scene yourself as an original flat vector illustration (SVG), the way popular
explainer Reels look: a dark night-blue background, simple bold shapes, glowing lights,
and labelled callouts that point at the important part. Use photos (next section) only when the
topic is a specific real place or thing that a drawing can't show.

- **Canvas:** each `svg` is a complete `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1920">`.
  - Draw the background over the whole canvas.
  - Keep the main subject between y = 520 and y = 1250 and x = 80–1000. Above y = 500 is the
    headline, around y = 1300–1400 are the captions, and below y = 1450 the Instagram buttons cover the screen.
  - Under 80 KB per drawing. Everything must be drawn: no `<image>`, no links, no external fonts or files.
- **Style:**
  - Background: a deep navy gradient (#070d22 → #14224a) with a few small stars, or a scene-appropriate dark tone.
  - Objects: flat fills with a 2–3 px darker outline, and one bright accent colour per scene.
  - Avoid text inside the drawing. Labels go in `callouts`.
- **Motion:**
  - `class="glow"` makes an element pulse softly: use it for lights, arrows, highlights and water.
  - `class="blink"` makes it flash like a strobe: use it for warning lights or stars.
- **Camera:** `"focus": {"x": 760, "y": 1010, "zoom": 1.5}` zooms into a point.
  - To zoom into a detail of the previous drawing, reuse it with `"same_as": <earlier scene index, 0-based>`
    plus a new `focus`. The camera glides there smoothly, which saves drawing and looks cinematic.
- **Animate things, don't just show them.** Every scene needs at least one element that moves,
  timed to the narration. Make each moving part a **top-level** `<g id="...">` in the SVG, then
  animate it in the scene's `anims` list. All times are seconds from the start of the scene.
  - Motion: `move` [dx, dy] or `path` [[x, y], ...], `rotate` (degrees over the window),
    `spin` (degrees per second, for wheels and fans), `scale` [from, to], `fade` [from, to].
  - Timing: `from` / `to`, `ease` (linear, in, out, inout, back), `loop` (repeat the window,
    for rain, flowing water or conveyor belts).
  - Idle motion: `bob` [pixels, seconds] for a gentle float, `shake` (pixels) for vibration.
  - Entrances: `enter` = pop, fade, slide_left, slide_right, slide_up, slide_down or draw
    (wipe in), starting at `from`. Exits: `exit` = fade or pop, at `exit_at`.
  - `pivot` [x, y]: the point to scale or rotate around (defaults to the group's centre).
  - Example: a train approaching from the horizon:
    `{"id": "train", "from": 0, "to": 4.5, "ease": "in", "scale": [0.18, 1.25], "move": [0, 330], "pivot": [540, 600]}`.
  - Example: wheels rolling in: `{"id": "wheel1", "enter": "slide_right", "from": 0, "to": 0.6, "rotate": 540, "ease": "out"}`.
  - Example: rain falling, drawn on a 160 px vertical repeat so the loop is seamless:
    `{"id": "rain", "from": 0, "to": 0.42, "loop": true, "ease": "linear", "move": [-8, 160]}`.
  - Use one anim entry per id. To hide a group in one scene and reveal it in a later
    `same_as` scene, give it `"fade": [0, 0]` first and `"enter": "pop"` later.
- **The host.** Bulbu, the channel's own light-bulb character, appears bottom-left in the
  first and last scene and lip-syncs to the voice automatically. Keep the area x 30–260,
  y 1020–1260 free of important details in those scenes. Set `"mascot": true` / `false` on a
  scene to show or hide Bulbu elsewhere.
- **Callouts:** `"callouts": [{"x": 330, "y": 1330, "title": "Ballast", "text": "kachra nahi, engineering", "at": 0.9, "side": "up"}]`.
  - `x`/`y`: the point in the drawing (canvas coordinates).
  - `title`: up to 18 characters. `text`: up to 40, in the video's language/script.
  - `at`: seconds into the scene. `side`: up / down / left / right.
  - Use 1–2 callouts per scene, timed to the moment the narration names that thing.
- It's fine to write a short Python script that builds the SVGs (random stones, stars, repeated
  parts). See `samples/make_ballast_sample.py` for a complete example of this style.
- **Never draw** copyrighted characters, mascots, logos, brand designs, or another creator's
  artwork or video frames. Take inspiration only from the general style.

### Write it to be *spoken* like a storyteller (the voice follows your punctuation)

The voice is a free AI voice. It sounds human only if the script is written the way a person
talks to a friend.
- Talk to the viewer: "Socho…", "Kabhi notice kiya hai?", "Aur sabse mazedaar baat?", "Ab suno…".
- Use short sentences. Ask questions and then answer them.
- Use `…` for suspense before a reveal.
- Use `[short pause]` before a surprising fact, `[pause]` for a dramatic beat, and `<breath>`
  before a new idea. About 1–3 tags per scene is enough. They become real pauses; they are never read aloud.
- `"pace": "fast"` suits hooks and quick lists, `"pace": "slow"` suits the one key fact.
  Leave `pace` out for normal speed.
- Every sentence ends with `.`, `?`, `!` or `।` so the voice takes a natural breath.

**Human sounds (22 Dec 2026, the reels are now voiced by Gemini).** Add at most TWO per reel, only where a
person would really make them, inside `say` only (never in `say_roman`, `show` or the caption): `<laugh>`,
`<sigh>` or `<gasp>`. For example `<laugh> नहीं नहीं, ऐसा नहीं है!`. No coughs, and no sounds in the hook.

### Hinglish scripts

For `"lang": "hinglish"`, each scene needs:
- `say`: the narration in **Devanagari**, used by the voice. English words are written in
  Devanagari, e.g. "स्ट्रोब लाइट".
- `say_roman`: exactly the same sentence in Roman-script Hinglish, used for the captions,
  e.g. "Ye strobe light hai".

`show`, callouts, `label` and the caption are in Roman Hinglish too.

### Pronunciation (every language)

Every word must be said the way a native speaker says it. The voice text is fixed automatically, and
captions always keep your normal spelling:
- **English words inside Hindi / Hinglish** (pilot, light, tower) are given to the bilingual voice
  in English letters and marked as Indian English, so it says "pilot", not "pai-lot". This works for
  words in `assets/pronunciation.json` → `en_words`. When you use an English word in Devanagari
  that isn't listed there, add it (`"पायलट": "pilot"`). Don't add words that are also Hindi words
  (बस, बार, पास, सेल, मेल, डोर…).
- **Spellings picked by ear** (`hi_say`) win over everything else, e.g. पायलट is always said as
  पाइलट. Never remove one. When a word keeps sounding wrong, run the pronunciation lab
  (`assets/pron_lab.json` + workflow input `pron_lab`) to make a numbered clip of versions and
  ask the user which number is right, then add their pick here.
- **Hindi sound rules** (`hi_rules`): a word that ends in a consonant before a helper verb keeps
  its ending short, e.g. उड़ रहा is said "ud raha", not "uda raha". If a listen-back report shows a
  new word with an added vowel (heard "उड़ा" where you wrote "उड़"), add the word to the rule.
- **Names and unusual words in any language** (people, places, missions, brands): add a
  `"pronounce"` list to the script with how to say each one, e.g.
  `"pronounce": {"Chandrayaan": "Chun-druh-yaan", "Nvidia": "En-vidia"}`. Use it for English
  scripts too, whenever a name isn't English.
- Write numbers as digits and units as symbols (110 km/h, 40°C) or words. Both are read in full.
- After each test render, read the `[listen-back]` lines (or `listen_back` in the meta) and fix
  every flagged word before posting more scripts.

### Copyright rules (never break these)

- **Words:** write every script, caption and on-screen line yourself. Never quote song
  lyrics, poems, book or article passages, film or TV dialogue, or slogans. Facts are fine;
  someone else's wording isn't.
- **Pictures:** only Wikimedia Commons files under **CC0, public domain or plain CC BY**.
  Never use CC BY-SA, GFDL or anything with extra restrictions. The renderer rejects these
  automatically, but don't pick them in the first place.
  - Never use logos, posters, film or TV stills, screenshots, game footage, album or book covers,
    cartoons or characters, artworks or sculptures, or photos of private people.
  - For films, games, brands and celebrities, show a related generic photo (a cinema, a game
    controller, a city) or no photo at all.
- **No outside video or audio.** The system only uses its own generated music and AI voice.
  Never add links to download, re-upload or embed anyone else's clips.
- If a topic can't be illustrated within these rules, use emoji scenes with no photos.

### Photos (only when a drawing can't show it)

Photos come from **Wikimedia Commons**.
Credits are added automatically: a line in the caption plus a full page in `credits/`.
- Best: find a fitting photo on commons.wikimedia.org and give its exact file name:
  `"image": "File:Exact name.jpg"`. Check that the page exists and that its licence is CC0,
  public domain or CC BY.
  Open the file page and make sure the photo really shows the thing the scene talks about.
  It shouldn't be a toy, a model, an unrelated close-up or a blurry shot.
- Otherwise give 2–5 plain English search words: `"image_query": "airliner cabin windows"`.
  Search results are less reliable than an exact file you checked.
- Prefer objects, places, machines, nature, maps and diagrams. Avoid photos of private
  people and anything gruesome. Scenes with no image get a coloured background and the emoji.
- At least half the scenes must have a drawing (`svg` / `same_as`), a photo (`image` / `image_query`)
  or a clip (`video` / `video_query`).

### Realistic 3D moving shots (every scene, required)

Every scene gets `"visual"`: ONE English sentence (12–30 words) for a realistic, cinematic 3D-rendered
*moving* shot that shows exactly what **this scene's words** say. Kaggle's free GPU makes a picture from it
(Stable Diffusion XL) and then a 4-second moving clip of that picture (LTX-Video); the 3D world is the
fallback, so keep `three` / `same_as` in the script as usual.
- Name the place, object and time of day the words mention: words say Delhi → a recognisable Delhi
  landmark or street; early morning → dawn light, mist, the sun just rising; the Earth's tilted axis → the
  Earth tilted on its axis in space.
- Say what moves: the sun sinking, mist drifting, clouds rolling, the camera slowly flying over the city.
- Never people, faces, hands, text, letters, numbers, logos, brands or flags, and **never clocks, watches,
  calendars, screens, signs or maps**: AI pictures can't draw their numbers correctly.
- When the scene says one exact number, time or date, put it in `"big"` (at most 18 characters:
  `"5:27 PM"`, `"22 Dec"`, `"23.4°"`, `"24 h 30 s"`). It appears large on screen while it is said.
- Keep one look across the video: similar light and colours in every scene.

### Sound effects (only where they're needed)

Most scenes need no sound effect: the voice, the soft beat and the whoosh on each cut are enough.
Add `"sfx": "<id>"` only where a sound makes the moment real or lands the reveal. Pick the id from
`assets/sfx-catalogue.txt` (`grep -i rain assets/sfx-catalogue.txt`).
- **Background** (8 s or longer in the catalogue, e.g. `rain/window`, `waves/sand`, `wind/mountain`,
  `fire/camp`, `night/crickets`): only on a scene whose picture shows that thing (a real clip of rain
  gets `rain/window`). It plays quietly under the voice for that scene only.
- **One moment sound at most** (shorter than 8 s, e.g. `rise/air`, `boom/deep`, `pass/flyby`): on the
  scene with the big reveal. Its loudest point lands on that scene's first word, in place of the whoosh.
- At most 3 per video. 0–2 is normal. Never one on every scene, never a funny or cartoon sound
  on a serious topic, and never crowds, voices or sounds of people being hurt.

### Real footage clips (OFF: config "real_images": false — the user wants realistic 3D, not real photos or footage)

Give every middle scene (not the first, not the last) a `"video_query"` with 2–5 English words for what
should be moving on screen, and keep its `same_as` 3D shot: the video uses the clip when a good one is
found and the 3D shot when not. The opening scene keeps the 3D world, or an AI picture once that's set up.

#### Clip details

Real moving footage keeps people watching. Use it for things that look best real: weather, sky,
the sea, volcanoes, animals, plants, machines working, traffic, cities, factories, space footage.
Keep the 3D world for the hook and for anything you need to explain step by step.
- Give 2–5 plain English words for what should be *moving on screen*:
  `"video_query": "lightning storm night timelapse"`. Or name an exact clip:
  `"video": "pixabay:123456"`, `"video": "nasa:<nasa_id>"` or `"video": "File:Exact name.webm"`.
- A clip scene has no `three`, `svg` or `same_as`. You can add an `image` / `image_query` as a fallback
  in case no clip is found.
- Sources: Pixabay (once its key is set), Wikimedia Commons (same licence rules as photos), and NASA
  for `"category": "space"`. Clips are muted, trimmed to the scene and credited automatically.
- Never ask for footage of identifiable people as the subject, news footage, brand logos, sports
  broadcasts or film or TV scenes.
- Pixabay's key lives only in GitHub, so check clips on GitHub: push the scripts to queue/, then
  `gh api -X POST repos/johnbosdk/insta-auto-videos/actions/workflows/clip-preview.yml/dispatches -f ref=main -f "inputs[files]=queue/<file1> queue/<file2>"`.
  About 2 minutes later, `git fetch origin clip-previews` has `clips.txt` (the clip id picked for each
  scene) and `<id>-preview.jpg` (three frames per scene). Local `python3 pipeline/preview.py` only
  sees Commons and NASA.
- Required: look at the three frames of each clip on that sheet. Make sure the
  clip really shows what the scene says, with no faces, presenters, logos or text burned into it. If it
  fits, copy the clip id from clips.txt (`scene 2: clip pixabay:123456 (full)`) into `"video"` and push again so the video uses
  exactly the clip you checked. If it doesn't fit, try other words. If preview can't fetch any clip,
  don't use a clip in that scene: use a photo or the 3D world instead.

### File format

File: `queue/<id>.json`, where `id` = `YYYY-MM-DD-NN-short-slug` (lowercase, dashes).

```json
{
  "id": "2026-12-16-01-why-plane-windows-round",
  "post_at": "2026-12-16T09:00:00+05:30",
  "lang": "en",
  "category": "transport",
  "pronounce": {},
  "label": "Explained",
  "title": "Why plane windows are never square",
  "scenes": [
    {"emoji": "✈️", "show": "Plane windows are *never* square",
     "image_query": "airplane window seat view wing",
     "say": "Plane windows are never square. And the reason is a lesson engineers learned the hard way."},
    {"emoji": "👀", "show": "Next flight, look *closely*",
     "image_query": "airplane window clouds",
     "say": "So next time you fly, look closely, because plane windows are never square."}
  ],
  "caption": "Why plane windows are never square ✈️ The 1954 lesson that changed every airliner.\n\nRounded corners spread the stress that cracked the first jet airliners.",
  "hashtags": ["#aviation", "#engineering", "#didyouknow"],
  "sources": ["https://...", "https://..."]
}
```

- `show`: 2–6 words, with one key word wrapped in `*stars*` for the accent colour.
- `emoji`: one common emoji per scene (used when the scene has no photo).
- `category`: the subject area (see "Change the subject on every post"). Required.
- `label`: a short tag such as Explained, Trending, Science, Tech, Space or Money.
  In Hindi: जानिए, ट्रेंडिंग or विज्ञान.
- No `send_prompt`. Apart from the closing question, never ask viewers to send, share, comment, like, tag, save or follow, anywhere:
  not on screen, not in the narration, not in the caption. Instagram and Facebook treat explicit
  engagement requests as engagement bait and stop recommending the video to non-followers. Earn
  sends and comments with a surprising, useful fact instead. The validator rejects such requests.
- `caption`:
  - First line: a keyword-rich title (Instagram search reads it).
  - Second line: one line of value (the key fact, stated plainly).
  - Use 3–5 specific hashtags, not generic ones like #viral or #fyp.
- Every video is published with Meta's **AI info** label automatically (the narration is an AI
  voice). Don't hide or deny that the voice is AI anywhere.
- No braces `{}` or backslashes in any text.

## 5. Check, save and report

1. `python3 pipeline/validate.py` must print `ok` for every file. Fix anything that fails.
2. `git add queue config.json && git commit -m "writer: scripts for <date>" && git push`.
3. Report in a few lines:
   - how many videos, and each one's time, language and topic,
   - any change to the count, language mix or times, and why,
   - what you learned from the best and worst videos.
