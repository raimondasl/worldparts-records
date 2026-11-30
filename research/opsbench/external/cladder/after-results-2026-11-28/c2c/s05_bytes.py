"""Byte-level check: the corrected test file with CRLF row ends turned into LF, against the
original. Read-only. Usage: python -I -B -X utf8 s05_bytes.py ORIGINAL CORRECTED"""
import sys, hashlib
o = open(sys.argv[1], 'rb').read(); c = open(sys.argv[2], 'rb').read()
n = c.replace(b'\r\n', b'\n')
print('lengths', len(o), len(c), len(n))
d = [i for i in range(min(len(o), len(n))) if o[i] != n[i]]
print('differing bytes after CRLF->LF', len(d), 'values', sorted({(o[i:i+1], n[i:i+1]) for i in d}))
print('sha256 normalised', hashlib.sha256(n).hexdigest())
