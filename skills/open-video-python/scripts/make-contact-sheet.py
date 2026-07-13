from __future__ import annotations

import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create a contact sheet from image frames.")
    parser.add_argument("frames_dir", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cols", type=int, default=4)
    parser.add_argument("--thumb-width", type=int, default=360)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    frames = sorted(
        path for path in args.frames_dir.iterdir()
        if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
    )
    if not frames:
        raise SystemExit(f"No image frames found in {args.frames_dir}")

    first = Image.open(frames[0]).convert("RGB")
    ratio = first.height / first.width
    thumb_w = args.thumb_width
    thumb_h = int(thumb_w * ratio)
    label_h = 34
    cols = max(1, args.cols)
    rows = math.ceil(len(frames) / cols)
    sheet = Image.new("RGB", (cols * thumb_w, rows * (thumb_h + label_h)), "white")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()

    for index, path in enumerate(frames):
        image = Image.open(path).convert("RGB").resize((thumb_w, thumb_h))
        x = (index % cols) * thumb_w
        y = (index // cols) * (thumb_h + label_h)
        sheet.paste(image, (x, y))
        draw.text((x + 8, y + thumb_h + 8), path.name, fill=(20, 20, 20), font=font)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.output)


if __name__ == "__main__":
    main()

