from pathlib import Path
from zipfile import ZipFile
import re
import xml.etree.ElementTree as ET

def slide_number(name: str) -> int:
    return int(re.search(r"slide(\d+)\.xml", name).group(1))

for raw in ["Bao_ve_do_an_Giam_sat_giao_dich.pptx", r"C:\Users\hangu\Downloads\Bao_ve_do_an_Giam_sat_giao_dich.pptx"]:
    path = Path(raw)
    print("PPT", path, path.exists())
    if not path.exists():
        continue
    with ZipFile(path) as zf:
        slides = sorted([name for name in zf.namelist() if name.startswith("ppt/slides/slide") and name.endswith(".xml")], key=slide_number)
        print("slides", len(slides))
        for index, name in enumerate(slides, start=1):
            root = ET.fromstring(zf.read(name))
            ns = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
            texts = [node.text for node in root.findall(".//a:t", ns) if node.text]
            print(f"--- {index}: " + " | ".join(texts)[:600])
