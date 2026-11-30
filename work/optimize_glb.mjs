// Invisible size optimisation of the web GLBs (see PERFORMANCE.md, "Load-size pass").
//   - identical embedded images are stored once
//   - PNG images are re-encoded losslessly (pixels are verified identical, kept only if smaller)
//   - uncompressed geometry (balcony_plants.glb) is Draco-compressed with sequential encoding
//     (vertex order preserved) and high-precision quantisation
// Usage: node optimize_glb.mjs <in.glb> <out.glb> [--draco]
// Needs: @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions sharp draco3dgltf
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, draco } from '@gltf-transform/functions';
import draco3d from 'draco3dgltf';
import sharp from 'sharp';
import crypto from 'crypto';

const [input, output, ...flags] = process.argv.slice(2);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({
  'draco3d.decoder': await draco3d.createDecoderModule(),
  'draco3d.encoder': await draco3d.createEncoderModule(),
});
const doc = await io.read(input);
const root = doc.getRoot();

await doc.transform(dedup({ propertyTypes: ['Texture'] }));

let pngSaved = 0;
for (const tex of root.listTextures()) {
  if (tex.getMimeType() !== 'image/png') continue;
  const src = Buffer.from(tex.getImage());
  const a = await sharp(src, { limitInputPixels: false }).raw().toBuffer({ resolveWithObject: true });
  const out = await sharp(src, { limitInputPixels: false }).png({ compressionLevel: 9, effort: 10, adaptiveFiltering: true, palette: false }).toBuffer();
  const b = await sharp(out, { limitInputPixels: false }).raw().toBuffer({ resolveWithObject: true });
  const same = a.info.width === b.info.width && a.info.height === b.info.height && a.info.channels === b.info.channels && a.data.equals(b.data);
  if (same && out.length < src.length) { tex.setImage(new Uint8Array(out)); pngSaved += src.length - out.length; }
}

if (flags.includes('--draco')) {
  await doc.transform(draco({ method: 'sequential', quantizePosition: 16, quantizeNormal: 14, quantizeTexcoord: 14, quantizeColor: 10, quantizeGeneric: 14 }));
}
await io.write(output, doc);
console.log(`${input} -> ${output}  png saved ${(pngSaved / 1024) | 0} KB`);
