import { useRef, useEffect, useMemo, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';

const SET_COLORS = ['#EF4444', '#3B82F6', '#22C55E', '#F59E0B', '#06B6D4', '#D4AF37'];

export default function PointCloudViewer({ pointcloud, planes, sets, selectedPlane, colorMode }) {
  const containerRef = useRef(null);
  const rendererRef = useRef(null);
  const sceneRef = useRef(null);
  const cameraRef = useRef(null);
  const controlsRef = useRef(null);
  const animFrameRef = useRef(null);
  const pointsObjRef = useRef(null);
  const [hoverInfo, setHoverInfo] = useState(null);

  // Initialize Three.js scene
  useEffect(() => {
    if (!containerRef.current) return;

    const container = containerRef.current;
    const width = container.clientWidth;
    const height = container.clientHeight;

    // Scene
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0a0a0b);
    scene.fog = new THREE.FogExp2(0x0a0a0b, 0.015);
    sceneRef.current = scene;

    // Camera
    const camera = new THREE.PerspectiveCamera(60, width / height, 0.01, 1000);
    camera.position.set(15, 10, 15);
    cameraRef.current = camera;

    // Renderer
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    container.appendChild(renderer.domElement);
    rendererRef.current = renderer;

    // Controls
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.minDistance = 1;
    controls.maxDistance = 200;
    controlsRef.current = controls;

    // Ambient light
    const ambient = new THREE.AmbientLight(0xffffff, 0.6);
    scene.add(ambient);
    const dirLight = new THREE.DirectionalLight(0xffffff, 0.4);
    dirLight.position.set(10, 20, 10);
    scene.add(dirLight);

    // Grid helper
    const grid = new THREE.GridHelper(30, 30, 0x333333, 0x1a1a1a);
    grid.position.y = -0.1;
    scene.add(grid);

    // Axis helper
    const axes = new THREE.AxesHelper(3);
    scene.add(axes);

    // Animate
    function animate() {
      animFrameRef.current = requestAnimationFrame(animate);
      controls.update();
      renderer.render(scene, camera);
    }
    animate();

    // Handle resize
    const handleResize = () => {
      const w = container.clientWidth;
      const h = container.clientHeight;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };
    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      cancelAnimationFrame(animFrameRef.current);
      controls.dispose();
      renderer.dispose();
      if (container.contains(renderer.domElement)) {
        container.removeChild(renderer.domElement);
      }
    };
  }, []);

  // Update point cloud when data changes
  useEffect(() => {
    if (!pointcloud || !sceneRef.current) return;

    const scene = sceneRef.current;

    // Remove old points
    if (pointsObjRef.current) {
      scene.remove(pointsObjRef.current);
      pointsObjRef.current.geometry.dispose();
      pointsObjRef.current.material.dispose();
    }

    const { positions, colors, set_labels, plane_labels, num_points } = pointcloud;

    // Create geometry
    const geometry = new THREE.BufferGeometry();
    const posArray = new Float32Array(positions);
    geometry.setAttribute('position', new THREE.BufferAttribute(posArray, 3));

    // Compute center for camera target
    geometry.computeBoundingSphere();
    const center = geometry.boundingSphere.center;
    const radius = geometry.boundingSphere.radius;

    // Apply colors based on mode
    const colorArray = new Float32Array(num_points * 3);
    applyColors(colorArray, colorMode, positions, colors, set_labels, plane_labels, num_points, selectedPlane);
    geometry.setAttribute('color', new THREE.BufferAttribute(colorArray, 3));

    // Material
    const material = new THREE.PointsMaterial({
      size: 0.06,
      vertexColors: true,
      sizeAttenuation: true,
      transparent: true,
      opacity: 0.85,
    });

    const pointsObj = new THREE.Points(geometry, material);
    scene.add(pointsObj);
    pointsObjRef.current = pointsObj;

    // Center camera on point cloud
    if (cameraRef.current && controlsRef.current) {
      controlsRef.current.target.copy(center);
      cameraRef.current.position.set(
        center.x + radius * 1.5,
        center.y + radius * 1.0,
        center.z + radius * 1.5
      );
      controlsRef.current.update();
    }
  }, [pointcloud]);

  // Update colors when mode or selection changes
  useEffect(() => {
    if (!pointsObjRef.current || !pointcloud) return;

    const { positions, colors, set_labels, plane_labels, num_points } = pointcloud;
    const geometry = pointsObjRef.current.geometry;
    const colorAttr = geometry.getAttribute('color');
    const colorArray = colorAttr.array;

    applyColors(colorArray, colorMode, positions, colors, set_labels, plane_labels, num_points, selectedPlane);
    colorAttr.needsUpdate = true;
  }, [colorMode, selectedPlane]);

  return (
    <div className="viewer-container">
      <div ref={containerRef} className="viewer-canvas" />

      <div className="viewer-toolbar">
        {['sets', 'planes', 'elevation', 'rgb'].map(mode => (
          <button
            key={mode}
            className={`btn btn-icon ${colorMode === mode ? 'active' : ''}`}
            onClick={() => {/* Color mode is managed by parent */}}
            title={`Color: ${mode}`}
          >
            {mode === 'sets' ? '🎨' : mode === 'planes' ? '📐' : mode === 'elevation' ? '📊' : '🖼️'}
          </button>
        ))}
      </div>

      <div className="viewer-info">
        <span>{pointcloud?.num_points?.toLocaleString() || 0} pts</span>
        <span>{planes?.length || 0} planes</span>
        <span>{sets?.n_sets || 0} sets</span>
        {selectedPlane !== null && <span style={{ color: 'var(--accent)' }}>Plane #{selectedPlane}</span>}
      </div>
    </div>
  );
}

