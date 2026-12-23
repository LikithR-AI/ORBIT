"use client";

import { useTexture } from "@react-three/drei";
import { useFrame } from "@react-three/fiber";
import { useEffect, useRef } from "react";
import * as THREE from "three";

export function Earth({
    sunDir,
    showClouds,
    onReady,
}: {
    sunDir: THREE.Vector3;
    showClouds: boolean;
    onReady?: () => void;
}) {
    const [day, night, spec, clouds, normal] = useTexture([
        "/textures/earth_atmos_2048.jpg",
        "/textures/earth_lights_2048.png",
        "/textures/earth_specular_2048.jpg",
        "/textures/earth_clouds_1024.png",
        "/textures/earth_normal_2048.jpg",
    ]);
    day.colorSpace = THREE.SRGBColorSpace;
    night.colorSpace = THREE.SRGBColorSpace;
    day.anisotropy = 8;

    useEffect(() => {
        onReady?.();
    }, [onReady]);

    const cloudRef = useRef<THREE.Mesh>(null);
    useFrame((_, delta) => {
        // Cosmetic drift only; cloud texture is a static climatology image, not live weather.
        if (cloudRef.current) cloudRef.current.rotation.y += delta * 0.004;
    });

    return (
        <group>
            <mesh>
                <sphereGeometry args={[1, 128, 128]} />
                <meshStandardMaterial
                    map={day}
                    normalMap={normal}
                    normalScale={new THREE.Vector2(0.18, 0.18)}
                    emissiveMap={night}
                    emissive="#d08b55"
                    emissiveIntensity={0.35}
                    roughnessMap={spec}
                    roughness={0.82}
                    metalness={0.05}
                />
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
                <meshBasicMaterial
                    color="#8060b0"
                    side={THREE.BackSide}
                    transparent
                    depthWrite={false}
                    opacity={0.18}
                    blending={THREE.AdditiveBlending}
                />
            </mesh>
        </group>
    );
}
