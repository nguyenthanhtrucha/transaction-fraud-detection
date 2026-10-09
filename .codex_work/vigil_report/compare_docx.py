from __future__ import annotations

import hashlib
import sys
import zipfile
from collections import Counter

from docx import Document
from docx.oxml.ns import qn
from lxml import etree


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def part_hashes(path):
    with zipfile.ZipFile(path) as z:
        return {n: sha(z.read(n)) for n in z.namelist()}


def fmt_length(v):
    return None if v is None else {"emu": int(v), "pt": round(v.pt, 2), "cm": round(v.cm, 3)}


def style_info(doc, name):
    s = doc.styles[name]
    pf = s.paragraph_format
    return {
        "name": name,
        "base": s.base_style.name if s.base_style else None,
        "font": s.font.name,
        "size": fmt_length(s.font.size),
        "bold": s.font.bold,
        "italic": s.font.italic,
        "color": str(s.font.color.rgb) if s.font.color and s.font.color.rgb else None,
        "align": str(pf.alignment),
        "left_indent": fmt_length(pf.left_indent),
        "first_line_indent": fmt_length(pf.first_line_indent),
        "space_before": fmt_length(pf.space_before),
        "space_after": fmt_length(pf.space_after),
        "line_spacing": str(pf.line_spacing),
        "keep_with_next": pf.keep_with_next,
        "page_break_before": pf.page_break_before,
    }


def doc_summary(path):
    doc = Document(path)
    styles = [n for n in ["Normal", "Title", "Heading 1", "Heading 2", "Heading 3", "Caption", "table of figures"] if n in doc.styles]
    para_styles = Counter(p.style.name if p.style else "" for p in doc.paragraphs)
    run_fonts = Counter()
    run_sizes = Counter()
    para_align = Counter()
    para_lines = Counter()
    for p in doc.paragraphs:
        para_align[str(p.alignment)] += 1
        para_lines[str(p.paragraph_format.line_spacing)] += 1
        for r in p.runs:
            if r.text.strip():
                run_fonts[str(r.font.name)] += len(r.text)
                run_sizes[str(r.font.size)] += len(r.text)
    return {
        "styles": {n: style_info(doc, n) for n in styles},
        "paragraph_style_counts": para_styles.most_common(),
        "direct_run_fonts_by_chars": run_fonts.most_common(12),
        "direct_run_sizes_by_chars": run_sizes.most_common(12),
        "paragraph_alignments": para_align.most_common(),
        "direct_line_spacing": para_lines.most_common(),
    }


def style_xml_summary(path):
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    with zipfile.ZipFile(path) as z:
        root = etree.fromstring(z.read("word/styles.xml"))
    result = {}
    defaults = root.find("w:docDefaults", ns)
    result["docDefaults"] = etree.tostring(defaults, encoding="unicode") if defaults is not None else None
    for sid in ["Normal", "Title", "Heading1", "Heading2", "Heading3", "Caption", "NormalWeb", "tableoffigures"]:
        node = root.xpath(f"w:style[@w:styleId='{sid}']", namespaces=ns)
        if node:
            result[sid] = etree.tostring(node[0], encoding="unicode")
    return result


def main(a, b):
    ah = part_hashes(a)
    bh = part_hashes(b)
    names = sorted(set(ah) | set(bh))
    focus = [
        n for n in names if n in {
            "word/styles.xml", "word/numbering.xml", "word/settings.xml",
            "word/theme/theme1.xml", "word/fontTable.xml", "word/footer1.xml",
            "word/endnotes.xml", "word/footnotes.xml"
        } or n.startswith("word/fonts/")
    ]
    print("PART COMPARISON")
    for n in focus:
        state = "same" if ah.get(n) == bh.get(n) else "different"
        print(f"{state:9s} {n}")
    print("\nTEMPLATE SUMMARY")
    print(doc_summary(a))
    print("\nTEMPLATE STYLE XML")
    print(style_xml_summary(a))
    print("\nSOURCE SUMMARY")
    print(doc_summary(b))
    print("\nSOURCE STYLE XML")
    print(style_xml_summary(b))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
