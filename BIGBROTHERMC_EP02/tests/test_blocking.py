"""Blender structural checks only; these cannot validate visual quality."""
from pathlib import Path
import bpy
root=Path(__file__).resolve().parents[1]
for file,start,end in [('scene-02/scene-02.blend',1501,3000),('scene-03-05/scene-03-05.blend',3001,8700),('scene-06-08/scene-06-08.blend',8701,12600)]:
    path=root/'previews'/file
    if not path.is_file(): raise SystemExit('Build first: '+str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene
    assert (s.frame_start,s.frame_end,s.render.fps)==(start,end,60)
    assert s.camera and s.camera.name=='Steve POV'
    assert bpy.data.objects.get('Herobrine root') and bpy.data.objects.get('Steve POV arm rig')
    if start==3001:
        assert len([o for o in s.objects if o.name.startswith('Building block')])>40
        assert len([o for o in s.objects if o.name.startswith('Snowflake ')])==100
    if start==8701:
        assert len(s.sequence_editor.strips)==12
        last=start
        for strip in sorted(s.sequence_editor.strips,key=lambda x:x.frame_final_start):
            assert strip.type=='SOUND' and strip.sound.packed_file
            assert strip.frame_final_start>=last and strip.frame_final_end<=end+1
            last=strip.frame_final_end
    print('PASS structural:',file)
print('NOT CHECKED: animation, sync, art, continuous render, final film')
