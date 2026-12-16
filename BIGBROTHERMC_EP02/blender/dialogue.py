"""WIP dialogue edit from existing takes. Boundaries require listening approval.

Source takes are preserved. Segment times are estimates from silence detection,
not transcript-level forced alignment. Captions are 2D VSE text, provisional.
"""
from pathlib import Path
import wave
import numpy as np
from title_graphics import subtitle_asset

# frame, source, in seconds, out seconds (None = end), provisional caption
CUES=[
(1640,'scene02-steve.wav',0,2.1,'This place actually looks pretty cool.'),
(1860,'scene02-hero.wav',0,None,"Yeah. Just don't wander too far."),
(2100,'scene02-steve.wav',2.1,None,'I know, I know.'),
(3150,'scene03-steve.wav',0,None,'Uh, Herobrine? Did you see that?'),
(3450,'scene03-hero.wav',0,None,"What is it? See what? It's probably just a reflection."),
(4660,'scene04-hero.wav',0,3.05,"Okay. We're not going anywhere in this weather."),
(4940,'scene04-steve.wav',0,1.55,'So, what now?'),
(5100,'scene04-hero.wav',3.05,6.75,'We build a little shelter, just until the storm passes.'),
(5360,'scene04-hero.wav',6.75,None,'Then you can help me.'),
(5540,'scene04-steve.wav',1.55,None,'Right. Sounds easy.'),
(6150,'scene05-steve.wav',0,1.5,'How big should we make it?'),
(6300,'scene05-hero.wav',0,1.6,'Big enough for both of us.'),
(6480,'scene05-steve.wav',1.5,3.5,"That's a lot of digging."),
(6650,'scene05-hero.wav',1.6,None,"You're the one who said you weren't scared."),
(6860,'scene05-steve.wav',3.5,None,'I was just saying.'),
]
CAPTIONS={
'01-hero-01.wav':"Looks like the storm is getting closer.",
'01-hero-02.wav':"We should probably head back.",
'01-steve-01.wav':"It's just a little snow.",
'01-steve-02.wav':"Come on. I'm not scared of the dark.",
'scene06-steve-a.wav':'Okay, this is actually pretty nice.',
'scene06-hero-a.wav':'Told you.',
'scene06-steve-b.wav':'Not bad for something we built in a snowstorm.',
'scene06-hero-b.wav':"You're welcome.",
'lines/07-steve-01.wav':'Hey?', 'lines/07-hero-01.wav':'Yeah?',
'lines/07-steve-02.wav':"I wasn't actually that comfortable outside.",
'lines/07-hero-02.wav':'I know.', 'lines/07-steve-03.wav':'How?',
'lines/07-hero-03.wav':"You're my little brother. I can tell. Don't worry. I'm here.",
'scene08-steve.wav':'Did you hear that?', 'scene08-hero.wav':'Stay here.',
}

def segment(source, output, a, b):
    with wave.open(str(source),'rb') as inp:
        params=inp.getparams();rate=inp.getframerate();total=inp.getnframes()
        lo=max(0,min(total,round(a*rate)));hi=total if b is None else min(total,round(b*rate))
        if lo>=hi:raise ValueError(f'invalid segment: {source} {a} {b}')
        inp.setpos(lo);frames=inp.readframes(hi-lo)
    with wave.open(str(output),'wb') as out:out.setparams(params);out.writeframes(frames)

def audible_window(path):
    """Return first/last active 20 ms window for a PCM dialogue file."""
    with wave.open(str(path),'rb') as src:
        rate=src.getframerate();channels=src.getnchannels();width=src.getsampwidth()
        count=src.getnframes();raw=src.readframes(count)
    if width!=2 or not count:return 0.0,count/max(rate,1)
    samples=np.frombuffer(raw,dtype='<i2').astype(np.float32)
    if channels>1:samples=samples.reshape(-1,channels).mean(axis=1)
    hop=max(1,int(rate*.01));win=max(hop,int(rate*.02))
    env=np.array([np.sqrt(np.mean(samples[i:i+win]**2)) for i in range(0,len(samples)-win+1,hop)])
    if not len(env) or not np.any(env):return 0.0,count/rate
    threshold=max(48.0,float(env.max())*.015)
    active=np.flatnonzero(env>threshold)
    if not len(active):return 0.0,count/rate
    return max(0.0,active[0]*hop/rate),min(count/rate,(active[-1]*hop+win)/rate)

def add_caption(seq,start,end,text,channel=3,audio_path=None):
    start=int(start);end=int(end)
    if audio_path and Path(audio_path).is_file():
        lead,tail=audible_window(audio_path)
        # Show the phrase a few frames before onset and retain a short reading
        # tail, but don't leave captions up over long source silence.
        clip_start=start
        start=max(clip_start,clip_start+round(lead*60)-2)
        end=min(end,clip_start+round(tail*60)+4)
    if end<=start:end=start+1
    image=subtitle_asset(text)
    strip=seq.strips.new_image(name='Minecraft subtitle: '+text,filepath=str(image),channel=channel,frame_start=start)
    strip.frame_final_end=end
    strip.transform.scale_x=1/3;strip.transform.scale_y=1/3
    return strip

def add_dialogue(seq,project,out):
    out.mkdir(parents=True,exist_ok=True)
    for index,(frame,filename,a,b,text) in enumerate(CUES):
        src=project/'audio'/filename;dest=out/f'cue_{index:02}.wav';segment(src,dest,a,b)
        strip=seq.strips.new_sound(name=f'provisional dialogue {index:02}',filepath=str(dest),channel=2,frame_start=frame)
        strip.sound.pack();strip.volume=.8
        add_caption(seq,frame,strip.frame_final_end,text,audio_path=dest)
    # Previously packed one-line takes; captions now follow audible phrase bounds.
    for strip in list(seq.strips):
        if strip.type!='SOUND' or ': ' not in strip.name:continue
        filename=strip.name.split(': ',1)[1];text=CAPTIONS.get(filename)
        if text:add_caption(seq,strip.frame_final_start,strip.frame_final_end,text,audio_path=strip.sound.filepath)
