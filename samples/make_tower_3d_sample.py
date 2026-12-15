#!/usr/bin/env python3
"""Builds samples/sample-3d.json: an original 3D Hinglish explainer.

Pattern worth copying: ONE build() that creates the whole world, and every scene picks a
camera shot with params.shot. Scenes 1..5 reuse scene 0's code with "same_as": 0.
"""
import json
from pathlib import Path

WORLD = r"""
export default function build({THREE, kit, params}) {
  const shot = params.shot || 'hook';
  const day = shot === 'day';
  const {scene, camera} = kit.world({sky: day ? 'day' : 'night', fogDensity: day ? 0.0035 : 0.0075});
  kit.seed(42);
  scene.add(kit.ground({color: day ? 0x6f8f5c : 0x16213a}));
  scene.add(kit.city({size: 300, blocks: 10, day, lit: shot === 'pov' ? 0.15 : 0.5, z0: -260,
                      clear: [[0, -30, 26], [-22, 24, 30], [18, 4, 18]]}));
  if (!day) scene.add(kit.moon({pos: [-180, 300, -700]}));

  // the tall tower: orange and white bands, steady red lights, flashing beacon on top
  const tower = new THREE.Group();
  const H = 90;
  for (let k = 0; k < 9; k++) {
    const seg = kit.cyl(1.7 - k * 0.11, 1.8 - k * 0.11, H / 9, k % 2 ? 0xf8fafc : 0xf97316, 8);
    seg.position.y = H / 18 + k * H / 9;
    tower.add(seg);
  }
  tower.add(kit.at(kit.box(5, 1, 5, 0x9ca3af), 0, 0.5, 0));
  const mids = [H * 0.36, H * 0.68].map(y => {
    const l = kit.glowLight(0xff2020, {size: 0.9, intensity: 18, distance: 40});
    l.position.set(0, y, 1.6); tower.add(l); return l;
  });
  const top = kit.glowLight(day ? 0xffffff : 0xff2020, {size: 1.3, intensity: 40, distance: 90, halo: 1.2});
  top.position.y = H + 1.2;
  tower.add(top);
  tower.position.set(0, 0, -30);
  scene.add(tower);

  const far = new THREE.Group();
  far.add(kit.cyl(1.0, 1.2, 60, 0x9ca3af, 6));
  far.children[0].position.y = 30;
  const farTop = kit.glowLight(0xff2020, {size: 1.1, intensity: 25, distance: 60, halo: 1.5});
  farTop.position.y = 61; far.add(farTop);
  far.position.set(-70, 0, -150);
  scene.add(far);

  for (let i = 0; i < 14; i++) {
    const c = kit.cloud({size: kit.rand(1.5, 3), opacity: day ? 1 : 0.85});
    c.position.set(kit.rand(-120, 120), kit.rand(110, 150), kit.rand(-220, 40));
    scene.add(c);
  }
  const plane = kit.airplane();
  scene.add(plane);

  return {
    scene, camera,
    bloom: {strength: day ? 0.45 : 1.0, radius: 0.6, threshold: day ? 0.92 : 0.78},
    anchors: {top, mid: mids[1], plane: plane.lights.beacon},
    update(t) {
      const T = t + (params.start || 0);
      const flash = kit.blink(T, 1.8, 0.45);              // about 33 flashes a minute
      top.setOn(day ? kit.blink(T, 1.5, 0.08) : flash);
      farTop.setOn(kit.blink(T + 0.7, 1.8, 0.45));
      mids.forEach(l => l.setOn(day ? 0 : 1));             // steady red at night
      plane.lights.beacon.setOn(kit.blink(T, 1.1, 0.12));
      plane.lights.tail.setOn(kit.blink(T, 1.1, 0.08, 0.3));

      if (shot === 'hook') {
        plane.visible = false;
        kit.shots(camera, [{t: 0, pos: [-34, 5, 34], target: [0, 45, -30]},
                           {t: 6, pos: [-16, 34, 6], target: [0, 88, -30]}], t);
      } else if (shot === 'plane') {
        const z = 70 - t * 26;
        plane.position.set(0, 118, z); plane.rotation.z = Math.sin(T * 0.8) * 0.06;
        kit.look(camera, [16, 126, z + 34], [0, 112, z - 10]);
      } else if (shot === 'pov') {
        plane.visible = false;
        kit.look(camera, [0, 78, 140 - t * 14], [0, 86, -30]);
      } else if (shot === 'label') {
        plane.visible = false;
        kit.orbit(camera, [0, 84, -30], 46, 5, 30 + t * 12);
      } else if (shot === 'day') {
        plane.visible = false;
        kit.shots(camera, [{t: 0, pos: [22, 4, 2], target: [0, 50, -30]},
                           {t: 6, pos: [12, 22, -8], target: [0, 86, -30]}], t);
      } else {
        const z = 60 - t * 24;
        plane.position.set(-26, 104, z);
        kit.shots(camera, [{t: 0, pos: [-40, 30, 60], target: [0, 80, -30]},
                           {t: 6, pos: [-30, 46, 40], target: [0, 92, -40]}], t);
      }
    },
  };
}
"""

