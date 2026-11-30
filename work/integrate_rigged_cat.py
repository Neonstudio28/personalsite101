import sys,json,bpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'work'))
import integrate_rebuilt_cat as pipeline
pipeline.CAT_FILE=pipeline.OUT/'supplied_tabby_rigged.blend'
pipeline.REVISION='supplied-tabby-rigged-v2'
bpy.ops.wm.open_mainfile(filepath=str(pipeline.OUT/'balcony_with_living_railway.blend'))
before=pipeline.pose_digest(bpy.context.scene)
scene=pipeline.install('balcony_with_living_railway.blend','balcony_with_living_railway_rigged_cat.blend')
assert pipeline.pose_digest(scene)==before
pipeline.install('cozy_tokyo_balcony_v3.blend','cozy_tokyo_balcony_rigged_cat.blend')
report=pipeline.export_balcony(pipeline.OUT/'cozy_tokyo_balcony_rigged_cat.blend','cozy_tokyo_balcony_rigged_cat_web.glb')
report['railway_poses_unchanged']=True
(pipeline.OUT/'rigged_cat_web_report.json').write_text(json.dumps(report,indent=2))
print('RIGGED_CAT_INTEGRATED',json.dumps(report),flush=True)
