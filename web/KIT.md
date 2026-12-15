# 3D kit reference (`web/kit.js`)

A 3D scene is one JavaScript module. It gets `THREE` (three.js) and `kit`, and must not import or
load anything else: no files, textures, models, fonts or network.

```js
export default function build({THREE, kit, params}) {
  const {scene, camera} = kit.world({sky: 'night'});
  scene.add(kit.city({size: 300, clear: [[0, -30, 26]]}));
  const plane = kit.airplane(); scene.add(plane);
  return {
    scene, camera,
    anchors: {red: plane.lights.left},          // names for callouts
    bloom: {strength: 0.9},                     // optional glow strength
    update(t) {                                 // t = seconds since the scene started
      const T = t + params.start;               // absolute video time, for motion that continues across scenes
      plane.position.set(0, 60, 40 - t * 20);
      plane.lights.tail.setOn(kit.blink(T, 1.1, 0.1));
      kit.look(camera, [14, 66, plane.position.z + 30], [0, 58, plane.position.z - 10]);
    },
  };
}
```

`params` = the scene's `"params"` plus `start` and `duration` (seconds). The video is portrait
(9:16): keep the subject in the centre, lower-middle of the frame. The headline covers the top
fifth and the captions sit at about 70% height.

## World

- `world({sky, fogDensity, stars, fov, shadows, keyPos})` returns `{scene, camera, key}`.
  - `sky`: `night` | `dusk` | `day` | `space` | `studio`.
- `ground({size, color, bumpy})`, `ocean({size, color, waves})` (animated), `stars(n)`, `moon({r, pos})`,
  `sun({r})`, `planet({r, color, land, ice, glow})`.
- `city({size, blocks, maxH, lit, day, traffic, z0, clear: [[x, z, r]...]})`: roads, buildings with lit
  windows, street lamps and moving car lights.
- `building({w, h, d, lit})`, `house({w, d, h, color, roof})`, `tree({h})`, `cloud({size, opacity})`,
  `mountain({r, h})`, `road({w, length})`, `runway({length, w})` with edge lights.

## Vehicles and things (forward is −Z)

- `airplane({body, accent, scale})`: `.lights.left` (red), `.right` (green), `.tail` (white), `.beacon`.
- `locomotive({color})` (`.lights.head`), `wagon()`, `track({length})` (rails, sleepers, ballast).
- `ship()`: `.lights.port` (red), `.starboard` (green), `.mast`, `.stern`.
- `car({color})` (`.lights.headL/headR`), `rocket()` (animated flame), `person({skin, shirt, hair})`
  (`.head`, `.armL`, `.armR`).

## Building blocks

- `box(w,h,d,color)`, `cyl(rTop,rBottom,h,color,segments)`, `cone(r,h,color,seg)`, `ball(r,color,detail)`,
  `torus(r,tube,color)`, `extrude([[x,y]...], depth, color)`.
- `mat(color, {emissive, rough, metal, opacity})`, `glowMat(color, intensity)`.
- `group(...objects)`, `at(obj, x,y,z, rotY, rotX, rotZ, scale)` (sets position, rotation and scale; returns obj).
- `glowLight(color, {size, intensity, distance, halo})`: a glowing bulb with halo + real light; `.setOn(0..1)`.
- `halo(color, size, opacity)`: a soft glow sprite.

## Motion and camera

- `blink(t, period, duty, phase)` → 0/1, `pulse(t, period)` → 0..1, `prog(t, t0, t1)` → 0..1.
- `lerp`, `smooth`, `easeIn`, `easeOut`, `easeInOut`, `backOut`, `rand(a,b)`, `seed(n)`.
- `look(camera, [x,y,z], [tx,ty,tz])`, `orbit(camera, target, radius, height, degrees)`.
- `shots(camera, [{t, pos, target, fov}...], t)`: glides between camera positions.
- `curve([[x,y,z]...])`: a smooth path (`.getPoint(p)`).
- `onTick(fn)`: run `fn(t)` every frame.
