// Lighting-only art direction. No geometry, transforms or texture replacements.
export function gradeBalconyLighting(THREE, scene, renderer, dusk, outdoorSun, lanterns, railwayRoot, balconyRoot) {
  renderer.toneMappingExposure = 0.90;
  dusk.color.set(0xd8e5ff);
  dusk.intensity = 0.65;
  outdoorSun.color.set(0xb6ceff);
  outdoorSun.intensity = 0.60;

  // Sky/ground irradiance: inexpensive soft bounce, not additional visible props.
  const fill = new THREE.HemisphereLight(0x9cbcff, 0x69768f, 1.25);
  fill.name = '06:00 blue-hour sky and soft ground bounce';
  fill.position.set(0, 20, 0);
  scene.add(fill);
  const practicalPower = [3.8, 2.6, 2.0, 2.5, 1.6, 1.6, 2.0];
  lanterns.forEach((light, i) => {
    light.color.set(i === 6 ? 0xd4dffc : 0xffdbad);
    light.intensity = light.userData.base = practicalPower[i];
  });
  // Keep all 35 neighborhood sources, but stop their overlapping light pools
  // from washing whole facades white. Do not alter position, range or falloff.
  scene.traverse(o => {
    if (!o.isPointLight || lanterns.includes(o)) return;
    o.intensity *= o.layers.mask === 4 ? 0.16 : 0.32;
    o.color.lerp(new THREE.Color(0xffe4c4), 0.42);
  });

  const railwayMaterials = new Set();
  railwayRoot.traverse(o => {
    for (const m of (Array.isArray(o.material) ? o.material : [o.material])) if (m) railwayMaterials.add(m);
  });
  const materials = new Set();
  const balconyMaterials = new Set();
  balconyRoot.traverse(o => {
    for (const m of (Array.isArray(o.material) ? o.material : [o.material])) if (m) balconyMaterials.add(m);
  });
  const basicSample = 'shadow = texture2DCompare( shadowMap, shadowCoord.xy, shadowCoord.z );';
  const fourTapFilter = `
    vec2 texel = 1.0 / shadowMapSize;
    vec2 grid = shadowCoord.xy * shadowMapSize - 0.5;
    vec2 blend = fract(grid);
    vec2 baseUV = (floor(grid) + 0.5) * texel;
    shadow = mix(
      mix(texture2DCompare(shadowMap, baseUV, shadowCoord.z),
          texture2DCompare(shadowMap, baseUV + vec2(texel.x,0.0), shadowCoord.z), blend.x),
      mix(texture2DCompare(shadowMap, baseUV + vec2(0.0,texel.y), shadowCoord.z),
          texture2DCompare(shadowMap, baseUV + texel, shadowCoord.z), blend.x), blend.y);
  `;
  const softShadows = THREE.ShaderChunk.shadowmap_pars_fragment.replace(basicSample, fourTapFilter)
    .replace(/#elif defined\( SHADOWMAP_TYPE_PCF_SOFT \)[\s\S]*?#elif defined\( SHADOWMAP_TYPE_VSM \)/,
      '#elif defined( SHADOWMAP_TYPE_PCF_SOFT )\n' + fourTapFilter + '\n#elif defined( SHADOWMAP_TYPE_VSM )');
  if (!THREE.ShaderChunk.shadowmap_pars_fragment.includes(basicSample)) throw new Error('Review cinematic shadow filter for this Three.js revision');
  let authoredAO = 0;
  scene.traverse(o => {
    for (const m of (Array.isArray(o.material) ? o.material : [o.material])) {
      if (!m || materials.has(m)) continue;
      materials.add(m);
      if (m.isMeshStandardMaterial || m.isMeshPhysicalMaterial) {
        const previous = m.onBeforeCompile;
        const previousKey = m.customProgramCacheKey.call(m);
        const contact = balconyMaterials.has(m);
        m.onBeforeCompile = function(shader, renderer) {
          previous.call(this, shader, renderer);
          shader.fragmentShader = shader.fragmentShader.replace('#include <shadowmap_pars_fragment>', softShadows);
          if (contact) {
            // Authored, subtle local contact approximation, not screen-space AO.
            // Affect only indirect light near the existing floor/table/wall.
            shader.vertexShader = 'varying vec3 vContactWorld;\n' + shader.vertexShader;
            shader.vertexShader = shader.vertexShader.replace('#include <project_vertex>', `
              #include <project_vertex>
              vec4 contactPosition = vec4(transformed, 1.0);
              #ifdef USE_INSTANCING
                contactPosition = instanceMatrix * contactPosition;
              #endif
              vContactWorld = (modelMatrix * contactPosition).xyz;
            `);
            shader.fragmentShader = 'varying vec3 vContactWorld;\n' + shader.fragmentShader;
            shader.fragmentShader = shader.fragmentShader.replace('#include <aomap_fragment>', `
              #include <aomap_fragment>
              vec2 underTable = (vContactWorld.xz - vec2(-5.62, 0.18)) / vec2(0.85,0.72);
              float floorBand = 1.0 - smoothstep(0.04, 0.32, abs(vContactWorld.y));
              float tabletopAO = exp(-dot(underTable, underTable) * 1.8) * floorBand;
              float wallAO = (1.0 - smoothstep(0.02,0.24,abs(vContactWorld.x + 7.5))) * floorBand;
              float contactVisibility = 1.0 - min(0.20, 0.15 * tabletopAO + 0.10 * wallAO);
              reflectedLight.indirectDiffuse *= contactVisibility;
              reflectedLight.indirectSpecular *= contactVisibility;
            `);
          }
        };
        m.customProgramCacheKey = () => previousKey + '|cinematic-bilinear-contact-' + contact;
        m.needsUpdate = true;
      }
      if (m.aoMap) { m.aoMapIntensity = 0.65; authoredAO++; }
      if (!m.emissive) continue;
      const name = (m.name || '').toLowerCase();
      const isSignal = /signal|headlamp|red.?lamp|warning|beacon/.test(name);
      const isScreen = /screen|display/.test(name);
      const scale = railwayMaterials.has(m) ? (isSignal ? 0.35 : 0.12) : (isScreen ? 0.65 : 0.45);
      m.userData.cinematicEmissionScale = scale;
      m.userData.cinematicEmissionMax = isSignal ? 1.5 : (isScreen ? 0.7 : 0.65);
      m.emissiveIntensity = Math.min(m.emissiveIntensity * scale, m.userData.cinematicEmissionMax);
      if (!isSignal && !isScreen && m.emissive.r > m.emissive.b) {
        m.emissive.lerp(new THREE.Color(0xffd9ae), 0.25);
      }
    }
  });
  return {timeOfDay:'06:00 blue hour (art directed)', authoredAO, ambientContact:'indirect-only floor/table/wall approximation', skyFillIntensity:fill.intensity, exposure:renderer.toneMappingExposure};
}
