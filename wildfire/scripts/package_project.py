"""Create a self-contained ZIP and SHA-256 manifest without local virtualenvs."""
from __future__ import annotations
from datetime import datetime, timezone
import hashlib, json
import os
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT=Path(__file__).resolve().parents[1]
ZIP_PATH=ROOT.parent/'wildfire_spread_risk_mapping.zip'
MANIFEST=ROOT/'data/reports/phase_11_export_manifest.json'
SKIP_DIRS={'.venv','.pytest_cache','__pycache__','work','.git'}
SKIP_FILES={'.env',ZIP_PATH.name}

def files():
    for base,dirs,names in os.walk(ROOT):
        dirs[:]=[d for d in dirs if d not in SKIP_DIRS]
        for name in sorted(names):
            path=Path(base)/name
            if name in SKIP_FILES or path.suffix=='.pyc': continue
            yield path

def main():
    listed=[]
    for path in files():
        if path==MANIFEST: continue
        digest=hashlib.sha256()
        with path.open('rb') as f:
            for chunk in iter(lambda:f.read(1024*1024),b''): digest.update(chunk)
        listed.append({'path':path.relative_to(ROOT).as_posix(),'size_bytes':path.stat().st_size,'sha256':digest.hexdigest()})
    MANIFEST.parent.mkdir(parents=True,exist_ok=True)
    MANIFEST.write_text(json.dumps({'generated_at_utc':datetime.now(timezone.utc).isoformat(),'project':'Wildfire Spread & Risk Mapping System','zip_file':ZIP_PATH.name,'excluded':['.venv','__pycache__','*.pyc','.pytest_cache','.env'],'files':listed},indent=2),encoding='utf-8')
    with ZipFile(ZIP_PATH,'w',ZIP_DEFLATED,compresslevel=6) as archive:
        for path in files(): archive.write(path,Path(ROOT.name)/path.relative_to(ROOT))
    print(json.dumps({'zip':str(ZIP_PATH),'zip_bytes':ZIP_PATH.stat().st_size,'manifest':str(MANIFEST),'files':len(listed)},indent=2))

if __name__=='__main__': main()
