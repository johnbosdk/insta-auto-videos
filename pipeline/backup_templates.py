"""Ready-made 3D worlds for the backup writer (pipeline/auto_writer.py).

Claude writes a custom 3D world for every video. The backup writer uses a free AI that can't
write reliable 3D code, so it picks one of these tested worlds by subject area, and each
scene picks a camera shot. Middle scenes can also show a free-licence photo of the subject.
"""

STUDIO = r"""
export default function build({THREE, kit, params}) {
  const shot = params.shot || 'hook';
  const accent = params.color || 0x38bdf8;
  const {scene, camera} = kit.world({sky: 'studio'});
  kit.seed(params.seed || 5);
  scene.add(kit.at(kit.cyl(14, 15, 1.2, 0x1e293b, 48), 0, -0.6, 0));
  const ring = kit.torus(15.2, 0.16, kit.glowMat(accent, 0.9)); ring.rotation.x = Math.PI / 2; ring.position.y = 0.06;
  scene.add(ring);
  const hero = new THREE.Group();
  const core = kit.ball(3.0, kit.mat(accent, {emissive: accent, ei: 0.35, rough: 0.35, metal: 0.25}), 1);
  const shell = new THREE.Mesh(new THREE.IcosahedronGeometry(4.5, 0),
    new THREE.MeshBasicMaterial({color: accent, wireframe: true, transparent: true, opacity: 0.55}));
  const orb1 = kit.torus(6.3, 0.09, kit.glowMat(0xfef3c7, 0.7));
  const orb2 = kit.torus(7.3, 0.07, kit.glowMat(accent, 0.7));
  hero.add(core, shell, orb1, orb2); hero.position.y = 7; scene.add(hero);
  const sats = [];
  for (let i = 0; i < 12; i++) {
    const g = [kit.box(1, 1, 1, accent), kit.cone(0.7, 1.4, 0xfef3c7), kit.ball(0.6, 0xf472b6, 1)][i % 3];
    scene.add(g);
    sats.push({g, r: kit.rand(9, 14), h: kit.rand(2.5, 12), sp: kit.rand(0.2, 0.45) * (i % 2 ? 1 : -1), ph: kit.rand(0, 6.28)});
  }
  const lamps = [];
  for (let i = 0; i < 8; i++) {
    const a = i / 8 * Math.PI * 2, l = kit.glowLight(accent, {size: 0.5, intensity: 6, distance: 30});
    l.position.set(Math.cos(a) * 15.2, 0.4, Math.sin(a) * 15.2); scene.add(l); lamps.push(l);
  }
  const pts = [];
  for (let i = 0; i < 400; i++) pts.push(kit.rand(-40, 40), kit.rand(0, 30), kit.rand(-40, 40));
  const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
  const dust = new THREE.Points(pg, new THREE.PointsMaterial({color: accent, size: 0.18, transparent: true, opacity: 0.7}));
  scene.add(dust);
  return {
    scene, camera, bloom: {strength: 0.45, radius: 0.5, threshold: 0.85}, anchors: {hero},
    update(t) {
      const T = t + (params.start || 0);
      hero.rotation.y = T * 0.4; shell.rotation.x = T * 0.3;
      orb1.rotation.x = Math.PI / 2 + Math.sin(T * 0.7) * 0.4; orb2.rotation.set(1.0, T * 0.6, 0);
      hero.position.y = 7 + Math.sin(T * 1.3) * 0.4;
      dust.rotation.y = T * 0.03;
      lamps.forEach((l, k) => l.setOn(0.5 + 0.5 * kit.pulse(T + k * 0.3, 2.4)));
      sats.forEach(s => {
        const a = s.ph + T * s.sp;
        s.g.position.set(Math.cos(a) * s.r, s.h + Math.sin(T + s.ph) * 0.6, Math.sin(a) * s.r);
        s.g.rotation.set(T, T * 0.7, 0);
      });
      if (shot === 'hook') kit.shots(camera, [{t: 0, pos: [0, 9, 34], target: [0, 7, 0]}, {t: 6, pos: [6, 8, 24], target: [0, 7, 0]}], t);
      else if (shot === 'orbit') kit.orbit(camera, [0, 7, 0], 27, 4, T * 12);
      else if (shot === 'close') kit.shots(camera, [{t: 0, pos: [4, 8, 14], target: [0, 7, 0]}, {t: 6, pos: [-4, 9, 13], target: [0, 7, 0]}], t);
      else if (shot === 'top') kit.shots(camera, [{t: 0, pos: [0, 34, 10], target: [0, 4, 0]}, {t: 6, pos: [6, 30, 14], target: [0, 4, 0]}], t);
      else if (shot === 'low') kit.shots(camera, [{t: 0, pos: [18, 1.5, 18], target: [0, 8, 0]}, {t: 6, pos: [12, 1.5, 22], target: [0, 9, 0]}], t);
      else kit.shots(camera, [{t: 0, pos: [6, 8, 24], target: [0, 7, 0]}, {t: 6, pos: [0, 9, 34], target: [0, 7, 0]}], t);
    },
  };
}
"""

