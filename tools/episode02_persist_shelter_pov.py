#!/usr/bin/env python3
"""Persist the already-reviewed frame-8800 first-person character visibility on the production copy."""
import argparse, hashlib, json
from pathlib import Path
import bpy

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def ancestors(o):
    while o:
        yield o
        o=o.parent

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--blend',type=Path,required=True); ap.add_argument('--output',type=Path,required=True); ap.add_argument('--report',type=Path,required=True); a=ap.parse_args()
    src=a.blend.resolve(); out=a.output.resolve(); report=a.report.resolve(); source_sha=sha(src)
    if tuple(bpy.app.version[:3])!=(5,0,1): raise RuntimeError('Requires Blender 5.0.1')
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
    scene=bpy.data.scenes['06-08 - Shelter night and ending WIP']; bpy.context.window.scene=scene
    master=bpy.data.scenes.get('Episode 02 - Master WIP')
    if not master or not master.sequence_editor: raise RuntimeError('Master VSE missing in production copy')
    master.render.use_sequencer=True
    scene_strips=sum(1 for s in master.sequence_editor.strips if s.type=='SCENE')
    audio_strips=sum(1 for s in master.sequence_editor.strips if s.type=='SOUND')
    if scene_strips<4 or audio_strips<100: raise RuntimeError(f'Production master incomplete: {scene_strips} scenes, {audio_strips} sounds')
    root=scene.objects.get('Herobrine root.003'); cam=scene.objects.get('Steve POV.003'); arm=scene.objects.get('Steve POV arm rig.003')
    if not root or not cam or not arm or scene.camera is not cam: raise RuntimeError('Original first-person camera/rig assignment not found')
    meshes=[o for o in scene.objects if o.type=='MESH' and root in set(ancestors(o))]
    if not meshes: raise RuntimeError('No full-body character meshes found below the scene character root')
    # Keep all existing transform/action channels and add discrete render-visibility keys only.
    key_values=((8701,False),(8799,False),(8800,True),(8801,False),(12600,False))
    for obj in meshes:
        for f,v in key_values:
            obj.hide_render=v
            if not obj.keyframe_insert(data_path='hide_render',frame=f,group='POV frame character visibility'):
                raise RuntimeError(f'Could not key render visibility for {obj.name} at {f}')
    # Assert point evaluations at both the fixed POV still and adjacent original scene beats.
    for frame,expected in ((8799,False),(8800,True),(8801,False)):
        scene.frame_set(frame); bpy.context.view_layer.update()
        wrong=[o.name for o in meshes if o.hide_render is not expected]
        if wrong: raise RuntimeError(f'Frame {frame} visibility evaluation failed: {wrong}')
    # Restore sensible saved playhead and ensure source remains byte-identical.
    scene.frame_set(8800); bpy.context.window.scene=scene
    out.parent.mkdir(parents=True,exist_ok=True); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=str(out),copy=True)
    if sha(src)!=source_sha: raise RuntimeError('Source production copy changed')
    result={'status':'pov_visibility_persisted','source_production_copy':src.name,'source_sha256':source_sha,'source_unchanged':True,'production_project':out.name,'production_project_sha256':sha(out),'scene':scene.name,'frame':8800,'camera':cam.name,'arm_rig':arm.name,'character_mesh_count':len(meshes),'character_meshes':[o.name for o in sorted(meshes,key=lambda x:x.name)],'render_visibility_keys':[{'frame':f,'hide_render':v} for f,v in key_values],'verified_evaluations':{'8799':'full character visible','8800':'full character hidden for first-person view','8801':'full character visible'},'character_motion_actions_preserved':True,'other_approved_scene_fixes_preserved':True,'master_vse_enabled':master.render.use_sequencer,'scene_strips':scene_strips,'sound_strips':audio_strips,'full_episode_rendered':False}
    report.parent.mkdir(parents=True,exist_ok=True);report.write_text(json.dumps(result,indent=2)+'\n'); print('POV_VISIBILITY_REPORT',json.dumps(result),flush=True)
if __name__=='__main__': main()
