import React, { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import {
  Sun,
  Sparkles,
  Eye,
  EyeOff,
  Sliders,
  Layers,
  Github,
  ArrowUpRight,
  RotateCw,
  Flame,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';

// ============================================================================
// PRESETS DE CONFIGURATION DU SOLEIL
// Facilement extensibles ou copiables dans votre propre projet React
// ============================================================================
export const SUN_PRESETS = {
  classic: {
    id: 'classic',
    name: 'Soleil Classique',
    badge: 'G2V',
    swatch: 'from-amber-300 via-orange-500 to-red-700',
    colors: {
      dark: '#3b0702',
      mid: '#d93800',
      bright: '#ff9d1c',
      hot: '#fff6cc',
      corona: '#ff6a00',
      ember: '#ffb74d',
    },
    eclipse: 0.0,
    defaultGlow: 1.0,
  },
  blueGiant: {
    id: 'blueGiant',
    name: 'Géante Bleue',
    badge: 'O9V',
    swatch: 'from-cyan-200 via-sky-500 to-indigo-800',
    colors: {
      dark: '#040d2b',
      mid: '#0c4ab8',
      bright: '#38bdf8',
      hot: '#f0f9ff',
      corona: '#3b82f6',
      ember: '#7dd3fc',
    },
    eclipse: 0.0,
    defaultGlow: 1.15,
  },
  redDwarf: {
    id: 'redDwarf',
    name: 'Naine Rouge',
    badge: 'M4V',
    swatch: 'from-rose-400 via-red-600 to-stone-950',
    colors: {
      dark: '#1a0202',
      mid: '#7f1108',
      bright: '#e11d48',
      hot: '#fda4af',
      corona: '#dc2626',
      ember: '#fb7185',
    },
    eclipse: 0.0,
    defaultGlow: 0.9,
  },
  eclipse: {
    id: 'eclipse',
    name: 'Éclipse',
    badge: 'TOTALE',
    swatch: 'from-amber-200 via-zinc-900 to-black',
    colors: {
      dark: '#020205',
      mid: '#090910',
      bright: '#f59e0b',
      hot: '#ffffff',
      corona: '#fbbf24',
      ember: '#fde68a',
    },
    eclipse: 1.0,
    defaultGlow: 1.35,
  },
};

// ============================================================================
// SHADERS GLSL PERSONNALISÉS
// ============================================================================

// Bruit Simplex 3D (Ashima Arts) partagé entre les shaders
const SIMPLEX_NOISE_3D = /* glsl */ `
vec4 permute(vec4 x){return mod(((x*34.0)+1.0)*x, 289.0);}
vec4 taylorInvSqrt(vec4 r){return 1.79284291400159 - 0.85373472095314 * r;}

float snoise(vec3 v){
  const vec2 C = vec2(1.0/6.0, 1.0/3.0);
  const vec4 D = vec4(0.0, 0.5, 1.0, 2.0);

  vec3 i  = floor(v + dot(v, C.yyy));
  vec3 x0 = v - i + dot(i, C.xxx);

  vec3 g = step(x0.yzx, x0.xyz);
  vec3 l = 1.0 - g;
  vec3 i1 = min(g.xyz, l.zxy);
  vec3 i2 = max(g.xyz, l.zxy);

  vec3 x1 = x0 - i1 + C.xxx;
  vec3 x2 = x0 - i2 + C.yyy;
  vec3 x3 = x0 - D.yyy;

  i = mod(i, 289.0);
  vec4 p = permute(permute(permute(
             i.z + vec4(0.0, i1.z, i2.z, 1.0))
           + i.y + vec4(0.0, i1.y, i2.y, 1.0))
           + i.x + vec4(0.0, i1.x, i2.x, 1.0));

  float n_ = 1.0/7.0;
  vec3 ns = n_ * D.wyz - D.xzx;

  vec4 j = p - 49.0 * floor(p * ns.z * ns.z);

  vec4 x_ = floor(j * ns.z);
  vec4 y_ = floor(j - 7.0 * x_);

  vec4 x = x_ * ns.x + ns.yyyy;
  vec4 y = y_ * ns.x + ns.yyyy;
  vec4 h = 1.0 - abs(x) - abs(y);

  vec4 b0 = vec4(x.xy, y.xy);
  vec4 b1 = vec4(x.zw, y.zw);

  vec4 s0 = floor(b0)*2.0 + 1.0;
  vec4 s1 = floor(b1)*2.0 + 1.0;
  vec4 sh = -step(h, vec4(0.0));

  vec4 a0 = b0.xzyw + s0.xzyw*sh.xxyy;
  vec4 a1 = b1.xzyw + s1.xzyw*sh.zzww;

  vec3 p0 = vec3(a0.xy, h.x);
  vec3 p1 = vec3(a0.zw, h.y);
  vec3 p2 = vec3(a1.xy, h.z);
  vec3 p3 = vec3(a1.zw, h.w);

  vec4 norm = taylorInvSqrt(vec4(dot(p0,p0), dot(p1,p1), dot(p2,p2), dot(p3,p3)));
  p0 *= norm.x;
  p1 *= norm.y;
  p2 *= norm.z;
  p3 *= norm.w;

  vec4 m = max(0.6 - vec4(dot(x0,x0), dot(x1,x1), dot(x2,x2), dot(x3,x3)), 0.0);
  m = m * m;
  return 42.0 * dot(m*m, vec4(dot(p0,x0), dot(p1,x1), dot(p2,x2), dot(p3,x3)));
}

// Fractal Brownian Motion (5 octaves) pour simuler la turbulence du plasma
float fbm(vec3 p) {
  float value = 0.0;
  float amplitude = 0.5;
  float frequency = 1.0;
  for (int i = 0; i < 5; i++) {
    value += amplitude * snoise(p * frequency);
    frequency *= 2.05;
    amplitude *= 0.5;
  }
  return value;
}
`;

// 1. Shaders du noyau solaire (surface turbulente + taches solaires + Fresnel)
const SUN_CORE_VERTEX = /* glsl */ `
uniform float uTime;
varying vec3 vNormal;
varying vec3 vPosition;
varying vec3 vViewPosition;

${SIMPLEX_NOISE_3D}

void main() {
  vPosition = position;

  // Légère déformation organique de la surface (protubérances bouillonnantes)
  float displacement = snoise(position * 1.8 + vec3(uTime * 0.18)) * 0.032;
  vec3 displacedPosition = position + normal * displacement;

  vec4 mvPosition = modelViewMatrix * vec4(displacedPosition, 1.0);
  vViewPosition = -mvPosition.xyz;
  vNormal = normalize(normalMatrix * normal);

  gl_Position = projectionMatrix * mvPosition;
}
`;

const SUN_CORE_FRAGMENT = /* glsl */ `
uniform float uTime;
uniform vec3 uColorDark;
uniform vec3 uColorMid;
uniform vec3 uColorBright;
uniform vec3 uColorHot;
uniform float uEclipse;
uniform float uGlowIntensity;

varying vec3 vNormal;
varying vec3 vPosition;
varying vec3 vViewPosition;

${SIMPLEX_NOISE_3D}

void main() {
  vec3 normPos = normalize(vPosition);
  float t = uTime * 0.12;

  // Domain warping : déforme les coordonnées de bruit pour créer des filaments de plasma
  vec3 q = vec3(
    fbm(normPos * 2.2 + vec3(0.0, t, 0.0)),
    fbm(normPos * 2.2 + vec3(5.2, -t * 0.8, 1.3)),
    fbm(normPos * 2.2 + vec3(-2.8, 1.7, t * 0.6))
  );

  float plasma = fbm(normPos * 3.0 + q * 1.45 + vec3(t * 0.4));
  // Normalisation approximative vers [0, 1]
  float intensity = clamp(plasma * 0.55 + 0.52, 0.0, 1.0);

  // Taches solaires sombres (bruit basse fréquence)
  float spots = snoise(normPos * 1.6 - vec3(t * 0.25));
  float spotMask = smoothstep(-0.52, -0.15, spots);
  intensity *= mix(0.28, 1.0, spotMask);

  // Filaments incandescents haute fréquence
  float ridges = 1.0 - abs(snoise(normPos * 6.5 + q * 1.2 - vec3(t * 0.5)));
  ridges = pow(clamp(ridges, 0.0, 1.0), 3.5);
  intensity = clamp(intensity + ridges * 0.35, 0.0, 1.2);

  // Palette de couleurs thermique
  vec3 color = mix(uColorDark, uColorMid, smoothstep(0.05, 0.45, intensity));
  color = mix(color, uColorBright, smoothstep(0.4, 0.78, intensity));
  color = mix(color, uColorHot, smoothstep(0.75, 1.12, intensity));

  // Effet Fresnel (illumination intense sur les bords / limbe solaire)
  vec3 viewDir = normalize(vViewPosition);
  float ndotv = clamp(dot(normalize(vNormal), viewDir), 0.0, 1.0);
  float fresnel = pow(1.0 - ndotv, 2.8);

  // Mode Éclipse : assombrit le disque lunaire tout en enflammant le limbe
  if (uEclipse > 0.01) {
    float rim = pow(1.0 - ndotv, 4.2);
    float innerDark = smoothstep(0.08, 0.32, ndotv);
    vec3 eclipseBody = mix(uColorBright * 1.4, vec3(0.008, 0.008, 0.015), innerDark);
    vec3 eclipseRim = mix(uColorBright, uColorHot, rim) * rim * (2.6 * uGlowIntensity);
    color = mix(color, eclipseBody + eclipseRim, uEclipse);
  } else {
    color += mix(uColorBright, uColorHot, 0.6) * fresnel * (0.85 * uGlowIntensity);
  }

  gl_FragColor = vec4(color, 1.0);
}
`;

// 2. Shaders de la couronne atmosphérique 3D (coque additive Fresnel)
const ATMOSPHERE_VERTEX = /* glsl */ `
varying vec3 vNormal;
varying vec3 vViewPosition;

void main() {
  vec4 mvPosition = modelViewMatrix * vec4(position, 1.0);
  vViewPosition = -mvPosition.xyz;
  vNormal = normalize(normalMatrix * normal);
  gl_Position = projectionMatrix * mvPosition;
}
`;

const ATMOSPHERE_FRAGMENT = /* glsl */ `
uniform vec3 uCoronaColor;
uniform vec3 uHotColor;
uniform float uGlowIntensity;
uniform float uTime;

varying vec3 vNormal;
varying vec3 vViewPosition;

void main() {
  vec3 viewDir = normalize(vViewPosition);
  float ndotv = dot(normalize(vNormal), viewDir);
  // Coque inversée (BackSide) pour un halo doux qui s'estompe vers l'extérieur
  float glow = pow(clamp(0.65 - ndotv, 0.0, 1.0), 3.6);
  float pulse = 0.94 + 0.06 * sin(uTime * 1.4);

  vec3 col = mix(uCoronaColor, uHotColor, glow * 0.55);
  float alpha = glow * 0.95 * uGlowIntensity * pulse;

  gl_FragColor = vec4(col * alpha, alpha);
}
`;

// 3. Shaders du halo volumétrique & rayons coronaux (Billboard orienté caméra)
const CORONA_BILLBOARD_VERTEX = /* glsl */ `
varying vec2 vUv;
void main() {
  vUv = uv;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}
`;

const CORONA_BILLBOARD_FRAGMENT = /* glsl */ `
uniform float uTime;
uniform vec3 uCoronaColor;
uniform vec3 uHotColor;
uniform float uGlowIntensity;

varying vec2 vUv;

${SIMPLEX_NOISE_3D}

void main() {
  vec2 centered = (vUv - 0.5) * 2.0;
  float dist = length(centered);
  if (dist > 1.0) discard;

  // Coordonnées polaires pour les rayons coronaux
  float angle = atan(centered.y, centered.x);
  float rayNoise1 = snoise(vec3(cos(angle) * 2.4, sin(angle) * 2.4, uTime * 0.16));
  float rayNoise2 = snoise(vec3(cos(angle) * 6.0, sin(angle) * 6.0, -uTime * 0.22));
  float rays = 0.72 + 0.28 * (rayNoise1 * 0.65 + rayNoise2 * 0.35);

  // Décroissance radiale exponentielle réaliste
  float innerGlow = exp(-dist * 3.8) * 1.15;
  float outerHalo = pow(max(0.0, 1.0 - dist), 3.2) * rays * 0.85;
  float pulse = 0.95 + 0.05 * sin(uTime * 1.1);

  float intensity = (innerGlow + outerHalo) * uGlowIntensity * pulse;

  vec3 color = mix(uCoronaColor, uHotColor, smoothstep(0.45, 0.15, dist));
  // Fondu propre sur les bords du quad pour éviter toute coupure carrée
  float edgeFade = smoothstep(1.0, 0.75, dist);
  float alpha = clamp(intensity * edgeFade, 0.0, 1.0);

  gl_FragColor = vec4(color * alpha, alpha);
}
`;

// 4. Shaders du champ d'étoiles scintillantes
const STARFIELD_VERTEX = /* glsl */ `
attribute float aSize;
attribute float aPhase;
attribute vec3 aColor;

uniform float uTime;
uniform float uPixelRatio;

varying vec3 vColor;
varying float vAlpha;

void main() {
  vColor = aColor;
  // Scintillement doux propre à chaque étoile
  vAlpha = 0.45 + 0.55 * (0.5 + 0.5 * sin(uTime * 1.6 + aPhase));

  vec4 mvPosition = modelViewMatrix * vec4(position, 1.0);
  gl_PointSize = aSize * uPixelRatio * (180.0 / -mvPosition.z);
  gl_Position = projectionMatrix * mvPosition;
}
`;

const STARFIELD_FRAGMENT = /* glsl */ `
varying vec3 vColor;
varying float vAlpha;

void main() {
  float d = length(gl_PointCoord - vec2(0.5));
  if (d > 0.5) discard;
  float strength = pow(1.0 - d * 2.0, 2.2);
  gl_FragColor = vec4(vColor, strength * vAlpha);
}
`;

// 5. Shaders des braises / poussières solaires en orbite
const EMBERS_VERTEX = /* glsl */ `
attribute float aSize;
attribute float aPhase;

uniform float uTime;
uniform float uPixelRatio;

varying float vAlpha;

void main() {
  // Légère dérive orbitale et verticale
  vec3 pos = position;
  float angle = uTime * 0.08 + aPhase;
  pos.x += sin(angle) * 0.18;
  pos.y += cos(angle * 0.7) * 0.18;

  vAlpha = 0.25 + 0.75 * (0.5 + 0.5 * sin(uTime * 2.2 + aPhase * 3.0));

  vec4 mvPosition = modelViewMatrix * vec4(pos, 1.0);
  gl_PointSize = aSize * uPixelRatio * (120.0 / -mvPosition.z);
  gl_Position = projectionMatrix * mvPosition;
}
`;

const EMBERS_FRAGMENT = /* glsl */ `
uniform vec3 uEmberColor;
uniform float uGlowIntensity;
varying float vAlpha;

void main() {
  float d = length(gl_PointCoord - vec2(0.5));
  if (d > 0.5) discard;
  float glow = pow(1.0 - d * 2.0, 2.5);
  gl_FragColor = vec4(uEmberColor * 1.4, glow * vAlpha * min(uGlowIntensity, 1.3));
}
`;

// ============================================================================
// COMPOSANT RÉUTILISABLE : SunBackground
// Copiez ce composant (et les shaders ci-dessus) dans votre projet GitHub !
// ============================================================================
export function SunBackground({
  preset = 'classic',
  rotationSpeed = 1.0,
  glowIntensity = 1.0,
  className = '',
}) {
  const containerRef = useRef(null);
  const configRef = useRef({ preset, rotationSpeed, glowIntensity });
  const uniformsRef = useRef(null);

  // Met à jour les paramètres dynamiques sans recréer la scène WebGL
  useEffect(() => {
    configRef.current = { preset, rotationSpeed, glowIntensity };
  }, [preset, rotationSpeed, glowIntensity]);

  // Transition fluide des couleurs et de l'intensité lors d'un changement de preset
  useEffect(() => {
    if (!uniformsRef.current) return;
    const p = SUN_PRESETS[preset] || SUN_PRESETS.classic;
    const u = uniformsRef.current;

    u.targetDark.set(p.colors.dark);
    u.targetMid.set(p.colors.mid);
    u.targetBright.set(p.colors.bright);
    u.targetHot.set(p.colors.hot);
    u.targetCorona.set(p.colors.corona);
    u.targetEmber.set(p.colors.ember);
    u.targetEclipse = p.eclipse;
  }, [preset]);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    let animationFrameId;
    let renderer;

    try {
      // Initialisation de la scène et de la caméra
      const scene = new THREE.Scene();
      const width = container.clientWidth || window.innerWidth;
      const height = container.clientHeight || window.innerHeight;

      const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 200);
      camera.position.set(0, 0, 8.6);

      renderer = new THREE.WebGLRenderer({
        antialias: true,
        alpha: true,
        powerPreference: 'high-performance',
      });
      const pixelRatio = Math.min(window.devicePixelRatio || 1, 2);
      renderer.setPixelRatio(pixelRatio);
      renderer.setSize(width, height);
      renderer.setClearColor(0x030308, 1);
      container.appendChild(renderer.domElement);

      const initialPreset = SUN_PRESETS[configRef.current.preset] || SUN_PRESETS.classic;

      // Groupe principal du soleil pour la rotation et la parallaxe
      const sunGroup = new THREE.Group();
      scene.add(sunGroup);

      // 1. Noyau solaire procédural (Sphère haute résolution)
      const sunGeo = new THREE.SphereGeometry(2.15, 96, 96);
      const sunUniforms = {
        uTime: { value: 0 },
        uColorDark: { value: new THREE.Color(initialPreset.colors.dark) },
        uColorMid: { value: new THREE.Color(initialPreset.colors.mid) },
        uColorBright: { value: new THREE.Color(initialPreset.colors.bright) },
        uColorHot: { value: new THREE.Color(initialPreset.colors.hot) },
        uEclipse: { value: initialPreset.eclipse },
        uGlowIntensity: { value: configRef.current.glowIntensity },
      };
      const sunMat = new THREE.ShaderMaterial({
        vertexShader: SUN_CORE_VERTEX,
        fragmentShader: SUN_CORE_FRAGMENT,
        uniforms: sunUniforms,
      });
      const sunMesh = new THREE.Mesh(sunGeo, sunMat);
      sunGroup.add(sunMesh);

      // 2. Atmosphère solaire 3D (Coque additive)
      const atmoGeo = new THREE.SphereGeometry(2.55, 64, 64);
      const atmoUniforms = {
        uTime: { value: 0 },
        uCoronaColor: { value: new THREE.Color(initialPreset.colors.corona) },
        uHotColor: { value: new THREE.Color(initialPreset.colors.hot) },
        uGlowIntensity: { value: configRef.current.glowIntensity },
      };
      const atmoMat = new THREE.ShaderMaterial({
        vertexShader: ATMOSPHERE_VERTEX,
        fragmentShader: ATMOSPHERE_FRAGMENT,
        uniforms: atmoUniforms,
        side: THREE.BackSide,
        blending: THREE.AdditiveBlending,
        transparent: true,
        depthWrite: false,
      });
      const atmoMesh = new THREE.Mesh(atmoGeo, atmoMat);
      sunGroup.add(atmoMesh);

      // 3. Couronne volumétrique & rayons (Billboard orienté vers la caméra)
      const coronaGeo = new THREE.PlaneGeometry(11.8, 11.8);
      const coronaUniforms = {
        uTime: { value: 0 },
        uCoronaColor: { value: new THREE.Color(initialPreset.colors.corona) },
        uHotColor: { value: new THREE.Color(initialPreset.colors.hot) },
        uGlowIntensity: { value: configRef.current.glowIntensity },
      };
      const coronaMat = new THREE.ShaderMaterial({
        vertexShader: CORONA_BILLBOARD_VERTEX,
        fragmentShader: CORONA_BILLBOARD_FRAGMENT,
        uniforms: coronaUniforms,
        blending: THREE.AdditiveBlending,
        transparent: true,
        depthWrite: false,
      });
      const coronaMesh = new THREE.Mesh(coronaGeo, coronaMat);
      scene.add(coronaMesh);

      // 4. Champ d'étoiles profond (2 800 étoiles avec teintes chaudes/froides)
      const starCount = 2800;
      const starPositions = new Float32Array(starCount * 3);
      const starSizes = new Float32Array(starCount);
      const starPhases = new Float32Array(starCount);
      const starColors = new Float32Array(starCount * 3);

      const starPalette = [
        new THREE.Color('#ffffff'),
        new THREE.Color('#cfe4ff'),
        new THREE.Color('#ffe9c4'),
        new THREE.Color('#ffd2a1'),
        new THREE.Color('#b5d0ff'),
      ];

      for (let i = 0; i < starCount; i++) {
        const radius = 26 + Math.random() * 54;
        const theta = Math.random() * Math.PI * 2;
        const phi = Math.acos(2 * Math.random() - 1);

        starPositions[i * 3] = radius * Math.sin(phi) * Math.cos(theta);
        starPositions[i * 3 + 1] = radius * Math.sin(phi) * Math.sin(theta);
        starPositions[i * 3 + 2] = radius * Math.cos(phi);

        starSizes[i] = 0.6 + Math.pow(Math.random(), 2.5) * 2.4;
        starPhases[i] = Math.random() * Math.PI * 2;

        const c = starPalette[Math.floor(Math.random() * starPalette.length)];
        starColors[i * 3] = c.r;
        starColors[i * 3 + 1] = c.g;
        starColors[i * 3 + 2] = c.b;
      }

      const starGeo = new THREE.BufferGeometry();
      starGeo.setAttribute('position', new THREE.BufferAttribute(starPositions, 3));
      starGeo.setAttribute('aSize', new THREE.BufferAttribute(starSizes, 1));
      starGeo.setAttribute('aPhase', new THREE.BufferAttribute(starPhases, 1));
      starGeo.setAttribute('aColor', new THREE.BufferAttribute(starColors, 3));

      const starUniforms = {
        uTime: { value: 0 },
        uPixelRatio: { value: pixelRatio },
      };
      const starMat = new THREE.ShaderMaterial({
        vertexShader: STARFIELD_VERTEX,
        fragmentShader: STARFIELD_FRAGMENT,
        uniforms: starUniforms,
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      });
      const starPoints = new THREE.Points(starGeo, starMat);
      scene.add(starPoints);

      // 5. Braises / Poussières solaires en orbite (320 particules)
      const emberCount = 320;
      const emberPositions = new Float32Array(emberCount * 3);
      const emberSizes = new Float32Array(emberCount);
      const emberPhases = new Float32Array(emberCount);

      for (let i = 0; i < emberCount; i++) {
        const r = 2.6 + Math.random() * 4.2;
        const theta = Math.random() * Math.PI * 2;
        const phi = Math.acos(2 * Math.random() - 1);

        emberPositions[i * 3] = r * Math.sin(phi) * Math.cos(theta);
        emberPositions[i * 3 + 1] = r * Math.sin(phi) * Math.sin(theta);
        emberPositions[i * 3 + 2] = r * Math.cos(phi);

        emberSizes[i] = 0.8 + Math.random() * 2.0;
        emberPhases[i] = Math.random() * Math.PI * 2;
      }

      const emberGeo = new THREE.BufferGeometry();
      emberGeo.setAttribute('position', new THREE.BufferAttribute(emberPositions, 3));
      emberGeo.setAttribute('aSize', new THREE.BufferAttribute(emberSizes, 1));
      emberGeo.setAttribute('aPhase', new THREE.BufferAttribute(emberPhases, 1));

      const emberUniforms = {
        uTime: { value: 0 },
        uPixelRatio: { value: pixelRatio },
        uEmberColor: { value: new THREE.Color(initialPreset.colors.ember) },
        uGlowIntensity: { value: configRef.current.glowIntensity },
      };
      const emberMat = new THREE.ShaderMaterial({
        vertexShader: EMBERS_VERTEX,
        fragmentShader: EMBERS_FRAGMENT,
        uniforms: emberUniforms,
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      });
      const emberPoints = new THREE.Points(emberGeo, emberMat);
      sunGroup.add(emberPoints);

      // Cibles d'interpolation pour des transitions de presets ultra-fluides
      uniformsRef.current = {
        targetDark: new THREE.Color(initialPreset.colors.dark),
        targetMid: new THREE.Color(initialPreset.colors.mid),
        targetBright: new THREE.Color(initialPreset.colors.bright),
        targetHot: new THREE.Color(initialPreset.colors.hot),
        targetCorona: new THREE.Color(initialPreset.colors.corona),
        targetEmber: new THREE.Color(initialPreset.colors.ember),
        targetEclipse: initialPreset.eclipse,
      };

      // Parallaxe interactive (souris et tactile)
      const pointer = { x: 0, y: 0, targetX: 0, targetY: 0 };

      const handlePointerMove = (e) => {
        const clientX = e.touches ? e.touches[0].clientX : e.clientX;
        const clientY = e.touches ? e.touches[0].clientY : e.clientY;
        pointer.targetX = (clientX / window.innerWidth - 0.5) * 2;
        pointer.targetY = -(clientY / window.innerHeight - 0.5) * 2;
      };

      window.addEventListener('pointermove', handlePointerMove, { passive: true });
      window.addEventListener('touchmove', handlePointerMove, { passive: true });

      // Gestion du redimensionnement responsive
      const handleResize = () => {
        if (!container) return;
        const w = container.clientWidth || window.innerWidth;
        const h = container.clientHeight || window.innerHeight;
        camera.aspect = w / h;
        // Ajuste légèrement la distance sur mobile pour que le soleil respire bien
        camera.position.z = w < 640 ? 10.2 : 8.6;
        camera.updateProjectionMatrix();

        const pr = Math.min(window.devicePixelRatio || 1, 2);
        renderer.setPixelRatio(pr);
        renderer.setSize(w, h);
        starUniforms.uPixelRatio.value = pr;
        emberUniforms.uPixelRatio.value = pr;
      };

      handleResize();
      window.addEventListener('resize', handleResize);

      // Boucle d'animation
      const clock = new THREE.Clock();
      let elapsedSunTime = 0;

      const animate = () => {
        animationFrameId = requestAnimationFrame(animate);
        const delta = Math.min(clock.getDelta(), 0.05);
        const totalTime = clock.getElapsedTime();
        const { rotationSpeed: speed, glowIntensity: glow } = configRef.current;

        elapsedSunTime += delta * (0.4 + speed * 0.6);

        // Interpolation fluide des couleurs et de l'état d'éclipse
        const lerpFactor = Math.min(delta * 4.0, 1.0);
        const targets = uniformsRef.current;

        sunUniforms.uColorDark.value.lerp(targets.targetDark, lerpFactor);
        sunUniforms.uColorMid.value.lerp(targets.targetMid, lerpFactor);
        sunUniforms.uColorBright.value.lerp(targets.targetBright, lerpFactor);
        sunUniforms.uColorHot.value.lerp(targets.targetHot, lerpFactor);
        sunUniforms.uEclipse.value = THREE.MathUtils.lerp(
          sunUniforms.uEclipse.value,
          targets.targetEclipse,
          lerpFactor
        );

        atmoUniforms.uCoronaColor.value.lerp(targets.targetCorona, lerpFactor);
        atmoUniforms.uHotColor.value.lerp(targets.targetHot, lerpFactor);
        coronaUniforms.uCoronaColor.value.lerp(targets.targetCorona, lerpFactor);
        coronaUniforms.uHotColor.value.lerp(targets.targetHot, lerpFactor);
        emberUniforms.uEmberColor.value.lerp(targets.targetEmber, lerpFactor);

        // Mise à jour des uniforms de temps et de luminosité
        sunUniforms.uTime.value = elapsedSunTime;
        sunUniforms.uGlowIntensity.value = glow;
        atmoUniforms.uTime.value = totalTime;
        atmoUniforms.uGlowIntensity.value = glow;
        coronaUniforms.uTime.value = elapsedSunTime;
        coronaUniforms.uGlowIntensity.value = glow;
        starUniforms.uTime.value = totalTime;
        emberUniforms.uTime.value = elapsedSunTime;
        emberUniforms.uGlowIntensity.value = glow;

        // Rotation douce du soleil et du champ d'étoiles
        sunMesh.rotation.y += delta * 0.14 * speed;
        sunMesh.rotation.x += delta * 0.025 * speed;
        emberPoints.rotation.y -= delta * 0.06 * speed;
        starPoints.rotation.y += delta * 0.012;
        starPoints.rotation.x += delta * 0.004;

        // Parallaxe caméra fluide
        pointer.x += (pointer.targetX - pointer.x) * 0.045;
        pointer.y += (pointer.targetY - pointer.y) * 0.045;

        camera.position.x = pointer.x * 0.85;
        camera.position.y = pointer.y * 0.55;
        camera.lookAt(0, 0, 0);

        // Le billboard de couronne reste toujours face à la caméra
        coronaMesh.quaternion.copy(camera.quaternion);

        renderer.render(scene, camera);
      };

      animate();

      // Nettoyage complet des ressources WebGL au démontage
      return () => {
        cancelAnimationFrame(animationFrameId);
        window.removeEventListener('pointermove', handlePointerMove);
        window.removeEventListener('touchmove', handlePointerMove);
        window.removeEventListener('resize', handleResize);

        sunGeo.dispose();
        sunMat.dispose();
        atmoGeo.dispose();
        atmoMat.dispose();
        coronaGeo.dispose();
        coronaMat.dispose();
        starGeo.dispose();
        starMat.dispose();
        emberGeo.dispose();
        emberMat.dispose();

        renderer.dispose();
        if (renderer.domElement && renderer.domElement.parentNode === container) {
          container.removeChild(renderer.domElement);
        }
      };
    } catch (err) {
      console.error('Erreur WebGL dans SunBackground:', err);
    }
  }, []);

  return (
    <div
      ref={containerRef}
      className={`fixed inset-0 w-full h-full overflow-hidden bg-[#030308] ${className}`}
      aria-hidden="true"
    />
  );
}

