import sys,json,bpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'work'))
import integrate_rebuilt_cat as pipeline
pipeline.CAT_FILE=pipeline.OUT/'supplied_tabby_loaf.blend'
pipeline.REVISION='supplied-tabby-loaf-v3'
bpy.ops.wm.open_mainfile(filepath=str(pipeline.OUT/'balcony_with_living_railway.blend'))
before=pipeline.pose_digest(bpy.context.scene)
scene=pipeline.install('balcony_with_living_railway.blend','balcony_with_living_railway_loaf_cat.blend')
assert pipeline.pose_digest(scene)==before
pipeline.install('cozy_tokyo_balcony_v3.blend','cozy_tokyo_balcony_loaf_cat.blend')
report=pipeline.export_balcony(pipeline.OUT/'cozy_tokyo_balcony_loaf_cat.blend','cozy_tokyo_balcony_loaf_cat_web.glb')
report['railway_poses_unchanged']=True
(pipeline.OUT/'loaf_cat_web_report.json').write_text(json.dumps(report,indent=2))
print('LOAF_CAT_INTEGRATED',json.dumps(report),flush=True)
