# Two realistic reels a day (user: only videos like the manhole reel; 24 Dec: at least 2 a day)

Each run makes ONE reel for one slot: 18:00 or 20:30 IST, the next slot today that has nothing queued or posted.
If both are filled, stop. If the reel is ready after its slot, post it at once; after 21:30 IST, set post_at to
18:00 tomorrow instead. The two reels of a day must differ in topic area and in set and camera work.

Only this style gets posted. Never queue the old code-drawn reels.

0. If reels/ has a JSON for this slot that is not yet queued or posted, use that script (the user has seen it) and go to step 2.
1. If "Next topic" (last line of this file) names one, make that. Otherwise pick one trending or everyday "why" topic that can be SHOWN with solid objects (engineering, everyday things,
   nature). No maps, faces, people, politics, medical or money. Don't repeat posted/ topics. Check facts. Then do "Audience first" below.
2. Write `blender/reels/<YYYY-MM-DD>-<slug>.py`: exactly 13 scenes using blender/kit.py (see reels/_example.py and
   blender/manhole.py for the quality expected: textured materials, a full surrounding set, moving objects and
   camera that show what each line says; keep the subject above the captions).
3. Write `reels/<id>.json` like samples/blender-manhole-test.json (13 scenes, video_file blender-clips/s0..s12.mp4,
   140-160 words, hook first, question last), post_at = this run's slot, +05:30. "category": one that neither of
   the last two posted/queued reels has (user, 24 Dec 2026), then run `python pipeline/validate.py reels/<id>.json`
   and fix everything it lists before rendering.
4. Dispatch .github/workflows/blender-daily.yml mode=stills count=13; look at every still. Fix what is wrong or plain.
5. Dispatch mode=full count=13 with script=reels/<id>.json (up to ~3 h; wait with long sleeps). Download the "reel"
   artifact; check the listen-back report has no unclear words and view frames; ffprobe
   the length, it must be 45-60 seconds (shorter: add explanation and render again). Not clean: don't post, say why.
6. Publish: add <id>.mp4 and <id>.meta.json to the `approved` branch, put the JSON in queue/ with
   "approved_video": true, push. Update the "Next topic" line in the same push. The normal timer posts it (Instagram, Facebook, YouTube Short only for the 18:00 one: Buffer allows one
   YouTube post a day).

## Length and completeness (user, 25 Dec 2026: longer reels do better on Facebook)
45-60 seconds, never shorter. The reel must fully explain its question: what happens, WHY (the mechanism, step by
step, shown in the pictures), one concrete example, and the answer's last step before the closing question. A viewer
who knows nothing about the topic should need no other source.

## Script and sound (from two videos the user sent, 24 Dec 2026)
- Start from the viewer: do "Audience first" below before writing a line.
- Structure: hook (0-3 s), why it matters to the viewer, one surprise held back until scene 5 or 6, then ONE
  easy question about the viewer's own life (never "comment X", "share this" or "tag": Instagram shows such reels to fewer people).
- Two hooks that differ: the on-screen text ("show", 2-5 words) adds to the spoken line instead of repeating it.
- Sound effects: 2-3 per reel, only where they match the picture, as scene "sfx": "<id>" from
  assets/sfx-catalogue.txt (riser before the surprise, whoosh/impact on a reveal, the real sound of the object).
  After the full render, check the log says they were added.

## Audience first (user said yes, 24 Dec 2026)
Why: the first 38 reels got 22,054 views but 1 comment, 11 shares and 3 followers, and the weaker 23 were watched for
only 26% of their length (the better 15: 41%). Most titles read like exam questions. Same topic, angithi: our "why is
it dangerous" title got 180 views; a bigger account's line about a family who never woke up got 40 lakh.
Do this before you write the script or build a scene, and save it in the reel's JSON as `"audience"` (a list of short strings):
1. Viewer: an ordinary Hindi-speaking person in India, on a phone, on the way to work or in bed. Not a student.
2. Write 8 things about THIS topic from their life: 2 fears, 2 mistakes they make, 2 moments they have lived ("20%
   battery thi, phir bhi phone band ho gaya"), 2 questions or wrong beliefs, in the words they would use. These are
   your own ideas, not research: never present one as a fact or a survey.
3. Pick the ONE they would feel most. Build the hook, the title and the caption's first line on it.
4. Hooks: a moment, a danger or a "what if", then the reason. A bare "X kyun hota hai?" is the last choice.
   - Weak: "Thand mein phone battery bachi hone par bhi band kyun hota hai?"  Better: "20% battery thi, phir bhi phone band ho gaya?"
   - Weak: "Sone ke gehne par 916 kyun likha hota hai?"  Better: "Aapke gehne mein asli sona kitna hai? Ye 3 number dekho."
   - Weak: "Manhole ke dhakkan gol kyun hote hain?"  Better: "Agar ye dhakkan chaukor hota, to khud gadhe mein gir sakta tha."
5. Useful at the end: one thing they can check, do or tell somebody at home today.
6. Still honest: no invented people or stories, no false danger, no "shocking"; the reel must fully answer its hook.

**A real reason to follow.** Choose the NEXT reel's topic now (one that needs no news), write it in the last line of
this file, and tease it with `"follow": {"show": "...", "say": "..."}` in the JSON, 14 words or fewer, said as
"agli reel", never a day or time. Example: show "Agli reel: lift ki rassi toot jaaye to? Follow ya subscribe karein",
say "अगली reel: लिफ़्ट की रस्सी टूट जाए तो? देखने के लिए follow या subscribe करें।" It replaces the usual follow line. The next run
MUST make that topic. No good next topic, or a sad subject: leave "follow" out.

**Learn from it.** From 25 Dec note in state/lessons.md, one line a day: the hook type used (fear, mistake, moment, what
if), views, share of the length watched, comments, shares. After 7 reels, use the best two types more.

**Keep or remove (user, 24 Dec 2026: keep what works, remove what does not).** Checked on 1 Jan 2027 with the reels of
25-31 Dec; until then follow the rules as they are. Compare middle values (medians), because one lucky reel hides the rest.
- Hook rules stay if people watch more than 41% of the length (manhole 44%, flyover 38% before the rules), or if likes +
  comments + shares + saves are above 14 for every 1,000 people reached (the first 38 reels: 13.7).
- The "next reel" line stays if followers grow by more than 3 in those 7 days (3 in total on 24 Dec).
- What fails is removed from this file. Posted videos are never deleted or changed.

Next topic (promised in the last reel): fridge ka darwaza band karte hi turant dobara kyun nahi khulta? (the warm room air that came in cools and shrinks, the pressure inside drops, the rubber seal holds the door shut; within a minute air seeps back in and it opens easily)

Caption (Facebook: 10-400 characters in total): at most 220 before the hashtags, in 3 short lines: a curiosity hook
that differs from the spoken opening, one line of useful value without giving away the whole answer, and one easy
question the viewer can answer from their own life. Simple Hinglish, at most one emoji, no links, few capitals.

## Hashtags (user, 25 Dec 2026: use viral hashtags)
Instagram allows 5. Use: #viralreels #trending (general) + #hindifacts + 2 tags people would search for this exact
topic (e.g. #indianrailways #science). No unrelated event, film or people tags.