// ============================================================================
// APPLICATION PRINCIPALE : DÉMO + HUD GLASSMORPHISM EN FRANÇAIS
// ============================================================================
export default function App() {
  const [preset, setPreset] = useState('classic');
  const [rotationSpeed, setRotationSpeed] = useState(1.0);
  const [glowIntensity, setGlowIntensity] = useState(1.0);
  const [showUI, setShowUI] = useState(true);
  const [showHeroPreview, setShowHeroPreview] = useState(true);
  const [controlsExpanded, setControlsExpanded] = useState(false);

  const activePreset = SUN_PRESETS[preset];

  const handleSelectPreset = (key) => {
    setPreset(key);
    setGlowIntensity(SUN_PRESETS[key].defaultGlow);
  };

  return (
    <div className="relative min-h-screen w-full overflow-hidden text-white font-sans select-none">
      {/* Arrière-plan 3D WebGL */}
      <SunBackground
        preset={preset}
        rotationSpeed={rotationSpeed}
        glowIntensity={glowIntensity}
      />

      {/* Vignette subtile pour améliorer la lisibilité du texte en mode Hero */}
      <div
        className="pointer-events-none fixed inset-0 bg-[radial-gradient(circle_at_center,transparent_35%,rgba(3,3,8,0.65)_100%)]"
        aria-hidden="true"
      />

      {/* Aperçu Hero (Portfolio / Projet GitHub) */}
      {showUI && showHeroPreview && (
        <main className="relative z-10 flex min-h-screen flex-col items-center justify-center px-6 pb-28 text-center pointer-events-none">
          <div className="max-w-2xl space-y-5 pointer-events-auto">
            <div className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-black/30 px-3.5 py-1.5 text-xs font-medium tracking-wide text-white/85 backdrop-blur-md">
              <Sparkles className="h-3.5 w-3.5 text-amber-300" />
              <span>Three.js • Shaders GLSL • React</span>
              <span className="rounded bg-white/10 px-1.5 py-0.5 text-[10px] font-semibold text-white/90">
                {activePreset.badge}
              </span>
            </div>

            <h1 className="text-4xl sm:text-6xl font-semibold tracking-tight text-white drop-shadow-[0_4px_24px_rgba(0,0,0,0.65)]">
              Votre Univers{' '}
              <span className="bg-gradient-to-r from-amber-200 via-orange-300 to-amber-100 bg-clip-text text-transparent">
                en Temps Réel
              </span>
            </h1>

            <p className="mx-auto max-w-lg text-sm sm:text-base leading-relaxed text-white/75 drop-shadow-[0_2px_10px_rgba(0,0,0,0.8)]">
              Un arrière-plan solaire 3D procédural avec plasma animé, couronne
              volumétrique et parallaxe fluide, prêt à intégrer dans votre
              portfolio ou dépôt GitHub.
            </p>

            <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
              <button
                type="button"
                onClick={() => setShowHeroPreview(false)}
                className="inline-flex items-center gap-2 rounded-full bg-white px-5 py-2.5 text-sm font-medium text-zinc-950 shadow-lg shadow-black/30 transition hover:bg-white/90 active:scale-[0.98]"
              >
                <Sun className="h-4 w-4" />
                Admirer le Soleil seul
              </button>
              <a
                href="#sun-controls"
                onClick={(e) => {
                  e.preventDefault();
                  setControlsExpanded(true);
                }}
                className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-black/35 px-5 py-2.5 text-sm font-medium text-white backdrop-blur-md transition hover:bg-white/15 active:scale-[0.98]"
              >
                <Github className="h-4 w-4" />
                Personnaliser
                <ArrowUpRight className="h-3.5 w-3.5 opacity-75" />
              </a>
            </div>
          </div>
        </main>
      )}

      {/* Bouton discret pour réafficher l'interface lorsqu'elle est masquée */}
      {!showUI && (
        <button
          type="button"
          onClick={() => setShowUI(true)}
          className="fixed bottom-5 right-5 z-30 inline-flex items-center gap-2 rounded-full border border-white/15 bg-black/45 px-4 py-2.5 text-xs font-medium text-white/90 backdrop-blur-xl shadow-lg transition hover:bg-black/65 hover:border-white/30"
          title="Afficher l'interface"
        >
          <Eye className="h-3.5 w-3.5" />
          <span>Afficher l'interface</span>
        </button>
      )}

      {/* HUD Glassmorphism flottant en bas d'écran */}
      {showUI && (
        <aside
          id="sun-controls"
          className="fixed bottom-4 left-1/2 z-20 w-[calc(100%-1.5rem)] max-w-2xl -translate-x-1/2 rounded-2xl border border-white/15 bg-black/45 p-3 sm:p-3.5 shadow-[0_12px_40px_rgba(0,0,0,0.55)] backdrop-blur-xl transition-all"
        >
          {/* Panneau de réglages avancés (dépliable) */}
          {controlsExpanded && (
            <div className="mb-3 grid grid-cols-1 gap-3 border-b border-white/10 pb-3 sm:grid-cols-2">
              {/* Vitesse de rotation */}
              <label className="flex flex-col gap-1.5 px-1">
                <div className="flex items-center justify-between text-xs text-white/80">
                  <span className="inline-flex items-center gap-1.5 font-medium">
                    <RotateCw className="h-3.5 w-3.5 text-amber-300" />
                    Vitesse de rotation
                  </span>
                  <span className="tabular-nums text-white/60">
                    {rotationSpeed.toFixed(1)}×
                  </span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="3"
                  step="0.1"
                  value={rotationSpeed}
                  onChange={(e) => setRotationSpeed(parseFloat(e.target.value))}
                  className="h-1.5 w-full cursor-pointer appearance-none rounded-lg bg-white/15 accent-amber-400"
                />
              </label>

              {/* Intensité du halo */}
              <label className="flex flex-col gap-1.5 px-1">
                <div className="flex items-center justify-between text-xs text-white/80">
                  <span className="inline-flex items-center gap-1.5 font-medium">
                    <Flame className="h-3.5 w-3.5 text-orange-400" />
                    Intensité du halo
                  </span>
                  <span className="tabular-nums text-white/60">
                    {Math.round(glowIntensity * 100)}%
                  </span>
                </div>
                <input
                  type="range"
                  min="0.3"
                  max="2.0"
                  step="0.05"
                  value={glowIntensity}
                  onChange={(e) => setGlowIntensity(parseFloat(e.target.value))}
                  className="h-1.5 w-full cursor-pointer appearance-none rounded-lg bg-white/15 accent-amber-400"
                />
              </label>
            </div>
          )}

          {/* Barre principale : Presets + Actions */}
          <div className="flex flex-wrap items-center justify-between gap-2">
            {/* Sélecteur de presets */}
            <div className="flex flex-wrap items-center gap-1.5">
              {Object.values(SUN_PRESETS).map((item) => {
                const isActive = preset === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => handleSelectPreset(item.id)}
                    className={`inline-flex items-center gap-2 rounded-xl px-2.5 py-1.5 text-xs font-medium transition ${
                      isActive
                        ? 'bg-white/20 text-white ring-1 ring-white/35 shadow-sm'
                        : 'bg-white/5 text-white/70 hover:bg-white/10 hover:text-white'
                    }`}
                  >
                    <span
                      className={`h-2.5 w-2.5 rounded-full bg-gradient-to-br ${item.swatch} ring-1 ring-white/30`}
                    />
                    <span className="hidden xs:inline sm:inline">
                      {item.name}
                    </span>
                  </button>
                );
              })}
            </div>

            {/* Boutons d'actions rapides */}
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => setControlsExpanded((prev) => !prev)}
                className={`inline-flex items-center gap-1.5 rounded-xl px-2.5 py-1.5 text-xs font-medium transition ${
                  controlsExpanded
                    ? 'bg-amber-400/20 text-amber-200 ring-1 ring-amber-300/30'
                    : 'bg-white/5 text-white/75 hover:bg-white/10 hover:text-white'
                }`}
                title="Réglages"
              >
                <Sliders className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">Réglages</span>
                {controlsExpanded ? (
                  <ChevronDown className="h-3 w-3 opacity-75" />
                ) : (
                  <ChevronUp className="h-3 w-3 opacity-75" />
                )}
              </button>

              <button
                type="button"
                onClick={() => setShowHeroPreview((prev) => !prev)}
                className={`inline-flex items-center gap-1.5 rounded-xl px-2.5 py-1.5 text-xs font-medium transition ${
                  showHeroPreview
                    ? 'bg-white/15 text-white ring-1 ring-white/25'
                    : 'bg-white/5 text-white/75 hover:bg-white/10 hover:text-white'
                }`}
                title="Afficher / masquer l'aperçu Hero"
              >
                <Layers className="h-3.5 w-3.5" />
                <span className="hidden md:inline">Aperçu Hero</span>
              </button>

              <button
                type="button"
                onClick={() => setShowUI(false)}
                className="inline-flex items-center gap-1.5 rounded-xl bg-white/5 px-2.5 py-1.5 text-xs font-medium text-white/75 transition hover:bg-white/10 hover:text-white"
                title="Masquer l'interface"
              >
                <EyeOff className="h-3.5 w-3.5" />
                <span className="hidden md:inline">Masquer l'interface</span>
              </button>
            </div>
          </div>
        </aside>
      )}
    </div>
  );
}