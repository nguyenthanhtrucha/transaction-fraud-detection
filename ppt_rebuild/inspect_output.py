from pathlib import Path
from zipfile import ZipFile
import re, xml.etree.ElementTree as ET
p=Path(r'E:\OU\YEAR3\DOAN\transaction-fraud-detection\ppt_rebuild\output\Bao_ve_do_an_Giam_sat_giao_dich_hoan_thien_UI.pptx')
print('PPT', p, p.exists())
with ZipFile(p) as z:
    slides=sorted([n for n in z.namelist() if n.startswith('ppt/slides/slide') and n.endswith('.xml')], key=lambda n:int(re.search(r'slide(\d+)\.xml', n).group(1)))
    print('slides', len(slides))
    for i,n in enumerate(slides,1):
        root=ET.fromstring(z.read(n)); ns={'a':'http://schemas.openxmlformats.org/drawingml/2006/main'}
        texts=[node.text for node in root.findall('.//a:t', ns) if node.text]
        if 20 <= i <= 27 or i in (34,35):
            print(f'--- {i}: ' + ' | '.join(texts)[:900])
