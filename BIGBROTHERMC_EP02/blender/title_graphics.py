"""Minecraft atlas lettering for editable transparent 2D VSE overlays.

The atlas was supplied in the repository; publication rights require review.
"""
from pathlib import Path
from hashlib import sha256
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
ASSET=ROOT/'BIGBROTHERMC_EP02'/'assets'
ATLAS_PATH=ROOT/'textures'/'ascii.png'

def _line(text,atlas):
    pieces=[]
    for c in text:
        n=ord(c)
        if n>=128:c='?';n=ord(c)
        glyph=atlas.crop(((n%16)*8,(n//16)*8,(n%16)*8+8,(n//16)*8+8))
        bbox=glyph.getchannel('A').getbbox();width=max(3,bbox[2] if bbox else 3)
        pieces.append((glyph,width))
    width=max(1,sum(w+1 for _,w in pieces)-1)
    line=Image.new('RGBA',(width,8));x=0
    for glyph,w in pieces:
        # Keep the resource-pack bitmap shape while recolouring to clean white.
        colored=Image.new('RGBA',(8,8),(255,255,255,0));colored.putalpha(glyph.getchannel('A'))
        line.alpha_composite(colored,(x,0));x+=w+1
    return line

def draw_lines(lines,path,vertical_position=.10):
    atlas=Image.open(ATLAS_PATH).convert('RGBA')
    glyphs=[_line(text,atlas) for text in lines]
    text_width=max(x.width for x in glyphs)
    scale=max(1,min(12,round(900/text_width)))
    overlay=Image.new('RGBA',(1080,1920));spacing=12*scale
    block_h=(len(glyphs)-1)*spacing+8*scale
    start_y=round((1920-block_h)*vertical_position)
    for i,line in enumerate(glyphs):
        image=line.resize((line.width*scale,line.height*scale),Image.Resampling.NEAREST)
        shadow=Image.new('RGBA',image.size,(0,0,0,0));shadow.putalpha(image.getchannel('A').point(lambda v:round(v*.85)))
        xx=(1080-image.width)//2;yy=start_y+i*spacing
        overlay.alpha_composite(shadow,(xx+scale//2,yy+scale//2));overlay.alpha_composite(image,(xx,yy))
    overlay.save(path,optimize=True)

def _wrap_caption(text,atlas,max_width=158):
    words=text.split();rows=[];current=''
    for word in words:
        candidate=(current+' '+word).strip()
        if current and _line(candidate,atlas).width>max_width:
            rows.append(current);current=word
        else:current=candidate
    if current:rows.append(current)
    return rows or ['']

def subtitle_asset(text):
    """Create one lower-third pixel-font subtitle card at final 1080x1920 size."""
    folder=ASSET/'subtitles';folder.mkdir(parents=True,exist_ok=True)
    path=folder/('caption_'+sha256(text.encode('utf-8')).hexdigest()[:14]+'.png')
    atlas=Image.open(ATLAS_PATH).convert('RGBA');rows=_wrap_caption(text,atlas)
    scale=6;gap=10;pad_x=20;pad_y=14
    lines=[]
    for row in rows:
        base=_line(row,atlas)
        lines.append(base.resize((base.width*scale,8*scale),Image.Resampling.NEAREST))
    box_w=max(line.width for line in lines)+2*pad_x
    box_h=len(lines)*8*scale+(len(lines)-1)*gap+2*pad_y
    overlay=Image.new('RGBA',(1080,1920),(0,0,0,0))
    center_y=1594;left=(1080-box_w)//2;top=center_y-box_h//2
    # Soft translucent black rectangle, pixel font remains crisp on any shot.
    card=Image.new('RGBA',(box_w,box_h),(0,0,0,188));overlay.alpha_composite(card,(left,top))
    y=top+pad_y
    for line in lines:
        x=(1080-line.width)//2
        shadow=Image.new('RGBA',line.size,(0,0,0,0));shadow.putalpha(line.getchannel('A'))
        overlay.alpha_composite(shadow,(x+2,y+2));overlay.alpha_composite(line,(x,y));y+=8*scale+gap
    overlay.save(path,optimize=True)
    return path

def create_title_assets():
    ASSET.mkdir(parents=True,exist_ok=True)
    intro=ASSET/'episode-title-overlay.png';end=ASSET/'continued-overlay.png'
    draw_lines(["I'M NOT SCARED",'OF THE DARK'],intro,vertical_position=.10)
    draw_lines(['TO BE','CONTINUED'],end,vertical_position=.37)
    return intro,end

if __name__=='__main__':create_title_assets()
