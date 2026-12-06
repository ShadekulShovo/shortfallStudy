"""Checks the files in original/ against data_manifest.csv (size and sha256).
usage: python scripts/verify_originals.py [ORIG]    (default: original, run from the repository root)"""
import csv, hashlib, sys
from pathlib import Path
orig = Path(sys.argv[1] if len(sys.argv) > 1 else 'original')
bad = missing = ok = 0
with open('data_manifest.csv', newline='') as fh:
    for r in csv.DictReader(fh):
        p = orig / r['path_under_original']
        if not p.is_file():
            missing += 1; print('MISSING', r['path_under_original']); continue
        h = hashlib.sha256()
        with open(p, 'rb') as f:
            for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
        if h.hexdigest() == r['sha256']: ok += 1
        else: bad += 1; print('DIFFERENT', r['path_under_original'])
print(f'{ok} match, {bad} different, {missing} missing')
sys.exit(1 if bad or missing else 0)
