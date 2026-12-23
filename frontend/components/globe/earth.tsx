"use client";

import { useTexture } from "@react-three/drei";
import { useFrame } from "@react-three/fiber";
import { useEffect, useMemo, useRef } from "react";
import * as THREE from "three";

const earthVertex = /* glsl */ `
  varying vec2 vUv;
  varying vec3 vNormalW;
  varying vec3 vPosW;
  void main() {
    vUv = uv;
    vNormalW = normalize(mat3(modelMatrix) * normal);
    vec4 wp = modelMatrix * vec4(position, 1.0);
    vPosW = wp.xyz;
    gl_Position = projectionMatrix * viewMatrix * wp;
  }
`;

const earthFragment = /* glsl */ `
  uniform sampler2D dayMap;
  uniform sampler2D nightMap;
  uniform sampler2D specMap;
  uniform vec3 sunDir;
  varying vec2 vUv;
  varying vec3 vNormalW;
  varying vec3 vPosW;
  void main() {
    vec3 n = normalize(vNormalW);
    vec3 v = normalize(cameraPosition - vPosW);
    float d = dot(n, sunDir);
    float dayMix = smoothstep(-0.12, 0.22, d);

    vec3 day = texture2D(dayMap, vUv).rgb * (0.08 + 1.05 * max(d, 0.0));
    vec3 night = texture2D(nightMap, vUv).rgb * vec3(1.0, 0.82, 0.58) * 1.6;

    float ocean = texture2D(specMap, vUv).r;
    vec3 h = normalize(sunDir + v);
    float spec = pow(max(dot(n, h), 0.0), 48.0) * ocean * 0.55 * dayMix;

    float rim = pow(1.0 - max(dot(n, v), 0.0), 3.0);
    vec3 atmo = vec3(0.56, 0.42, 0.78) * rim * (0.15 + 0.85 * dayMix);

    vec3 color = mix(night, day, dayMix) + spec + atmo;
    gl_FragColor = vec4(color, 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }
`;

const atmoVertex = /* glsl */ `
  varying vec3 vNormalW;
  varying vec3 vPosW;
  void main() {
    vNormalW = normalize(mat3(modelMatrix) * normal);
    vec4 wp = modelMatrix * vec4(position, 1.0);
    vPosW = wp.xyz;
    gl_Position = projectionMatrix * viewMatrix * wp;
  }
`;

const atmoFragment = /* glsl */ `
  uniform vec3 sunDir;
  varying vec3 vNormalW;
  varying vec3 vPosW;
  void main() {
    vec3 n = normalize(vNormalW);
    vec3 v = normalize(cameraPosition - vPosW);
    float fres = pow(1.0 - abs(dot(n, v)), 2.2);
    float lit = smoothstep(-0.35, 0.6, dot(n, sunDir));
    vec3 c = vec3(0.56, 0.42, 0.78) * fres * (0.1 + 0.9 * lit);
    gl_FragColor = vec4(c, fres * 0.9);
  }
`;

export function Earth({
    sunDir,
    showClouds,
    onReady,
}: {
    sunDir: THREE.Vector3;
    showClouds: boolean;
    onReady?: () => void;
}) {
    const [day, night, spec, clouds] = useTexture([
        "/textures/earth_atmos_2048.jpg",
        "/textures/earth_lights_2048.png",
        "/textures/earth_specular_2048.jpg",
        "/textures/earth_clouds_1024.png",
    ]);
    day.colorSpace = THREE.SRGBColorSpace;
    night.colorSpace = THREE.SRGBColorSpace;
    day.anisotropy = 8;

    useEffect(() => {
        onReady?.();
    }, [onReady]);

    const earthUniforms = useMemo(
        () => ({
            dayMap: { value: day },
            nightMap: { value: night },
            specMap: { value: spec },
            sunDir: { value: sunDir },
        }),
        [day, night, spec, sunDir],
    );
    const atmoUniforms = useMemo(() => ({ sunDir: { value: sunDir } }), [sunDir]);

    const cloudRef = useRef<THREE.Mesh>(null);
    useFrame((_, delta) => {
        // Cosmetic drift only; cloud texture is a static climatology image, not live weather.
        if (cloudRef.current) cloudRef.current.rotation.y += delta * 0.004;
    });

    return (
        <group>
            <mesh>
                <sphereGeometry args={[1, 128, 128]} />
                <shaderMaterial vertexShader={earthVertex} fragmentShader={earthFragment} uniforms={earthUniforms} />
            </mesh>
            {showClouds ? (
                <mesh ref={cloudRef} scale={1.008}>
                    <sphereGeometry args={[1, 96, 96]} />
                    <meshStandardMaterial
                        alphaMap={clouds}
                        transparent
                        depthWrite={false}
                        color="#ffffff"
                        opacity={0.85}
                    />
                </mesh>
            ) : null}
            <mesh scale={1.045}>
                <sphereGeometry args={[1, 64, 64]} />
                <shaderMaterial
                    vertexShader={atmoVertex}
                    fragmentShader={atmoFragment}
                    uniforms={atmoUniforms}
                    side={THREE.BackSide}
                    transparent
                    depthWrite={false}
                    blending={THREE.AdditiveBlending}
                />
            </mesh>
        </group>
    );
}
