"""Build and render a draft shelter lighting and geometry still in real Blender."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector
from shelter import build_shelter
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'BIGBROTHERMC_EP02'/'previews'/'shelter-test';OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=12;s.cycles.use_denoising=True
s.render.resolution_x=360;s.render.resolution_y=640;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG'
s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.1,.14,.23,1);s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.35
build_shelter()
bpy.ops.object.camera_add(location=(0,-1.85,1.62));cam=bpy.context.object;cam.name='Steve shelter camera';cam.rotation_euler=(Vector((0,2.4,1.25))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=22;s.camera=cam
bpy.ops.object.light_add(type='AREA',location=(0,0,2.65));bpy.context.object.name='Soft bounce';bpy.context.object.data.energy=45;bpy.context.object.data.color=(1,.73,.5);bpy.context.object.data.size=3
s.view_settings.view_transform='AgX';s.render.filepath=str(OUT/'shelter.png')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'shelter-test.blend'))
bpy.ops.render.render(write_still=True)
print('Rendered one unfinished shelter still:',s.render.filepath)
