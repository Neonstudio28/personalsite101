/**
 * debugGui.js — Updated for new cloud uniform shape (spherical UV system)
 */

export async function createDebugGui({ skyUniforms, cloudLayers, postProcess, cfg }) {
  let GUI;
  try {
    const mod = await import('https://cdn.jsdelivr.net/npm/lil-gui@0.19/+esm');
    GUI = mod.GUI;
  } catch (e) {
    console.warn('[debug] lil-gui not available', e);
    return;
  }

  const gui = new GUI({ title: '🌅 Tokyo Sky Debug' });
  gui.domElement.style.zIndex = '9999';

  // ── Sky ────────────────────────────────────────────────────────────────────
  const skyFolder = gui.addFolder('☀️ Sky');
  skyFolder.add(skyUniforms.uSunIntensity,   'value', 0.5, 10.0, 0.1).name('Sun Intensity');
  skyFolder.add(skyUniforms.uSunSize,        'value', 0.005, 0.12, 0.001).name('Sun Size');
  skyFolder.add(skyUniforms.uHazeStrength,   'value', 0.0, 2.0, 0.01).name('Haze');
  skyFolder.add(skyUniforms.uScatterStrength,'value', 0.0, 3.0, 0.01).name('Scatter');
  skyFolder.add(skyUniforms.uMieStrength,    'value', 0.0, 2.5, 0.01).name('Mie Strength');
  skyFolder.add(skyUniforms.uMieDirectionality,'value',0.0, 0.99, 0.01).name('Mie g');
  skyFolder.add(skyUniforms.uExposure,       'value', 0.3, 3.0, 0.01).name('Exposure');

  // ── Clouds ─────────────────────────────────────────────────────────────────
  cloudLayers.forEach((layer, i) => {
    const cf = gui.addFolder(`☁️ Cloud Layer ${i + 1}`);
    const u = layer.uniforms;
    cf.add(u.uCoverage,     'value', 0.0, 1.0, 0.01).name('Coverage');
    cf.add(u.uDensity,      'value', 0.0, 4.0, 0.05).name('Density');
    cf.add(u.uSharpness,    'value', 0.5, 10.0, 0.1).name('Sharpness');
    cf.add(u.uScale,        'value', 1.0, 15.0, 0.1).name('Scale');
    cf.add(u.uDetailScale,  'value', 1.0, 10.0, 0.1).name('Detail Scale');
    cf.add(u.uSilverLining, 'value', 0.0, 5.0, 0.1).name('Silver Lining');
    cf.add(u.uElevMin,      'value', 0.0, 0.5, 0.01).name('Elev Min');
    cf.add(u.uElevMax,      'value', 0.5, 1.0, 0.01).name('Elev Max');
    cf.add(u.uHeightBias,   'value', 0.0, 1.0, 0.01).name('Height Bias');
    cf.add(u.uLightAbsorption,'value',0.0, 2.0, 0.05).name('Light Absorption');
    cf.add(u.uShadowStrength, 'value',0.0, 1.0, 0.01).name('Shadow Strength');
    cf.close();
  });

  // ── Post ───────────────────────────────────────────────────────────────────
  const pp = postProcess;
  const ppFolder = gui.addFolder('✨ Post-Processing');
  ppFolder.add(pp.bloom, 'strength', 0.0, 3.0, 0.01).name('Bloom Strength');
  ppFolder.add(pp.bloom, 'threshold', 0.0, 1.0, 0.01).name('Bloom Threshold');
  ppFolder.add(pp.bloom, 'radius', 0.0, 1.5, 0.01).name('Bloom Radius');
  ppFolder.add(pp.finalPass.uniforms.uVignette,    'value', 0.0, 1.0, 0.01).name('Vignette');
  ppFolder.add(pp.finalPass.uniforms.uGrain,       'value', 0.0, 0.1, 0.001).name('Grain');
  ppFolder.add(pp.finalPass.uniforms.uSaturation,  'value', 0.0, 2.0, 0.01).name('Saturation');
  ppFolder.add(pp.finalPass.uniforms.uContrast,    'value', 0.5, 2.0, 0.01).name('Contrast');
  ppFolder.add(pp.finalPass.uniforms.uBrightness,  'value', 0.5, 1.5, 0.01).name('Brightness');

  return gui;
}
