"""Technical checks for representative Episode 2 visual-review frames."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean, pstdev

from PIL import Image, ImageDraw

EXPECTED = {
    "forest": 720,
    "forest-transition": 2581,
    "lake-reflection": 3300,
    "storm": 5200,
    "storm-dialogue": 5580,
    "shelter-build": 6600,
    "doorway-reaction": 8820,
    "santa-hat": 9361,
    "interior-conversation": 11100,
    "bed-rest": 10860,
    "cliffhanger": 12180,
    "cliffhanger-hold": 12450,
}

# Extremely conservative per-shot lower bounds: the cliffhanger may be dim,
# but an exterior shelter-construction shot must not collapse into black.
MIN_MEAN_LUMINANCE = {
    "forest": 12.0,
    "forest-transition": 12.0,
    "lake-reflection": 8.0,
    "storm": 8.0,
    "storm-dialogue": 8.0,
    "shelter-build": 10.0,
    "doorway-reaction": 6.0,
    "santa-hat": 6.0,
    "interior-conversation": 6.0,
    "bed-rest": 6.0,
    "cliffhanger": 4.0,
    "cliffhanger-hold": 4.0,
}
MAX_NEAR_BLACK_FRACTION = {
    "forest": .96,
    "forest-transition": .96,
    "lake-reflection": .96,
    "storm": .96,
    "storm-dialogue": .96,
    "shelter-build": .70,
    "doorway-reaction": .96,
    "santa-hat": .96,
    "interior-conversation": .96,
    "bed-rest": .96,
    "cliffhanger": .98,
    "cliffhanger-hold": .98,
}


def inspect(path: Path):
    with Image.open(path) as source:
        image = source.convert("RGB")
        width, height = image.size
        sample = image.resize((180, 320), Image.Resampling.BILINEAR)
        values = []
        black = 0
        for r, g, b in sample.getdata():
            luminance = .2126*r + .7152*g + .0722*b
            values.append(luminance)
            if max(r,g,b) <= 3:
                black += 1
        return {
            "resolution": [width,height],
            "mean_luminance_0_255": round(mean(values), 3),
            "luminance_stddev": round(pstdev(values), 3),
            "near_black_fraction": round(black/len(values), 5),
            "file_bytes": path.stat().st_size,
        }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--contact-sheet", type=Path)
    args = parser.parse_args()
    errors = []
    metrics = {}
    images = []
    for name, frame in EXPECTED.items():
        path = args.frames / f"{name}.png"
        if not path.is_file():
            errors.append(f"Missing representative render: {path.name}")
            continue
        result = inspect(path)
        minimum_luminance = MIN_MEAN_LUMINANCE[name]
        maximum_near_black = MAX_NEAR_BLACK_FRACTION[name]
        metrics[name] = {
            "frame": frame,
            **result,
            "minimum_mean_luminance": minimum_luminance,
            "maximum_near_black_fraction": maximum_near_black,
        }
        if result["mean_luminance_0_255"] < minimum_luminance:
            errors.append(
                f"{path.name} appears underexposed: mean luminance "
                f"{result['mean_luminance_0_255']} is below the {minimum_luminance} shot threshold."
            )
        if result["near_black_fraction"] > maximum_near_black:
            errors.append(
                f"{path.name} contains too many near-black pixels: "
                f"{result['near_black_fraction']:.1%} exceeds the {maximum_near_black:.0%} shot threshold."
            )
        if result["resolution"] != [1080,1920]:
            errors.append(f"{path.name} is {result['resolution']}, expected 1080x1920.")
        if result["file_bytes"] < 25_000:
            errors.append(f"{path.name} is implausibly small ({result['file_bytes']} bytes).")
        if result["luminance_stddev"] < 3.0:
            errors.append(f"{path.name} has almost no image contrast; possible blank render.")
        if result["near_black_fraction"] > .98:
            errors.append(f"{path.name} is almost entirely black.")
        images.append((name, Image.open(path).convert("RGB")))

    if args.contact_sheet and images:
        thumb_w, thumb_h = 270, 480
        margin, label_h, columns = 18, 32, 3
        rows = (len(images) + columns - 1) // columns
        sheet = Image.new(
            "RGB",
            (columns*thumb_w+(columns+1)*margin,
             rows*(thumb_h+label_h)+(rows+1)*margin),
            (24,28,34),
        )
        draw = ImageDraw.Draw(sheet)
        for index, (name, image) in enumerate(images):
            col, row = index%columns, index//columns
            x, y = margin+col*(thumb_w+margin), margin+row*(thumb_h+label_h+margin)
            thumb = image.resize((thumb_w,thumb_h), Image.Resampling.LANCZOS)
            sheet.paste(thumb,(x,y))
            draw.text((x,y+thumb_h+7),f"{name} · frame {EXPECTED[name]}",fill=(240,242,246))
            image.close()
        args.contact_sheet.parent.mkdir(parents=True,exist_ok=True)
        sheet.save(args.contact_sheet)

    report = {
        "status": "FAIL" if errors else "PASS_IMAGE_FILE_CHECKS",
        "expected_test_frames": len(EXPECTED),
        "frames": metrics,
        "errors": errors,
        "visual_review": "NOT_PERFORMED_BY_AUTOMATED_METRICS; inspect the contact sheet and actual PNGs before describing a render as visually approved.",
        "dialogue_status": "DRAFT_UNAPPROVED",
        "audio_status": "NO_AUDIO_IN_TEST_FRAMES_OR_PICTURE_MASTER",
    }
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
