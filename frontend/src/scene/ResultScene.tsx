import { useEffect, useRef, useState } from "react";
import type { SimulationResult } from "../lib/types";

const PALETTE = ["#6f9170", "#d69a55", "#7da5bd", "#c77e75", "#9988b5", "#d4c26c"];

/** A lightweight, illustrative 3D view of the final concentrations in a run. */
export default function ResultScene({ result }: { result: SimulationResult }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [available, setAvailable] = useState(true);
  const species = Object.entries(result.species)
    .map(([name, values]) => ({ name, value: values.at(-1) ?? 0 }))
    .filter((item) => Number.isFinite(item.value));

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || species.length === 0) return;
    let renderer: import("three").WebGLRenderer | null = null;
    let raf = 0;
    let active = true;
    let visible = true;
    let resizeObserver: ResizeObserver | undefined;
    let intersectionObserver: IntersectionObserver | undefined;
    let scene: import("three").Scene | null = null;
    let camera: import("three").PerspectiveCamera | null = null;
    let group: import("three").Group | null = null;
    let geometry: import("three").SphereGeometry | null = null;
    const materials: import("three").MeshStandardMaterial[] = [];

    // Kept inside the lazy scene chunk so the initial app route stays light.
    void import("three")
      .then((THREE) => {
        if (!active) return;
        try {
          const webglRenderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
          renderer = webglRenderer;
          webglRenderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
          webglRenderer.setClearColor(0x000000, 0);
          const sceneGraph = new THREE.Scene();
          scene = sceneGraph;
          const viewCamera = new THREE.PerspectiveCamera(38, 1, 0.1, 50);
          camera = viewCamera;
          viewCamera.position.set(0, 2.5, Math.max(8, species.length * 1.2));
          const moleculeGroup = new THREE.Group();
          group = moleculeGroup;
          sceneGraph.add(moleculeGroup);
          const key = new THREE.DirectionalLight(0xffffff, 2.4);
          key.position.set(-3, 5, 6);
          sceneGraph.add(key);
          const sphereGeometry = new THREE.SphereGeometry(1, 32, 24);
          geometry = sphereGeometry;
          const max = Math.max(...species.map((item) => Math.abs(item.value)), 1e-9);
          species.forEach((item, index) => {
            const color = PALETTE[index % PALETTE.length];
            const material = new THREE.MeshStandardMaterial({ color, roughness: 0.28, metalness: 0.04 });
            materials.push(material);
            const sphere = new THREE.Mesh(sphereGeometry, material);
            const amount = Math.abs(item.value) / max;
            const radius = 0.28 + Math.sqrt(amount) * 0.5;
            sphere.scale.setScalar(radius);
            sphere.position.set((index - (species.length - 1) / 2) * 1.65, amount * 1.2 - 0.4, 0);
            moleculeGroup.add(sphere);
          });
          const resize = () => {
            if (!canvas.parentElement) return;
            const { width, height } = canvas.parentElement.getBoundingClientRect();
            if (!width || !height) return;
            webglRenderer.setSize(width, height, false);
            viewCamera.aspect = width / height;
            viewCamera.updateProjectionMatrix();
          };
          resizeObserver = new ResizeObserver(resize);
          resizeObserver.observe(canvas.parentElement ?? canvas);
          resize();
          intersectionObserver = new IntersectionObserver(([entry]) => {
            visible = Boolean(entry?.isIntersecting);
          });
          intersectionObserver.observe(canvas);
          const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
          const frame = () => {
            if (!active) return;
            raf = requestAnimationFrame(frame);
            if (!visible) return;
            if (!reducedMotion.matches) moleculeGroup.rotation.y += 0.0025;
            webglRenderer.render(sceneGraph, viewCamera);
          };
          frame();
        } catch {
          if (active) setAvailable(false);
        }
      })
      .catch(() => {
        if (active) setAvailable(false);
      });

    return () => {
      active = false;
      cancelAnimationFrame(raf);
      resizeObserver?.disconnect();
      intersectionObserver?.disconnect();
      geometry?.dispose();
      materials.forEach((item) => item.dispose());
      renderer?.dispose();
    };
  }, [result]);

  return (
    <section className="result-scene" aria-label="Three dimensional final species concentrations">
      <div className="result-scene__heading">
        <div><p className="result-scene__eyebrow">3D result view</p><h3>Final concentrations</h3></div>
        <span>Illustrative · final values</span>
      </div>
      {available ? <canvas ref={canvasRef} className="result-scene__canvas" aria-hidden="true" /> : (
        <div className="result-scene__fallback">3D rendering is unavailable here. The chart and exact values remain available below.</div>
      )}
      <ul className="result-scene__legend">
        {species.map((item, index) => <li key={item.name}><i style={{ background: PALETTE[index % PALETTE.length] }} /><span>{item.name}</span><b>{Number(item.value).toPrecision(4)}</b></li>)}
      </ul>
      <p className="result-scene__note">Sphere size and height compare final concentrations within this run. This view is illustrative and does not represent molecular structure or dynamics.</p>
    </section>
  );
}