SPACE = r"""
export default function build({THREE, kit, params}) {
  const shot = params.shot || 'hook';
  const {scene, camera} = kit.world({sky: 'space', starCount: 2600});
  kit.seed(params.seed || 9);
  const sun = kit.sun({r: 9}); sun.position.set(-160, 40, -260); scene.add(sun);
  const sunLight = new THREE.PointLight(0xfff0d0, 2.2, 0, 0); sunLight.position.copy(sun.position); scene.add(sunLight);
  const earth = kit.planet({r: 10}); scene.add(earth);
  const moon = kit.ball(2.6, kit.mat(0xcbd5e1, {rough: 1}), 2); scene.add(moon);
  const orbit = kit.torus(26, 0.05, kit.glowMat(0x93c5fd, 0.8)); orbit.rotation.x = Math.PI / 2; scene.add(orbit);
  const sat = kit.group(kit.box(1.2, 1.2, 2, 0xe5e7eb), kit.at(kit.box(5, 0.1, 1.6, kit.glowMat(0x1d4ed8, 0.6)), 0, 0, 0));
  scene.add(sat);
  const rocket = kit.rocket(); rocket.scale.setScalar(0.6); scene.add(rocket);
  const rp = [];
  for (let i = 0; i < 3000; i++) { const a = kit.rand(0, Math.PI * 2), r = kit.rand(60, 75); rp.push(Math.cos(a) * r, kit.rand(-2, 2), Math.sin(a) * r); }
  const bg = new THREE.BufferGeometry(); bg.setAttribute('position', new THREE.Float32BufferAttribute(rp, 3));
  const belt = new THREE.Points(bg, new THREE.PointsMaterial({color: 0xd6c3a0, size: 0.35, transparent: true, opacity: 0.85}));
  belt.rotation.x = 0.25; scene.add(belt);
  return {
    scene, camera, bloom: {strength: 0.75, radius: 0.6, threshold: 0.78}, anchors: {earth, moon, rocket},
    update(t) {
      const T = t + (params.start || 0);
      earth.rotation.y = T * 0.15;
      moon.position.set(Math.cos(T * 0.2) * 26, 0, Math.sin(T * 0.2) * 26);
      sat.position.set(Math.cos(-T * 0.5) * 15, 4, Math.sin(-T * 0.5) * 15); sat.rotation.y = -T * 0.5;
      belt.rotation.y = T * 0.02;
      rocket.position.set(18, -14 + (shot === 'rocket' ? t * 4 : 0), 18); rocket.visible = shot === 'rocket';
      if (shot === 'hook') kit.shots(camera, [{t: 0, pos: [0, 8, 90], target: [0, 0, 0]}, {t: 6, pos: [10, 6, 42], target: [0, 0, 0]}], t);
      else if (shot === 'orbit') kit.orbit(camera, [0, 0, 0], 44, 10, T * 10);
      else if (shot === 'moon') { const m = moon.position; kit.look(camera, [m.x + 7, 3, m.z + 9], [m.x, 0, m.z]); }
      else if (shot === 'sun') kit.shots(camera, [{t: 0, pos: [30, 10, 60], target: [-160, 40, -260]}, {t: 6, pos: [20, 14, 50], target: [-120, 30, -200]}], t);
      else if (shot === 'rocket') kit.look(camera, [34, -6 + t * 3, 40], [18, -10 + t * 4, 18]);
      else if (shot === 'belt') kit.shots(camera, [{t: 0, pos: [0, 40, 120], target: [0, 0, 0]}, {t: 6, pos: [30, 30, 100], target: [0, 0, 0]}], t);
      else kit.shots(camera, [{t: 0, pos: [10, 6, 42], target: [0, 0, 0]}, {t: 6, pos: [0, 8, 90], target: [0, 0, 0]}], t);
    },
  };
}
"""

