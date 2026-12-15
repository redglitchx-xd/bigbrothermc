"""Build a draft enclosed winter shelter for Blender scene tests.

The geometry is intentionally independent from the forest prototype for now.
Not an animated scene and not yet connected to the story timeline.
"""
import bpy
import math
from environment import shared_box, block
from materials import textured, solid

def build_shelter():
    stone=textured('Shelter stone','textures/stone.png')
    dirt=textured('Shelter dirt','textures/dirt.png')
    planks=textured('Spruce plank','textures/spruce_planks.png')
    craft=textured('Crafting table front','episode2/crafting_table_front.png')
    furnace=textured('Furnace front','episode2/furnace_front_on.png',emission=.08)
    redbed=textured('Red bed top','episode2/red_bed_foot_up.png')
    bluebed=textured('Blue bed top','episode2/blue_bed_foot_up.png')
    white=solid('Pillow',(0.72,.77,.8)); dark=solid('Dark wood',(.12,.06,.025))
    flame=textured('Campfire flame','textures/campfire_fire.png',alpha=True,emission=1.4)
    campfire_log=textured('Campfire logs','textures/campfire_log.png')
    meshes={k:shared_box(k,v) for k,v in locals().copy().items() if k in ('stone','dirt','planks','craft','furnace','redbed','bluebed','white','dark','campfire_log')}
    def cube(kind,pos,size=(1,1,1)):
        return block('Shelter '+kind,meshes[kind],pos,size)
    # Room spans x=-3..3, y=-2..4 and z=0..3. Rows meet exactly at faces.
    for x in range(-3,4):
        for y in range(-2,5):
            cube('stone',(x,y,-.5));cube('dirt',(x,y,3.5))
    for z in range(3):
        for x in range(-3,4):
            cube('stone' if z<2 else 'dirt',(x,4.5,z+.5))
            if abs(x)>1 or z==2: cube('stone' if z<2 else 'dirt',(x,-2.5,z+.5))
        for y in range(-2,5):
            for x in (-3.5,3.5): cube('stone' if z<2 else 'dirt',(x,y,z+.5))
    # Beds are physical pieces, not single floating slabs.
    for x,kind in [(-1.45,'bluebed'),(1.45,'redbed')]:
        cube('planks',(x,2,.30),(1.0,2.0,.18))
        cube(kind,(x,1.7,.46),(1.0,1.35,.16))
        cube('white',(x,2.65,.48),(.86,.46,.18))
        for dx in (-.38,.38):
            for dy in (-.82,.82):cube('dark',(x+dx,2+dy,.15),(.12,.12,.30))
    cube('craft',(2.48,3.2,.5));cube('furnace',(-2.48,3.2,.5))
    # Minecraft flame atlas shown on two intersecting double-sided planes.
    # The first atlas cell is used for this lighting still; no animation yet.
    for dx in (-.28,.28):cube('campfire_log',(dx,3.2,.13),(.34,.9,.26))
    for angle in (0,math.pi/2):
        bpy.ops.mesh.primitive_plane_add(size=1,location=(0,3.2,.66),rotation=(math.pi/2,0,angle))
        fire=bpy.context.object;fire.name='Campfire sprite test';fire.scale=(.8,.8,.8)
        fire.data.materials.append(flame)
        for uv in fire.data.uv_layers.active.data:uv.uv.y=.875+uv.uv.y*.125
    data=bpy.data.lights.new('Fire warm light','POINT');data.energy=95;data.color=(1,.47,.16);data.shadow_soft_size=1.0
    obj=bpy.data.objects.new('Fire warm light',data);bpy.context.collection.objects.link(obj);obj.location=(0,3.0,.85)
    return meshes
