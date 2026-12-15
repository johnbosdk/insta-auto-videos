// Low-poly 3D kit: original models and helpers for explainer scenes.
// Units are roughly metres. Forward for vehicles is -Z, up is +Y, right is +X.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

let W = 1080, H = 1920, NOW = 0;
const tickers = [];
export function _setSize(w, h) { W = w; H = h; }
export function _reset() { tickers.length = 0; rng = mulberry(1234); }
export function _tick(t) { NOW = t; for (const f of tickers) f(t); }
export function onTick(f) { tickers.push(f); }

// ------------------------------------------------------------------ random + easing
function mulberry(a) { return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
let rng = mulberry(1234);
export const rand = (a = 0, b = 1) => a + (b - a) * rng();
export const seed = s => { rng = mulberry(s); };
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, p) => a + (b - a) * p;
export const smooth = p => { p = clamp(p); return p * p * (3 - 2 * p); };
export const easeOut = p => 1 - Math.pow(1 - clamp(p), 3);
export const easeIn = p => Math.pow(clamp(p), 3);
export const easeInOut = p => { p = clamp(p); return p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2; };
export const backOut = p => { p = clamp(p); const c = 1.70158; return 1 + (c + 1) * Math.pow(p - 1, 3) + c * Math.pow(p - 1, 2); };
/** progress 0..1 of time t through the window [t0, t1] */
export const prog = (t, t0, t1) => clamp((t - t0) / Math.max(1e-6, t1 - t0));
export const blink = (t, period = 1.2, duty = 0.1, phase = 0) => (((t + phase) % period) / period) < duty ? 1 : 0;
export const pulse = (t, period = 1.4, phase = 0) => 0.5 + 0.5 * Math.sin(2 * Math.PI * (t + phase) / period);
export const v3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const col = c => new THREE.Color(c);

// ------------------------------------------------------------------ materials + primitives
export function mat(color, o = {}) {
  return new THREE.MeshStandardMaterial({
    color, flatShading: o.flat ?? true, roughness: o.rough ?? 0.8, metalness: o.metal ?? 0.05,
    emissive: o.emissive ?? 0x000000, emissiveIntensity: o.ei ?? 1,
    transparent: (o.opacity ?? 1) < 1, opacity: o.opacity ?? 1, side: o.side ?? THREE.FrontSide,
  });
}
export const glowMat = (color, ei = 3) => new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: ei, roughness: 0.4 });
export function mesh(geo, m, o = {}) {
  const x = new THREE.Mesh(geo, typeof m === 'number' || typeof m === 'string' ? mat(m, o) : m);
  x.castShadow = o.cast ?? true; x.receiveShadow = o.receive ?? true;
  return x;
}
export const box = (w, h, d, c, o) => mesh(new THREE.BoxGeometry(w, h, d), c, o);
export const cyl = (rt, rb, h, c, seg = 10, o) => mesh(new THREE.CylinderGeometry(rt, rb, h, seg), c, o);
export const cone = (r, h, c, seg = 8, o) => mesh(new THREE.ConeGeometry(r, h, seg), c, o);
export const ball = (r, c, detail = 1, o) => mesh(new THREE.IcosahedronGeometry(r, detail), c, o);
export const torus = (r, tube, c, o) => mesh(new THREE.TorusGeometry(r, tube, 8, 24), c, o);
export function extrude(points, depth, c, o = {}) {
  const s = new THREE.Shape(points.map(p => new THREE.Vector2(p[0], p[1])));
  const g = new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: o.bevel ?? true, bevelThickness: 0.05, bevelSize: 0.05, bevelSegments: 1 });
  g.translate(0, 0, -depth / 2);
  return mesh(g, c, o);
}
export function group(...children) { const g = new THREE.Group(); children.flat().forEach(c => c && g.add(c)); return g; }
export function at(obj, x = 0, y = 0, z = 0, ry = 0, rx = 0, rz = 0, s = 1) {
  obj.position.set(x, y, z); obj.rotation.set(rx, ry, rz); obj.scale.setScalar(s); return obj;
}

