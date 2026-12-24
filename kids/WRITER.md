# Nanhe Munne Bacche: how to make one Short

Hindi cartoon Shorts (30-45 s, 1080x1920) for children aged 3-7, YouTube @NanheMunneBacchee, one every other day.
Everything lives on the **`kids` branch**. Never touch `main` (it runs the Its Ai Abhishek reels).

## Rules
- **A new look every time (the user asked for this, 24 Dec 2026):** never the same place, main characters or colours as any of the last 4 videos in the log. Pick from the library below.
- Only our own characters, never known ones (when you change colours, do not end up near a film or TV character: no orange-and-white fish, blue genie, green one-eyed creature, pink pig family), and no known songs, rhymes or brands. Music only from `assets/music`; change the track too (it is set in audio.py).
- One small idea a story: a moral, a good habit, a simple "why", counting, colours, letters. Rotate; see the log below. Facts must be right.
- Kind and calm. Nothing scary, violent or sad at the end. Nothing unsafe a child might copy (heights, fire, water, plugs, medicine, sharp things, going off alone, strangers). Brushing, crossing roads and the like: a grown-up is there or mentioned.
- 7 scenes or so, 8-12 short spoken lines, simple words. Start with action or a question in the first 2 seconds. End on a short, catchy line (`big` in lines.json).
- Made for Kids: comments are off, so never ask to comment, like, share, follow or subscribe.
- **Never post without the user's clear yes for that exact video.**

## Two audiences (user said yes, 24 Dec 2026)
The **parent** picks the video, the **child** decides whether to stay. Before the story, write 6 things parents of 3-7 year olds deal with on this subject (a daily fight, a worry, a question the child keeps asking) in their own words, and 3 things that make the child look (a funny mistake, a favourite friend in trouble, a surprise). These are your own ideas, not facts. Pick one of each.
- **Title and first line of the description: for the parent.** The daily moment, then what the video is: "बच्चा ब्रश नहीं करता? शेरू की कहानी दिखाइए 🦁". Up to about 60 letters, so that it is not cut on a phone. No fear, no blame, no promise that the child will change.
- **The video itself: for the child.** Never a lecture: the friend makes the funny mistake in the first 2 seconds, sees why it matters, tries, and wins. Something moves or makes a sound in every scene, and the child has one thing to do along with it (count, copy a move, say the last line).
- Still no asking to comment, like, share, follow or subscribe. The reason to come back is the friends: end with a line children want to repeat.

**Lessons from the first Short (looked at on 24 Dec 2026):** Pihu stood still with the mango for about 4 seconds, the whole story stayed in one place with people mostly standing, and the problem ("नहीं! ये मेरा है!") came only after about 10 seconds. So: the problem or funny mistake is on screen within 2 seconds, no pose is held longer than 1.5 seconds, the camera or place changes in every scene, and the title is short. A slow first line ("रात हो गई थी...") is cut or moved: for sheru_brush open on 1c, 2s ("शेरू, तुमने ब्रश किया?" "नहीं!") with Sheru sneaking off to bed; those voices exist.

**Honest ways to be recommended (the user asked for this, 24 Dec 2026):**
- Write 8 openings before the story: a funny mistake, a surprise, a question the child wants to shout the answer to, something hidden, something far too big or small. Use the strongest; the first picture alone, with no sound, must show the problem.
- Loop: the last picture leads back into the first, so that it plays again without a jump. No goodbye, no logo at the end. Aim for 20-30 seconds.
- One surprise in the middle, so there is a reason to stay.
- Something to do along with it (count, copy, shout the answer).
- Use the calendar: festivals, seasons, school days, made 2-3 days before. Next: New Year, Makar Sankranti (kites, 14 Jan), Republic Day (26 Jan), Holi.
- What does well becomes a series with the same friend and a new problem.
- Never: false or frightening titles or covers, tags that do not fit, bought views, the same video again, famous characters' names. They can cost the channel its recommendations or its earnings.

