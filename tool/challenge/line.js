// One bottling line. A decision ("same", "different", "engineer", "missed") and the truth go in;
// the line acts out what would follow on a factory floor.
import * as T from "./vendor/three.module.js";

const C = { wall: 0xc3d2bb, floor: 0x94aa8f, body: 0x6b8f78, bodyDark: 0x466453, oxide: 0xb3361c, black: 0x1b1f1c,
  steel: 0xc9cfcc, milk: 0xfffdf4, tag: 0xfffef8, lampOff: 0x5b3a30, red: 0xff2a12, amber: 0xffa400, green: 0x35d06a };
const mat = (color, rough = .55, metal = 0) => new T.MeshStandardMaterial({ color, roughness: rough, metalness: metal });
const M = { body: mat(C.body), dark: mat(C.bodyDark), oxide: mat(C.oxide, .5), black: mat(C.black, .7), steel: mat(C.steel, .28, .55),
  milk: mat(C.milk, .25), cap: mat(C.oxide, .35), tag: mat(C.tag, .8), rubber: mat(0x2a2d2b, .9), brass: mat(0xd2a24a, .35, .5) };
const BELT = .1, GATE = 3.4, BENCH = 5.6, DOCK = 2.35, RAIL = 4.55, SPACING = 1.15, N = 26, HALF = N * SPACING / 2;

function box(w, h, d, m, x = 0, y = 0, z = 0, bevel = .06) {
  const s = new T.Shape(), a = w / 2 - bevel, b = h / 2 - bevel;
  s.moveTo(-a, -b); s.lineTo(a, -b); s.lineTo(a, b); s.lineTo(-a, b); s.closePath();
  const g = new T.ExtrudeGeometry(s, { depth: Math.max(.001, d - 2 * bevel), bevelSize: bevel, bevelThickness: bevel, bevelSegments: 3 });
  g.translate(0, 0, -(d - 2 * bevel) / 2);
  return put(new T.Mesh(g, m), x, y, z);
}
function cyl(r, h, m, x = 0, y = 0, z = 0, face = true, r2 = r) {
  const g = new T.CylinderGeometry(r, r2, h, 40);
  if (face) g.rotateX(Math.PI / 2);
  return put(new T.Mesh(g, m), x, y, z);
}
function put(o, x, y, z) { o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; return o; }

const bottleShape = new T.LatheGeometry([[0, 0], [.27, 0], [.31, .05], [.31, .62], [.27, .78], [.15, .92], [.14, 1.08], [0, 1.08]].map(p => new T.Vector2(...p)), 28);
const capShape = new T.CylinderGeometry(.175, .175, .13, 24);
const glass = new T.MeshStandardMaterial({ color: 0xe6f2e6, roughness: .08, transparent: true, opacity: .5 });

function textSign(w, h) {
  const cv = document.createElement("canvas"); cv.width = 1024; cv.height = Math.round(1024 * h / w);
  const tx = new T.CanvasTexture(cv); tx.colorSpace = T.SRGBColorSpace; tx.anisotropy = 8;
  const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshStandardMaterial({ map: tx, roughness: .8 }));
  m.write = (s, ink = "#1b1f1c", paper = "#fffef8") => {
    const c = cv.getContext("2d"); c.fillStyle = paper; c.fillRect(0, 0, cv.width, cv.height);
    c.strokeStyle = ink; c.lineWidth = 10; c.strokeRect(16, 16, cv.width - 32, cv.height - 32);
    let z = cv.height * .56; c.fillStyle = ink; c.textAlign = "center"; c.textBaseline = "middle"; c.direction = /[\u0600-\u06FF]/.test(s) ? "rtl" : "ltr";
    do { c.font = `700 ${z}px Beiruti, Tahoma`; z *= .94; } while (c.measureText(s).width > cv.width - 110 && z > 20);
    c.fillText(s, cv.width / 2, cv.height * .52); tx.needsUpdate = true;
  };
  return m;
}

