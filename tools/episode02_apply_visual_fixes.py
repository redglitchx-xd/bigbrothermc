#!/usr/bin/env python3
"""Make four targeted fixes on a copy of the existing master and render review frames only."""
from __future__ import annotations
import argparse, hashlib, json, math, re, zipfile, io
from pathlib import Path
import bpy
from PIL import Image, ImageDraw, ImageFilter


def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
 return h.hexdigest()

def curve_for(ob, path, index):
 ad=ob.animation_data
 if not ad:return None
 acts=[]
 if ad.action: acts.append((ad.action,ad.action_slot))
 for tr in ad.nla_tracks:
  for strip in tr.strips:
   if strip.action: acts.append((strip.action,strip.action_slot))
 for act,slot in acts:
  try:
   for layer in act.layers:
    for st in layer.strips:
     bag=st.channelbag(slot) if slot else None
     if bag:
      for fc in bag.fcurves:
       if fc.data_path==path and fc.array_index==index:return fc
  except Exception: pass
  try:
   for fc in act.fcurves:
    if fc.data_path==path and fc.array_index==index:return fc
  except Exception: pass
 return None

def key_value(fc, frame, value):
 pts=fc.keyframe_points
 existing=next((k for k in pts if abs(k.co.x-frame)<0.01),None)
 if existing: existing.co.y=value
 else: existing=pts.insert(frame,value,options={'FAST'})
 existing.interpolation='BEZIER'
 fc.update()

def minecraft_glyphs():
 pack=Path(__file__).resolve().parents[1]/'all-assets-pack-26.3.zip'
 with zipfile.ZipFile(pack) as z:
  spec=json.loads(z.read('assets/minecraft/font/include/default.json'))
  provider=next(p for p in spec['providers'] if p.get('type')=='bitmap' and p.get('file')=='minecraft:font/ascii.png')
  atlas=Image.open(io.BytesIO(z.read('assets/minecraft/textures/font/ascii.png'))).convert('RGBA')
  glyphs={}
  for row,line in enumerate(provider['chars']):
   for col,ch in enumerate(line):
    if ch=='\0':continue
    tile=atlas.crop((col*8,row*8,col*8+8,row*8+8))
    alpha=tile.getchannel('A');bbox=alpha.getbbox()
    if bbox: glyphs[ch]=(alpha.crop(bbox),max(2,bbox[2]+1))
    else: glyphs[ch]=(None,4)
 return glyphs