// ------------------------------------------------------------------ glow sprites + lights
let _glowTex = null;
function glowTex() {
  if (_glowTex) return _glowTex;
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const g = c.getContext('2d'), gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.25, 'rgba(255,255,255,0.55)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
  _glowTex = new THREE.CanvasTexture(c); return _glowTex;
}
/** A glowing light: small bright bulb + soft halo + real point light. light.setOn(0..1) dims it. */
export function glowLight(color = 0xffffff, o = {}) {
  const size = o.size ?? 0.35;
  const bulb = mesh(new THREE.IcosahedronGeometry(size * 0.45, 1), glowMat(color, 4), { cast: false, receive: false });
  const sm = new THREE.SpriteMaterial({ map: glowTex(), color, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true });
  const halo = new THREE.Sprite(sm); halo.scale.setScalar(size * 6 * (o.halo ?? 1));
  const g = group(bulb, halo);
  let pl = null;
  if (o.cast !== false) { pl = new THREE.PointLight(color, o.intensity ?? 6, o.distance ?? 14, 2); g.add(pl); }
  g.setOn = v => { bulb.material.emissiveIntensity = 0.3 + 4 * v; sm.opacity = v; halo.visible = v > 0.02; if (pl) pl.intensity = (o.intensity ?? 6) * v; };
  g.setOn(1);
  return g;
}
export function halo(color, size = 4, opacity = 0.8) {
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex(), color, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity }));
  s.scale.setScalar(size); return s;
}

