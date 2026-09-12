"""Package source only; never include local secrets, runtimes or customer data."""
from pathlib import Path
import hashlib
import os
import zipfile

ROOT = Path(__file__).resolve().parents[1]
EXCLUDE_DIRS = {'.venv','.local','node_modules','.npm-cache','__pycache__','.pytest_cache','.git','dist'}

def main():
    paths=[]
    for current, dirs, files in os.walk(ROOT):
        dirs[:]=sorted(d for d in dirs if d not in EXCLUDE_DIRS)
        for name in sorted(files):
            if (name.startswith('.env') and name!='.env.example') or name.endswith(('.pyc','.log','.zip')):
                continue
            if name in {'.coverage','SOURCE_MANIFEST.txt'}: continue
            paths.append(Path(current)/name)
    package_dir=ROOT/'.local/packages'
    package_dir.mkdir(parents=True, exist_ok=True)
    # Generated integrity list: kept next to the zip and at its root, never in docs/.
    manifest=package_dir/'SOURCE_MANIFEST.txt'
    manifest.write_text('\n'.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT).as_posix()}' for p in paths)+'\n',encoding='utf-8')
    target=package_dir/'transaction-monitoring-fraud-detection-source.zip'
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as archive:
        for path in paths:
            archive.write(path, 'transaction-fraud-detection/'+path.relative_to(ROOT).as_posix())
        archive.write(manifest, 'transaction-fraud-detection/SOURCE_MANIFEST.txt')
    with zipfile.ZipFile(target) as archive:
        assert archive.testzip() is None
    print(f'{target}: {len(paths)+1} files; {target.stat().st_size} bytes')

if __name__=='__main__': main()
