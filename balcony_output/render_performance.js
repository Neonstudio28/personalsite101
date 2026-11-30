// Exact-output optimizations: no light removal, resolution scaling, or LOD.
export function optimizeLighting(THREE, scene) {
  const original = THREE.ShaderChunk.lights_fragment_begin;
  const start = 'getPointLightInfo( pointLight, geometryPosition, directLight );';
  const end = 'RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );';
  const pointEnd = original.indexOf('#if ( NUM_SPOT_LIGHTS');
  const pointSection = original.slice(0, pointEnd);
  if (pointEnd < 0 || !pointSection.includes(start) || !pointSection.includes(end)) {
    throw new Error('Unsupported Three.js point-light shader; review the optimization before upgrading.');
  }
  // Beyond a finite cutoff Three.js attenuation is exactly zero. Branch before
  // normalization, attenuation, shadow sampling, and the physical BRDF work.
  // Keep the unrolled loop intact; do not use continue in an unrolled shader.
  const optimized = pointSection.replace(start, `
    { vec3 balconyLightOffset = pointLight.position - geometryPosition;
    if (dot(pointLight.color, pointLight.color) > 0.0 &&
        (pointLight.distance == 0.0 || dot(balconyLightOffset, balconyLightOffset) < pointLight.distance * pointLight.distance)) {
      ${start}
  `).replace(end, `${end}\n    } }`) + original.slice(pointEnd);
  const materials = new Set();
  scene.traverse(object => {
    for (const material of (Array.isArray(object.material) ? object.material : [object.material])) {
      if (!material || materials.has(material) || !(material.isMeshStandardMaterial || material.isMeshPhysicalMaterial)) continue;
      materials.add(material);
      const previousCompile = material.onBeforeCompile;
      const previousKey = material.customProgramCacheKey.call(material);
      material.onBeforeCompile = function(shader, renderer) {
        previousCompile.call(this, shader, renderer);
        shader.fragmentShader = shader.fragmentShader.replace('#include <lights_fragment_begin>', optimized);
      };
      material.customProgramCacheKey = () => previousKey + '|finite-light-cutoff-v2';
      material.needsUpdate = true;
    }
  });
  return materials.size;
}

export function freezeStaticLocalTransforms(roots, animatedNodes) {
  let count = 0;
  for (const root of roots) root.traverse(object => {
    // Children still inherit moving parents normally. Never freeze skeletons,
    // skinned meshes, or nodes explicitly targeted by animation/motion code.
    if (animatedNodes.has(object) || object.isBone || object.isSkinnedMesh) return;
    object.updateMatrix();
    object.matrixAutoUpdate = false;
    count++;
  });
  return count;
}

export function createFrameMetrics(canvas) {
  const samples = [];
  let previous = 0;
  let count = 0;
  let lifetimeMaxMs=0,stallCount=0,previousCpuMs=0;
  const stalls=[];
  return {
    tick(now, cpuMs, renderer) {
      // Hidden/offscreen time is explicitly reset by the caller. Do not hide
      // long visible-frame stalls from the performance report.
      if (previous) {
        const frame=now-previous;
        samples.push({frame, cpu:cpuMs});
        lifetimeMaxMs=Math.max(lifetimeMaxMs,frame);
        if(frame>100){
          stallCount++;
          stalls.push({frameMs:+frame.toFixed(1),previousCpuMs:+previousCpuMs.toFixed(1),cpuMs:+cpuMs.toFixed(1),programs:renderer.info.programs?.length??null});
          if(stalls.length>10)stalls.shift();
        }
      }
      previousCpuMs=cpuMs;
      previous = now;
      if (samples.length > 240) samples.shift();
      if (samples.length && ++count % 30 === 0) {
        const percentile = (key, p) => {
          const values = samples.map(s => s[key]).sort((a,b) => a-b);
          return +values[Math.floor((values.length - 1) * p)].toFixed(2);
        };
        canvas.dataset.performance = JSON.stringify({samples:samples.length,
          frameMedianMs:percentile('frame', .5), frameP95Ms:percentile('frame', .95),
          frameP99Ms:percentile('frame', .99), frameMaxMs:percentile('frame', 1),
          cpuMedianMs:percentile('cpu', .5), cpuP95Ms:percentile('cpu', .95),
          lifetimeMaxMs:+lifetimeMaxMs.toFixed(1),stallCount,stalls:[...stalls],
          programs:renderer.info.programs?.length??null,
          calls:renderer.info.render.calls, triangles:renderer.info.render.triangles,
          pixelRatio:renderer.getPixelRatio()});
      }
    },
    reset() { samples.length = 0; previous = 0; count = 0; }
  };
}
