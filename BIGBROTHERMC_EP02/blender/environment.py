"""Early Blender forest environment, deterministic and expressed in block units.

This is a draft asset test, not the final episode environment. Texture image maps
come from the existing project; block geometry and scene are actual Blender data.
"""
import random
import bpy
from materials import textured

def tint(material, colour):
    nodes=material.node_tree.nodes
    bsdf=nodes.get('Principled BSDF')
    colour_input=bsdf.inputs['Base Color']
    source=colour_input.links[0].from_socket
    mix=nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY'
    mix.inputs[0].default_value=1
    mix.inputs[2].default_value=(*colour,1)
    material.node_tree.links.new(source,mix.inputs[1])
    material.node_tree.links.new(mix.outputs[0],colour_input)

def shared_box(name, material):
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj=bpy.context.object;obj.name=name+' prototype';mesh=obj.data
    mesh.materials.append(material)
    # Keep the prototype out of both render and bounds. Instances share its UVs.
    bpy.data.objects.remove(obj,do_unlink=True)
    return mesh

def block(name, mesh, pos, size=(1,1,1)):
    obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
    obj.location=pos;obj.scale=size
    return obj

def build_forest():
    rng=random.Random(1802)
    snow=textured('Snow terrain texture','textures/winter_ground.png')
    bark=textured('Spruce log texture','textures/spruce_log.png')
    leaf=textured('Spruce foliage texture','textures/spruce_leaves.png');tint(leaf,(.24,.48,.35))
    snow_mesh=shared_box('Snow',snow);bark_mesh=shared_box('Spruce log',bark);leaf_mesh=shared_box('Spruce leaf',leaf)
    # Block-based ground; terrain is deliberately flat in the walk test so that
    # gait/foot contact can be judged before introducing uneven elevation.
    for x in range(-12,13):
        for y in range(-8,28):block('Snow ground block',snow_mesh,(x,y,-.5))
    # Keep a clear central path and place recognizable block-built trees.
    for x,y in [(-6,-3),(-4,0),(-6,4),(-4,8),(-7,11),(4,-2),(6,1),(4,5),(6,9),(9,12),(-9,9),(-4,14),(4,14),(-8,17),(8,17),(-3,19),(3,19),(-10,23),(10,23),(-5,24),(5,24),(0,27)]:
        h=rng.choice([4,5,6]);
        for z in range(h):block('Spruce trunk block',bark_mesh,(x,y,z+.5))
        for level,z in enumerate(range(2,h+1)):
            radius=2 if level==0 else (1 if z<h else 0)
            for dx in range(-radius,radius+1):
                for dy in range(-radius,radius+1):
                    if dx==0 and dy==0 and z<h:continue
                    if abs(dx)==radius and abs(dy)==radius and radius>0:continue
                    block('Spruce bough block',leaf_mesh,(x+dx,y+dy,z+.5))
                    if (dx+dy+z)%2==0:
                        block('Snow on bough',snow_mesh,(x+dx,y+dy,z+1.025),(1,1,.05))
    return {'snow':snow_mesh,'bark':bark_mesh,'leaf':leaf_mesh}
