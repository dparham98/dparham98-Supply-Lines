"""Export the authored Academy model. Its standalone death effect is shared with the original scene."""
from pathlib import Path
import sys
import bpy

def export_main(package):
    stage=package/"export"/"chapterhouse.glb"
    stage.parent.mkdir(parents=True,exist_ok=True)
    # The painted material (docs/TEXTURING_PILOT.md) is baked in memory here; --no-bake exports the flat materials.
    if "--no-bake" not in sys.argv:
        sys.path.insert(0,str(package.parents[1]/"lib"))
        import painterly_bake
        bpy.context.scene.frame_set(0)
        painterly_bake.bake_collection("chapterhouse","chapterhouse","knights")
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.data.collections["chapterhouse"].objects:
        obj.hide_set(False)
        obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(stage),export_format="GLB",use_selection=True,
         export_apply=True,export_yup=True,export_animations=True,export_animation_mode="NLA_TRACKS",
         export_force_sampling=True,export_cameras=False,export_lights=False,export_extras=False,
         export_optimize_animation_size=True,export_optimize_animation_keep_anim_object=True)
    return stage

if __name__=="__main__":
    package=Path(__file__).resolve().parents[1]
    model=export_main(package)
    if "--to-assets" in sys.argv:
        import shutil
        shutil.copy2(model,package.parents[2]/"assets/models/buildings/chapterhouse.glb")