// Three families are enough to recognise what is being fitted: bearing, box and round body.
function makePart(kind) {
  const g = new T.Group();
  if (kind === "bearing") {
    const ring = (o, i, d, m) => { const s = new T.Shape(); s.absarc(0, 0, o, 0, Math.PI * 2, false); const h = new T.Path(); h.absarc(0, 0, i, 0, Math.PI * 2, true); s.holes.push(h);
      const e = new T.ExtrudeGeometry(s, { depth: d, bevelSize: .03, bevelThickness: .03, bevelSegments: 3, curveSegments: 48 }); e.translate(0, 0, -d / 2); return put(new T.Mesh(e, m), 0, 0, 0); };
    g.add(ring(.82, .63, .34, M.steel), ring(.42, .24, .34, M.steel), ring(.62, .43, .1, M.oxide));
    for (let i = 0; i < 10; i++) { const a = i / 10 * Math.PI * 2, b = new T.Mesh(new T.SphereGeometry(.115, 20, 16), M.steel); g.add(put(b, Math.cos(a) * .525, Math.sin(a) * .525, .08)); }
  } else if (kind === "round") {
    g.add(cyl(.5, .5, M.brass), cyl(.36, .8, M.steel, 0, 0, .1), cyl(.62, .12, M.black, 0, 0, -.1));
    for (let i = 0; i < 6; i++) { const a = i / 6 * Math.PI * 2; g.add(cyl(.06, .16, M.steel, Math.cos(a) * .5, Math.sin(a) * .5, -.02)); }
  } else {
    g.add(box(1.15, 1.35, .5, M.black), box(.95, .5, .16, M.oxide, 0, 0, .3));
    for (const y of [.5, -.5]) for (const x of [-.35, 0, .35]) g.add(cyl(.09, .1, M.steel, x, y, .27));
  }
  return g;
}

export class Line {
  constructor() {
    const s = this.scene = new T.Scene(); s.background = new T.Color(C.wall); s.fog = new T.Fog(C.wall, 24, 40);
    s.add(new T.HemisphereLight(0xffffff, 0x8da286, 2.1));
    const sun = new T.DirectionalLight(0xfff3dc, 2.6); sun.position.set(-5, 11, 9); sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 1024); Object.assign(sun.shadow.camera, { left: -14, right: 14, top: 8, bottom: -6, near: 1, far: 32 }); sun.shadow.radius = 5; sun.shadow.bias = -.0006; s.add(sun);
    this.camera = new T.PerspectiveCamera(20, 2, .1, 80);

    const wall = put(new T.Mesh(new T.PlaneGeometry(70, 30), mat(C.wall, 1)), 0, 5, -2.4); wall.castShadow = false; s.add(wall);
    const floor = new T.Mesh(new T.PlaneGeometry(70, 20), mat(C.floor, 1)); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; floor.position.set(0, -1.35, 4); s.add(floor);

    // conveyor
    s.add(box(56, .3, 1.15, M.black, 0, BELT - .17, .9), box(56, .16, .12, M.steel, 0, BELT + .02, 1.53, .03));
    this.rollers = [];
    for (let x = -16; x <= 16; x += 1.6) { s.add(box(.14, 1.1, .14, M.dark, x, -.78, 1.3, .03)); const r = cyl(.13, .06, M.steel, x + .8, BELT - .17, 1.5); r.add(box(.16, .03, .03, M.black, 0, 0, .04, .005)); this.rollers.push(r); s.add(r); }