CITY = r"""
export default function build({THREE, kit, params}) {
  const shot = params.shot || 'hook';
  const {scene, camera} = kit.world({sky: 'night', fogDensity: 0.006});
  kit.seed(params.seed || 42);
  scene.add(kit.ground({color: 0x16213a}));
  scene.add(kit.city({size: 300, blocks: 10, lit: 0.5, z0: -260, clear: [[0, -30, 26], [-22, 24, 30], [18, 4, 18]]}));
  scene.add(kit.moon({pos: [-180, 300, -700]}));
  const tower = new THREE.Group();
  for (let k = 0; k < 9; k++) { const s = kit.cyl(1.7 - k * 0.11, 1.8 - k * 0.11, 10, k % 2 ? 0xf8fafc : 0xf97316, 8); s.position.y = 5 + k * 10; tower.add(s); }
  const top = kit.glowLight(0xff2020, {size: 1.3, intensity: 40, distance: 90, halo: 1.2}); top.position.y = 91; tower.add(top);
  tower.position.set(0, 0, -30); scene.add(tower);
  for (let i = 0; i < 14; i++) { const c = kit.cloud({size: kit.rand(1.5, 3), opacity: 0.85}); c.position.set(kit.rand(-120, 120), kit.rand(110, 150), kit.rand(-220, 40)); scene.add(c); }
  const plane = kit.airplane(); scene.add(plane);
  const car = kit.car({color: 0xef4444}); scene.add(car);
  return {
    scene, camera, bloom: {strength: 1.0, radius: 0.6, threshold: 0.78}, anchors: {top, plane: plane.lights.beacon, car},
    update(t) {
      const T = t + (params.start || 0);
      top.setOn(kit.blink(T, 1.8, 0.45));
      plane.lights.beacon.setOn(kit.blink(T, 1.1, 0.12)); plane.lights.tail.setOn(kit.blink(T, 1.1, 0.08, 0.3));
      const pz = 70 - t * 24; plane.position.set(-20, 112, pz);
      car.position.set(-22, 0, 40 - ((T * 9) % 60)); car.rotation.y = 0;
      if (shot === 'hook') kit.shots(camera, [{t: 0, pos: [-34, 5, 34], target: [0, 45, -30]}, {t: 6, pos: [-16, 34, 6], target: [0, 88, -30]}], t);
      else if (shot === 'plane') kit.look(camera, [-4, 120, pz + 34], [-20, 112, pz - 10]);
      else if (shot === 'city') kit.orbit(camera, [0, 20, -90], 150, 70, 20 + t * 6);
      else if (shot === 'street') kit.look(camera, [-15, 2.6, 46], [-22, 3, -6]);
      else if (shot === 'top') kit.shots(camera, [{t: 0, pos: [0, 200, 60], target: [0, 0, -80]}, {t: 6, pos: [20, 180, 40], target: [0, 0, -80]}], t);
      else kit.shots(camera, [{t: 0, pos: [-16, 34, 6], target: [0, 88, -30]}, {t: 6, pos: [-34, 5, 34], target: [0, 45, -30]}], t);
    },
  };
}
"""