// ------------------------------------------------------------------ worlds
const SKIES = {
  night: { top: '#050a20', bottom: '#22397a', hemi: [0x8fa3ee, 0x18213d, 1.15], key: [0xcfdcff, 1.7], fog: 0x1a2a5a, stars: true },
  dusk: { top: '#1b1442', bottom: '#f08a5d', hemi: [0xffb38a, 0x2a1a3a, 0.8], key: [0xffc28a, 1.8], fog: 0x6b4a6e, stars: true },
  day: { top: '#2f80ed', bottom: '#cfe8ff', hemi: [0xdbeeff, 0x6b8e4e, 1.0], key: [0xfff1d6, 2.6], fog: 0xb9d7f2, stars: false },
  space: { top: '#000004', bottom: '#060b22', hemi: [0x334477, 0x000000, 0.35], key: [0xffffff, 2.4], fog: null, stars: true },
  studio: { top: '#0e1630', bottom: '#24345e', hemi: [0x9fb2ff, 0x101420, 0.9], key: [0xffffff, 1.6], fog: null, stars: false },
};
function gradientTex(top, bottom) {
  const c = document.createElement('canvas'); c.width = 4; c.height = 512;
  const g = c.getContext('2d'), gr = g.createLinearGradient(0, 0, 0, 512);
  gr.addColorStop(0, top); gr.addColorStop(1, bottom); g.fillStyle = gr; g.fillRect(0, 0, 4, 512);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
/** Scene + camera + lights. sky: night | dusk | day | space | studio. */
export function world(o = {}) {
  const sk = SKIES[o.sky || 'night'];
  const scene = new THREE.Scene();
  scene.background = gradientTex(o.top || sk.top, o.bottom || sk.bottom);
  if (sk.fog && o.fog !== false) scene.fog = new THREE.FogExp2(o.fogColor || o.bottom || sk.bottom, o.fogDensity ?? 0.012);
  scene.add(new THREE.HemisphereLight(sk.hemi[0], sk.hemi[1], sk.hemi[2]));
  const key = new THREE.DirectionalLight(sk.key[0], sk.key[1]);
  key.position.set(...(o.keyPos || [30, 50, 20]));
  key.castShadow = o.shadows ?? true;
  key.shadow.mapSize.set(1024, 1024);
  const sc = o.shadowSize ?? 60;
  Object.assign(key.shadow.camera, { left: -sc, right: sc, top: sc, bottom: -sc, near: 1, far: 200 });
  key.shadow.bias = -0.0005;
  scene.add(key, key.target);
  if ((o.stars ?? sk.stars)) scene.add(stars(o.starCount ?? 1600, o.starRadius ?? 900));
  const camera = new THREE.PerspectiveCamera(o.fov ?? 38, W / H, 0.1, 3000);
  camera.position.set(0, 5, 20);
  return { scene, camera, key };
}
export function stars(n = 900, r = 600) {
  const pos = [];
  for (let i = 0; i < n; i++) {
    const u = rand(), v = rand(0.05, 1), th = 2 * Math.PI * u, ph = Math.acos(v);
    pos.push(r * Math.sin(ph) * Math.cos(th), r * Math.cos(ph), r * Math.sin(ph) * Math.sin(th));
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  const m = new THREE.PointsMaterial({ color: 0xdfe8ff, size: 3.2, sizeAttenuation: false, transparent: true, opacity: 0.9, fog: false });
  const p = new THREE.Points(g, m);
  onTick(t => { m.opacity = 0.75 + 0.2 * Math.sin(t * 2.1); });
  return p;
}
export function ground(o = {}) {
  const g = new THREE.PlaneGeometry(o.size ?? 3000, o.size ?? 3000, 60, 60);
  if (o.bumpy) { const p = g.attributes.position; for (let i = 0; i < p.count; i++) p.setZ(i, rand(-0.4, 0.4) * o.bumpy); g.computeVertexNormals(); }
  const m = mesh(g, o.color ?? 0x1b2a44, { cast: false });
  m.rotation.x = -Math.PI / 2; m.position.y = o.y ?? 0; return m;
}
export function ocean(o = {}) {
  const size = o.size ?? 600, g = new THREE.PlaneGeometry(size, size, 80, 80);
  const m = mesh(g, mat(o.color ?? 0x123a6b, { rough: 0.35, metal: 0.2 }), { cast: false });
  m.rotation.x = -Math.PI / 2;
  const base = g.attributes.position.array.slice();
  onTick(t => {
    const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const x = base[i * 3], y = base[i * 3 + 1];
      p.setZ(i, (o.waves ?? 0.35) * (Math.sin(x * 0.15 + t * 1.3) + Math.cos(y * 0.18 + t * 1.1)));
    }
    p.needsUpdate = true; g.computeVertexNormals();
  });
  return m;
}

// ------------------------------------------------------------------ nature + places
export function tree(o = {}) {
  const h = o.h ?? rand(3, 5);
  return group(at(cyl(0.18, 0.25, h * 0.35, 0x5b3a22, 6), 0, h * 0.17, 0),
    at(cone(h * 0.32, h * 0.6, o.color ?? 0x2f7d4f, 7), 0, h * 0.6, 0),
    at(cone(h * 0.24, h * 0.45, o.color2 ?? 0x3d9a62, 7), 0, h * 0.85, 0));
}
export function cloud(o = {}) {
  const geos = [];
  for (let i = 0; i < (o.puffs ?? 6); i++) {
    const r = rand(1.2, 2.2) * (o.size ?? 1);
    const g = new THREE.IcosahedronGeometry(r, 1); g.translate(rand(-2.5, 2.5) * (o.size ?? 1), rand(-0.4, 0.6) * (o.size ?? 1), rand(-1, 1) * (o.size ?? 1));
    geos.push(g);
  }
  return mesh(mergeGeometries(geos), mat(o.color ?? 0xe9eef7, { rough: 1, opacity: o.opacity ?? 1 }), { cast: false });
}
export function mountain(o = {}) { return cone(o.r ?? 30, o.h ?? 25, o.color ?? 0x2b3a5c, 6, { receive: true }); }
export function house(o = {}) {
  const w = o.w ?? 4, d = o.d ?? 4, h = o.h ?? 3;
  const g = group(at(box(w, h, d, o.color ?? 0xd9c7a3), 0, h / 2, 0),
    at(mesh(new THREE.ConeGeometry(Math.max(w, d) * 0.78, h * 0.7, 4), o.roof ?? 0x9b2c2c), 0, h + h * 0.35, 0, Math.PI / 4));
  if (o.lit !== false) g.add(at(box(0.8, 0.8, 0.05, glowMat(0xffd27a, 1.6)), w * 0.2, h * 0.55, d / 2 + 0.03));
  return g;
}
export function building(o = {}) {
  const w = o.w ?? 8, h = o.h ?? 24, d = o.d ?? 8;
  const c = document.createElement('canvas'); c.width = 64; c.height = 256; const g = c.getContext('2d');
  g.fillStyle = '#1d2740'; g.fillRect(0, 0, 64, 256);
  for (let y = 6; y < 250; y += 14) for (let x = 5; x < 60; x += 12) { g.fillStyle = rand() < (o.lit ?? 0.45) ? '#ffd98a' : '#2c3757'; g.fillRect(x, y, 7, 8); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const m = new THREE.MeshStandardMaterial({ map: t, emissiveMap: t, emissive: 0xffffff, emissiveIntensity: 0.55, roughness: 0.9 });
  const b = mesh(new THREE.BoxGeometry(w, h, d), m); b.position.y = h / 2; return group(b);
}
export function road(o = {}) {
  const g = group(at(box(o.w ?? 8, 0.05, o.length ?? 200, 0x2a2f3a, { cast: false }), 0, 0.03, 0));
  for (let z = -(o.length ?? 200) / 2; z < (o.length ?? 200) / 2; z += 6) g.add(at(box(0.2, 0.06, 2.5, glowMat(0xf5f5f5, 0.4), { cast: false }), 0, 0.04, z));
  return g;
}
export function runway(o = {}) {
  const L = o.length ?? 300, w = o.w ?? 30, g = group(at(box(w, 0.05, L, 0x2b2f38, { cast: false }), 0, 0.02, 0));
  for (let z = -L / 2; z < L / 2; z += 12) g.add(at(box(0.6, 0.06, 5, glowMat(0xeeeeee, 0.5), { cast: false }), 0, 0.05, z));
  for (let z = -L / 2; z <= L / 2; z += 10) for (const s of [-1, 1]) g.add(at(glowLight(0xffe7a3, { size: 0.25, cast: false, halo: 0.8 }), s * w / 2, 0.25, z));
  return g;
}

// ------------------------------------------------------------------ vehicles
/** Airliner facing -Z. Returns group with .lights {left (red), right (green), tail (white), beacon (red, top)}. */
export function airplane(o = {}) {
  const body = o.body ?? 0xe6ebf2, acc = o.accent ?? 0x2563eb, g = new THREE.Group();
  const fus = cyl(1.1, 1.1, 14, body, 14); fus.rotation.x = Math.PI / 2; g.add(fus);
  const nose = mesh(new THREE.SphereGeometry(1.1, 14, 10), body); nose.position.z = -7; nose.scale.set(1, 1, 1.7); g.add(nose);
  const tailc = cone(1.1, 4, body, 14); tailc.rotation.x = Math.PI / 2; tailc.position.set(0, 0.25, 9); tailc.scale.set(1, 0.75, 1); g.add(tailc);
  g.add(at(box(2.3, 0.06, 0.5, 0x1f2937, { cast: false }), 0, 0.55, -7.9, 0, -0.5));
  for (let z = -5; z <= 5.5; z += 0.9) for (const s of [-1, 1]) g.add(at(box(0.05, 0.28, 0.35, glowMat(0xffe9b0, 0.9), { cast: false }), s * 1.1, 0.25, z));
  const wing = side => extrude([[0, 0], [side * 8.5, 3.2], [side * 8.5, 4.4], [0, 3.6]], 0.25, body);
  for (const s of [-1, 1]) {
    const w = wing(s); w.rotation.x = Math.PI / 2; w.position.set(0, -0.35, -1.8); g.add(w);
    const eng = cyl(0.55, 0.5, 2.4, 0x9aa4b2, 12); eng.rotation.x = Math.PI / 2; eng.position.set(s * 3.4, -0.95, -1.2); g.add(eng);
    const st = extrude([[0, 0], [s * 3.4, 1.3], [s * 3.4, 1.9], [0, 1.4]], 0.15, body); st.rotation.x = Math.PI / 2; st.position.set(0, 0.6, 7.3); g.add(st);
  }
  const fin = extrude([[0, 0], [2.6, 3.6], [3.8, 3.6], [3.0, 0]], 0.2, acc); fin.rotation.y = -Math.PI / 2; fin.position.set(0, 0.8, 6.2); g.add(fin);
  g.add(at(box(0.02, 0.35, 12, acc, { cast: false }), 1.11, -0.15, -0.6), at(box(0.02, 0.35, 12, acc, { cast: false }), -1.11, -0.15, -0.6));
  const L = { left: glowLight(0xff2a2a, { size: 0.32 }), right: glowLight(0x22ff66, { size: 0.32 }),
    tail: glowLight(0xffffff, { size: 0.3 }), beacon: glowLight(0xff3b3b, { size: 0.28 }) };
  L.left.position.set(-8.5, -0.2, 2.2); L.right.position.set(8.5, -0.2, 2.2); L.tail.position.set(0, 0.6, 11); L.beacon.position.set(0, 1.25, 0);
  Object.values(L).forEach(l => g.add(l));
  if (o.lights === false) Object.values(L).forEach(l => l.setOn(0));
  g.lights = L;
  g.scale.setScalar(o.scale ?? 1);
  return g;
}
/** Locomotive facing -Z, sits on y=0 rails. .lights {head}. */
export function locomotive(o = {}) {
  const c = o.color ?? 0xc2410c, g = group(
    at(box(3.2, 3.2, 14, c), 0, 2.6, 0), at(box(3.3, 0.35, 14.1, o.stripe ?? 0xfdba74), 0, 2.2, 0),
    at(box(3.0, 1.2, 0.1, glowMat(0x9ecbff, 0.5)), 0, 3.4, -7.02), at(box(3.4, 0.8, 14.4, 0x2b2f38), 0, 0.8, 0));
  for (const z of [-5, -3, 3, 5]) for (const s of [-1, 1]) { const w = cyl(0.55, 0.55, 0.3, 0x1f2937, 12); w.rotation.z = Math.PI / 2; w.position.set(s * 0.8, 0.55, z); g.add(w); }
  const head = glowLight(0xfff1b8, { size: 0.45, intensity: 12, distance: 30 }); head.position.set(0, 2.2, -7.2); g.add(head);
  g.lights = { head };
  return g;
}
export function wagon(o = {}) {
  const g = group(at(box(3.2, 2.6, 13, o.color ?? 0x7c2d12), 0, 2.4, 0), at(box(3.4, 0.6, 13.2, 0x2b2f38), 0, 0.8, 0));
  for (const z of [-4.5, 4.5]) for (const s of [-1, 1]) { const w = cyl(0.55, 0.55, 0.3, 0x1f2937, 12); w.rotation.z = Math.PI / 2; w.position.set(s * 0.8, 0.55, z); g.add(w); }
  return g;
}
/** Railway track along Z with sleepers and ballast stones. */
export function track(o = {}) {
  const L = o.length ?? 200, g = new THREE.Group();
  g.add(at(mesh(new THREE.BoxGeometry(4.6, 0.6, L), 0x4b5260, { cast: false }), 0, 0.15, 0));
  const sl = new THREE.InstancedMesh(new THREE.BoxGeometry(2.8, 0.18, 0.3), mat(0xa3adbb), Math.floor(L / 0.65));
  const m4 = new THREE.Matrix4();
  for (let i = 0; i < sl.count; i++) { m4.makeTranslation(0, 0.5, -L / 2 + i * 0.65); sl.setMatrixAt(i, m4); }
  sl.receiveShadow = true; g.add(sl);
  for (const s of [-1, 1]) g.add(at(box(0.12, 0.18, L, mat(0xdfe6ee, { metal: 0.6, rough: 0.3 })), s * 0.72, 0.68, 0));
  if (o.ballast !== false) {
    const n = Math.floor(L * 26), st = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(0.11, 0), mat(0x8a94a3), n);
    const q = new THREE.Quaternion(), e = new THREE.Euler(), s3 = new THREE.Vector3(), p = new THREE.Vector3(), cc = new THREE.Color();
    for (let i = 0; i < n; i++) {
      p.set(rand(-2.2, 2.2), 0.45 + rand(0, 0.12), rand(-L / 2, L / 2)); e.set(rand(0, 3), rand(0, 3), rand(0, 3)); q.setFromEuler(e);
      s3.setScalar(rand(0.6, 1.4)); m4.compose(p, q, s3); st.setMatrixAt(i, m4); st.setColorAt(i, cc.setHSL(0.6, 0.06, rand(0.35, 0.6)));
    }
    st.receiveShadow = true; g.add(st);
  }
  return g;
}
/** Ship facing -Z. .lights {port (red, left), starboard (green, right), mast (white), stern (white)}. */
export function ship(o = {}) {
  const g = new THREE.Group();
  const hull = extrude([[-3, 0], [3, 0], [3.6, 2.2], [-3.6, 2.2]], 18, o.hull ?? 0x1f2a3a); g.add(hull);
  const bow = cone(3.6, 6, o.hull ?? 0x1f2a3a, 4); bow.rotation.x = -Math.PI / 2; bow.rotation.y = Math.PI / 4; bow.position.set(0, 1.1, -12); bow.scale.set(1, 1, 0.36); g.add(bow);
  g.add(at(box(7.2, 0.2, 18.4, o.deck ?? 0x8b6b45), 0, 2.3, 0), at(box(4.5, 3, 5, o.cabin ?? 0xe5e7eb), 0, 3.9, 3.5),
    at(box(3.6, 1.6, 3.6, o.cabin ?? 0xe5e7eb), 0, 6.1, 3.8), at(cyl(0.15, 0.15, 9, 0x9ca3af, 6), 0, 7, -4));
  for (let x = -1.5; x <= 1.5; x += 1) g.add(at(box(0.6, 0.6, 0.05, glowMat(0xffd88a, 1.4)), x, 4.2, 0.98));
  const L = { port: glowLight(0xff2a2a, { size: 0.4 }), starboard: glowLight(0x22ff66, { size: 0.4 }),
    mast: glowLight(0xffffff, { size: 0.35 }), stern: glowLight(0xffffff, { size: 0.3 }) };
  L.port.position.set(-2.4, 7.1, 2); L.starboard.position.set(2.4, 7.1, 2); L.mast.position.set(0, 11.6, -4); L.stern.position.set(0, 2.9, 9.4);
  Object.values(L).forEach(l => g.add(l)); g.lights = L;
  return g;
}
export function car(o = {}) {
  const c = o.color ?? 0x2563eb, g = group(at(box(1.9, 0.8, 4.2, c), 0, 0.75, 0), at(box(1.7, 0.7, 2.2, c), 0, 1.45, 0.2),
    at(box(1.65, 0.5, 2.0, mat(0x9ecbff, { rough: 0.2, metal: 0.4 })), 0, 1.47, 0.2));
  for (const z of [-1.4, 1.4]) for (const s of [-1, 1]) { const w = cyl(0.38, 0.38, 0.3, 0x111827, 12); w.rotation.z = Math.PI / 2; w.position.set(s * 0.95, 0.38, z); g.add(w); }
  const hl = glowLight(0xfff1c4, { size: 0.22, intensity: 5 }), hr = glowLight(0xfff1c4, { size: 0.22, intensity: 5 });
  hl.position.set(-0.6, 0.85, -2.12); hr.position.set(0.6, 0.85, -2.12); g.add(hl, hr); g.lights = { headL: hl, headR: hr };
  return g;
}
export function rocket(o = {}) {
  const g = group(at(cyl(0.9, 0.9, 7, o.color ?? 0xf1f5f9, 14), 0, 3.5, 0), at(cone(0.9, 2.4, o.nose ?? 0xef4444, 14), 0, 8.2, 0));
  for (let i = 0; i < 4; i++) { const f = extrude([[0, 0], [1.4, -0.4], [1.4, 1.2], [0, 2.4]], 0.12, 0xef4444); f.rotation.y = i * Math.PI / 2; f.position.y = 0.2; g.add(f); }
  const flame = halo(0xffa23a, 5, 0.95); flame.position.y = -0.8; g.add(flame); g.flame = flame;
  onTick(t => flame.scale.setScalar(4 + Math.sin(t * 40) * 0.6));
  return g;
}

// ------------------------------------------------------------------ space
export function planet(o = {}) {
  const r = o.r ?? 10, geo = new THREE.IcosahedronGeometry(r, o.detail ?? 3), colors = [];
  const a = col(o.color ?? 0x2f6fd6), b = col(o.land ?? 0x3fa864), c = col(o.ice ?? 0xf0f4ff), p = geo.attributes.position, v = new THREE.Vector3();
  const n = (x, y, z) => Math.sin(x * 0.9 + 1.3) * Math.cos(y * 1.1) + Math.sin(z * 0.8 + x * 0.3);
  for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).normalize(); const k = n(v.x * 3, v.y * 3, v.z * 3); const cc = Math.abs(v.y) > 0.88 ? c : (k > 0.35 && o.land !== null ? b : a); colors.push(cc.r, cc.g, cc.b); }
  geo.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  const m = mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true, roughness: 0.9 }), { cast: false });
  if (o.atmosphere !== false) { const h = halo(o.glow ?? 0x6ab7ff, r * 2.9, 0.35); m.add(h); }
  return m;
}
export function sun(o = {}) { const g = group(ball(o.r ?? 6, glowMat(0xffd54a, 3), 2), halo(0xffb02e, (o.r ?? 6) * 5, 0.9)); return g; }

