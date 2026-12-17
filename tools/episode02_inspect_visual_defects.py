#!/usr/bin/env python3
"""Compact read-only inventory of relevant Episode 02 cameras, assets, and keyframes."""
import bpy, json, sys
from pathlib import Path
src=Path(sys.argv[-1])
if 'FINISHED' not in bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False): raise SystemExit('open failed')
tokens=('camera','pov','herobrine','steve','door','hinge','eye','torso','head','ice','lake','mystery','subtitle')
def v(x): return [round(float(a),4) for a in x]
def action_data(ob):
 out=[]; ad=ob.animation_data
 if not ad:return out
 acts=[]
 if ad.action: acts.append(ad.action)
 if ad.nla_tracks: acts.extend(st.action for tr in ad.nla_tracks for st in tr.strips if st.action)
 for act in acts:
  curves={}
  def add(fc):
   if fc.data_path not in ('location','rotation_euler','scale'): return
   vals=sorted((round(float(k.co.x),2),round(float(k.co.y),4)) for k in fc.keyframe_points)
   # Compress Blender's per-frame keys into only the frames where a value changes.
   changes=[]; prev=None
   for fr,val in vals:
    if prev is None or abs(val-prev)>0.0002: changes.append([fr,val]); prev=val
   curves[(fc.data_path,fc.array_index)]=changes
  try:
   for fc in act.fcurves: add(fc)
  except Exception: pass
  try:
   slot=ad.action_slot
   for layer in act.layers:
    for ast in layer.strips:
     bag=ast.channelbag(slot) if slot else None
     if bag:
      for fc in bag.fcurves: add(fc)
  except Exception: pass
  out.append({'name':act.name,'range':[round(float(x),2) for x in act.frame_range],
              'curves':[{'path':k[0],'index':k[1],'changes':v} for k,v in sorted(curves.items())]})
 return out
report={'blender':bpy.app.version_string,'source':src.name,'scenes':[],'images':[]}
for im in bpy.data.images:
 report['images'].append({'name':im.name,'filepath':im.filepath,'packed':bool(im.packed_file),'size':list(im.size)})
for sc in bpy.data.scenes:
 if not any(t in sc.name.lower() for t in ('forest walk','camp and frozen','shelter night','master')): continue
 row={'name':sc.name,'camera':sc.camera.name if sc.camera else None,'range':[sc.frame_start,sc.frame_end],'objects':[],'vse':[]}
 if sc.sequence_editor:
  for st in sc.sequence_editor.strips:
   if st.type in {'IMAGE','MOVIE','SCENE','COLOR','TEXT'}:
    files=[]
    if st.type=='IMAGE':
     try: files=[{'name':e.filename,'filepath':e.directory} for e in st.elements]
     except: pass
    row['vse'].append({'name':st.name,'type':st.type,'start':int(st.frame_final_start),'end':int(st.frame_final_end),'directory':getattr(st,'directory',''),'filepath':getattr(st,'filepath',''),'files':files,'source_scene':st.scene.name if st.type=='SCENE' and st.scene else None})
 for ob in sc.objects:
  low=ob.name.lower()
  if not any(t in low for t in tokens): continue
  mats=[]
  for slot in ob.material_slots:
   m=slot.material
   if not m: continue
   tex=[]
   if m.use_nodes and m.node_tree:
    for n in m.node_tree.nodes:
     if n.type=='TEX_IMAGE' and n.image: tex.append({'image':n.image.name,'filepath':n.image.filepath,'packed':bool(n.image.packed_file),'size':list(n.image.size)})
   mats.append({'name':m.name,'diffuse':v(m.diffuse_color),'textures':tex})
  row['objects'].append({'name':ob.name,'type':ob.type,'parent':ob.parent.name if ob.parent else None,'local_location':v(ob.location),'local_rotation':v(ob.rotation_euler),'dimensions':v(ob.dimensions),'materials':mats,'actions':action_data(ob)})
 report['scenes'].append(row)
out=Path('evidence/episode02-visual-review/defect-inspection.json'); out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(report,indent=2)+'\n')
print('Wrote compact defect inventory:',out,'bytes',out.stat().st_size)
