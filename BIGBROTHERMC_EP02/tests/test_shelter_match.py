"""Compare final exterior wall/roof positions to translated interior room geometry.

Does not prove camera continuity, lighting, material appearance or construction motion.
"""
from pathlib import Path
import bpy
root=Path(__file__).resolve().parents[1]/'previews'
bpy.ops.wm.open_mainfile(filepath=str(root/'scene-06-08'/'scene-06-08.blend'))
interior=set()
for o in bpy.context.scene.objects:
    if not (o.name.startswith('Shelter stone') or o.name.startswith('Shelter dirt')):continue
    x,y,z=o.location
    if z<0:continue
    if abs(o.scale.x-1)>.001 or abs(o.scale.y-1)>.001 or abs(o.scale.z-1)>.001:continue
    interior.add((round(x,2),round(y+13.5,2),round(z,2)))
bpy.ops.wm.open_mainfile(filepath=str(root/'scene-03-05'/'scene-03-05.blend'))
s=bpy.context.scene;s.frame_set(8690);bpy.context.view_layer.update()
exterior={tuple(round(x,2) for x in o.location) for o in s.objects if o.name.startswith('Building block')}
assert interior==exterior, f'Geometry mismatch: {len(interior-exterior)} missing, {len(exterior-interior)} extra; examples {list(interior-exterior)[:5]} / {list(exterior-interior)[:5]}'
print(f'PASS: {len(interior)} translated wall/roof block positions match')
print('NOT CHECKED: floor, door, materials, construction motion or camera continuity')