// ------------------------------------------------------------------ people (original, simple)
/** Stylised person (about 1.7 m) facing -Z. .head, .armL, .armR for simple animation. */
export function person(o = {}) {
  const skin = o.skin ?? 0xc68e63, shirt = o.shirt ?? 0x14b8a6, g = new THREE.Group();
  const legs = group(at(cyl(0.13, 0.12, 0.8, o.pants ?? 0x1e293b, 8), -0.14, 0.4, 0), at(cyl(0.13, 0.12, 0.8, o.pants ?? 0x1e293b, 8), 0.14, 0.4, 0));
  const torso = at(cyl(0.3, 0.36, 0.75, shirt, 10), 0, 1.15, 0);
  const head = group(ball(0.27, skin, 2), at(mesh(new THREE.SphereGeometry(0.285, 12, 8, 0, Math.PI * 2, 0, Math.PI / 2.1), o.hair ?? 0x1f1712), 0, 0.03, 0.02));
  for (const s of [-1, 1]) head.add(at(ball(0.035, 0x111111, 1), s * 0.09, 0.03, -0.25));
  head.position.y = 1.78;
  const arm = s => { const a = group(at(cyl(0.07, 0.07, 0.65, shirt, 6), 0, -0.3, 0)); a.position.set(s * 0.4, 1.45, 0); return a; };
  const armL = arm(-1), armR = arm(1);
  g.add(legs, torso, head, armL, armR); g.head = head; g.armL = armL; g.armR = armR;
  g.scale.setScalar(o.scale ?? 1);
  return g;
}

