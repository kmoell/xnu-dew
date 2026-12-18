#!/usr/bin/env python3
"""Decode D1 trace and (when panic hits early) bounded basic string args."""
import argparse
import json
import struct
from pathlib import Path


def unpack(data):
    if len(data) < 32:
        raise ValueError('trace data truncated')
    magic, mask, last, panic = struct.unpack_from('<4Q', data)
    result = dict(pass_d1=False, magic=f'{magic:#x}', mask=f'{mask:#x}', last=last, panic=panic)
    if len(data) >= 288:
        raw = data[32:288].split(b'\0', 1)[0]
        result['panic_text'] = raw.decode('ascii', errors='replace')
    result['pass_d1'] = magic == 0x4445575452433031 and last == 15 and not panic and (mask >> 15) & 1
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('path', type=Path)
    a = parser.parse_args()
    print(json.dumps(unpack(a.path.read_bytes()), indent=2))
