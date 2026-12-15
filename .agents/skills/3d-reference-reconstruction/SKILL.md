---
name: 3d-reference-reconstruction
description: Reconstruct detailed 3D objects from reference images using image analysis, Blender, geometry, materials and iterative visual validation.
---

# 3D Reference Reconstruction

## Objective
Create visually faithful, detailed and technically coherent 3D models from supplied reference images.

## 1. Reference analysis
- Inspect every supplied reference image before modelling.
- Identify the object's silhouette, proportions, major components and surface details.
- Analyse front, side, rear, top and perspective views when available.
- Identify symmetry, scale relationships and component placement.
- Record visible features and distinguish uncertain hidden geometry.
- Never silently invent details that cannot be observed.

## 2. Reconstruction planning
- Create a component breakdown before modelling.
- Establish coordinate axes, origin, scale and object hierarchy.
- Define approximate dimensions and proportions from available references.
- Plan geometry, materials, textures and lighting separately.
- Prioritise silhouette and proportions before small details.

## 3. Geometry creation
- Use Blender for detailed modelling.
- Use appropriate mesh topology and modifiers.
- Build components as separate, logically named objects.
- Model mechanical structures, panels, antennas, sensors, connectors and surface details carefully.
- Avoid primitive-looking placeholder models in final renders.
- Maintain clean geometry and consistent scale.

## 4. Materials and appearance
- Match reference colours, surface finishes and roughness.
- Use physically based materials where appropriate.
- Create detailed UV maps and textures when necessary.
- Reproduce visible labels, panel patterns and surface features.
- Avoid excessive metallic effects, artificial glow and unrealistic reflections.

## 5. Visual validation
- Render from camera angles matching the references.
- Compare silhouette, proportions, component placement, colours and details.
- Identify differences and correct them iteratively.
- Do not consider a model complete after the first render.
- Use multiple reference views whenever available.

## 6. Engineering quality
- Keep the scene organised and reproducible.
- Use meaningful object and material names.
- Optimise geometry without sacrificing important details.
- Export compatible GLB/glTF assets when required.
- Verify exported models by reopening and inspecting them.

## 7. Accuracy and honesty
- Never claim pixel-perfect or dimensionally exact reconstruction without evidence.
- A single image cannot establish hidden geometry or exact dimensions.
- Label inferred and approximate components.
- Prioritise fidelity to supplied references over unnecessary creative redesign.
