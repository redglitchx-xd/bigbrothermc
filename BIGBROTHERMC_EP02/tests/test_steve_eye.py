"""Check the requested single-eye Steve skin edit against the Herobrine atlas."""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
with Image.open(ROOT / "textures" / "Steve.png") as source:
    steve = source.convert("RGBA")
with Image.open(ROOT / "textures" / "herobrine.png") as source:
    herobrine = source.convert("RGBA")

if steve.size != (64, 64) or herobrine.size != (64, 64):
    raise SystemExit("Expected classic 64x64 Minecraft skin atlases.")
# Front face is x=8..15, y=8..15. In atlas order the wearer's right eye is
# the first two-pixel eye at x=9..10, row 12; only its blue pixel was changed.
if steve.getpixel((10, 12)) != herobrine.getpixel((10, 12)):
    raise SystemExit("Steve's wearer-right eye does not match Herobrine white.")
if steve.getpixel((13, 12))[:3] == (255, 255, 255):
    raise SystemExit("The other eye was also changed; only the right eye was requested.")
print("PASS: Steve's wearer-right eye is white like Herobrine; opposite eye is preserved.")