## Library
See it: `python catalogue.py [place..]`, `python faces.py [a,b,c]`, `python thing_sheet.py [name,name]` draw into cat/.
- **43 places.** places4.py: xmas (snowy evening, lit tree, houses, string of lights). places.py: meadow, beach, snow, night, bedroom, bathroom, classroom, jungle, farm, space, underwater, rainbow. places2.py: village, city, market, river, harbour, park, station, desert, mountain, kitchen, autumn, palace, rainy, living. places3.py: reading (library), checkup (doctor's room), playground (football), sunflowers, falls, isle, camp, mela (fair), polar, candy, dinoland, rooftop (kites), toyroom, stage_show, fairywood, works (building site). In story.py write `PLACE='river'`, or a list with one name a scene.
- **Friends** (friends.py): `p=friend('sheru')`, posed with `setk(p,loc,rz=,armL=,armR=,head=,op=,mood=,bl=,s=)`; use `s=SIZE.get(name,1)`.
  children: chintu, tara, riya, aarav, zoya, kabir. Grown-ups: maa, papa, dada, dadi, teacher, doctor, kisan (farmer), halwai (sweet-maker).
  animals: sheru lion, chunmun rabbit, mini cat, golu panda, natkhat monkey, chatur fox, gauri calf, rui sheep, bholu bear, moti dog, bagha tiger, chuhu mouse, zebu (white, black stripes), pinku pig, koko koala, hiru deer, totu frog. Birds: pipu penguin, batku duckling, ullu owl, murgi hen.
  More animals: gilly squirrel, hippo, jirafi giraffe, ghodu horse, bakri goat, dino, dragu (baby dragon), pari (unicorn). Birds: kaua crow, chidiya, mor peacock, gulabo flamingo.
  creatures.py: machhli fish, octo, whalu whale, kekda crab, titli butterfly, bhanwra bee, lali ladybird, ghongha snail, kachhua turtle, illi caterpillar; suraj sun, chanda moon, badal cloud, taara star, boond raindrop; robo, aalu (one-eyed visitor from space), jinni. Only robo, aalu and jinni have arms.
  **New colours:** `friend('chintu',top='#E8402F',bottom='#2F6FB0')`, `friend('sheru',fur=..,dark=..,scarf=..)`. **Full outfits** (costumes.py, people only): `p=dress('chintu','king')`: king, queen, kurta, sherwani, lehenga, saree, school, school frock, doctor, police, firefighter, astronaut, chef, farmer, superhero, pilot, raincoat, winter, pyjamas, cricketer, santa, fairy, magician, dancer, sailor, lion suit, artist; colours can be changed (`top=`, `bottom=`, `trim=`, `shoes=`). See them with `python thing_sheet.py "chintu:king,tara:pilot" 333`. **Extras for anyone:** `wear(p,'crown')`, also party, cap, helmet, magic, muffler, bag, wings, cape, flowers, headphones; a third argument is the colour.
- **things2.py**: `letter('अ')`, `letter('A')`, `letter('a')`, `letter('5')`, `letter('५')` for one letter or number (all of A-Z, a-z, 0-9, ०-९ and the Hindi vowels and consonants were checked); `word('Aa')` and `word('CAT')` put English letters on one line. Never use `word` for Hindi: its letters must join; orange, grapes, strawberry, pineapple, corn, tomato, brinjal, potato, pumpkin, roti, samosa, laddu, milk, egg, bread, pizza, tiffin; schoolbag, clock(h=,m=), globe, crayons, teddy, blocks, balloons, pinwheel, trophy, diya; drum, guitar, tabla, flute; bat, cricketball, stumps, football; cycle, scooter, truck, firetruck, ambulance, police, digger, rocket, ufo, hand_cart; treehouse, mushroom_house, igloo, tent, circus, giant_wheel(turn=), carousel, fountain, waterfall, island, postbox, nest, rocks, sunflower, fruit_tree.
- **Movements and faces** (acts.py; put `from acts import *` in story.py): `act(p,'walk',t,loc,rz,op=talk(..),bl=blink(t,1))`. Actions: stand walk run tiptoe march jump dance clap cheer wave namaste point think eat drink brush hold give pick sit sleep nod shake laugh cry shiver yawn spin fly swim wash write. `loc,rz,on=go((-3,-.1,0),(-.85,-.1,0),t,0,2)` walks somebody in. Faces, with act or setk: `face='sleepy'`: happy sad angry surprised laugh cry sleepy think wink scared love proud. `z=zzz(loc,0)` once, then `z(t)`, floats sleeping Zs (a lying body needs about 1.6 units on the head side: keep it inside the picture). See them: `python act_sheet.py stills`, `python act_sheet.py faces`. **Use them in every story**: people walk in, move while they talk and react with their faces; nobody just stands. Characters without arms or legs (fish, sun, cloud...) take faces only, through setk.
- **55 things** (things.py), each `name((x,y,z),s=1)`, returning a group to move or turn: home, hut, tower, shop(kind= fruit, toys, sweets, books, flowers, icecream), school, clinic, castle, lighthouse, windmill, well, bridge; boat, sailboat, ship, pirate (sun-sail ship), submarine; car, bus, auto, train, tractor, plane, balloon, helicopter, kite; slide, swing, bench, table, chair, sofa, lamp_post, signal(on=0 red/1/2 green), fence, bus_stop; apple, banana, melon, carrot, icecream, cake, gift, ball, book, pencil, flower, umbrella, bucket, toothbrush, soap. Colours are arguments: change them so that no two videos have the same house or car.
- Friends hide what stands right behind them (x -1.9 to 1.9): move them aside or put the thing in front when the story is about it.
- **First friends** (cast.py): pihu, gappu, mithu with `setp`, `setg`, `setm`. They are the channel picture; use them now and then.
- **Faces (the user asked, 24 Dec 2026):** no painted red circles on cheeks. Animals have none; people get only the soft `blush`. Each friend has its own eye style in `EYES`; give every new friend a different one. `python faces.py` shows all faces.
- Each has a voice in tts.py: use the name as `who` in lines.json (n = narrator, p/g/m = Pihu, Gappu, Mithu).
- When a story needs something new, add it to the library so that later stories can use it. Friends stand about as tall as Pihu; the same x and camera work.

## Steps
1. `stories/<id>/lines.json`: `scenes` = `lead` seconds, then `[line, pause after]`; `lines` = `who` (see Library), `say`, `caption` (use \n; about 14 letters a row). Copy an old one.
2. Set `build.json` to `{"story":"<id>","stage":"voice"}`, commit, push. Download artifact `kids-voice`, read `report.txt` (wrote / heard). Small spelling differences are fine; if a word could be taken for another word (बाँटकर was heard as बात कर), reword and run again. Then commit the .wav files to `stories/<id>/voice/`.
3. `stories/<id>/story.py`: `from stage import *`, one function a scene that builds characters, props and a camera, and returns `up(t)`, which poses them at second t; list them in `SCN`. Read `meetha_aam/story.py` first. Poses: `setp`, `setg`, `setm` (stage.py). Props: build from `ell`, `tube`, `blob`, `lathe` (cast.py).
   - x = right, z = up, characters face -y. Pihu's face z 1.4-2.7, Gappu's 0.9-1.9; Mithu stands on Gappu's head at z 1.80. Two characters: x about -0.85 and 0.82, camera `cam((0,-9.5,1.75),(0,0,1.5),50,3)`.
   - `talk('2g',1,t)` opens the mouth with line 2g in scene 1 (scenes count from 0). `blink(t,offset)`. `mood` below 0 = sad. Things held must follow the hand, turned with the body.
   - Captions cover the area about 78% down the picture; the channel name is at the top.
4. `stories/<id>/sound.py`: a few soft effects, no loud or sudden ones. Use real ones: `from sfx import sfx`, then `add(sfx('jump/spring'),st[0]+1.2,.3)`. Names are in `../assets/sfx-catalogue.txt`; good for children: pop/mouth, jump/spring, sparkle/magic (secs=2), whoosh/soft, laugh/person, yawn/person, snore/person, kiss/lips, apple/bite, straw/bubbles, splash/small, step/grass, step/tile, clap/group, party_popper/pop, whistle/person, bell/desk, toy/squeak, duck/quack, frog/croak, dog/bark, cat/meow, train/horn, bicycle_bell/ring, drum/roll, water/pour, rain/umbrella. At most one a line of speech, quieter than the voice.
5. Test in place first: `pip install bpy==5.3.1` (Python 3.13), `cd kids; python film.py <id> stills 3` (add scene numbers to limit it). Then stage `stills`, look at `short.jpg` in artifact `kids-short`. Check faces, hands, held props, cropping, floating feet.
   **To change only part of a finished film** (its pictures are kept 2 days): `{"story":..,"stage":"film","reuse":<film run id>,"only":[3,4]}` draws scenes 3 and 4 again and takes the rest from that run; `"only":[]` = new sound or captions, no drawing (about 3 minutes).
6. Stage `film` (about 30-40 min; wait in long sleeps, no tight polling). Download `short.mp4`: look at a sheet of frames and the fastest moments, and run a listen-back on the final sound.
7. Send the video to the user with the title and description. Wait for a clear yes.
8. After the yes: add `kids_post/<date>-<id>.json` (copy the last one: title up to 100 letters, caption, hashtags, `run` = the film run's id, `sha256` of short.mp4), commit only that file, push once. Add `"at": "2026-12-24T18:00:00+05:30"` to have Buffer post it at that time. Buffer takes only 1 YouTube post a day for this channel (seen 24 Dec 2026), so never plan two for one day. `.github/workflows/kids-post.yml` posts it to Nanhe Munne Bacche only, public, Made for Kids, AI label on. Check it on YouTube, add it to the log.

## Check before sending (the user asked for this, 24 Dec 2026: no small mistakes)
Look at 6 full-size frames, one a scene, and at the edges: anything cut off, hands or feet through things, mouths loose from the face in side view (turn people at most .65 plus head .22), gaps behind hats, corners on round things, a line on the ground, text or numbers touching something. Listen-back on the FINISHED film: no effect may cover the end of a word. Numbers and other one-word lines: record them together ("एक... दो... तीन!") and cut the pieces apart. `SAMPLES=12` in story.py gives cleaner faces; `"snow":1` in lines.json adds falling snow; `MUSIC` and `START` in sound.py choose the music; `sack()` is a big bag.

## Log
| Date | Story (friends; place) | Idea | Link |
|---|---|---|---|
| 24 Dec 2026 | meetha_aam (Pihu, Gappu, Mithu; meadow) | Sharing | https://youtube.com/shorts/-jN2CUzsf6k |
| EXTRA festival video, made 24 Dec, for 25 Dec morning; handled in the user's own chat. It does not count for the alternate-day rule: still make sheru_brush on 25 Dec | xmas_thaila (Aarav, Tara, Chunmun; xmas) | Christmas surprise, counting to 3 | |
| next, for 26 Dec | sheru_brush (Chintu, Sheru, Dadi; bathroom) | Brushing morning and night | lines and voices done and checked 24 Dec (saved in voice/); story.py and sound.py still to write. Title idea: बच्चा ब्रश नहीं करता? शेरू की कहानी दिखाइए 🦁. Opening: sleepy Sheru yawns and tiptoes past the brush |

Ideas: आसमान नीला क्यों है?; मिट्ठू की गिनती (1-5); colours of a rainbow; saying धन्यवाद; washing hands; helping a friend who fell; day and night; अ आ इ ई.
