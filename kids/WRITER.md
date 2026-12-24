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

## Library
See it: `python catalogue.py [place..]`, `python faces.py [a,b,c]`, `python thing_sheet.py [name,name]` draw into cat/.
- **42 places.** places.py: meadow, beach, snow, night, bedroom, bathroom, classroom, jungle, farm, space, underwater, rainbow. places2.py: village, city, market, river, harbour, park, station, desert, mountain, kitchen, autumn, palace, rainy, living. places3.py: reading (library), checkup (doctor's room), playground (football), sunflowers, falls, isle, camp, mela (fair), polar, candy, dinoland, rooftop (kites), toyroom, stage_show, fairywood, works (building site). In story.py write `PLACE='river'`, or a list with one name a scene.
- **Friends** (friends.py): `p=friend('sheru')`, posed with `setk(p,loc,rz=,armL=,armR=,head=,op=,mood=,bl=,s=)`; use `s=SIZE.get(name,1)`.
  children: chintu, tara, riya, aarav, zoya, kabir. Grown-ups: maa, papa, dada, dadi, teacher, doctor, kisan (farmer), halwai (sweet-maker).
  animals: sheru lion, chunmun rabbit, mini cat, golu panda, natkhat monkey, chatur fox, gauri calf, rui sheep, bholu bear, moti dog, bagha tiger, chuhu mouse, zebu (white, black stripes), pinku pig, koko koala, hiru deer, totu frog. Birds: pipu penguin, batku duckling, ullu owl, murgi hen.
  More animals: gilly squirrel, hippo, jirafi giraffe, ghodu horse, bakri goat, dino, dragu (baby dragon), pari (unicorn). Birds: kaua crow, chidiya, mor peacock, gulabo flamingo.
  creatures.py: machhli fish, octo, whalu whale, kekda crab, titli butterfly, bhanwra bee, lali ladybird, ghongha snail, kachhua turtle, illi caterpillar; suraj sun, chanda moon, badal cloud, taara star, boond raindrop; robo, aalu (one-eyed visitor from space), jinni. Only robo, aalu and jinni have arms.
  **New colours:** `friend('chintu',top='#E8402F',bottom='#2F6FB0')`, `friend('sheru',fur=..,dark=..,scarf=..)`. **Full outfits** (costumes.py, people only): `p=dress('chintu','king')`: king, queen, kurta, sherwani, lehenga, saree, school, school frock, doctor, police, firefighter, astronaut, chef, farmer, superhero, pilot, raincoat, winter, pyjamas, cricketer, santa, fairy, magician, dancer, sailor, lion suit, artist; colours can be changed (`top=`, `bottom=`, `trim=`, `shoes=`). See them with `python thing_sheet.py "chintu:king,tara:pilot" 333`. **Extras for anyone:** `wear(p,'crown')`, also party, cap, helmet, magic, muffler, bag, wings, cape, flowers, headphones; a third argument is the colour.
- **things2.py**: `letter('अ')`, `letter('A')`, `letter('a')`, `letter('5')`, `letter('५')` for one letter or number (all of A-Z, a-z, 0-9, ०-९ and the Hindi vowels and consonants were checked); `word('Aa')` and `word('CAT')` put English letters on one line. Never use `word` for Hindi: its letters must join; orange, grapes, strawberry, pineapple, corn, tomato, brinjal, potato, pumpkin, roti, samosa, laddu, milk, egg, bread, pizza, tiffin; schoolbag, clock(h=,m=), globe, crayons, teddy, blocks, balloons, pinwheel, trophy, diya; drum, guitar, tabla, flute; bat, cricketball, stumps, football; cycle, scooter, truck, firetruck, ambulance, police, digger, rocket, ufo, hand_cart; treehouse, mushroom_house, igloo, tent, circus, giant_wheel(turn=), carousel, fountain, waterfall, island, postbox, nest, rocks, sunflower, fruit_tree.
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
4. `stories/<id>/sound.py`: a few soft effects, no loud or sudden ones.
5. Test in place first: `pip install bpy==5.3.1` (Python 3.13), `cd kids; python film.py <id> stills 3` (add scene numbers to limit it). Then stage `stills`, look at `short.jpg` in artifact `kids-short`. Check faces, hands, held props, cropping, floating feet.
6. Stage `film` (about 30-40 min; wait in long sleeps, no tight polling). Download `short.mp4`: look at a sheet of frames and the fastest moments, and run a listen-back on the final sound.
7. Send the video to the user with the title and description. Wait for a clear yes.
8. After the yes: add `kids_post/<date>-<id>.json` (copy the last one: title up to 100 letters, caption, hashtags, `run` = the film run's id, `sha256` of short.mp4), commit only that file, push once. `.github/workflows/kids-post.yml` posts it to Nanhe Munne Bacche only, public, Made for Kids, AI label on. Check it on YouTube, add it to the log.

## Log
| Date | Story (friends; place) | Idea | Link |
|---|---|---|---|
| 24 Dec 2026 | meetha_aam (Pihu, Gappu, Mithu; meadow) | Sharing | https://youtube.com/shorts/-jN2CUzsf6k |
| next, for 26 Dec | sheru_brush (Chintu, Sheru, Dadi; bathroom) | Brushing morning and night | lines and voices done and checked 24 Dec (saved in voice/); story.py and sound.py still to write |

Ideas: आसमान नीला क्यों है?; मिट्ठू की गिनती (1-5); colours of a rainbow; saying धन्यवाद; washing hands; helping a friend who fell; day and night; अ आ इ ई.
