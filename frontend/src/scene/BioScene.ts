import * as THREE from "three";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { story } from "../lib/story";

/* ------------------------------------------------------------------ */
/* helpers                                                             */
/* ------------------------------------------------------------------ */

const clamp01 = (v: number) => Math.min(1, Math.max(0, v));
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const smooth = (a: number, b: number, v: number) => {
  const t = clamp01((v - a) / (b - a));
  return t * t * (3 - 2 * t);
};

function mulberry32(seed: number) {
  return () => {
    seed |= 0;
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function hashString(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

/* ------------------------------------------------------------------ */
/* camera path (progress 0..1 through the pinned scroll sequence)      */
/* ------------------------------------------------------------------ */

interface Key {
  p: number;
  y: number;
  z: number;
  look: number;
}

// 0.00  the row of vials          0.34  the label, up close
// 0.46  the neck and cap          0.56  the open neck
// 0.78  clusters rising           1.00  clusters dispersed
const CAMERA_KEYS: Key[] = [
  { p: 0.0, y: 1.7, z: 12.5, look: 3.05 },
  { p: 0.16, y: 1.6, z: 10.6, look: 2.5 },
  { p: 0.34, y: 1.5, z: 4.7, look: 1.05 },
  { p: 0.46, y: 2.45, z: 3.3, look: 2.45 },
  { p: 0.56, y: 2.7, z: 3.2, look: 2.65 },
  { p: 0.78, y: 3.1, z: 6.0, look: 3.6 },
  { p: 1.0, y: 3.3, z: 6.8, look: 3.9 },
];

function sampleCamera(p: number) {
  const last = CAMERA_KEYS.length - 1;
  if (p <= CAMERA_KEYS[0].p) return CAMERA_KEYS[0];
  if (p >= CAMERA_KEYS[last].p) return CAMERA_KEYS[last];
  for (let i = 0; i < last; i++) {
    const a = CAMERA_KEYS[i];
    const b = CAMERA_KEYS[i + 1];
    if (p >= a.p && p <= b.p) {
      const t = smooth(a.p, b.p, p);
      return {
        p,
        y: lerp(a.y, b.y, t),
        z: lerp(a.z, b.z, t),
        look: lerp(a.look, b.look, t),
      };
    }
  }
  return CAMERA_KEYS[last];
}

/* ------------------------------------------------------------------ */
/* vial                                                                */
/* ------------------------------------------------------------------ */

interface VialSpec {
  x: number;
  z: number;
  scale: number;
  tilt: number;
  yaw: number;
  liquid: string;
  phase: number;
  hero?: boolean;
}

const VIALS: VialSpec[] = [
  { x: -5.5, z: -1.0, scale: 0.92, tilt: 0.24, yaw: 0.55, liquid: "#e2a468", phase: 0.0 },
  { x: -2.75, z: -0.2, scale: 1.0, tilt: -0.17, yaw: 0.32, liquid: "#e6cf7a", phase: 1.3 },
  { x: 0, z: 0.8, scale: 1.18, tilt: 0.0, yaw: 0, liquid: "#8fae8a", phase: 2.1, hero: true },
  { x: 2.75, z: -0.2, scale: 1.0, tilt: 0.16, yaw: -0.32, liquid: "#8db5d6", phase: 3.4 },
  { x: 5.5, z: -1.0, scale: 0.92, tilt: -0.22, yaw: -0.55, liquid: "#da8e8a", phase: 4.2 },
];

const NECK_Y = 2.09; // local height of the vial's lip

// Outer wall up, over the lip, inner wall back down: a real glass wall.
const GLASS_PROFILE: [number, number][] = [
  [0.0, 0.0], [0.46, 0.0], [0.56, 0.015], [0.61, 0.06], [0.625, 0.14],
  [0.625, 1.28], [0.615, 1.36], [0.585, 1.44], [0.53, 1.51], [0.45, 1.57],
  [0.36, 1.62], [0.31, 1.67], [0.3, 1.74], [0.3, 1.97], [0.335, 1.99],
  [0.355, 2.03], [0.345, 2.075], [0.3, 2.09],
  [0.255, 2.085], [0.245, 2.0], [0.245, 1.74], [0.27, 1.66], [0.33, 1.6],
  [0.43, 1.53], [0.5, 1.47], [0.54, 1.4], [0.56, 1.3], [0.575, 1.2],
  [0.575, 0.2], [0.55, 0.14], [0.48, 0.115], [0.0, 0.115],
];

const LIQUID_PROFILE: [number, number][] = [
  [0.0, 0.125], [0.47, 0.125], [0.54, 0.15], [0.562, 0.2], [0.565, 1.1],
  [0.55, 1.15], [0.45, 1.17], [0.2, 1.18], [0.0, 1.18],
];

const toV2 = (pts: [number, number][]) => pts.map(([x, y]) => new THREE.Vector2(x, y));

interface Vial {
  spec: VialSpec;
  group: THREE.Group;
  cap: THREE.Group;
  shadow: THREE.Mesh;
  labelMat: THREE.MeshBasicMaterial;
}

function drawLabel(
  ctx: CanvasRenderingContext2D,
  w: number,
  h: number,
  label: { name: string; id: string; version: string } | null,
) {
  ctx.fillStyle = "#f5f5ef";
  ctx.fillRect(0, 0, w, h);
  ctx.fillStyle = "#e3e8da";
  ctx.fillRect(0, 0, w, 16);
  ctx.fillRect(0, h - 16, w, 16);

  if (!label) {
    ctx.fillStyle = "#d7ddcc";
    ctx.fillRect(w * 0.2, h * 0.56, w * 0.6, 3);
    ctx.fillRect(w * 0.2, h * 0.66, w * 0.38, 3);
    return;
  }

  // Barcode derived from the model id, so it is stable per model.
  const rng = mulberry32(hashString(label.id || label.name || "bioveris"));
  ctx.fillStyle = "#16211b";
  let x = 120;
  for (let i = 0; i < 26; i++) {
    const bw = 3 + Math.floor(rng() * 4) * 2;
    ctx.fillRect(x, 150, bw, 250);
    x += bw + 3 + Math.floor(rng() * 3) * 2;
    if (x > 280) break;
  }

  const name = label.name || "BioVeris";
  ctx.fillStyle = "#16211b";
  ctx.textBaseline = "alphabetic";
  ctx.font = '600 68px "Instrument Sans Variable", "Instrument Sans", system-ui, sans-serif';
  const maxW = 500;
  const words = name.split(" ");
  const lines: string[] = [];
  let line = "";
  for (const word of words) {
    const test = line ? `${line} ${word}` : word;
    if (ctx.measureText(test).width > maxW && line) {
      lines.push(line);
      line = word;
    } else {
      line = test;
    }
  }
  if (line) lines.push(line);
  const shown = lines.slice(0, 3);
  const top = 240 - ((shown.length - 1) * 78) / 2;
  shown.forEach((l, i) => ctx.fillText(l, 310, top + i * 78));

  ctx.fillStyle = "#5b6a60";
  ctx.font = '500 32px "Geist Mono Variable", "Geist Mono", ui-monospace, monospace';
  const meta = [label.id, label.version ? `v${label.version}` : ""].filter(Boolean).join("   ");
  ctx.fillText(meta, 310, top + shown.length * 78 + 10);
}

/* ------------------------------------------------------------------ */
/* molecule clusters                                                   */
/* ------------------------------------------------------------------ */

const MOLECULE_COLORS = ["#efebdd", "#efebdd", "#f6f2e6", "#8fa984", "#8fa984", "#6f9170", "#c6d6b4"];

function buildCluster(seed: number, count: number, radius: number): THREE.Group {
  const rng = mulberry32(seed);
  const nodes: { p: THREE.Vector3; r: number }[] = [];
  let guard = 0;
  while (nodes.length < count && guard++ < 6000) {
    const p = new THREE.Vector3(rng() * 2 - 1, rng() * 2 - 1, rng() * 2 - 1);
    if (p.lengthSq() > 1) continue;
    p.multiplyScalar(radius);
    const r = radius * (0.08 + 0.17 * Math.pow(rng(), 1.7));
    if (nodes.every((n) => n.p.distanceTo(p) > n.r + r + radius * 0.05)) nodes.push({ p, r });
  }

  // connect each node to its nearest neighbours
  const edges = new Map<string, [number, number]>();
  nodes.forEach((a, i) => {
    const near = nodes
      .map((b, j) => ({ j, d: a.p.distanceTo(b.p) - a.r - b.r }))
      .filter((o) => o.j !== i)
      .sort((x, y) => x.d - y.d)
      .slice(0, 1 + Math.floor(rng() * 2));
    near.forEach(({ j }) => edges.set(i < j ? `${i}-${j}` : `${j}-${i}`, i < j ? [i, j] : [j, i]));
  });

  const group = new THREE.Group();

  const sphereGeo = new THREE.SphereGeometry(1, 32, 24);
  const sphereMat = new THREE.MeshStandardMaterial({ roughness: 0.62, metalness: 0, envMapIntensity: 0.7 });
  const spheres = new THREE.InstancedMesh(sphereGeo, sphereMat, nodes.length);
  const m = new THREE.Matrix4();
  const color = new THREE.Color();
  nodes.forEach((n, i) => {
    m.compose(n.p, new THREE.Quaternion(), new THREE.Vector3(n.r, n.r, n.r));
    spheres.setMatrixAt(i, m);
    color.set(MOLECULE_COLORS[Math.floor(rng() * MOLECULE_COLORS.length)]);
    spheres.setColorAt(i, color);
  });
  group.add(spheres);

  const rodGeo = new THREE.CylinderGeometry(radius * 0.02, radius * 0.02, 1, 10);
  const rodMat = new THREE.MeshStandardMaterial({ color: "#e6eadc", roughness: 0.5, metalness: 0 });
  const rods = new THREE.InstancedMesh(rodGeo, rodMat, edges.size);
  const up = new THREE.Vector3(0, 1, 0);
  let k = 0;
  edges.forEach(([i, j]) => {
    const a = nodes[i].p;
    const b = nodes[j].p;
    const dir = new THREE.Vector3().subVectors(b, a);
    const len = dir.length();
    const q = new THREE.Quaternion().setFromUnitVectors(up, dir.normalize());
    m.compose(new THREE.Vector3().addVectors(a, b).multiplyScalar(0.5), q, new THREE.Vector3(1, len, 1));
    rods.setMatrixAt(k++, m);
  });
  group.add(rods);
  return group;
}

/* ------------------------------------------------------------------ */
/* scene                                                               */
/* ------------------------------------------------------------------ */

interface ClusterSpec {
  group: THREE.Group;
  start: number;
  end: number;
  rise: number;
  sway: number;
  spin: number;
  phase: number;
  dx: number;
}

export class BioScene {
  private renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(34, 1, 0.1, 80);
  private vials: Vial[] = [];
  private clusters: ClusterSpec[] = [];
  private clusterRoot = new THREE.Group();
  private raf = 0;
  private last = performance.now();
  private time = 0;
  private visible = true;
  private px = 0;
  private py = 0;
  private resizeObserver: ResizeObserver;
  private intersectObserver: IntersectionObserver;
  private labelCanvas = document.createElement("canvas");
  private labelTexture: THREE.CanvasTexture;
  private blankTexture: THREE.CanvasTexture;
  private labelKey = "";
  private disposables: { dispose: () => void }[] = [];
  private canvas: HTMLCanvasElement;
  private zScale = 1;

  constructor(canvas: HTMLCanvasElement) {
    this.canvas = canvas;
    this.renderer = new THREE.WebGLRenderer({
      canvas,
      antialias: true,
      alpha: false,
      powerPreference: "high-performance",
    });
    this.renderer.toneMapping = THREE.NeutralToneMapping;
    this.renderer.toneMappingExposure = 1.0;
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));

    // soft studio reflections for the glass and metal
    const pmrem = new THREE.PMREMGenerator(this.renderer);
    const envScene = new RoomEnvironment();
    const envMap = pmrem.fromScene(envScene, 0.04).texture;
    this.scene.environment = envMap;
    this.scene.environmentIntensity = 0.95;
    this.disposables.push(pmrem, envMap);
    envScene.traverse((o) => {
      const mesh = o as THREE.Mesh;
      mesh.geometry?.dispose?.();
    });

    this.scene.background = this.makeBackground();

    const key = new THREE.DirectionalLight("#ffffff", 1.5);
    key.position.set(-4, 8, 6);
    this.scene.add(key);
    this.scene.add(new THREE.HemisphereLight("#ffffff", "#cdd8c2", 0.55));

    // label textures
    this.labelCanvas.width = 1024;
    this.labelCanvas.height = 560;
    this.labelTexture = new THREE.CanvasTexture(this.labelCanvas);
    this.labelTexture.colorSpace = THREE.SRGBColorSpace;
    this.labelTexture.anisotropy = this.renderer.capabilities.getMaxAnisotropy();
    const blank = document.createElement("canvas");
    blank.width = 1024;
    blank.height = 560;
    drawLabel(blank.getContext("2d")!, 1024, 560, null);
    this.blankTexture = new THREE.CanvasTexture(blank);
    this.blankTexture.colorSpace = THREE.SRGBColorSpace;
    this.disposables.push(this.labelTexture, this.blankTexture);

    this.buildVials();
    this.buildClusters();
    this.scene.add(this.clusterRoot);

    this.resizeObserver = new ResizeObserver(() => this.resize());
    this.resizeObserver.observe(canvas.parentElement ?? canvas);
    this.intersectObserver = new IntersectionObserver(
      ([entry]) => {
        this.visible = entry.isIntersecting;
      },
      { threshold: 0 },
    );
    this.intersectObserver.observe(canvas);
    this.resize();

    // redraw the label once the web fonts are available
    void Promise.all([
      document.fonts.load('600 40px "Instrument Sans Variable"'),
      document.fonts.load('500 20px "Geist Mono Variable"'),
    ]).then(() => {
      this.labelKey = "";
    });

    this.raf = requestAnimationFrame(this.frame);
  }

  /* ---- construction -------------------------------------------------- */

  private makeBackground(): THREE.Texture {
    const c = document.createElement("canvas");
    c.width = c.height = 1024;
    const g = c.getContext("2d")!;
    g.fillStyle = "#edf0e8";
    g.fillRect(0, 0, 1024, 1024);
    const blob = (x: number, y: number, r: number, rgba: string) => {
      const grad = g.createRadialGradient(x, y, 0, x, y, r);
      grad.addColorStop(0, rgba);
      grad.addColorStop(1, "rgba(237,240,232,0)");
      g.fillStyle = grad;
      g.fillRect(0, 0, 1024, 1024);
    };
    blob(120, 80, 700, "rgba(176,200,160,0.55)");
    blob(900, 960, 760, "rgba(238,214,196,0.6)");
    blob(980, 140, 560, "rgba(200,212,226,0.45)");
    blob(500, 560, 520, "rgba(250,251,246,0.8)");
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    this.disposables.push(tex);
    return tex;
  }

  private buildVials() {
    const glassGeo = new THREE.LatheGeometry(toV2(GLASS_PROFILE), 72);
    const liquidGeo = new THREE.LatheGeometry(toV2(LIQUID_PROFILE), 64);
    const capGeo = new THREE.CylinderGeometry(0.37, 0.385, 0.22, 48);
    const stopperGeo = new THREE.CylinderGeometry(0.17, 0.17, 0.03, 32);
    const ringGeo = new THREE.TorusGeometry(0.375, 0.018, 12, 48);
    const labelGeo = new THREE.CylinderGeometry(0.633, 0.633, 0.86, 64, 1, true, -1.25, 2.5);
    const shadowGeo = new THREE.PlaneGeometry(1, 1);
    this.disposables.push(glassGeo, liquidGeo, capGeo, stopperGeo, ringGeo, labelGeo, shadowGeo);

    const shadowTex = (() => {
      const c = document.createElement("canvas");
      c.width = c.height = 128;
      const g = c.getContext("2d")!;
      const grad = g.createRadialGradient(64, 64, 0, 64, 64, 64);
      grad.addColorStop(0, "rgba(40,56,44,0.34)");
      grad.addColorStop(1, "rgba(40,56,44,0)");
      g.fillStyle = grad;
      g.fillRect(0, 0, 128, 128);
      const t = new THREE.CanvasTexture(c);
      t.colorSpace = THREE.SRGBColorSpace;
      return t;
    })();
    this.disposables.push(shadowTex);

    const metal = new THREE.MeshStandardMaterial({ color: "#cfd3d5", metalness: 1, roughness: 0.3 });
    const rubber = new THREE.MeshStandardMaterial({ color: "#2f3533", roughness: 0.8 });
    this.disposables.push(metal, rubber);

    for (const spec of VIALS) {
      const group = new THREE.Group();
      group.scale.setScalar(spec.scale);

      const glassMat = spec.hero
        ? new THREE.MeshPhysicalMaterial({
            color: "#ffffff",
            roughness: 0.04,
            metalness: 0,
            transmission: 1,
            thickness: 0.55,
            ior: 1.5,
            attenuationColor: new THREE.Color("#cfe2d3"),
            attenuationDistance: 2.6,
            clearcoat: 1,
            clearcoatRoughness: 0.05,
            side: THREE.DoubleSide,
            envMapIntensity: 1.3,
          })
        : new THREE.MeshPhysicalMaterial({
            color: "#ffffff",
            roughness: 0.06,
            metalness: 0,
            transparent: true,
            opacity: 0.4,
            depthWrite: false,
            clearcoat: 1,
            side: THREE.DoubleSide,
            envMapIntensity: 1.5,
          });
      const glass = new THREE.Mesh(glassGeo, glassMat);
      glass.renderOrder = 2;

      const liquidMat = new THREE.MeshStandardMaterial({
        color: spec.liquid,
        roughness: 0.28,
        emissive: new THREE.Color(spec.liquid),
        emissiveIntensity: 0.12,
      });
      const liquid = new THREE.Mesh(liquidGeo, liquidMat);

      const labelMat = new THREE.MeshBasicMaterial({
        map: spec.hero ? this.labelTexture : this.blankTexture,
        side: THREE.FrontSide,
        toneMapped: false,
      });
      const label = new THREE.Mesh(labelGeo, labelMat);
      label.position.y = 0.78;

      const cap = new THREE.Group();
      const capBody = new THREE.Mesh(capGeo, metal);
      const ring = new THREE.Mesh(ringGeo, metal);
      ring.rotation.x = Math.PI / 2;
      ring.position.y = -0.1;
      const stopper = new THREE.Mesh(stopperGeo, rubber);
      stopper.position.y = 0.115;
      cap.add(capBody, ring, stopper);
      cap.position.y = NECK_Y + 0.02;

      const shadow = new THREE.Mesh(
        shadowGeo,
        new THREE.MeshBasicMaterial({ map: shadowTex, transparent: true, depthWrite: false, toneMapped: false }),
      );
      shadow.rotation.x = -Math.PI / 2;

      group.add(liquid, glass, label, cap);
      this.scene.add(group, shadow);
      this.vials.push({ spec, group, cap, shadow, labelMat });
      this.disposables.push(glassMat, liquidMat, labelMat, shadow.material as THREE.Material);
    }
  }

  private buildClusters() {
    const defs = [
      { seed: 11, count: 24, radius: 0.95, start: 0.5, end: 0.9, rise: 3.3, dx: 0.1, spin: 0.12 },
      { seed: 29, count: 14, radius: 0.6, start: 0.52, end: 0.9, rise: 1.75, dx: -0.22, spin: -0.18 },
      { seed: 47, count: 9, radius: 0.4, start: 0.54, end: 0.92, rise: 0.8, dx: 0.14, spin: 0.22 },
      { seed: 83, count: 5, radius: 0.28, start: 0.56, end: 0.94, rise: 4.7, dx: 0.85, spin: 0.3 },
      { seed: 97, count: 4, radius: 0.24, start: 0.58, end: 0.95, rise: 2.4, dx: -0.95, spin: -0.26 },
    ];
    for (const d of defs) {
      const group = buildCluster(d.seed, d.count, d.radius);
      group.scale.setScalar(0.001);
      this.clusterRoot.add(group);
      this.clusters.push({
        group,
        start: d.start,
        end: d.end,
        rise: d.rise,
        sway: 0.12 + (d.seed % 5) * 0.02,
        spin: d.spin,
        phase: d.seed * 0.37,
        dx: d.dx,
      });
      group.traverse((o) => {
        const mesh = o as THREE.InstancedMesh;
        if (mesh.isInstancedMesh) {
          this.disposables.push(mesh.geometry, mesh.material as THREE.Material, mesh);
        }
      });
    }
  }

  /* ---- per frame ----------------------------------------------------- */

  private resize() {
    const parent = this.canvas.parentElement ?? this.canvas;
    const w = Math.max(1, parent.clientWidth);
    const h = Math.max(1, parent.clientHeight);
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    // On tall screens, back the camera off so the row of vials still fits.
    this.zScale = Math.min(2.3, Math.max(1, 1.62 / this.camera.aspect));
    this.camera.updateProjectionMatrix();
  }

  private frame = (now: number) => {
    this.raf = requestAnimationFrame(this.frame);
    if (!this.visible) {
      this.last = now;
      return;
    }
    const dt = Math.min(0.05, (now - this.last) / 1000);
    this.last = now;
    this.time += dt;
    this.update(dt);
    this.renderer.render(this.scene, this.camera);
  };

  private updateLabel() {
    const { name, id, version } = story.label;
    const key = `${name}|${id}|${version}`;
    if (key === this.labelKey) return;
    this.labelKey = key;
    drawLabel(
      this.labelCanvas.getContext("2d")!,
      this.labelCanvas.width,
      this.labelCanvas.height,
      name || id ? { name, id, version } : null,
    );
    this.labelTexture.needsUpdate = true;
  }

  private update(dt: number) {
    const p = story.progress;
    const calm = story.reducedMotion;
    this.updateLabel();

    const ease = 1 - Math.exp(-dt * 5);
    this.px += ((calm ? 0 : story.pointerX) - this.px) * ease;
    this.py += ((calm ? 0 : story.pointerY) - this.py) * ease;

    // --- vials -----------------------------------------------------------
    const straighten = 1 - smooth(0.04, 0.3, p);
    const floatAmp = calm ? 0 : 1 - smooth(0.18, 0.38, p);
    const spread = 1 + smooth(0.08, 0.45, p) * 1.3;
    const capLift = smooth(0.4, 0.53, p);

    for (const v of this.vials) {
      const s = v.spec;
      const bob = Math.sin(this.time * 0.9 + s.phase) * 0.14 * floatAmp;
      const sway = Math.sin(this.time * 0.6 + s.phase * 1.7) * 0.035 * floatAmp;
      const lift = s.hero ? 0.16 : 0.1;
      const y = lift + bob;

      if (s.hero) {
        v.group.position.set(0, y * (1 - smooth(0.2, 0.4, p)), s.z);
      } else {
        v.group.position.set(s.x * spread, y, s.z - smooth(0.1, 0.45, p) * 3);
      }
      v.group.rotation.set(
        this.py * 0.06 * straighten,
        (s.yaw + this.px * 0.22) * straighten + this.px * 0.05,
        (s.tilt + sway) * straighten,
        "YXZ",
      );
      v.group.visible = s.hero ? true : p < 0.55;

      const shadowScale = s.scale * (2.3 - bob * 1.4);
      v.shadow.position.set(v.group.position.x, 0.0, v.group.position.z);
      v.shadow.scale.set(shadowScale, shadowScale * 0.85, 1);
      (v.shadow.material as THREE.MeshBasicMaterial).opacity = (0.95 - bob * 1.5) * (1 - smooth(0.2, 0.45, p));
      v.shadow.visible = p < 0.5;

      if (s.hero) {
        // cap lifts off and leaves the frame
        v.cap.position.y = NECK_Y + 0.02 + capLift * 2.6;
        v.cap.position.z = -capLift * 0.9;
        v.cap.rotation.z = capLift * 0.8;
        v.cap.rotation.x = capLift * 0.5;
        v.cap.visible = capLift < 0.995;
      }
    }

    // --- clusters ----------------------------------------------------------
    const hero = VIALS.find((v) => v.hero)!;
    this.clusterRoot.position.set(0, NECK_Y * hero.scale + 0.1, hero.z);
    const spinScale = calm ? 0 : 1;
    this.clusters.forEach((c, i) => {
      const appear = smooth(c.start, c.start + 0.12, p);
      const rise = smooth(c.start, c.end, p);
      c.group.visible = appear > 0.002;
      c.group.scale.setScalar(Math.max(0.001, appear));
      const drift = calm ? 0 : Math.sin(this.time * 0.55 + c.phase);
      c.group.position.set(
        c.dx * rise + drift * c.sway,
        rise * c.rise + (calm ? 0 : Math.sin(this.time * 0.7 + c.phase * 1.3) * 0.08),
        Math.sin(c.phase) * 0.25 * rise,
      );
      c.group.rotation.y = this.time * c.spin * spinScale + i;
      c.group.rotation.x = Math.sin(this.time * 0.3 + c.phase) * 0.25 * spinScale;
    });

    // --- camera -------------------------------------------------------------
    const cam = sampleCamera(p);
    const parallax = 1 - smooth(0.25, 0.5, p);
    this.camera.position.set(this.px * 0.5 * parallax, cam.y + this.py * -0.2 * parallax, cam.z * this.zScale);
    this.camera.lookAt(0, cam.look, hero.z);
  }

  dispose() {
    cancelAnimationFrame(this.raf);
    this.resizeObserver.disconnect();
    this.intersectObserver.disconnect();
    this.scene.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (mesh.isMesh && !(mesh as THREE.InstancedMesh).isInstancedMesh) {
        mesh.geometry?.dispose?.();
      }
    });
    this.disposables.forEach((d) => d.dispose());
    this.renderer.dispose();
  }
}
