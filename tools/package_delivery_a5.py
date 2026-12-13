#!/usr/bin/env python3
"""Package the frozen Rev A.5 D1 artifacts and a compact rebuilding source tree."""
from pathlib import Path
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'deliverables/Rev_A5_D1'
ZIP_PATH = ROOT / 'deliverables/M30C_Rev_A5_D1_Package.zip'
PREFIX = 'M30C_Rev_A5_D1/'

SOURCE = {
    'source/README.md': 'tools/README-delivery-a5.md',
    'source/tools/README-delivery-a5.md': 'tools/README-delivery-a5.md',
    'source/tools/requirements-delivery-a5.txt': 'tools/requirements-delivery-a5.txt',
    'source/tools/build_delivery_cad_a5.py': 'tools/build_delivery_cad_a5.py',
    'source/tools/build_delivery_pdf_a5.py': 'tools/build_delivery_pdf_a5.py',
    'source/tools/build_delivery_webgl_a5.py': 'tools/build_delivery_webgl_a5.py',
    'source/tools/export_delivery_glb_a5.py': 'tools/export_delivery_glb_a5.py',
    'source/webgl/viewer_template_a5.html': 'webgl/viewer_template_a5.html',
    'source/cad/fit-parameters.json': 'deliverables/Rev_A5_D1/parameters.json',
    'source/deliverables/Rev_A5_D1/parameters.json': 'deliverables/Rev_A5_D1/parameters.json',
}

def record(path, zip_path, repo_path):
    data = path.read_bytes()
    return {'path': zip_path, 'repository_path': repo_path,
            'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}

def main():
    required = ['M30C_Adapter_Rev_A5_D1.stp', 'M30C_Rev_A5_D1_Drawings.pdf',
                'M30C_Rev_A5_D1_WebGL.html', 'README.md', 'parameters.json',
                'model_metrics.json', 'model_mesh.json', 'delivery_validation.json',
                'M30C_Rev_A5_D1.glb', 'glb_validation.json', 'webgl_validation.json']
    for name in required:
        assert (OUT / name).is_file(), name
    files = sorted(p for p in OUT.iterdir() if p.is_file() and p.name != 'manifest.json')
    manifest = {
        'delivery_id': 'Rev_A5_D1', 'date': '2026-12-13', 'units': 'mm',
        'path_base': 'M30C_Rev_A5_D1 ZIP root',
        'excludes': ['manifest.json (this manifest)', 'outer ZIP archive'],
        'files': [record(p, p.name, str(p.relative_to(ROOT))) for p in files],
        'sources': [record(ROOT / rp, zp, rp) for zp, rp in SOURCE.items()],
    }
    (OUT / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    with zipfile.ZipFile(ZIP_PATH, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for p in files + [OUT / 'manifest.json']:
            archive.write(p, PREFIX + p.name)
        for zp, rp in SOURCE.items():
            archive.write(ROOT / rp, PREFIX + zp)
    with zipfile.ZipFile(ZIP_PATH) as archive:
        assert archive.testzip() is None
        for item in manifest['files'] + manifest['sources']:
            data = archive.read(PREFIX + item['path'])
            assert len(data) == item['bytes']
            assert hashlib.sha256(data).hexdigest() == item['sha256']
        count = len(archive.namelist())
    data = ZIP_PATH.read_bytes()
    print(json.dumps({'path': str(ZIP_PATH), 'entries': count, 'bytes': len(data),
                      'sha256': hashlib.sha256(data).hexdigest()}, ensure_ascii=False))

if __name__ == '__main__':
    main()
