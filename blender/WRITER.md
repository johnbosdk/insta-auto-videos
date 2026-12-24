# One realistic reel a day (user, 23 Dec 2026: only videos like the manhole reel)

Only this style gets posted. Never queue the old code-drawn reels.

0. If reels/ already has a JSON for today, use that script (the user has seen it) and go to step 2.
1. Pick one trending or everyday "why" topic that can be SHOWN with solid objects (engineering, everyday things,
   nature). No maps, faces, people, politics, medical or money. Don't repeat posted/ topics. Check facts.
2. Write `blender/reels/<YYYY-MM-DD>-<slug>.py`: exactly 7 scenes using blender/kit.py (see reels/_example.py and
   blender/manhole.py for the quality expected: textured materials, a full surrounding set, moving objects and
   camera that show what each line says; keep the subject above the captions).
3. Write `reels/<id>.json` like samples/blender-manhole-test.json (7 scenes, video_file blender-clips/s0..s6.mp4,
   55-75 words, hook first, question last), post_at today 10:30 +05:30.
4. Dispatch .github/workflows/blender-daily.yml mode=stills; look at every still. Fix what is wrong or plain.
5. Dispatch mode=full with script=reels/<id>.json (up to ~3 h; wait with long sleeps). Download the "reel"
   artifact; check the listen-back report has no unclear words and view frames. Not clean: don't post, say why.
6. Publish: add <id>.mp4 and <id>.meta.json to the `approved` branch, put the JSON in queue/ with
   "approved_video": true, push. The normal timer posts it (Instagram, Facebook, YouTube Short at 10:30).

## Script and sound (from two videos the user sent, 24 Dec 2026)
- Start from the viewer: write down the common mistake, doubt or question people have about the topic, and open
  on the one that makes them curious (not a textbook "why"). Never exaggerate or promise what the reel lacks.
- Structure: hook (0-3 s), why it matters to the viewer, one surprise held back until scene 5 or 6, then ONE
  clear ask (a question to comment on, or who to send it to).
- Two hooks that differ: the on-screen text ("show", 2-5 words) adds to the spoken line instead of repeating it.
- Sound effects: 2-3 per reel, only where they match the picture, as scene "sfx": "<id>" from
  assets/sfx-catalogue.txt (riser before the surprise, whoosh/impact on a reveal, the real sound of the object).
  After the full render, check the log says they were added.
