"""Install the new reference cat in saved balcony scenes and the browser asset."""
import bpy,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'work'))
import integrate_rebuilt_cat as pipeline
pipeline.CAT_FILE=pipeline.OUT/'reference_sitting_cat.blend'
pipeline.REVISION='reference-sitting-orange-cat-v4'
bpy.ops.wm.open_mainfile(filepath=str(pipeline.OUT/'balcony_with_living_railway.blend'))
before=pipeline.pose_digest(bpy.context.scene)
scene=pipeline.install('balcony_with_living_railway.blend','balcony_with_living_railway_sitting_cat.blend')
assert pipeline.pose_digest(scene)==before
pipeline.install('cozy_tokyo_balcony_v3.blend','cozy_tokyo_balcony_sitting_cat.blend')
report=pipeline.export_balcony(pipeline.OUT/'cozy_tokyo_balcony_sitting_cat.blend','cozy_tokyo_balcony_sitting_cat_web.glb')
report['railway_poses_unchanged']=True
report['reference']='codex-clipboard-558a29ec-03e8-4f9c-99db-47a91cba69ff.png'
(pipeline.OUT/'sitting_cat_web_report.json').write_text(json.dumps(report,indent=2))
print('SITTING_CAT_INTEGRATED',json.dumps(report),flush=True)
