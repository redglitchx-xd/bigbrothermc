"""Rough VSE ambience/FX layout.

Pack-derived ambience/foley still need publication clearance and listening review.
The ice reveal cue is synthesized locally from code, not from an unknown recording.
"""
from pathlib import Path
from procedural_fx import write_ice_reveal_wav

def add_sounds(seq,root):
    root=Path(root)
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
    ice_cue=write_ice_reveal_wav(root/'BIGBROTHERMC_EP02'/'assets'/'procedural'/'ice-reveal.wav')
    clip('FX procedural ice reveal shimmer',ice_cue,3210,4,.12,3290)
    clip('FX final mysterious sound','episode2/cave3.ogg',12020,4,.23,12601)
    # The authored gait has alternating contacts every 36 frames. Match the
    # Foley cadence and rotate the four snow-step samples to avoid a repeated tick.
    walks=((93,500),(808,1290),(2239,2551))
    steps=('sounds/step/snow1.ogg','sounds/step/snow2.ogg','sounds/step/snow3.ogg','sounds/step/snow4.ogg')
    index=0
    for first,last in walks:
        for frame in range(first,last,36):
            clip(f'FX snow footstep {frame:05}',steps[index%len(steps)],frame,5,.10)
            index+=1
