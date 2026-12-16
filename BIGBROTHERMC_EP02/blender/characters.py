"""Rigid Minecraft skin rig: dimensions and six-face atlas coordinates in pixels."""
import math
import bpy
from mathutils import Vector

def pivot(name, parent, loc):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location = loc
    obj.rotation_mode = 'XYZ'
    return obj

def linearize(obj, first_frame=None):
    """Use linear interpolation for densely sampled authored motion channels."""
    ad=getattr(obj,'animation_data',None)
    if not ad or not ad.action or not hasattr(ad.action,'layers'):
        return
    for layer in ad.action.layers:
        for strip in layer.strips:
            bag=strip.channelbag(ad.action_slot)
            if not bag:continue
            for curve in bag.fcurves:
                for key in curve.keyframe_points:
                    if first_frame is None or key.co.x>=first_frame:
                        key.interpolation='LINEAR'

def skin_part(name, parent, location, uv, dims, material, head=False):
    # World: +Z up, face toward -Y. Origin is at the shoulder/hip/head base.
    w, h, d = dims
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.name = name
    obj.parent = parent
    obj.location = (location[0], location[1], location[2] + (h/32 if head else -h/32))
    obj.dimensions = (w/16, d/16, h/16)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    # Standard 64x64 Minecraft skin layout, mapping each face explicitly.
    u,v = uv
    rects = {
        (0,-1,0): (u+d, v+d, w, h),
        (0,1,0): (u+2*d+w, v+d, w, h),
        (1,0,0): (u, v+d, d, h),
        (-1,0,0): (u+d+w, v+d, d, h),
        (0,0,1): (u+d, v, w, d),
        (0,0,-1): (u+d+w, v, w, d),
    }
    uv_layer = obj.data.uv_layers.active or obj.data.uv_layers.new(name='Minecraft UV')
    for face in obj.data.polygons:
        n = tuple(int(round(a)) for a in face.normal)
        x,y,rw,rh = rects[n]
        # Derive face coordinates from vertex positions, so loop order cannot flip UVs.
        for loop_index in face.loop_indices:
            p = obj.data.vertices[obj.data.loops[loop_index].vertex_index].co
            if n[1]: a = (1-(p.x/(w/16)+.5)) if n[1]>0 else (p.x/(w/16)+.5); b=p.z/(h/16)+.5
            elif n[0]: a = (1-(p.y/(d/16)+.5)) if n[0]<0 else (p.y/(d/16)+.5); b=p.z/(h/16)+.5
            else: a=p.x/(w/16)+.5; b=p.y/(d/16)+.5
            uv_layer.data[loop_index].uv = ((x + a*rw)/64, 1-(y+(1-b)*rh)/64)
    return obj

def build_hero(material, eye_material, hat_material):
    root = pivot('Herobrine root', None, (0,0,0))
    body = pivot('Body', root, (0,0,1.5))
    skin_part('Torso', body, (0,0,0), (16,16), (8,12,4), material)
    head = pivot('Head pivot', body, (0,0,0))
    skin_part('Head', head, (0,0,0), (0,0), (8,8,8), material, head=True)
    for x in [-.125,.125]:
        bpy.ops.mesh.primitive_cube_add(size=1)
        e=bpy.context.object; e.name='White eye'; e.parent=head
        e.location=(x,-.251,.28); e.dimensions=(.125,.008,.0625);e.data.materials.append(eye_material)
    # Stepped cap: individual block-like volumes are parented to the head pivot.
    def hat_box(name, location, dimensions, mat):
        bpy.ops.mesh.primitive_cube_add(size=1)
        ob=bpy.context.object;ob.name=name;ob.parent=head;ob.location=location
        ob.dimensions=dimensions;ob.data.materials.append(mat)
    band_material=bpy.data.materials.new('Hat white band');band_material.diffuse_color=(.9,.92,1,1)
    band_material.use_nodes=True;band_material.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.9,.92,1,1)
    hat_box('Hat white band',(0,0,.505),(.57,.57,.09),band_material)
    hat_box('Hat lower crown',(0,0,.60),(.52,.52,.12),hat_material)
    hat_box('Hat upper crown',(.04,.02,.69),(.40,.42,.10),hat_material)
    hat_box('Hat drooping tip',(.20,.03,.67),(.15,.20,.12),hat_material)
    hat_box('Hat pompom',(.27,.03,.60),(.12,.14,.12),band_material)
    arm_l=pivot('Left shoulder',body,(-.375,0,-.04)); arm_r=pivot('Right shoulder',body,(.375,0,-.04))
    # Rigid upper and lower rectangular segments. The elbow is a separate pivot;
    # legs below deliberately remain one unbent block each.
    skin_part('Left upper arm',arm_l,(0,0,0),(40,16),(4,6,4),material)
    skin_part('Right upper arm',arm_r,(0,0,0),(40,16),(4,6,4),material)
    elbow_l=pivot('Left elbow',arm_l,(0,0,-.375))
    elbow_r=pivot('Right elbow',arm_r,(0,0,-.375))
    skin_part('Left forearm',elbow_l,(0,0,0),(40,22),(4,6,4),material)
    skin_part('Right forearm',elbow_r,(0,0,0),(40,22),(4,6,4),material)
    hip_l=pivot('Left hip',root,(-.125,0,.75));hip_r=pivot('Right hip',root,(.125,0,.75))
    # Two rigid six-pixel sections retain the Minecraft silhouette while adding
    # knee flex for readable, less sliding walk cycles.
    upper_l=skin_part('Left leg',hip_l,(0,0,0),(0,16),(4,6,4),material)
    upper_r=skin_part('Right leg',hip_r,(0,0,0),(0,16),(4,6,4),material)
    knee_l=pivot('Left knee',hip_l,(0,0,-.375));knee_r=pivot('Right knee',hip_r,(0,0,-.375))
    shin_l=skin_part('Left shin',knee_l,(0,0,0),(0,22),(4,6,4),material)
    shin_r=skin_part('Right shin',knee_r,(0,0,0),(0,22),(4,6,4),material)
    hand=pivot('Lantern attachment',elbow_r,(0,0,-.375))
    return dict(root=root,body=body,head=head,arms=(arm_l,arm_r),elbows=(elbow_l,elbow_r),legs=(hip_l,hip_r),upper_legs=(upper_l,upper_r),knees=(knee_l,knee_r),shins=(shin_l,shin_r),hand=hand)
