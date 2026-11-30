# Reference sitting cat

The only visual reference is `user_reference.png`, supplied September 14.
This is fresh procedural geometry, not the previously imported tabby or loaf.

## Files

- `../reference_sitting_cat.blend`: editable asset, rail, lighting and five review cameras.
- `../reference_sitting_cat.glb`: standalone cat, metres, glTF Y up.
- `../balcony_with_living_railway_sitting_cat.blend`: combined authoring scene.
- `../cozy_tokyo_balcony_sitting_cat_web.glb`: material-batched browser balcony.
- `../../work/build_reference_sitting_cat.py`: rerunnable asset generator.
- `../../work/integrate_sitting_cat.py`: install and export pipeline.

## Comparison and verification

The reference is readable: an upright ginger-and-white cat, almond green eyes,
large pink triangular ears, broad white chest, four supported paws, and a thick
curved tail. These features were modeled and inspected in the hero, front, side,
rear and top renders. The tail was corrected to travel over the rail edge before
descending. All four paw meshes have a minimum local Z of exactly zero, matching
the rail top. Their contacts remain at world Z 1.585 in the balcony export.

The face and proportions are a stylized interpretation, not an exact recovery of
the reference's original mesh. The unseen rear form and back markings are inferred.
The Tokyo setting is retained from the existing project.

The current revision is `reference-sitting-orange-cat-v4`.
September 16 refinement shortens the torso, rounds the chest and haunches, bends
the forelegs gently, and adds haunch stripes and muzzle follicles. The tail uses
33 curved cross-sections with a strictly decreasing radius from 28.5 mm to 1.5 mm.
All four paw contacts remain at Z zero. Hero and side renders and the live browser
were inspected after exporting the refined model.
The final source hash matched the integration report. No browser errors appeared
in the inspected console log. Python and JavaScript syntax checks passed. The
integration pipeline confirmed unchanged railway transforms at four timeline
samples. Detailed counts and source hashes are in `../sitting_cat_web_report.json`.

Rebuild with Blender's Python runner:

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --threads 4 --python work/build_reference_sitting_cat.py
/Applications/Blender.app/Contents/MacOS/Blender --background --threads 4 --python work/integrate_sitting_cat.py
```
