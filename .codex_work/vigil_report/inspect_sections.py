from __future__ import annotations

import sys
import zipfile
from lxml import etree

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS = {"w": W, "r": R}


def w(tag):
    return f"{{{W}}}{tag}"


def text(el):
    return "".join(el.xpath(".//w:t/text()", namespaces=NS)).strip()


def main(path):
    with zipfile.ZipFile(path) as z:
        root = etree.fromstring(z.read("word/document.xml"))
        rel_root = etree.fromstring(z.read("word/_rels/document.xml.rels"))
        rels = {r.get("Id"): r.get("Target") for r in rel_root}
        paras = root.xpath("//w:body/w:p", namespaces=NS)
        print(f"BODY PARAGRAPHS: {len(paras)}")
        for i, p in enumerate(paras):
            if p.xpath(".//w:br[@w:type='page']|.//w:lastRenderedPageBreak", namespaces=NS):
                print(f"PAGE BREAK marker at body p {i}: '{text(p)[:80]}'")
        for i, p in enumerate(paras):
            sect = p.find("w:pPr/w:sectPr", NS)
            if sect is None:
                continue
            prev = text(paras[i - 1]) if i else ""
            print(f"\nSECTION BREAK after body p {i}: current='{text(p)[:80]}' prev='{prev[:80]}'")
            dump_sect(sect, rels)
        final = root.find("w:body/w:sectPr", NS)
        print("\nFINAL SECTION")
        dump_sect(final, rels)
        for name in sorted(n for n in z.namelist() if n.startswith("word/footer") and n.endswith(".xml")):
            footer = etree.fromstring(z.read(name))
            print(f"\n{name}: text='{text(footer)}' fields={footer.xpath('.//w:instrText/text()', namespaces=NS)}")


def dump_sect(sect, rels):
    pg = sect.find("w:pgNumType", NS)
    print("  pgNumType:", None if pg is None else {etree.QName(k).localname: v for k, v in pg.attrib.items()})
    for ref in sect.findall("w:footerReference", NS):
        rid = ref.get(f"{{{R}}}id")
        print("  footer:", ref.get(w("type")), rid, rels.get(rid))
    for ref in sect.findall("w:headerReference", NS):
        rid = ref.get(f"{{{R}}}id")
        print("  header:", ref.get(w("type")), rid, rels.get(rid))


if __name__ == "__main__":
    main(sys.argv[1])
