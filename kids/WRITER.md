# Nanhe Munne Bacche: how to make one Short

Hindi cartoon Shorts (30-45 s, 1080x1920) for children aged 3-7, YouTube @NanheMunneBacchee, one every other day.
Everything lives on the **`kids` branch**. Never touch `main` (it runs the Its Ai Abhishek reels).

## Rules
- Only our own characters: **Pihu** (girl, yellow frock), **Gappu** (baby elephant), **Mithu** (wise, funny parrot). No known characters, songs, rhymes or brands. Music only from `assets/music`.
- One small idea a story: a moral, a good habit, a simple "why", counting, colours, letters. Rotate; see the log below. Facts must be right.
- Kind and calm. Nothing scary, violent or sad at the end. Nothing unsafe a child might copy (heights, fire, water, plugs, medicine, sharp things, going off alone, strangers). Brushing, crossing roads and the like: a grown-up is there or mentioned.
- 7 scenes or so, 8-12 short spoken lines, simple words. Start with action or a question in the first 2 seconds. End on a short, catchy line (`big` in lines.json).
- Made for Kids: comments are off, so never ask to comment, like, share, follow or subscribe.
- **Never post without the user's clear yes for that exact video.**

## Steps
1. `stories/<id>/lines.json`: `scenes` = `lead` seconds, then `[line, pause after]`; `lines` = `who` (n narrator, p Pihu, g Gappu, m Mithu), `say`, `caption` (use \n; about 14 letters a row). Copy an old one.
2. Set `build.json` to `{"story":"<id>","stage":"voice"}`, commit, push. Download artifact `kids-voice`, read `report.txt` (wrote / heard). Small spelling differences are fine; if a word could be taken for another word (बाँटकर was heard as बात कर), reword and run again. Then commit the .wav files to `stories/<id>/voice/`.
3. `stories/<id>/story.py`: `from stage import *`, one function a scene that builds characters, props and a camera, and returns `up(t)`, which poses them at second t; list them in `SCN`. Read `meetha_aam/story.py` first. Poses: `setp`, `setg`, `setm` (stage.py). Props: build from `ell`, `tube`, `blob`, `lathe` (cast.py).
   - x = right, z = up, characters face -y. Pihu's face z 1.4-2.7, Gappu's 0.9-1.9; Mithu stands on Gappu's head at z 1.80. Two characters: x about -0.85 and 0.82, camera `cam((0,-9.5,1.75),(0,0,1.5),50,3)`.
   - `talk('2g',1,t)` opens the mouth with line 2g in scene 1 (scenes count from 0). `blink(t,offset)`. `mood` below 0 = sad. Things held must follow the hand, turned with the body.
   - Captions cover the area about 78% down the picture; the channel name is at the top.
4. `stories/<id>/sound.py`: a few soft effects, no loud or sudden ones.
5. Test in place first: `pip install bpy==5.3.1` (Python 3.13), `cd kids; python film.py <id> stills 3` (add scene numbers to limit it). Then stage `stills`, look at `short.jpg` in artifact `kids-short`. Check faces, hands, held props, cropping, floating feet.
6. Stage `film` (about 30-40 min; wait in long sleeps, no tight polling). Download `short.mp4`: look at a sheet of frames and the fastest moments, and run a listen-back on the final sound.
7. Send the video to the user with the title and description. Wait for a clear yes.
8. After the yes: add `kids_post/<date>-<id>.json` (copy the last one: title up to 100 letters, caption, hashtags, `run` = the film run's id, `sha256` of short.mp4), commit only that file, push once. `.github/workflows/kids-post.yml` posts it to Nanhe Munne Bacche only, public, Made for Kids, AI label on. Check it on YouTube, add it to the log.

## Log
| Date | Story | Idea | Link |
|---|---|---|---|
| 24 Dec 2026 | meetha_aam | Sharing | https://youtube.com/shorts/-jN2CUzsf6k |
| next | gappu_brush | Brushing morning and night | lines and voices started 24 Dec |

Ideas: आसमान नीला क्यों है?; मिट्ठू की गिनती (1-5); colours of a rainbow; saying धन्यवाद; washing hands; helping a friend who fell; day and night; अ आ इ ई.
