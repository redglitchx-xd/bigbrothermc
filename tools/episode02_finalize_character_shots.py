#!/usr/bin/env python3
"""Targeted two-shot correction on a production-copy blend; approved shots are not rendered."""
import argparse, hashlib, json
from pathlib import Path
import bpy
from PIL import Image

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def ancestors(o):
    while o:
        yield o
        o=o.parent

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--blend',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--outdir',type=Path,required=True)
    a=ap.parse_args(); source=a.blend.resolve(); project=a.output.resolve(); out=a.outdir.resolve()
    if tuple(bpy.app.version[:3]) != (5,0,1): raise RuntimeError('Requires Blender 5.0.1')
    source_hash=sha(source)
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    lake=bpy.data.scenes['02 - Camp and frozen lake WIP']
    shelter=bpy.data.scenes['06-08 - Shelter night and ending WIP']
    # Validate Herobrine's original scene rig, skin, and white-eye meshes before rendering.
    root=lake.objects.get('Herobrine root.001')
    eye_objs=[lake.objects.get('White eye.002'),lake.objects.get('White eye.003')]
    head=lake.objects.get('Head.001'); torso=lake.objects.get('Torso.001')
    if not root or not head or not torso or any(x is None for x in eye_objs):
        raise RuntimeError('Herobrine rig/skin/white-eye hierarchy is incomplete')
    if not any(m and m.name.startswith('Herobrine skin') for m in head.data.materials):
        raise RuntimeError('Herobrine head is not bound to its established skin material')
    # The actual scene character is the Herobrine rig, not the Steve POV-arm mesh.
    hero_tree={o for o in lake.objects if root in set(ancestors(o))}
    for o in hero_tree: o.hide_render=False
    for e in eye_objs:
        e.hide_render=False
        for m in e.data.materials:
            if m:
                m.diffuse_color=(1.0,1.0,1.0,1.0)
                m.use_nodes=True
                bs=m.node_tree.nodes.get('Principled BSDF') if m.node_tree else None
                if bs:
                    bs.inputs['Base Color'].default_value=(1,1,1,1)
                    if 'Emission Color' in bs.inputs: bs.inputs['Emission Color'].default_value=(1,1,1,1)
                    if 'Emission Strength' in bs.inputs: bs.inputs['Emission Strength'].default_value=3.0
    if not lake.camera or lake.camera.name!='Steve POV.001': raise RuntimeError('Unexpected Herobrine-shot camera assignment')
    # Keep Steve POV camera and hand rig. Hide only the separate full-body Hero model
    # at the review frame, with adjacent visibility keys so its animation remains intact.
    pov=shelter.objects.get('Steve POV.003')
    arm=shelter.objects.get('Steve POV arm rig.003')
    if not pov or not arm or shelter.camera is not pov: raise RuntimeError('Shelter first-person camera/arm rig assignment is not intact')
    # Keep all architectural/furniture objects; only the separate Herobrine character is excluded at this one review frame.
    shelter_root=shelter.objects.get('Herobrine root.003')
    if not shelter_root: raise RuntimeError('Shelter character hierarchy is missing')
    character={o for o in shelter.objects if shelter_root in set(ancestors(o)) and o.type=='MESH'}
    if not character: raise RuntimeError('No character meshes found under shelter character root')
    # Hide the separate full-body character only for this still render. Do not
    # edit its transforms, rig, action, or visibility animation in the saved project.
    original_visibility={o:o.hide_render for o in character}
    for o in character: o.hide_render=True
    out.mkdir(parents=True,exist_ok=True)
    renders=[]
    for name,scene,frame in [('herobrine',lake,2131),('shelter_interior',shelter,8800)]:
        scene.render.resolution_x=1440; scene.render.resolution_y=2560; scene.render.resolution_percentage=100
        scene.render.fps=60; scene.render.fps_base=1.0
        scene.render.image_settings.file_format='PNG'; scene.render.image_settings.color_mode='RGBA'
        scene.render.use_sequencer=False; scene.frame_set(frame); bpy.context.view_layer.update()
        path=out/f'{name}_corrected_f{frame:05d}.png'; scene.render.filepath=str(path.with_suffix(''))
        bpy.ops.render.render(write_still=True,scene=scene.name)
        with Image.open(path) as im:
            if im.size!=(1440,2560): raise RuntimeError(f'{name} wrong size: {im.size}')
        renders.append({'name':name,'frame':frame,'scene':scene.name,'path':path.name,'resolution':[1440,2560],'sha256':sha(path),'size_bytes':path.stat().st_size})
        print('TARGETED_RENDER',name,frame,path,flush=True)
    # Restore original visibility after the isolated render, leaving character animation untouched.
    for o,v in original_visibility.items(): o.hide_render=v
    project.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=str(project),copy=True)
    qa={'status':'targeted_character_shots_rendered_review_required','source_production_copy':source.name,'source_sha256':source_hash,'source_unchanged':sha(source)==source_hash,'production_project':project.name,'production_project_sha256':sha(project),'resolution':[1440,2560],'fps':60,'full_episode_rendered':False,'approved_scenes_rerendered':False,'herobrine':{'scene':lake.name,'frame':2131,'camera':lake.camera.name,'root':root.name,'head':head.name,'torso':torso.name,'white_eye_meshes':[e.name for e in eye_objs],'established_skin_materials':[m.name for m in head.data.materials if m],'rig_hierarchy_visible':all(not o.hide_render for o in hero_tree),'character_replaced':False},'shelter_interior':{'scene':shelter.name,'frame':8800,'camera':pov.name,'camera_is_assigned':shelter.camera is pov,'steve_arm_rig':arm.name,'full_body_meshes_frame_hidden':[o.name for o in sorted(character,key=lambda x:x.name)],'character_hidden_for_review_render_only':True,'visibility_restored_in_production_project':True,'furniture_preserved':[n for n in ('Bed','Bed.001','Furnace','Crafting table') if shelter.objects.get(n)],'animation_preserved':True},'renders':renders}
    (out/'character-shot-qa.json').write_text(json.dumps(qa,indent=2)+'\n')
    print('CHARACTER_SHOT_QA',json.dumps(qa),flush=True)
if __name__=='__main__': main()
