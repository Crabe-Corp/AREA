import { useEffect, useRef } from 'react';
import * as THREE from 'three';
import type { ThemeMode } from '../../types/api';

export type SunPresetKey = 'classic' | 'blueGiant' | 'redDwarf' | 'eclipse';

export interface SunPresetSpec {
  id: SunPresetKey;
  colors: {
    dark: string;
    mid: string;
    bright: string;
    hot: string;
    corona: string;
    ember: string;
  };
  eclipse: number;
  defaultGlow: number;
}

export const SUN_PRESETS: Record<SunPresetKey, SunPresetSpec> = {
  classic: {
    id: 'classic',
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

export interface SunConfig {
  preset: SunPresetKey;
  rotationSpeed: number;
  glowIntensity: number;
}

export const DEFAULT_SUN_CONFIG: SunConfig = {
  preset: 'classic',
  rotationSpeed: 1.0,
  glowIntensity: 1.0,
};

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

const SUN_CORE_VERTEX = /* glsl */ `
uniform float uTime;
varying vec3 vNormal;
varying vec3 vPosition;
varying vec3 vViewPosition;

${SIMPLEX_NOISE_3D}

void main() {
  vPosition = position;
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

  vec3 q = vec3(
    fbm(normPos * 2.2 + vec3(0.0, t, 0.0)),
    fbm(normPos * 2.2 + vec3(5.2, -t * 0.8, 1.3)),
    fbm(normPos * 2.2 + vec3(-2.8, 1.7, t * 0.6))
  );

  float plasma = fbm(normPos * 3.0 + q * 1.45 + vec3(t * 0.4));
  float intensity = clamp(plasma * 0.55 + 0.52, 0.0, 1.0);

  float spots = snoise(normPos * 1.6 - vec3(t * 0.25));
  float spotMask = smoothstep(-0.52, -0.15, spots);
  intensity *= mix(0.28, 1.0, spotMask);

  float ridges = 1.0 - abs(snoise(normPos * 6.5 + q * 1.2 - vec3(t * 0.5)));
  ridges = pow(clamp(ridges, 0.0, 1.0), 3.5);
  intensity = clamp(intensity + ridges * 0.35, 0.0, 1.2);

  vec3 color = mix(uColorDark, uColorMid, smoothstep(0.05, 0.45, intensity));
  color = mix(color, uColorBright, smoothstep(0.4, 0.78, intensity));
  color = mix(color, uColorHot, smoothstep(0.75, 1.12, intensity));

  vec3 viewDir = normalize(vViewPosition);
  float ndotv = clamp(dot(normalize(vNormal), viewDir), 0.0, 1.0);
  float fresnel = pow(1.0 - ndotv, 2.8);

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
  float glow = pow(clamp(0.65 - ndotv, 0.0, 1.0), 3.6);
  float pulse = 0.94 + 0.06 * sin(uTime * 1.4);

  vec3 col = mix(uCoronaColor, uHotColor, glow * 0.55);
  float alpha = glow * 0.95 * uGlowIntensity * pulse;

  gl_FragColor = vec4(col * alpha, alpha);
}
`;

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

  float angle = atan(centered.y, centered.x);
  float rayNoise1 = snoise(vec3(cos(angle) * 2.4, sin(angle) * 2.4, uTime * 0.16));
  float rayNoise2 = snoise(vec3(cos(angle) * 6.0, sin(angle) * 6.0, -uTime * 0.22));
  float rays = 0.72 + 0.28 * (rayNoise1 * 0.65 + rayNoise2 * 0.35);

  float innerGlow = exp(-dist * 3.8) * 1.15;
  float outerHalo = pow(max(0.0, 1.0 - dist), 3.2) * rays * 0.85;
  float pulse = 0.95 + 0.05 * sin(uTime * 1.1);

  float intensity = (innerGlow + outerHalo) * uGlowIntensity * pulse;
  vec3 color = mix(uCoronaColor, uHotColor, smoothstep(0.45, 0.15, dist));
  float edgeFade = smoothstep(1.0, 0.75, dist);
  float alpha = clamp(intensity * edgeFade, 0.0, 1.0);

  gl_FragColor = vec4(color * alpha, alpha);
}
`;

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
  vAlpha = 0.45 + 0.55 * (0.5 + 0.5 * sin(uTime * 1.6 + aPhase));

  vec4 mvPosition = modelViewMatrix * vec4(position, 1.0);
  gl_PointSize = aSize * uPixelRatio * (180.0 / -mvPosition.z);
  gl_Position = projectionMatrix * mvPosition;
}
`;

const STARFIELD_FRAGMENT = /* glsl */ `
uniform float uStarOpacity;
varying vec3 vColor;
varying float vAlpha;

void main() {
  float d = length(gl_PointCoord - vec2(0.5));
  if (d > 0.5) discard;
  float strength = pow(1.0 - d * 2.0, 2.2);
  gl_FragColor = vec4(vColor, strength * vAlpha * uStarOpacity);
}
`;

const EMBERS_VERTEX = /* glsl */ `
attribute float aSize;
attribute float aPhase;

uniform float uTime;
uniform float uPixelRatio;

varying float vAlpha;

void main() {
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

interface SunBackgroundProps {
  theme: ThemeMode;
  reducedMotion: boolean;
  config: SunConfig;
}

interface PaletteTargets {
  dark: THREE.Color;
  mid: THREE.Color;
  bright: THREE.Color;
  hot: THREE.Color;
  corona: THREE.Color;
  ember: THREE.Color;
  eclipse: number;
  starOpacity: number;
}

export function SunBackground({ theme, reducedMotion, config }: SunBackgroundProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const stateRef = useRef({ reducedMotion, config });
  const targetsRef = useRef<PaletteTargets | null>(null);

  useEffect(() => {
    stateRef.current = { reducedMotion, config };
  }, [reducedMotion, config]);

  useEffect(() => {
    if (!targetsRef.current) return;
    const presetSpec = SUN_PRESETS[config.preset] ?? SUN_PRESETS.classic;
    const t = targetsRef.current;
    t.dark.set(presetSpec.colors.dark);
    t.mid.set(presetSpec.colors.mid);
    t.bright.set(presetSpec.colors.bright);
    t.hot.set(presetSpec.colors.hot);
    t.corona.set(presetSpec.colors.corona);
    t.ember.set(presetSpec.colors.ember);
    t.eclipse = presetSpec.eclipse;
    t.starOpacity = theme === 'dark' ? 1.0 : 0.08;
  }, [config.preset, theme]);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    let animationFrameId = 0;
    let renderer: THREE.WebGLRenderer | null = null;

    try {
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
      renderer.setClearColor(0x000000, 0);
      container.appendChild(renderer.domElement);

      const initialPreset = SUN_PRESETS[config.preset] ?? SUN_PRESETS.classic;
      const sunGroup = new THREE.Group();
      sunGroup.scale.setScalar(1.88);
      scene.add(sunGroup);

      const sunGeo = new THREE.SphereGeometry(2.15, 96, 96);
      const sunUniforms = {
        uTime: { value: 0 },
        uColorDark: { value: new THREE.Color(initialPreset.colors.dark) },
        uColorMid: { value: new THREE.Color(initialPreset.colors.mid) },
        uColorBright: { value: new THREE.Color(initialPreset.colors.bright) },
        uColorHot: { value: new THREE.Color(initialPreset.colors.hot) },
        uEclipse: { value: initialPreset.eclipse },
        uGlowIntensity: { value: config.glowIntensity },
      };
      const sunMat = new THREE.ShaderMaterial({
        vertexShader: SUN_CORE_VERTEX,
        fragmentShader: SUN_CORE_FRAGMENT,
        uniforms: sunUniforms,
      });
      const sunMesh = new THREE.Mesh(sunGeo, sunMat);
      sunGroup.add(sunMesh);

      const atmoGeo = new THREE.SphereGeometry(2.55, 64, 64);
      const atmoUniforms = {
        uTime: { value: 0 },
        uCoronaColor: { value: new THREE.Color(initialPreset.colors.corona) },
        uHotColor: { value: new THREE.Color(initialPreset.colors.hot) },
        uGlowIntensity: { value: config.glowIntensity },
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

      const coronaGeo = new THREE.PlaneGeometry(11.8, 11.8);
      const coronaUniforms = {
        uTime: { value: 0 },
        uCoronaColor: { value: new THREE.Color(initialPreset.colors.corona) },
        uHotColor: { value: new THREE.Color(initialPreset.colors.hot) },
        uGlowIntensity: { value: config.glowIntensity },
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
      sunGroup.add(coronaMesh);

      const starCount = 2200;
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
        uStarOpacity: { value: theme === 'dark' ? 1.0 : 0.08 },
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

      const emberCount = 300;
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
        uGlowIntensity: { value: config.glowIntensity },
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

      targetsRef.current = {
        dark: new THREE.Color(initialPreset.colors.dark),
        mid: new THREE.Color(initialPreset.colors.mid),
        bright: new THREE.Color(initialPreset.colors.bright),
        hot: new THREE.Color(initialPreset.colors.hot),
        corona: new THREE.Color(initialPreset.colors.corona),
        ember: new THREE.Color(initialPreset.colors.ember),
        eclipse: initialPreset.eclipse,
        starOpacity: theme === 'dark' ? 1.0 : 0.08,
      };

      const pointer = { x: 0, y: 0, targetX: 0, targetY: 0 };

      const handlePointerMove = (e: PointerEvent | TouchEvent) => {
        if (stateRef.current.reducedMotion) return;
        const clientX = 'touches' in e ? e.touches[0]?.clientX ?? 0 : e.clientX;
        const clientY = 'touches' in e ? e.touches[0]?.clientY ?? 0 : e.clientY;
        pointer.targetX = (clientX / window.innerWidth - 0.5) * 2;
        pointer.targetY = -(clientY / window.innerHeight - 0.5) * 2;
      };

      window.addEventListener('pointermove', handlePointerMove, { passive: true });
      window.addEventListener('touchmove', handlePointerMove, { passive: true });

      const handleResize = () => {
        if (!container || !renderer) return;
        const w = container.clientWidth || window.innerWidth;
        const h = container.clientHeight || window.innerHeight;
        camera.aspect = w / h;
        camera.position.z = w < 640 ? 10.4 : 8.6;
        camera.updateProjectionMatrix();

        // Cale l'astre massif sur le bord gauche pour qu'il soit partiellement rogné hors écran
        sunGroup.position.x = w >= 900 ? -4.9 : -3.4;
        sunGroup.position.y = -0.15;

        const pr = Math.min(window.devicePixelRatio || 1, 2);
        renderer.setPixelRatio(pr);
        renderer.setSize(w, h);
        starUniforms.uPixelRatio.value = pr;
        emberUniforms.uPixelRatio.value = pr;
      };

      handleResize();
      window.addEventListener('resize', handleResize);

      const clock = new THREE.Clock();
      let elapsedSunTime = 0;

      const animate = () => {
        animationFrameId = requestAnimationFrame(animate);
        const delta = Math.min(clock.getDelta(), 0.05);
        const totalTime = clock.getElapsedTime();
        const { reducedMotion: isReduced, config: liveConfig } = stateRef.current;

        if (!isReduced) {
          elapsedSunTime += delta * (0.4 + liveConfig.rotationSpeed * 0.6);
        }

        const lerpFactor = Math.min(delta * 4.0, 1.0);
        const targets = targetsRef.current;
        if (targets) {
          sunUniforms.uColorDark.value.lerp(targets.dark, lerpFactor);
          sunUniforms.uColorMid.value.lerp(targets.mid, lerpFactor);
          sunUniforms.uColorBright.value.lerp(targets.bright, lerpFactor);
          sunUniforms.uColorHot.value.lerp(targets.hot, lerpFactor);
          sunUniforms.uEclipse.value = THREE.MathUtils.lerp(
            sunUniforms.uEclipse.value,
            targets.eclipse,
            lerpFactor,
          );

          atmoUniforms.uCoronaColor.value.lerp(targets.corona, lerpFactor);
          atmoUniforms.uHotColor.value.lerp(targets.hot, lerpFactor);
          coronaUniforms.uCoronaColor.value.lerp(targets.corona, lerpFactor);
          coronaUniforms.uHotColor.value.lerp(targets.hot, lerpFactor);
          emberUniforms.uEmberColor.value.lerp(targets.ember, lerpFactor);
          starUniforms.uStarOpacity.value = THREE.MathUtils.lerp(
            starUniforms.uStarOpacity.value,
            targets.starOpacity,
            lerpFactor,
          );
        }

        sunUniforms.uTime.value = elapsedSunTime;
        sunUniforms.uGlowIntensity.value = liveConfig.glowIntensity;
        atmoUniforms.uTime.value = isReduced ? 0 : totalTime;
        atmoUniforms.uGlowIntensity.value = liveConfig.glowIntensity;
        coronaUniforms.uTime.value = elapsedSunTime;
        coronaUniforms.uGlowIntensity.value = liveConfig.glowIntensity;
        starUniforms.uTime.value = isReduced ? 0 : totalTime;
        emberUniforms.uTime.value = elapsedSunTime;
        emberUniforms.uGlowIntensity.value = liveConfig.glowIntensity;

        if (!isReduced) {
          sunMesh.rotation.y += delta * 0.14 * liveConfig.rotationSpeed;
          sunMesh.rotation.x += delta * 0.025 * liveConfig.rotationSpeed;
          emberPoints.rotation.y -= delta * 0.06 * liveConfig.rotationSpeed;
          starPoints.rotation.y += delta * 0.012;
          starPoints.rotation.x += delta * 0.004;

          pointer.x += (pointer.targetX - pointer.x) * 0.045;
          pointer.y += (pointer.targetY - pointer.y) * 0.045;
        }

        camera.position.x = isReduced ? 0 : pointer.x * 0.72;
        camera.position.y = isReduced ? 0 : pointer.y * 0.45;
        camera.lookAt(0, 0, 0);

        coronaMesh.quaternion.copy(camera.quaternion);
        renderer?.render(scene, camera);
      };

      animate();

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

        if (renderer) {
          renderer.dispose();
          if (renderer.domElement.parentNode === container) {
            container.removeChild(renderer.domElement);
          }
        }
      };
    } catch {
      return undefined;
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return <div ref={containerRef} className={`sun-bg-canvas is-${theme}`} aria-hidden="true" />;
}
