import bpy, math, random
from mathutils import Vector
random.seed(8)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=16;s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=100
s.world.color=(.012,.025,.065)
def mat(n,c,emit=0):
 m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1)
 if emit:p.inputs['Emission Color'].default_value=(*c,1);p.inputs['Emission Strength'].default_value=emit
 return m
snow=mat('snow',(.55,.7,.85)); bark=mat('wood',(.08,.07,.075)); leaf=mat('spruce',(.018,.095,.095)); skin=mat('skin',(.42,.25,.15)); shirt=mat('teal shirt',(.015,.29,.32)); pants=mat('trousers',(.045,.045,.16));white=mat('eyes',(0.8,.95,1),4); lamp=mat('lantern light',(1,.39,.075),4)
def box(loc,dim,m):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);return o
box((0,2,-.26),(45,40,.5),snow)
for i in range(65):
 x=random.uniform(-15,15); y=random.uniform(1,19)
 if abs(x)<1.9 and y<9:continue
 height=random.uniform(3.2,5.8); box((x,y,height/2),(.35,.35,height),bark)
 for k in range(5):
  z=height*.37+k*height*.14; w=height*(.47-k*.075);box((x,y,z),(w,w,.57),leaf);box((x,y,z+.30),(w*.95,w*.95,.09),snow)
# Herobrine in the distance: voxel body and white glowing eyes, facing viewer
x=0;y=5
box((x,y,1.7),(1,.5,1.45),shirt);box((x,y,2.8),(.92,.7,.92),skin)
for dx in [-.26,.26]: box((x+dx,y-.356,2.81),(.2,.035,.105),white)
for dx in [-.33,.33]:box((x+dx,y,.48),(.39,.46,.95),pants)
for dx in [-.72,.72]:box((x+dx,y,1.7),(.4,.45,1.4),shirt)
# lantern as a voxel prop in the foreground
box((2.1,-4,.9),(.65,.65,.8),bark);box((2.1,-4,.96),(.52,.52,.57),lamp)
bpy.ops.object.light_add(type='POINT',location=(2,-4,1.4));bpy.context.object.data.energy=300;bpy.context.object.data.color=(1,.36,.09);bpy.context.object.data.shadow_soft_size=2
bpy.ops.object.light_add(type='AREA',location=(0,-7,12));bpy.context.object.data.energy=2200;bpy.context.object.data.color=(.42,.62,1);bpy.context.object.data.shape='DISK';bpy.context.object.data.size=15
bpy.ops.object.camera_add(location=(0,-15,6.0));cam=bpy.context.object;cam.rotation_euler=(Vector((0,3,2.5))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=14.6;s.camera=cam
# camera-facing typography, placed in camera-local coordinates
q=cam.rotation_euler.to_quaternion()
def text(body, pos, size, material):
 bpy.ops.object.text_add();o=bpy.context.object;o.data.body=body;o.data.align_x='CENTER';o.data.align_y='CENTER';o.data.size=size;o.data.extrude=.005;o.data.materials.append(material);o.rotation_euler=cam.rotation_euler;o.location=cam.location+q@Vector((pos[0],pos[1],-7));return o
ink=mat('ink',(.003,.008,.02),1);title=mat('title',(.85,.96,1),2);gold=mat('accent',(1,.58,.19),2)
def outlined(t,y,size,m):
 for dx,dy in [(-.035,0),(.035,0),(0,-.035),(0,.035),(.025,.025),(-.025,-.025)]:text(t,(dx,y+dy),size,ink)
 text(t,(0,y),size,m)
outlined('BIGBROTHERMC',5.95,.49,gold);outlined("I'M NOT SCARED",5.10,.68,title);outlined('OF THE DARK',4.33,.76,title);outlined('EPISODE 02',-5.9,.52,gold)
s.view_settings.view_transform='AgX';s.render.image_settings.file_format='PNG';s.render.filepath='Episode-02-Cover.png';bpy.ops.wm.save_as_mainfile(filepath='Episode-02-Cover.blend');bpy.ops.render.render(write_still=True)
