from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn


def text_of_cell(cell):
    return " | ".join(p.text.strip() for p in cell.paragraphs if p.text.strip())


def main(path_str: str, mode: str = "full"):
    path = Path(path_str)
    doc = Document(path)
    data = {
        "path": str(path),
        "paragraphs": [],
        "tables": [],
        "sections": [],
        "inline_shapes": len(doc.inline_shapes),
        "styles": [],
        "headers": [],
        "footers": [],
    }
    for i, p in enumerate(doc.paragraphs):
        txt = p.text.strip()
        if txt or p._p.xpath('.//w:drawing|.//w:pict|.//w:fldSimple|.//w:instrText'):
            data["paragraphs"].append({
                "i": i,
                "style": p.style.name if p.style else None,
                "text": txt,
                "align": str(p.alignment),
                "has_image": bool(p._p.xpath('.//w:drawing|.//w:pict')),
                "field_codes": [n.text for n in p._p.xpath('.//w:instrText')],
            })
    for ti, table in enumerate(doc.tables):
        rows = []
        for row in table.rows:
            rows.append([text_of_cell(c) for c in row.cells])
        data["tables"].append({"i": ti, "style": table.style.name if table.style else None, "rows": rows})
    for si, sec in enumerate(doc.sections):
        data["sections"].append({
            "i": si,
            "start_type": str(sec.start_type),
            "page_width": sec.page_width,
            "page_height": sec.page_height,
            "left_margin": sec.left_margin,
            "right_margin": sec.right_margin,
            "top_margin": sec.top_margin,
            "bottom_margin": sec.bottom_margin,
            "header_distance": sec.header_distance,
            "footer_distance": sec.footer_distance,
        })
        data["headers"].append([p.text for p in sec.header.paragraphs])
        data["footers"].append([p.text for p in sec.footer.paragraphs])
    used = sorted({p.style.name for p in doc.paragraphs if p.style})
    for name in used:
        s = doc.styles[name]
        data["styles"].append({
            "name": name,
            "type": str(s.type),
            "font": s.font.name,
            "size": s.font.size,
            "bold": s.font.bold,
            "italic": s.font.italic,
        })
    with zipfile.ZipFile(path) as z:
        data["package_parts"] = sorted(z.namelist())
        data["media"] = [
            {"name": n, "size": z.getinfo(n).file_size}
            for n in z.namelist() if n.startswith("word/media/")
        ]
        data["has_numbering"] = "word/numbering.xml" in z.namelist()
        data["has_comments"] = "word/comments.xml" in z.namelist()
        data["has_footnotes"] = "word/footnotes.xml" in z.namelist()
    if mode == "outline":
        compact = {
            "path": data["path"],
            "paragraph_count": len(doc.paragraphs),
            "table_count": len(doc.tables),
            "inline_shapes": data["inline_shapes"],
            "section_count": len(doc.sections),
            "outline": [
                p for p in data["paragraphs"]
                if p["style"].startswith("Heading")
                or (p["text"].isupper() and len(p["text"]) <= 120)
            ],
            "tables": [
                {"i": t["i"], "style": t["style"], "rows": len(t["rows"]), "first_rows": t["rows"][:2]}
                for t in data["tables"]
            ],
            "sections": data["sections"],
            "headers": data["headers"],
            "footers": data["footers"],
            "media_count": len(data["media"]),
            "fields": [p for p in data["paragraphs"] if p["field_codes"]],
            "package_feature_flags": {
                "numbering": data["has_numbering"],
                "comments": data["has_comments"],
                "footnotes": data["has_footnotes"],
            },
        }
        print(json.dumps(compact, ensure_ascii=False, indent=2, default=str))
    elif mode == "text":
        for p in data["paragraphs"]:
            print(f"[{p['i']:04d}] {p['style']}: {p['text']}")
        for t in data["tables"]:
            print(f"\n[TABLE {t['i']}] {t['style']}")
            for row in t["rows"]:
                print(" || ".join(row))
    else:
        print(json.dumps(data, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "full")