// ------------------------------------------------------------------ camera helpers
export function look(camera, pos, target) { camera.position.set(pos[0], pos[1], pos[2]); camera.lookAt(target[0], target[1], target[2]); }
/** Orbit around target: radius, height above target, angle in degrees (0 = looking along -Z). */
export function orbit(camera, target, radius, height, deg) {
  const a = deg * Math.PI / 180, t = Array.isArray(target) ? target : [target.x, target.y, target.z];
  camera.position.set(t[0] + radius * Math.sin(a), t[1] + height, t[2] + radius * Math.cos(a));
  camera.lookAt(t[0], t[1], t[2]);
}
/** Glide between camera shots: shots = [{t, pos:[x,y,z], target:[x,y,z], fov?}], eased. */
export function shots(camera, list, t) {
  let i = 0; while (i < list.length - 1 && t > list[i + 1].t) i++;
  const a = list[i], b = list[Math.min(i + 1, list.length - 1)];
  const p = b === a ? 1 : easeInOut((t - a.t) / Math.max(1e-6, b.t - a.t));
  const P = a.pos.map((x, k) => lerp(x, b.pos[k], p)), T = a.target.map((x, k) => lerp(x, b.target[k], p));
  camera.position.set(...P); camera.lookAt(...T);
  if (a.fov || b.fov) { camera.fov = lerp(a.fov ?? 38, b.fov ?? a.fov ?? 38, p); camera.updateProjectionMatrix(); }
}
export function curve(points) { return new THREE.CatmullRomCurve3(points.map(p => new THREE.Vector3(...p))); }

