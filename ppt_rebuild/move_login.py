from pathlib import Path
from pptx import Presentation
p=Path(r'E:\OU\YEAR3\DOAN\transaction-fraud-detection\ppt_rebuild\output\Bao_ve_do_an_Giam_sat_giao_dich_hoan_thien_UI.pptx')
prs=Presentation(p)
sldIdLst=prs.slides._sldIdLst
last=sldIdLst[-1]
sldIdLst.remove(last)
sldIdLst[22].addprevious(last)
prs.save(p)
print(p)