scenes = [
    {"three": WORLD.strip(), "params": {"shot": "hook"}, "show": "Tower pe *laal batti* kyun?",
     "pace": "fast",
     "say": "रात को कभी गौर किया है… ऊँचे टावर के ऊपर ये लाल बत्ती क्यों जलती रहती है?",
     "say_roman": "Raat ko kabhi gaur kiya hai… oonche tower ke upar ye laal batti kyun jalti rehti hai?",
     "callouts": [{"anchor": "top", "title": "Laal batti", "text": "har raat blink karti hai", "at": 1.8, "side": "down"}]},
    {"same_as": 0, "params": {"shot": "plane"}, "cut": True, "show": "Ye light *pilots* ke liye hai",
     "say": "[short pause] असल में, ये लाइट हमारे लिए है ही नहीं। ये पायलट के लिए है!",
     "say_roman": "Asal mein, ye light hamare liye hai hi nahi. Ye pilot ke liye hai!"},
    {"same_as": 0, "params": {"shot": "pov"}, "cut": True, "show": "Andhere mein *tower* gayab",
     "say": "<breath> सोचो… रात के अंधेरे में प्लेन उड़ रहा है, और नीचे ऊँचा टावर दिखता ही नहीं। लेकिन ये लाल रोशनी, दूर से दिख जाती है।",
     "say_roman": "Socho… raat ke andhere mein plane ud raha hai, aur neeche ooncha tower dikhta hi nahi. Lekin ye laal roshni, door se dikh jaati hai.",
     "callouts": [{"anchor": "top", "title": "Door se dikhe", "text": "pilot ko warning", "at": 2.2, "side": "down"}]},
    {"same_as": 0, "params": {"shot": "label"}, "cut": True, "show": "Naam: *obstruction light*",
     "pace": "slow",
     "say": "इसे कहते हैं, एविएशन ऑब्स्ट्रक्शन लाइट। [short pause] यानी, आगे रुकावट है, सावधान!",
     "say_roman": "Ise kehte hain, aviation obstruction light. Yaani, aage rukaavat hai, saavdhaan!",
     "callouts": [{"anchor": "top", "title": "Obstruction light", "text": "20 se 40 flash har minute", "at": 1.4, "side": "down"}]},
    {"same_as": 0, "params": {"shot": "day"}, "cut": True, "show": "Din mein *orange-safed*",
     "say": "<breath> और दिन में? ऐसे टावर ऑरेंज और सफ़ेद रंग से रंगे जाते हैं, और कुछ पर सफ़ेद फ़्लैश चमकती है।",
     "say_roman": "Aur din mein? Aise tower orange aur safed rang se range jaate hain, aur kuch par safed flash chamakti hai.",
     "callouts": [{"anchor": "top", "title": "White strobe", "text": "din mein chamakti hai", "at": 2.4, "side": "down"}]},
    {"same_as": 0, "params": {"shot": "end"}, "cut": True, "show": "Ab *samajh* aaya?",
     "say": "तो अगली बार ये लाल बत्ती ब्लिंक करे… [short pause] समझ जाना, कोई पायलट सुरक्षित उड़ रहा है।",
     "say_roman": "Toh agli baar ye laal batti blink kare… samajh jaana, koi pilot surakshit ud raha hai."},
]

script = {
    "id": "sample-3d-tower-red-light",
    "lang": "hinglish",
    "style": "3d",
    "label": "Jaano Kyun",
    "title": "Oonche tower par laal batti kyun jalti hai?",
    "scenes": scenes,
    "send_prompt": "Ye us dost ko bhejo jo raat ko city lights dekhta hai",
    "caption": "Oonche tower par laal batti kyun jalti hai? 🔴 Ye hamare liye nahi, pilots ke liye hai!\n\nKya aapko pata tha? Comment mein batao 👇\nUs dost ko bhejo jo raat ko terrace se city dekhta hai.",
    "hashtags": ["#aviation", "#jaanokyun", "#facts", "#hinglish", "#didyouknow"],
    "sources": ["https://en.wikipedia.org/wiki/Aviation_obstruction_lighting",
                "https://www.faa.gov/air_traffic/publications/atpubs/aim_html/chap2_section_2.html"],
}
out = Path(__file__).with_name("sample-3d.json")
out.write_text(json.dumps(script, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"wrote {out} ({out.stat().st_size // 1024} KB)")