    // machine
    const m = this.machine = new T.Group(); s.add(m);
    m.add(box(4.3, 4.7, 1.5, M.body, -.2, 1.15, -1.1, .14), box(2.5, 2.4, .14, M.dark, 0, DOCK, -.33, .05));
    for (const x of [-1.1, 1.1]) for (const y of [-1.05, 1.05]) m.add(cyl(.07, .08, M.steel, x, DOCK + y, -.23));
    m.add(cyl(.98, .06, M.black, 0, DOCK, -.24));
    this.shaft = cyl(.22, 1.1, M.steel, 0, DOCK, .1); this.shaft.add(box(.09, .3, .06, M.black, 0, 0, .55, .01)); m.add(this.shaft);
    // flywheel, seen from the front
    const w = this.wheel = new T.Group(); w.position.set(-3.05, DOCK - .15, -.35); m.add(w);
    const rim = new T.Mesh(new T.TorusGeometry(1.12, .15, 18, 60), M.oxide); w.add(put(rim, 0, 0, 0), cyl(.26, .36, M.oxide));
    for (let i = 0; i < 5; i++) { const p = new T.Group(); p.rotation.z = i / 5 * Math.PI * 2; p.add(box(.15, 1, .12, M.oxide, 0, .6, 0, .03)); w.add(p); }
    // beacon
    this.lampM = new T.MeshStandardMaterial({ color: C.lampOff, emissive: 0, roughness: .3 });
    m.add(cyl(.25, .12, M.black, 1.6, 3.58, -.6, false)); this.lamp = cyl(.2, .44, this.lampM, 1.6, 3.86, -.6, false); m.add(this.lamp);
    this.glow = new T.PointLight(C.red, 0, 9, 1.4); this.glow.position.set(1.6, 4, .5); s.add(this.glow);
    this.want = textSign(3.7, .62); this.want.position.set(-.75, 3.88, -.3); s.add(this.want);

    // rail, gate and the engineer's bench
    const rail = box(56, .13, .13, M.black, 0, RAIL + .33, .35, .02); rail.castShadow = false; s.add(rail);
    s.add(box(.16, 6, .16, M.black, GATE, 1.8, -.75, .02));
    this.gate = new T.Group(); this.gate.position.set(GATE, RAIL + .2, .35);
    this.gate.add(box(.14, 2.9, 1.5, M.oxide, 0, -1.45, 0, .03)); s.add(this.gate);
    const bench = new T.Group(); bench.position.set(BENCH, 0, 0); s.add(bench);
    bench.add(box(2.3, .12, 1.1, M.brass, 0, 1.55, -.7, .03), box(.12, 2.9, .12, M.dark, -.95, .1, -.9, .02), box(.12, 2.9, .12, M.dark, .95, .1, -.9, .02));
    this.bench = textSign(1.7, .4); this.bench.position.set(BENCH, 1.22, -.1); s.add(this.bench);

    // the load: hook, tag and part
    this.load = new T.Group(); s.add(this.load);
    this.trolley = new T.Group(); s.add(this.trolley); this.trolley.add(box(.7, .26, .4, M.oxide, 0, RAIL + .33, .35, .04));
    this.cable = put(new T.Mesh(new T.CylinderGeometry(.025, .025, 1, 8), M.black), 0, 0, .35); s.add(this.cable);
    this.has = textSign(3.1, .52); this.has.position.set(0, -1.2, .5); this.load.add(this.has);

