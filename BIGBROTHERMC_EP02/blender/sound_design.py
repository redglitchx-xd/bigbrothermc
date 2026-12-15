"""Rough VSE ambience/FX layout from existing repository sounds.

These are editing placeholders pending rights, playback, levels and sync review.
"""

def add_sounds(seq,root):
    def clip(name,path,frame,channel,volume,end=None):
        strip=seq.strips.new_sound(name=name,filepath=str(root/path),channel=channel,frame_start=frame)
        strip.sound.pack();strip.volume=volume
        if end is not None and strip.frame_final_end>end:strip.frame_final_end=end
        return strip
    def repeat(label,path,start,end,channel,volume):
        frame=start;i=0
        while frame<end:
            strip=clip(f'FX {label} {i:02}',path,frame,channel,volume,end)
            if strip.frame_final_end<=frame:raise RuntimeError('Zero length sound '+path)
            frame=int(strip.frame_final_end);i+=1
    repeat('storm wind','episode2/wind2.ogg',4520,8701,4,.12)
    repeat('fire outside','episode2/fire_crackle1.ogg',1501,3001,4,.15)
    repeat('fire shelter','episode2/fire_crackle1.ogg',8701,12001,4,.11)
    clip('FX final mysterious sound','episode2/cave3.ogg',12020,4,.23,12601)
    for f in list(range(100,500,52))+list(range(800,1250,52))+list(range(2250,2760,52)):
        clip(f'FX snow footstep {f}','sounds/step/snow1.ogg',f,5,.12)
