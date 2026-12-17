#!/usr/bin/env python3
"""Inspect only existing Episode 02 objects/materials/keyframes; makes no scene edits."""
import bpy, json, sys
from pathlib import Path
from mathutils import Vector
src=Path(sys.argv[-1])
res=bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
if 'FINISHED' not in res: raise SystemExit(res)
out={'blender':bpy.app.version_string,'source':src.name,'scenes':[],'images':[]}
for im in bpy.data.images:
 out['images'].append({'name':im.name,'filepath':im.filepath,'source':im.source,'packed':bool(im.packed_file),'size':list(im.size)})
for sc in bpy.data.scenes:
 rec={'name':sc.name,'range':[sc.frame_start,sc.frame_end],'camera':sc.camera.name if sc.camera else None,'objects':[]}
 target_frames=sorted({sc.frame_start,sc.frame_end,(sc.frame_start+sc.frame_end)//2,10105,12250,931,2131})
 target_frames=[f for f in target_frames if sc.frame_start<=f<=sc.frame_end]
 for frame in target_frames:
  sc.frame_set(frame)
  dg=bpy.context.evaluated_depsgraph_get(); dg.update()
  sample=[]
  for ob in sc.objects:
   ev=ob.evaluated_get(dg)
   box=[]
   if ob.type=='MESH':
    try: box=[[round(float(c),4) for c in ev.matrix_world @ Vector(v)] for v in ev.bound_box]
    except: pass
   mats=[]
   for slot in ob.material_slots:
    mat=slot.material
    if not mat: mats.append(None); continue
    textures=[]
    if mat.use_nodes and mat.node_tree:
     for node in mat.node_tree.nodes:
      if node.type=='TEX_IMAGE' and node.image:
       textures.append({'image':node.image.name,'filepath':node.image.filepath,'packed':bool(node.image.packed_file),'size':list(node.image.size)})
    mats.append({'name':mat.name,'diffuse_color':[round(float(x),4) for x in mat.diffuse_color],'textures':textures})
   anim=ob.animation_data
   actions=[]
   if anim:
    for track in anim.nla_tracks:
     for strip in track.strips:
      act=strip.action
      if act: actions.append({'name':act.name,'frame_range':list(act.frame_range)})
    if anim.action: actions.append({'name':anim.action.name,'frame_range':list(anim.action.frame_range)})
   sample.append({'name':ob.name,'type':ob.type,'parent':ob.parent.name if ob.parent else None,'location':[round(float(x),4) for x in ev.matrix_world.translation],'rotation':[round(float(x),4) for x in ev.matrix_world.to_euler()],'dimensions':[round(float(x),4) for x in ev.dimensions],'hide_render':ob.hide_render,'materials':mats,'actions':actions,'bounds_world':box})
  cam=sc.camera
  rec['objects'].append({'frame':frame,'camera':({'name':cam.name,'location':[round(float(x),4) for x in cam.evaluated_get(dg).matrix_world.translation],'rotation':[round(float(x),4) for x in cam.evaluated_get(dg).matrix_world.to_euler()],'lens':cam.data.lens,'fov':cam.data.angle} if cam else None),'items':sample})
 out['scenes'].append(rec)
p=Path('evidence/episode02-visual-review/defect-inspection.json'); p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(out,indent=2)+'\n'); print('Wrote',p, 'scene_count',len(out['scenes']),'image_count',len(out['images']))
