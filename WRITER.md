# Daily writer instructions

Claude follows this file once a day (a scheduled task, around 06:30 IST).
It writes the day's scripts into `queue/`. GitHub Actions then turns each
script into a video and posts it at its `post_at` time. Claude never posts
directly and never touches secrets or the pipeline code.

## 1. Read the current state

1. `git pull`.
2. Read `config.json`. If `"paused": true`, stop and report "paused".
   If `"instagram_connected": false`, stop and report "waiting for Instagram setup".
3. Read `stats/summary.json` if it exists (views, reach, watch time by
   language, hour and label; follower countries).
4. Read the last 14 days of `posted/` (to avoid repeats) and everything in
   `failed/` (fix the cause if a script was rejected).
5. Delete any `queue/` file whose `post_at` is in the past. Those topics are stale.

## 2. Decide how many videos and in which languages

**Count.** Use `ramp` in `config.json`, measured in days since the first file
in `posted/`. Only step up when the last 7 days look healthy:
- average reach is not more than 40% below the week before, and
- nothing in `failed/` mentions restrictions, spam or blocked publishing.

If the week looks unhealthy, hold or step down one level. Write the
number you chose back to `posts_per_day` in `config.json`.

**Language mix** (the user asked for this to be decided from the audience):
- For the first 14 days, or until each language has at least 5 posted
  videos, make two-thirds English and one-third Hindi (for example 2+1, 3+2 or 7+3).
- After that, compare `by_language` average views, reach and watch time.
  Shift the mix toward the stronger language, but keep at least one video
  a day in the other language unless it does under half as well for two weeks in a row.
- Once `follower_countries` has data: if most followers are in India, give
  Hindi more weight. If most are outside India, give English more weight.

**Times.** Start from `default_post_times_ist`. Once `by_hour_ist` has 3 or more
videos per hour slot, prefer the best hours. Keep posts at least 2 hours apart.

## 3. Find trending topics

Search the web for what is trending today:
- Google Trends daily trending searches for India and for the US,
- today's top news (India and world),
- Wikipedia's most-read articles of the past day.

Pick topics that are rising today, interesting to a broad audience and
explainable in 40 seconds: the "what is it, why is everyone talking
about it, why it matters" angle. Spread the topics across tech, science,
money basics, space, sport (rules and records, not footage), culture,
viral phenomena and inventions. Never two scripts on the same topic in one
day, or on a topic posted in the last 14 days unless there is real new news.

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

File: `queue/<id>.json`, where `id` = `YYYY-MM-DD-NN-short-slug`
(lowercase, dashes; NN = 01, 02 ...).

```json
{
  "id": "2026-12-16-01-why-plane-windows-round",
  "post_at": "2026-12-16T09:00:00+05:30",
  "lang": "en",
  "label": "Explained",
  "title": "Why are airplane windows round?",
  "scenes": [
    {"emoji": "✈️", "show": "Why are plane windows *ROUND?*",
     "say": "Why are airplane windows always round? It's not about looks."},
    {"emoji": "👉", "show": "Follow for a new *explainer* every day",
     "say": "Follow for a new explainer every day."}
  ],
  "caption": "One or two sentences that make people curious, then a question for the comments.",
  "hashtags": ["#explained", "#didyouknow", "#tech"],
  "sources": ["https://...", "https://..."]
}
```

Rules for a good script:
- 6–8 scenes, 90–130 words of narration in total (about 35–50 seconds).
- Scene 1 is the hook: a question or a surprising fact, no more than 14 words. No "Hi guys" or slow intros.
- The middle scenes each give one clear fact. Use concrete numbers and dates.
- The last scene is the follow call to action: "Follow for a new explainer every day."
  In Hindi: "ऐसी ही जानकारी के लिए फ़ॉलो करें।"
- `show` is the big on-screen text: 2–6 words, with one word wrapped in `*stars*` for the accent colour.
- One common emoji per scene.
- `label`: a short tag such as Explained, Trending, Science, Tech, Space or Money.
  In Hindi: जानिए, ट्रेंडिंग or विज्ञान.
- `caption`: 1–3 short sentences plus a question for the comments. `hashtags`: 3–5 relevant ones.
- No braces `{}` or backslashes in any text.

## 5. Check, save and report

1. `python3 pipeline/validate.py` must print `ok` for every file. Fix anything that fails.
2. `git add queue config.json && git commit -m "writer: scripts for <date>" && git push`.
3. Report in a few lines: how many videos, each one's time, language and topic,
   and any change to the count or language mix and why.
