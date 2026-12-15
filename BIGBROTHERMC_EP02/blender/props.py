"""Editable, block-style props. All positions are relative to an attachment pivot."""
import bpy
from materials import solid


def box(name, parent, location, scale, material):
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj=bpy.context.object;obj.name=name;obj.parent=parent
    obj.location=location;obj.scale=scale;obj.data.materials.append(material)
    return obj


def lantern(parent):
    """A geometric frame and warm light attached to the animated hand."""
    metal=solid('Lantern dark iron',(.065,.082,.09))
    glow=solid('Lantern glass flame',(1,.42,.08),2.0)
    # Its top handle starts at the hand and the cage hangs below it.
    box('Lantern handle top',parent,(0,0,-.025),(.13,.035,.035),metal)
    for x in (-.055,.055):
        box('Lantern handle side',parent,(x,0,-.07),(.025,.035,.10),metal)
    for z in (-.14,-.36):
        box('Lantern frame plate',parent,(0,0,z),(.24,.20,.035),metal)
    for x in (-.105,.105):
        for y in (-.085,.085):
            box('Lantern corner',parent,(x,y,-.25),(.03,.03,.22),metal)
    box('Lantern glowing glass',parent,(0,0,-.25),(.16,.12,.17),glow)
    data=bpy.data.lights.new('Lantern warm light','POINT');data.energy=12;data.color=(1,.48,.2);data.shadow_soft_size=.45
    light=bpy.data.objects.new('Lantern warm light',data);bpy.context.collection.objects.link(light);light.parent=parent;light.location=(0,-.02,-.25)
    return light
