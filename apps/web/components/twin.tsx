"use client";
import { useEffect, useRef } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
export default function Twin({
  threeD,
  onSelect,
  phase = 0,
}: {
  threeD: boolean;
  onSelect: (id: string) => void;
  phase?: number;
}) {
  const el = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!el.current) return;
    const host = el.current;
    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch {
      host.textContent =
        "WebGL is unavailable. Use the 2D intersection map on City overview.";
      return;
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    host.appendChild(renderer.domElement);
    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#101d2b");
    const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 500);
    camera.position.set(threeD ? 65 : 0, threeD ? 65 : 105, threeD ? 75 : 0.1);
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.maxPolarAngle = Math.PI / 2.1;
    scene.add(new THREE.AmbientLight(0xffffff, 1.3));
    const light = new THREE.DirectionalLight(0xffffff, 2);
    light.position.set(30, 50, 20);
    scene.add(light);
    const grid = new THREE.GridHelper(110, 22, 0x30445b, 0x203347);
    scene.add(grid);
    const nodes: THREE.Mesh[] = [];
    const cars: THREE.Mesh[] = [];
    const roadMat = new THREE.MeshStandardMaterial({ color: 0x27394b });
    for (let i = 0; i < 4; i++) {
      const road = new THREE.Mesh(new THREE.BoxGeometry(4, 0.1, 85), roadMat);
      road.position.set(-36 + i * 24, 0.1, 0);
      scene.add(road);
    }
    for (let i = 0; i < 3; i++) {
      const road = new THREE.Mesh(new THREE.BoxGeometry(100, 0.1, 4), roadMat);
      road.position.set(0, 0.1, -30 + i * 30);
      scene.add(road);
    }
    for (let i = 0; i < 12; i++) {
      const marker = new THREE.Mesh(
        new THREE.CylinderGeometry(1.5, 1.5, 0.5, 20),
        new THREE.MeshStandardMaterial({
          color: i % 4 === 0 ? 0xfbbf67 : 0x44d8bd,
          emissive: i % 4 === 0 ? 0x55300a : 0x114e42,
        }),
      );
      marker.position.set(
        -36 + (i % 4) * 24,
        0.5,
        -30 + Math.floor(i / 4) * 30,
      );
      marker.userData.id = `S${String(i).padStart(3, "0")}`;
      nodes.push(marker);
      scene.add(marker);
    }
    for (let i = 0; i < 64; i++) {
      const h = threeD ? 3 + ((i * 7) % 17) : 0.3;
      const b = new THREE.Mesh(
        new THREE.BoxGeometry(4, h, 5),
        new THREE.MeshStandardMaterial({
          color: [0x233c50, 0x2d485b, 0x365369][i % 3],
        }),
      );
      b.position.set(-46 + (i % 8) * 13, h / 2, -43 + Math.floor(i / 8) * 12);
      scene.add(b);
    }
    for (let i = 0; i < 36; i++) {
      const car = new THREE.Mesh(
        new THREE.BoxGeometry(1, 0.7, 1.8),
        new THREE.MeshStandardMaterial({
          color: i % 5 === 0 ? 0xffbe70 : 0x74e4d5,
        }),
      );
      cars.push(car);
      scene.add(car);
    }
    const resize = () => {
      renderer.setSize(host.clientWidth, 430);
      camera.aspect = host.clientWidth / 430;
      camera.updateProjectionMatrix();
    };
    resize();
    const observer = new ResizeObserver(resize);
    observer.observe(host);
    const click = (e: MouseEvent) => {
      const rect = renderer.domElement.getBoundingClientRect();
      const ray = new THREE.Raycaster();
      ray.setFromCamera(
        new THREE.Vector2(
          ((e.clientX - rect.left) / rect.width) * 2 - 1,
          (-(e.clientY - rect.top) / rect.height) * 2 + 1,
        ),
        camera,
      );
      const hit = ray.intersectObjects(nodes)[0];
      if (hit) onSelect(hit.object.userData.id);
    };
    renderer.domElement.addEventListener("click", click);
    let frame = 0;
    const clock = new THREE.Clock();
    const animate = () => {
      const t = clock.getElapsedTime() + phase;
      cars.forEach((c, i) =>
        c.position.set(
          -36 + (i % 4) * 24 + (i % 2 ? 1 : -1),
          0.6,
          ((((t * (i % 2 ? 7 : -7) + i * 11) % 80) + 80) % 80) - 40,
        ),
      );
      controls.update();
      renderer.render(scene, camera);
      frame = requestAnimationFrame(animate);
    };
    animate();
    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
      controls.dispose();
      renderer.domElement.removeEventListener("click", click);
      scene.traverse((o) => {
        if (o instanceof THREE.Mesh) {
          o.geometry.dispose();
          const mats = Array.isArray(o.material) ? o.material : [o.material];
          mats.forEach((m) => m.dispose());
        }
      });
      renderer.dispose();
      host.replaceChildren();
    };
  }, [threeD, onSelect, phase]);
  return (
    <div
      ref={el}
      className="twin"
      role="img"
      aria-label="Interactive synthetic city. Drag to orbit, scroll to zoom. Select intersections using the adjacent selector."
    />
  );
}
