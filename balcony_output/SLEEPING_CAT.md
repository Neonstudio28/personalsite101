# Sleeping cat rebuilt from scratch

Open `sleeping_cat_rebuilt.blend`. It contains the new cat, a 240 × 110 mm
rectangular rail, neutral studio lighting and seven named cameras. The saved
active camera is the front-left hero, with a 70 mm lens and approximately
12 degrees downward angle. All meshes remain editable and flat shaded.

The new cat uses only the two supplied reference sheets and the final
dimensional/pose instructions. No old cat mesh is loaded or reshaped.

## Reproduce

Run the supplied `rebuild_sleeping_cat.py` with Blender:

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --threads 4 --python rebuild_sleeping_cat.py
```

The standalone script needs only Blender's Python modules. It writes a
`balcony_output` folder beside itself (or in the project root when run from
`work/`). That folder contains the blend, a dimensional report and seven PNGs
under `sleeping_cat_review/`. No external textures or models are needed.

## Checked dimensions and support

| Check | Result |
| --- | --- |
| Overall cat length, excluding tail | 0.627 m |
| Head width / skull height | 0.196 / 0.160 m |
| Torso width / height | 0.266 / 0.204 m |
| Tail length | 0.360 m |
| Rail depth / height | 0.240 / 0.110 m |
| Minimum torso width over rail | 91.6% |
| Forepaw below top | 0.183 m |
| Torso / head faces | 194 / 122, before triangle conversion |
| Whole exported cat | 1,042 triangles |

The sternum, abdomen and pelvis have 27 contact vertices exactly at rail-top
Z=0. Both rear thighs, both rear paws and the folded front paw have compressed
undersides at that plane. The head rests on the folded paw. Only the single
near foreleg/paw and the curved tail extend below the rail top.

Reviewed views: front-left hero, exact left side, exact right side, front,
rear, top and low angle. The top camera shows the broad shoulders, narrower
waist and fuller haunch; side and low-angle views show support and contact.

The two supplied sheets differ slightly in pose and proportions; the final
explicit dimensions and support requirements govern this reconstruction.
Studio images use neutral light, while the website uses its existing warm
balcony lights, so displayed colors differ with lighting.

## Website integration

`cozy_tokyo_balcony_rebuilt_cat_web.glb` is the exported balcony asset.
`balcony_with_living_railway_rebuilt_cat.blend` is the combined authoring file.
The live page has a **Cat close-up** button and a seven-view reference review.
The existing railway animation was preserved and verified at four frames.