NATURE = r"""
export default function build({THREE, kit, params}) {
  const shot = params.shot || 'hook';
  const {scene, camera} = kit.world({sky: 'day', fogDensity: 0.0014});
  kit.seed(params.seed || 21);
  scene.add(kit.ground({color: 0x5f8f4e, bumpy: 2}));
  const sea = kit.ocean({size: 600, color: 0x1e6fa8}); sea.position.set(0, 0.3, 320); scene.add(sea);
  for (let i = 0; i < 9; i++) { const m = kit.mountain({r: kit.rand(50, 90), h: kit.rand(50, 110), color: 0x6b7f5e}); m.position.set(kit.rand(-300, 300), 0, kit.rand(-420, -220)); scene.add(m); }
  const peak = kit.mountain({r: 60, h: 120, color: 0x7c8b6e}); peak.position.set(0, 0, -200); scene.add(peak);
  const snow = kit.cone(16, 30, 0xf8fafc, 6); snow.position.set(0, 45.5, -200); scene.add(snow);
  for (let i = 0; i < 160; i++) { const tr = kit.tree({h: kit.rand(4, 9)}); tr.position.set(kit.rand(-160, 160), 0, kit.rand(-170, 120)); if (Math.abs(tr.position.x) < 8 && tr.position.z > 40) continue; scene.add(tr); }
  const clouds = [];
  for (let i = 0; i < 16; i++) { const c = kit.cloud({size: kit.rand(2, 4)}); c.position.set(kit.rand(-200, 200), kit.rand(70, 110), kit.rand(-260, 100)); scene.add(c); clouds.push(c); }
  const sunG = kit.sun({r: 10}); sunG.position.set(160, 170, -400); scene.add(sunG);
  const birds = [];
  for (let i = 0; i < 6; i++) { const b = kit.group(kit.at(kit.box(1.6, 0.1, 0.4, 0x111827), -0.7, 0, 0, 0, 0, 0.4), kit.at(kit.box(1.6, 0.1, 0.4, 0x111827), 0.7, 0, 0, 0, 0, -0.4)); scene.add(b); birds.push(b); }
  return {
    scene, camera, bloom: {strength: 0.4, radius: 0.5, threshold: 0.9}, anchors: {peak: snow, sea},
    update(t) {
      const T = t + (params.start || 0);
      clouds.forEach((c, k) => { c.position.x += 0.02 * (k % 3 + 1); });
      birds.forEach((b, k) => { b.position.set(-60 + ((T * 8 + k * 9) % 140), 60 + k * 2 + Math.sin(T * 2 + k) * 2, -40 - k * 6); b.children[0].rotation.z = 0.4 + Math.sin(T * 9 + k) * 0.4; b.children[1].rotation.z = -0.4 - Math.sin(T * 9 + k) * 0.4; });
      if (shot === 'hook') kit.shots(camera, [{t: 0, pos: [0, 30, 160], target: [0, 40, -100]}, {t: 6, pos: [0, 40, 100], target: [0, 60, -200]}], t);
      else if (shot === 'sea') kit.look(camera, [10 + t * 2, 6, 200], [0, 2, 400]);
      else if (shot === 'forest') kit.shots(camera, [{t: 0, pos: [0, 3, 90], target: [0, 4, 20]}, {t: 6, pos: [0, 3.5, 60], target: [0, 6, -20]}], t);
      else if (shot === 'peak') kit.orbit(camera, [0, 40, -200], 150, 25, -20 + t * 6);
      else if (shot === 'sky') kit.look(camera, [0, 8, 60], [30, 90, -120]);
      else kit.shots(camera, [{t: 0, pos: [0, 40, 100], target: [0, 60, -200]}, {t: 6, pos: [0, 30, 160], target: [0, 40, -100]}], t);
    },
  };
}
"""

TEMPLATES = {
    "studio": {"code": STUDIO, "shots": ["hook", "orbit", "close", "top", "low", "orbit", "close", "end"]},
    "space": {"code": SPACE, "shots": ["hook", "orbit", "moon", "sun", "rocket", "belt", "orbit", "end"]},
    "city": {"code": CITY, "shots": ["hook", "plane", "city", "street", "top", "plane", "city", "end"]},
    "nature": {"code": NATURE, "shots": ["hook", "forest", "peak", "sea", "sky", "forest", "peak", "end"]},
}

# which world each subject area uses, and the studio's accent colour
FOR_CATEGORY = {"space": "space", "transport": "city", "places": "city", "nature": "nature", "sport": "nature",
                "science": "studio", "tech": "studio", "money": "studio", "food": "studio", "history": "studio",
                "everyday": "studio"}
COLOURS = {"science": 0x38bdf8, "tech": 0x818cf8, "money": 0x34d399, "food": 0xfb923c, "history": 0xf59e0b,
           "everyday": 0xf472b6, "sport": 0x22c55e}


def visuals(category, n_scenes, seed=1):
    """Visual plan for n scenes: 3D shots everywhere, photos of the subject in scenes 2, 4 and 6 (1-based)."""
    name = FOR_CATEGORY.get(category, "studio")
    t = TEMPLATES[name]
    base = t["shots"]
    shots = [base[i % len(base)] for i in range(max(n_scenes - 1, 0))] + ["end"]   # up to 14 scenes: shots repeat
    params0 = {"shot": shots[0], "seed": seed}
    if name == "studio":
        params0["color"] = COLOURS.get(category, 0x38bdf8)
    plan = []
    for i in range(n_scenes):
        p = dict(params0, shot=shots[i])
        plan.append({"three": t["code"].strip(), "params": p} if i == 0 else {"same_as": 0, "params": p, "cut": True})
    photo_slots = [i for i in (1, 3, 5) if i < n_scenes - 1]   # never the opening world or the last scene
    return plan, photo_slots
