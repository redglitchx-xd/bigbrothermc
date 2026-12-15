"""WIP dialogue edit from existing takes. Boundaries require listening approval.

Source takes are preserved. Segment times are estimates from silence detection,
not transcript-level forced alignment. Captions are 2D VSE text, provisional.
"""
from pathlib import Path
import wave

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

def add_caption(seq,start,end,text,channel=3):
    effect=seq.strips.new_effect(name='Subtitle: '+text,type='TEXT',channel=channel,frame_start=int(start),length=int(end-start))
    effect.text=text;effect.font_size=22;effect.color=(1,1,1,1);effect.wrap_width=.82;effect.location=(.5,.17)
    effect.use_box=True;effect.box_color=(0,0,0,.72);effect.box_margin=.01
    effect.alignment_x='CENTER';effect.anchor_x='CENTER';effect.anchor_y='CENTER'
    effect.use_shadow=True;effect.shadow_offset=.025;effect.shadow_blur=.12;effect.use_outline=True;effect.outline_width=.06
    return effect

def add_dialogue(seq,project,out):
    out.mkdir(parents=True,exist_ok=True)
    for index,(frame,filename,a,b,text) in enumerate(CUES):
        src=project/'audio'/filename;dest=out/f'cue_{index:02}.wav';segment(src,dest,a,b)
        strip=seq.strips.new_sound(name=f'provisional dialogue {index:02}',filepath=str(dest),channel=2,frame_start=frame)
        strip.sound.pack();add_caption(seq,frame,strip.frame_final_end,text)
    # Previously packed one-line takes; all labels require audio review.
    for strip in list(seq.strips):
        if strip.type!='SOUND' or ': ' not in strip.name:continue
        filename=strip.name.split(': ',1)[1];text=CAPTIONS.get(filename)
        if text:add_caption(seq,strip.frame_final_start,strip.frame_final_end,text)