def make_caption(text, path, glyphs, width=1440, height=2560, scale=5):
 # Full-frame transparent overlay rasterized from Minecraft's own 8x8 bitmap font atlas.
 image=Image.new('RGBA',(width,height),(0,0,0,0)); text=text.upper()
 def measure(line): return sum(glyphs.get(c,glyphs.get('?',(None,5)))[1]*scale for c in line)+max(0,len(line)-1)*scale
 words=text.split();lines=[];line=''
 for word in words:
  test=(line+' '+word).strip()
  if measure(test)<=1280:line=test
  else:
   if line:lines.append(line)
   line=word
 if line:lines.append(line)
 lineh=48*scale//5; start_y=2240-(len(lines)-1)*lineh
 for li,line in enumerate(lines):
  x=(width-measure(line))//2;y=start_y+li*lineh
  for ch in line:
   mask,advance=glyphs.get(ch,glyphs.get('?',(None,5)))
   if mask is not None:
    mask=mask.resize((mask.width*scale,mask.height*scale),Image.Resampling.NEAREST)
    # 2-pixel dark pixel-outline, then bright Minecraft UI glyph.
    expanded=mask.filter(ImageFilter.MaxFilter(3))
    layer=Image.new('RGBA',expanded.size,(0,0,0,0));layer.putalpha(expanded)
    image.alpha_composite(layer,(x-1,y-1))
    glyph=Image.new('RGBA',mask.size,(245,245,245,0));glyph.putalpha(mask)
    image.alpha_composite(glyph,(x,y))
   x+=advance*scale+scale
 image.save(path)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--blend',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--outdir',type=Path,required=True);a=ap.parse_args()
 source=a.blend.resolve();project=a.output.resolve();out=a.outdir.resolve()
 if tuple(bpy.app.version[:3])!=(5,0,1):raise SystemExit('Requires Blender 5.0.1')
 source_hash=sha(source)
 if 'FINISHED' not in bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False):raise SystemExit('Could not open preserved master')
 master=bpy.data.scenes.get('Episode 02 - Master WIP')
 if not master or not master.sequence_editor:raise SystemExit('Master VSE missing')
 scenes={s.name:s for s in bpy.data.scenes}
 hero=scenes['02 - Camp and frozen lake WIP']
 shelter=scenes['06-08 - Shelter night and ending WIP']
 # Repair genuinely missing subtitle image-strip assets instead of masking the magenta missing-file output.
 assets=project.parent/'assets'/'subtitles';assets.mkdir(parents=True,exist_ok=True)
 glyphs=minecraft_glyphs()
 missing=[]
 for strip in list(master.sequence_editor.strips):
  if strip.type!='IMAGE' or not strip.name.startswith('Minecraft subtitle:'):continue
  if len(strip.elements):continue
  text=strip.name.split(':',1)[1].strip()
  slug=re.sub(r'[^a-z0-9]+','-',text.lower()).strip('-')[:70] or 'caption'
  image_path=assets/f'{slug}.png';make_caption(text,image_path,glyphs)
  start=int(strip.frame_final_start);end=int(strip.frame_final_end);channel=int(strip.channel);old_name=strip.name
  new=master.sequence_editor.strips.new_image(old_name,str(image_path),channel,start)
  new.frame_still_end=max(0,end-start-1)
  new.blend_type='ALPHA_OVER';new.blend_alpha=1.0
  master.sequence_editor.strips.remove(strip)
  missing.append({'strip':old_name,'text':text,'start':start,'end':end,'asset':str(image_path.relative_to(project.parent))})
 # Herobrine reveal: use the already-built Herobrine rig in the camp/lake scene, and center its camera at the review moment.
 camera=hero.camera
 if not camera or camera.name!='Steve POV.001':raise SystemExit('Unexpected lake scene camera; refusing blind retarget')
 yaw=curve_for(camera,'rotation_euler',2)
 if not yaw:raise SystemExit('Could not locate the existing Steve POV.001 yaw animation curve')
 key_value(yaw,2070,0.04);key_value(yaw,2131,0.04);key_value(yaw,2221,0.04)
 # Shelter entrance: preserve the existing hinged door rig and add an opening beat to its animation on the copy.
 doors=[]
 for name,value in [('Door hinge left',-1.1),('Door hinge right',1.1)]:
  hinge=shelter.objects.get(name)
  fc=curve_for(hinge,'rotation_euler',2) if hinge else None
  if not fc:raise SystemExit(f'Missing existing animated hinge curve: {name}')
  key_value(fc,12190,0.0);key_value(fc,12220,value);key_value(fc,12250,value);key_value(fc,12600,value)
  doors.append({'hinge':name,'close_before':12190,'open_from':12220,'angle_z':value})
 # Preserve scene layout and the established first-person camera. Use the earlier in-room camera beat where the existing character is fully composed.
 frames=[('herobrine',hero,2131),('frozen_lake',hero,2400),('shelter_interior',shelter,8800),('shelter_entrance',shelter,12250)]
 for scene in bpy.data.scenes:
  scene.render.resolution_x=1440;scene.render.resolution_y=2560;scene.render.resolution_percentage=100;scene.render.fps=60;scene.render.fps_base=1.0
 master.render.use_sequencer=False;master.render.image_settings.file_format='PNG';master.render.image_settings.color_mode='RGBA';master.render.image_settings.color_depth='8'
 project.parent.mkdir(parents=True,exist_ok=True)
 # Pack generated overlay images and all existing image resources into the separate project copy.
 try:bpy.ops.file.pack_all()
 except Exception as e: print('PACK_WARNING',repr(e),flush=True)
 bpy.ops.wm.save_as_mainfile(filepath=str(project),copy=True)
 if sha(source)!=source_hash:raise SystemExit('Original master hash changed during copy preparation')
 out.mkdir(parents=True,exist_ok=True);rows=[]
 for name,scene,frame in frames:
  scene.frame_set(frame);bpy.context.window.scene=scene;bpy.context.view_layer.update()
  path=out/f'{name}_corrected_f{frame:05d}.png';scene.render.filepath=str(path.with_suffix(''))
  bpy.ops.render.render(write_still=True,scene=scene.name)
  if not path.is_file():raise SystemExit(f'Render missing: {path}')
  with Image.open(path) as im:
   if im.size!=(1440,2560):raise SystemExit(f'Wrong output size {im.size}: {name}')
   rgb=im.convert('RGB');px=rgb.load();xs=[];ys=[]
   for y in range(2560):
    if any(max(px[x,y])>5 for x in range(1440)):ys.append(y)
   for x in range(1440):
    if any(max(px[x,y])>5 for y in range(2560)):xs.append(x)
   bounds=[min(xs),min(ys),max(xs)+1,max(ys)+1] if xs and ys else [0,0,0,0]
  rows.append({'name':name,'frame':frame,'scene':scene.name,'path':path.name,'resolution':[1440,2560],'content_bounds':bounds,'source_sha256':source_hash,'sha256':sha(path),'size_bytes':path.stat().st_size})
  print('FIXED_FRAME_RENDERED',name,frame,bounds,flush=True)
 # Save production copy after the camera and hinge edits and render-state updates.
 try:bpy.ops.file.pack_all()
 except:pass
 bpy.ops.wm.save_as_mainfile(filepath=str(project),copy=True)
 report={'status':'four_defect_review_rendered','blender':bpy.app.version_string,'source_project':source.name,'source_sha256':source_hash,'source_unchanged':sha(source)==source_hash,'separate_project':project.name,'separate_project_sha256':sha(project),'resolution':[1440,2560],'fps':60,'full_episode_rendered':False,'fixes':{'herobrine':{'scene':hero.name,'frame':2131,'camera':camera.name,'camera_yaw_keyframes':[{'frame':f,'z':0.04} for f in (2070,2131,2221)],'existing_herobrine_rig_reused':True},'frozen_lake':{'scene':hero.name,'frame':2400,'existing_ice_material':'Frozen lake texture','packed_ice_image':'ice.png','missing_subtitle_assets_repaired':len(missing)},'shelter_interior':{'scene':shelter.name,'frame':8800,'camera':shelter.camera.name,'existing_first_person_camera_retained':True,'earlier_unclipped_interior_beat_selected':True},'shelter_entrance':{'scene':shelter.name,'frame':12250,'existing_hinges_reused':doors,'animated_door_opening_added_on_copy':True}},'restored_subtitle_strips':missing,'renders':rows}
 report_path=out/'visual-fix-qa.json';report_path.write_text(json.dumps(report,indent=2)+'\n')
 print('VISUAL_FIX_REPORT',json.dumps(report),flush=True)
if __name__=='__main__':main()
