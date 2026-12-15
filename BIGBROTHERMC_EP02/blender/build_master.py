"""Assemble a single editable Blender VSE master from the blocking scenes.

Scene strips reference Blender scenes, not separately rendered movies. Do not use
this draft for final export: art, animation, continuity, sound and titles remain
unapproved. Render.use_sequencer is intentionally on so a future single Blender
animation render can cover frames 1–12600 continuously.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dialogue import add_dialogue
from sound_design import add_sounds
import bpy
ROOT=Path(__file__).resolve().parents[2];P=ROOT/'BIGBROTHERMC_EP02';OUT=P/'previews'/'master';OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
master=bpy.context.scene;master.name='Episode 02 - Master WIP';master.frame_start=1;master.frame_end=12600;master.render.fps=60
master.render.resolution_x=360;master.render.resolution_y=640;master.render.resolution_percentage=100;master.render.image_settings.file_format='PNG';master.render.use_sequencer=True
master.view_settings.view_transform='AgX'
seq=master.sequence_editor_create()
scenes=[('scene-01/scene-01.blend','01 - Forest Walk WIP',1,1500),('scene-02/scene-02.blend','02 - Camp and frozen lake WIP',1501,3000),('scene-03-05/scene-03-05.blend','03-05 - Mystery storm and construction WIP',3001,8700),('scene-06-08/scene-06-08.blend','06-08 - Shelter night and ending WIP',8701,12600)]
for path,name,start,end in scenes:
    source=P/'previews'/path
    if not source.is_file():raise SystemExit('Missing scene: '+str(source))
    with bpy.data.libraries.load(str(source),link=False) as (src,dst):
        if name not in src.scenes:raise ValueError(f'{name} missing from {source}')
        dst.scenes=[name]
    scene=dst.scenes[0];scene.render.use_sequencer=False
    strip=seq.strips.new_scene(name=name,scene=scene,channel=1,frame_start=start)
    strip.frame_final_end=end+1
    print('SCENE',name,'frames',strip.frame_final_start,strip.frame_final_end,'source start',scene.frame_start,flush=True)
    # Duplicate packed dialogue strips onto the master VSE; nested VSE is not
    # relied on to supply audio. Relative frame placements are already global.
    if scene.sequence_editor:
        for original in scene.sequence_editor.strips:
            if original.type!='SOUND':continue
            snd=seq.strips.new_sound(name=f'{name}: {original.name}',filepath=original.sound.filepath,channel=2,frame_start=int(original.frame_start))
            # Reuse source datablock; both refer to the packed sound.
            snd.sound=original.sound
            snd.frame_final_end=original.frame_final_end
            snd.volume=original.volume
add_dialogue(seq,P,OUT/'dialogue-segments')
add_sounds(seq,ROOT)
# Output settings are placeholders; no render is started here.
master.render.image_settings.color_mode='RGB';master.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'episode-02-master-WIP.blend'))
for frame in (630,1700,3400,9100):
    master.frame_set(frame);master.render.filepath=str(OUT/f'master_{frame}.png');bpy.ops.render.render(write_still=True)
print('WIP master saved; test stills rendered, not approved for final render.')