// ------------------------------------------------------------------ ready-made places
export function moon(o = {}) {
  const g = group(ball(o.r ?? 14, glowMat(0xeef3ff, 1.6), 2), halo(0xbcd0ff, (o.r ?? 14) * 6, 0.55));
  g.position.set(...(o.pos || [-160, 260, -600])); return g;
}
/** A whole low-poly city: road grid, buildings, street lights and moving car lights.
 *  clear: [[x, z, radius], ...] spots kept free for your own objects or camera. */
export function city(o = {}) {
  const size = o.size ?? 260, n = o.blocks ?? 9, cell = size / n, road = o.road ?? 7, day = !!o.day;
  const g = new THREE.Group(), x0 = -size / 2, z0 = o.z0 ?? -size + 40;
  const clear = o.clear || [];
  g.add(at(box(size + 60, 0.1, size + 60, day ? 0x5b6b4f : 0x16213a, { cast: false }), 0, 0.02, z0 + size / 2));
  const asphalt = mat(day ? 0x3a3f47 : 0x1f2633);
  for (let i = 0; i <= n; i++) {
    g.add(at(mesh(new THREE.BoxGeometry(road, 0.08, size), asphalt, { cast: false }), x0 + i * cell, 0.06, z0 + size / 2));
    g.add(at(mesh(new THREE.BoxGeometry(size, 0.08, road), asphalt, { cast: false }), 0, 0.06, z0 + i * cell));
  }
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
    const cx = x0 + (i + 0.5) * cell, cz = z0 + (j + 0.5) * cell;
    if (clear.some(c => Math.hypot(cx - c[0], cz - c[1]) < c[2])) continue;
    const k = Math.floor(rand(1, 3.99));
    for (let m = 0; m < k; m++) {
      const w = rand(cell * 0.22, cell * 0.42), d = rand(cell * 0.22, cell * 0.42), h = rand(6, o.maxH ?? 46) * (rand() < 0.15 ? 1.6 : 1);
      const b = building({ w, d, h, lit: day ? 0.04 : (o.lit ?? 0.45) });
      b.position.set(cx + rand(-cell * 0.2, cell * 0.2), 0, cz + rand(-cell * 0.2, cell * 0.2)); g.add(b);
    }
  }
  if (!day) {
    const lamps = [];
    for (let i = 0; i <= n; i++) for (let z = z0; z <= z0 + size; z += 14) lamps.push([x0 + i * cell + road / 2 + 0.6, z]);
    const lm = new THREE.InstancedMesh(new THREE.SphereGeometry(0.35, 6, 4), glowMat(0xffc46b, 3), lamps.length), m4 = new THREE.Matrix4();
    lamps.forEach((p, i) => { m4.makeTranslation(p[0], 5, p[1]); lm.setMatrixAt(i, m4); }); g.add(lm);
    // traffic: white headlights one way, red tail lights the other
    const cars = [];
    for (let i = 0; i <= n; i++) for (let c = 0; c < (o.traffic ?? 5); c++) cars.push({ x: x0 + i * cell + (rand() < 0.5 ? -1.6 : 1.6), z: rand(0, size), v: rand(8, 16) });
    const mk = colr => new THREE.InstancedMesh(new THREE.SphereGeometry(0.32, 6, 4), glowMat(colr, 5), cars.length);
    const white = mk(0xfff4d6), red = mk(0xff3030); g.add(white, red);
    onTick(t => {
      cars.forEach((c, i) => {
        const dir = c.x > Math.round((c.x - x0) / cell) * cell + x0 ? 1 : -1;
        const z = z0 + ((c.z + dir * c.v * t) % size + size) % size;
        m4.makeTranslation(c.x, 0.6, z); (dir > 0 ? white : red).setMatrixAt(i, m4);
        m4.makeTranslation(9999, -99, 9999); (dir > 0 ? red : white).setMatrixAt(i, m4);
      });
      white.instanceMatrix.needsUpdate = true; red.instanceMatrix.needsUpdate = true;
    });
  }
  return g;
}
