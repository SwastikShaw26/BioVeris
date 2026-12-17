/**
 * Mutable state shared between the DOM overlay (Story.tsx) and the WebGL
 * scene (scene/BioScene.ts). It lives outside React on purpose: scroll and
 * pointer move every frame and must not cause re-renders.
 */
export const story = {
  /** 0..1 progress through the pinned scroll sequence, already smoothed */
  progress: 0,
  /** pointer position, -1..1 on both axes */
  pointerX: 0,
  pointerY: 0,
  reducedMotion: false,
  /** text drawn onto the centre vial's label */
  label: { name: "", id: "", version: "" },
};
