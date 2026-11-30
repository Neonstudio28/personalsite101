import * as THREE from 'three';
import { CSS3DObject } from 'three/examples/jsm/renderers/CSS3DRenderer.js';

/**
 * Henry-style screen integration: a real website iframe, mounted into the
 * Three.js world with CSS3DObject. Point `url` to wherever this inner site is deployed.
 */
export function createMacBookScreen(options: {
  cssScene: THREE.Scene;
  webglScene: THREE.Scene;
  url: string;
  width?: number;
  height?: number;
  position: THREE.Vector3;
  rotation: THREE.Euler;
  scale?: number;
}) {
  const width = options.width ?? 1440;
  const height = options.height ?? 900;
  const scale = options.scale ?? 0.001;

  const container = document.createElement('div');
  container.style.width = `${width}px`;
  container.style.height = `${height}px`;
  container.style.boxSizing = 'border-box';
  container.style.background = '#000';
  container.style.overflow = 'hidden';
  container.style.display = 'block';

  const iframe = document.createElement('iframe');
  iframe.src = options.url;
  iframe.title = 'Harshit Verma — Showcase';
  iframe.style.width = '100%';
  iframe.style.height = '100%';
  iframe.style.border = '0';
  iframe.style.display = 'block';
  iframe.style.background = '#000';
  iframe.allow = 'fullscreen';
  iframe.loading = 'eager';
  iframe.referrerPolicy = 'no-referrer';
  container.appendChild(iframe);

  const cssObject = new CSS3DObject(container);
  cssObject.position.copy(options.position);
  cssObject.rotation.copy(options.rotation);
  cssObject.scale.setScalar(scale);
  options.cssScene.add(cssObject);

  // Invisible WebGL plane for correct CSS/WebGL occlusion.
  const geometry = new THREE.PlaneGeometry(width * scale, height * scale);
  const material = new THREE.MeshBasicMaterial({
    transparent: true,
    opacity: 0,
    side: THREE.DoubleSide,
    blending: THREE.NoBlending,
  });
  const occluder = new THREE.Mesh(geometry, material);
  occluder.position.copy(options.position);
  occluder.rotation.copy(options.rotation);
  options.webglScene.add(occluder);

  return { iframe, cssObject, occluder };
}
