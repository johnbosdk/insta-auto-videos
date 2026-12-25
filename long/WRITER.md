# Long video (YouTube, 16:9), Monday, Wednesday, Friday

Three a week. Keep the work small: one topic, one JSON, one render, one check, one upload.

1. Pick a topic people are searching this week in India (science, space, tech, nature, everyday "why").
   No politics, religion, medical claims, crime, tragedy, or anything not verifiable. Never remake a competitor's
   video. No AI-drawn maps. Check every fact against a reliable source; say "estimate"/"theory" where it is one.
2. Write `long/<YYYY-MM-DD>-<slug>.json` (see 2026-12-23-chaand.json): id, title (<=100 chars), description,
   tags, thumb (3 short Roman lines), scenes (18-24, about 650-750 spoken words, 4-6 minutes).
   Scene: shot, tag (Roman headline), big (optional), say (Devanagari, numbers as words), say_roman.
   First write 8 fears, mistakes, lived moments and wrong beliefs the viewer has about the topic (user, 24 Dec 2026);
   build the title and the first line on the strongest one, not on an exam-style "why". Honest, no invented stories.
   Hook in scene 1, the twist promised there and paid off late, a question to comment at the end.
3. Shots for any topic: `clip` (needs "query": plain English search for licensed footage; optional "category";
   "lines" as fallback card) and `card` ("lines": 1-3 short Roman lines). Space topics may also use the shots in
   pipeline/longform.py (hero, compare, orbit, laser, recede, tides, day, birth, eclipse, lock, question).
   The thumbnail is drawn with the Moon and Earth: for a non-space topic, adapt thumbnail() first.
4. Render: dispatch .github/workflows/long.yml with inputs[script]. It stops if any spoken word is unclear;
   reword that line and run again.
5. Download the artifact. Read listen-back.json "heard" line by line against the script (numbers especially),
   and look at stills.jpg: every picture must match what is being said. Wrong footage -> change the query.
6. Upload once: dispatch long.yml with inputs[script] and inputs[upload_run]=<render run id>.
   Confirm it is public with https://www.youtube.com/oembed?url=<video url>&format=json . Never upload twice.

## Monetization care (user, 23 Dec 2026: "i really don't want to take any risk")

YouTube does not pay for generic, templated, mass-produced videos. Every video must be clearly its own:
- An original angle with our own explanation or takeaway, not a list of facts read out.
- A different story structure and opening from the last three videos in long/.
- New visuals for this topic: at least half the scenes use pictures not used in the last video (new shot code or new
  licensed footage), and a thumbnail drawn for this topic.
- No health, money, legal or political advice, and no AI persona posing as an expert.
- Keep the AI disclosure and "Voice: AI" line as they are unless the user says otherwise.
If it would look like a copy of an earlier one with a new topic, rework it or publish nothing.

## Upload time (user, 25 Dec 2026)
Publish at about 16:00 IST (YouTube evening traffic). Render and check first; if ready early, wait and dispatch the
upload run at 15:50 IST. If ready later, upload at once.