function applyColors(colorArray, colorMode, positions, colors, setLabels, planeLabels, numPoints, selectedPlane) {
  for (let i = 0; i < numPoints; i++) {
    let r, g, b;
    const idx = i * 3;

    if (selectedPlane !== null && planeLabels[i] !== selectedPlane) {
      // Dim non-selected points
      if (colorMode === 'sets' || colorMode === 'planes') {
        r = g = b = 0.15;
      } else {
        r = g = b = 0.1;
      }

      if (planeLabels[i] >= 0 && planeLabels[i] !== selectedPlane) {
        r = g = b = 0.12;
      }

      colorArray[idx] = r;
      colorArray[idx + 1] = g;
      colorArray[idx + 2] = b;
      continue;
    }

    switch (colorMode) {
      case 'sets': {
        const setId = setLabels[i];
        if (setId >= 0 && setId < SET_COLORS.length) {
          const c = hexToRgb(SET_COLORS[setId]);
          r = c.r; g = c.g; b = c.b;
        } else {
          r = g = b = 0.35;
        }
        break;
      }
      case 'planes': {
        const planeId = planeLabels[i];
        if (planeId >= 0) {
          const hue = (planeId * 137.5) % 360;
          const c = hslToRgb(hue / 360, 0.7, 0.55);
          r = c.r; g = c.g; b = c.b;
        } else {
          r = g = b = 0.25;
        }
        break;
      }
      case 'elevation': {
        // Color by Z value (height)
        const z = positions[idx + 2];
        const minZ = 0;
        const maxZ = 10; // approximate
        const t = Math.max(0, Math.min(1, (z - minZ) / (maxZ - minZ + 0.001)));
        // Blue → Cyan → Green → Yellow → Red
        if (t < 0.25) {
          const s = t / 0.25;
          r = 0; g = s; b = 1;
        } else if (t < 0.5) {
          const s = (t - 0.25) / 0.25;
          r = 0; g = 1; b = 1 - s;
        } else if (t < 0.75) {
          const s = (t - 0.5) / 0.25;
          r = s; g = 1; b = 0;
        } else {
          const s = (t - 0.75) / 0.25;
          r = 1; g = 1 - s; b = 0;
        }
        break;
      }
      case 'rgb':
      default: {
        if (colors && colors.length > idx + 2) {
          r = colors[idx];
          g = colors[idx + 1];
          b = colors[idx + 2];
        } else {
          r = g = b = 0.5;
        }
        break;
      }
    }

    colorArray[idx] = r;
    colorArray[idx + 1] = g;
    colorArray[idx + 2] = b;
  }
}

function hexToRgb(hex) {
  const result = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex);
  return result ? {
    r: parseInt(result[1], 16) / 255,
    g: parseInt(result[2], 16) / 255,
    b: parseInt(result[3], 16) / 255,
  } : { r: 0.5, g: 0.5, b: 0.5 };
}

function hslToRgb(h, s, l) {
  let r, g, b;
  if (s === 0) {
    r = g = b = l;
  } else {
    const hue2rgb = (p, q, t) => {
      if (t < 0) t += 1;
      if (t > 1) t -= 1;
      if (t < 1/6) return p + (q - p) * 6 * t;
      if (t < 1/2) return q;
      if (t < 2/3) return p + (q - p) * (2/3 - t) * 6;
      return p;
    };
    const q = l < 0.5 ? l * (1 + s) : l + s - l * s;
    const p = 2 * l - q;
    r = hue2rgb(p, q, h + 1/3);
    g = hue2rgb(p, q, h);
    b = hue2rgb(p, q, h - 1/3);
  }
  return { r, g, b };
}
