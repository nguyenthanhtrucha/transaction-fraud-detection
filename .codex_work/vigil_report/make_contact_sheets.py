from __future__ import annotations

import math
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def natural_key(path: Path):
    nums = re.findall(r"\d+", path.stem)
    return int(nums[-1]) if nums else 0


def main(input_dir: str, output_dir: str, per_sheet: int = 4, thumb_width: int = 700):
    source = Path(input_dir)
    dest = Path(output_dir)
    dest.mkdir(parents=True, exist_ok=True)
    files = sorted(source.glob("page-*.png"), key=natural_key)
    cols = 2
    rows = math.ceil(per_sheet / cols)
    margin = 28
    label_h = 42
    font = ImageFont.truetype("arial.ttf", 24)
    for start in range(0, len(files), per_sheet):
        batch = files[start:start + per_sheet]
        thumbs = []
        for path in batch:
            im = Image.open(path).convert("RGB")
            h = round(im.height * thumb_width / im.width)
            thumbs.append((path, im.resize((thumb_width, h), Image.Resampling.LANCZOS)))
        cell_h = max(im.height for _, im in thumbs) + label_h
        sheet = Image.new("RGB", (cols * thumb_width + (cols + 1) * margin, rows * cell_h + (rows + 1) * margin), "#d8d8d8")
        draw = ImageDraw.Draw(sheet)
        for idx, (path, im) in enumerate(thumbs):
            c = idx % cols
            r = idx // cols
            x = margin + c * (thumb_width + margin)
            y = margin + r * (cell_h + margin)
            page_no = natural_key(path)
            draw.rectangle([x, y, x + thumb_width, y + label_h], fill="white")
            draw.text((x + 10, y + 8), f"Trang {page_no}", fill="black", font=font)
            sheet.paste(im, (x, y + label_h))
        out = dest / f"sheet-{start // per_sheet + 1:02d}.jpg"
        sheet.save(out, quality=88, optimize=True)
        print(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 4, int(sys.argv[4]) if len(sys.argv) > 4 else 700)
