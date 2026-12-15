import React, { useEffect, useRef } from "react";
import * as T from "three";
export default function Brain() {
  const el = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const box = el.current,
      scene = new T.Scene(),
      cam = new T.PerspectiveCamera(36, 1, 0.1, 20);
    cam.position.z = 5;
    let renderer: T.WebGLRenderer;
    try {
      renderer = new T.WebGLRenderer({ alpha: true, antialias: true });
    } catch {
      return;
    }
    box.append(renderer.domElement);
    const geo = new T.BufferGeometry(),
      points = [],
      colors = [];
    for (let side of [-1, 1])
      for (let i = 1; i < 130; i++)
        for (let j = 0; j < 220; j++) {
          let a = (i * Math.PI) / 130,
            b = (j * Math.PI) / 110,
            x = Math.sin(a) * Math.cos(b),
            y = Math.cos(a),
            z = Math.sin(a) * Math.sin(b);
          let fold =
              Math.sin(22 * y + 3 * Math.sin(6 * z) + 4 * x) *
              Math.cos(17 * z + 3 * Math.sin(5 * x)),
            r = 1 + 0.053 * fold;
          points.push(
            side * (0.53 + 0.48 * x * r),
            0.91 * y * r + 0.09 * z - 0.2 * Math.max(z, 0) ** 3,
            1.23 * z * r,
          );
          const c = new T.Color(
            y > 0.13 && y < 0.17 ? "#c07c23" : "#125948",
          ).multiplyScalar(1.2 + 0.6 * fold);
          colors.push(c.r, c.g, c.b);
        }
    geo.setAttribute("position", new T.Float32BufferAttribute(points, 3));
    geo.setAttribute("color", new T.Float32BufferAttribute(colors, 3));
    const mat = new T.PointsMaterial({
      size: 0.011,
      vertexColors: true,
      transparent: true,
      opacity: 0.7,
    });
    const brain = new T.Points(geo, mat);
    scene.add(brain);
    const resize = new ResizeObserver(() => {
      cam.aspect = box.clientWidth / box.clientHeight;
      cam.updateProjectionMatrix();
      renderer.setSize(box.clientWidth, box.clientHeight);
    });
    resize.observe(box);
    let angle = 0.65;
    box.onpointermove = (e) => {
      if (e.buttons) angle += e.movementX * 0.012;
    };
    renderer.setAnimationLoop((t) => {
      brain.rotation.set(
        0.39,
        angle +
          (matchMedia("(prefers-reduced-motion: reduce)").matches
            ? 0
            : 0.23 * Math.sin(t * 0.0005)),
        -0.18,
      );
      renderer.render(scene, cam);
    });
    return () => {
      resize.disconnect();
      renderer.setAnimationLoop(null);
      geo.dispose();
      mat.dispose();
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, []);
  return (
    <div
      className="brain"
      ref={el}
      aria-label="Abstract hemispheres, drag to rotate"
    />
  );
}
