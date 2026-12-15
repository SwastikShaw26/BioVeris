import { useEffect, useRef } from "react";

/**
 * Mounts the WebGL scene. Three.js is loaded on demand so the page text paints
 * first; calls onUnavailable if WebGL can't start.
 */
export default function SceneCanvas({ onUnavailable }: { onUnavailable?: () => void }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const unavailable = useRef(onUnavailable);
  unavailable.current = onUnavailable;

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    let disposed = false;
    let scene: { dispose: () => void } | null = null;

    import("./BioScene")
      .then(({ BioScene }) => {
        if (disposed) return;
        try {
          scene = new BioScene(canvas);
        } catch (err) {
          console.warn("BioVeris: the 3D scene could not start.", err);
          unavailable.current?.();
        }
      })
      .catch((err) => {
        console.warn("BioVeris: the 3D scene could not load.", err);
        unavailable.current?.();
      });

    return () => {
      disposed = true;
      scene?.dispose();
    };
  }, []);

  return <canvas ref={ref} className="absolute inset-0 block h-full w-full" aria-hidden="true" />;
}