    // bottles
    this.bottles = [];
    for (let i = 0; i < N; i++) {
      const g = new T.Group(), b = new T.Mesh(bottleShape, glass), milk = new T.Mesh(bottleShape, M.milk), cap = new T.Mesh(capShape, M.cap);
      milk.scale.setScalar(.985); cap.position.y = 1.1; for (const o of [b, milk, cap]) o.castShadow = true;
      g.add(b, milk, cap); Object.assign(g, { milk, cap, glass: b, home: i * SPACING - HALF }); this.bottles.push(g); s.add(g);
    }
    // smoke
    this.puffs = [];
    for (let i = 0; i < 60; i++) { const p = new T.Mesh(new T.SphereGeometry(.2, 14, 10), new T.MeshStandardMaterial({ color: 0x3a3d3a, transparent: true, opacity: 0, roughness: 1, depthWrite: false })); p.visible = false; this.puffs.push(p); s.add(p); }
    this.speed = 0; this.travel = 0; this.setup("bearing", "", ""); this.reset();
  }

  setup(kind, want, has) {
    if (this.part) this.load.remove(this.part);
    this.part = makePart(kind); this.part.position.z = .35; this.load.add(this.part); this.kind = kind;
    this.want.write(want || "—"); this.has.write(has || "—"); this.bench.write("میز مهندس", "#fffef8", "#1b1f1c");
  }

  reset() {
    this.t = 0; this.plan = null; this.target = 0; this.speed = 0; this.crashed = false; this.done = true; this.wob = 0;
    this.pos(11, RAIL - 1.15); this.gateOpen = 0; this.light(0, 0); this.machine.rotation.z = 0; this.load.visible = this.trolley.visible = this.cable.visible = true;
    this.bottles.forEach(b => { b.fall = null; b.rotation.set(0, 0, 0); b.position.set(b.home, BELT, .9); this.fill(b, b.home < 0); });
    this.puffs.forEach(p => { p.visible = false; p.life = 0; });
  }
  fill(b, full) { b.milk.visible = b.cap.visible = full; b.glass.visible = !full; }
  light(c, k) { this.lampM.color.setHex(c || C.lampOff); this.lampM.emissive.setHex(c || 0); this.lampM.emissiveIntensity = k; this.glow.color.setHex(c || 0); this.glow.intensity = c === C.red ? k * 22 : 0; }
  pos(x, y) { this.load.position.set(x, y, 0); this.trolley.position.x = x; const top = RAIL + .3, h = Math.max(.05, top - y - .4); this.cable.scale.y = h; this.cable.position.set(x, top - h / 2, .35); }

  // decision: same | different | engineer | missed. good: is it truly the same part?
  run(decision, good, onEnd) { this.reset(); this.done = false; this.plan = { decision, good, onEnd }; }

  step(dt) {
    const ease = k => k <= 0 ? 0 : k >= 1 ? 1 : k * k * (3 - 2 * k), up = RAIL - 1.15;
    if (this.plan) {
      const p = this.plan, t = this.t += dt, end = () => { if (!this.done) { this.done = true; p.onEnd && p.onEnd(); } };
      const inX = 11 + (GATE + 1.6 - 11) * ease(t / 1.3);
      if (t < 2) { this.pos(inX, up); if (t > 1.3) this.light(C.amber, .5 + .5 * Math.sin(t * 26)); }
      else if (p.decision === "same") {
        this.gateOpen = ease((t - 2) / .4);
        const k = ease((t - 2.3) / 1), d = ease((t - 3.3) / .5);
        if (t < 3.95) { this.pos((GATE + 1.6) * (1 - k), up + (DOCK - up) * d); this.light(C.green, .6); }
        this.has.visible = t < 3.8;
        if (t >= 3.95) {
          this.cable.visible = this.trolley.visible = false; this.gateOpen = 1 - ease((t - 3.95) / .5);
          if (p.good) { this.target = 2.6; this.light(C.green, 1); if (t > 5) end(); }
          else if (t < 5.6) { this.target = 4.2; this.wob = ease((t - 4.3) / 1.2); this.light(C.amber, 1); }
          else {
            if (!this.crashed) this.crash();
            this.target = 0; this.speed *= Math.pow(.002, dt); this.wob *= Math.pow(.08, dt);
            this.light(C.red, Math.sin(t * 9) > 0 ? 1 : .12); if (t > 6.4) end();
          }
        }
      } else if (p.decision === "engineer") {
        const k = ease((t - 2) / .7), d = ease((t - 2.6) / .7);
        this.light(C.amber, .8); this.pos(GATE + 1.6 + (BENCH - GATE - 1.6) * k, up + (2.45 - up) * d); if (t > 3.4) end();
      } else { this.pos(GATE + 1.6 + (14 - GATE) * ease((t - 2.1) / 1.4), up); this.light(p.good ? C.red : C.amber, .5); if (t > 3.2) end(); }
    }
    if (this.done && !this.plan) this.has.visible = true;
    if (this.t < 2) this.has.visible = true;
    this.speed += (this.target - this.speed) * Math.min(1, dt * 2.2);
    const v = this.speed, w = this.wob;
    this.travel += v * dt;
    this.wheel.rotation.z += v * dt * 1.5; this.shaft.rotation.z += v * dt * 2.4; this.rollers.forEach(r => r.rotation.z += v * dt * 3);
    if (this.plan && this.plan.decision === "same" && this.t >= 3.95) {
      const j = () => (Math.random() - .5) * w; if (this.kind === "bearing") this.part.rotation.z += v * dt * 2.4;
      this.load.position.set(j() * .3, DOCK + j() * .3 - (this.crashed ? .12 : 0), j() * .1); this.part.rotation.x = this.crashed ? .32 : j() * .4; this.machine.rotation.z = j() * .03;
    } else { this.part.rotation.set(0, 0, 0); }
    this.gate.scale.y = 1 - .86 * this.gateOpen;
    for (const b of this.bottles) {
      if (b.fall) { this.drop(b, dt); continue; }
      let x = ((b.home - this.travel + HALF) % (2 * HALF) + 2 * HALF) % (2 * HALF) - HALF;
      b.position.x = x; b.position.y = BELT; b.rotation.z = (Math.random() - .5) * w * .22; if (v > .02) this.fill(b, x < 0);
    }
    for (const p of this.puffs) if (p.life > 0) { p.life -= dt * .42; p.position.addScaledVector(p.v, dt); p.v.multiplyScalar(1 - dt * .7); p.scale.setScalar(.5 + (1 - p.life) * 2.4); p.material.opacity = Math.max(0, p.life) * .62; if (p.life <= 0) p.visible = false; }
  }
  crash() {
    this.crashed = true;
    for (const b of this.bottles) {
      const d = Math.abs(b.position.x); if (d > 7 || Math.random() < d / 11) continue;
      const k = 1 - d / 9; b.fall = { v: new T.Vector3((Math.random() - .6) * 4 * k, 2 + Math.random() * 3.4 * k, .9 + Math.random() * 1.7), s: new T.Vector3((Math.random() - .3) * 7, 0, (Math.random() - .5) * 11) };
    }
    this.puffs.forEach((p, i) => { p.visible = true; p.life = 1 + i * .02; p.position.set((Math.random() - .5) * .9, DOCK + (Math.random() - .5) * .8, .5); p.v = new T.Vector3((Math.random() - .5) * 1.7, .7 + Math.random() * 1.5, Math.random() * .7); });
  }
  drop(b, dt) {
    const f = b.fall, floor = -1.35 + .31; if (f.rest) return;
    f.v.y -= 13 * dt; b.position.addScaledVector(f.v, dt); b.rotation.x += f.s.x * dt; b.rotation.z += f.s.z * dt;
    if (b.position.y < floor) {
      b.position.y = floor; f.v.y = Math.abs(f.v.y) * .28; f.v.x *= .6; f.v.z *= .5; f.s.multiplyScalar(.45);
      if (f.v.y < .5) { f.rest = true; b.rotation.set(0, Math.random() * 3, Math.PI / 2 * (Math.random() < .5 ? -1 : 1), "YXZ"); }
    }
  }
  frame(aspect) {
    // Always show the gate and the machine; wide screens see more of the belt.
    const c = this.camera, h = Math.max(7.1, 10.4 / aspect), cy = aspect < 1.3 ? 3 : 1.65, cx = aspect > 2.4 ? -.5 : 1.75;
    c.aspect = aspect; const dist = h / 2 / Math.tan(c.fov * Math.PI / 360);
    this.scene.fog.near = dist + 5; this.scene.fog.far = dist + 22;
    c.position.set(cx + 1.1, cy + dist * .15, dist); c.lookAt(cx, cy, 0); c.updateProjectionMatrix();
  }
}
export const makeRenderer = canvas => { const r = new T.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" }); r.shadowMap.enabled = true; r.shadowMap.type = T.PCFShadowMap; r.setScissorTest(true); return r; };
