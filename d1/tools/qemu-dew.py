#!/usr/bin/env python3
"""D1 headless smoke: require XNU itself to mark the return from arm_vm_init."""
import argparse
import json
from pathlib import Path
import runpy
import struct
import subprocess
import tempfile
import time

import mkpayload

virt = runpy.run_path(str(Path(__file__).with_name('qemu-sweet.py')))
MAGIC = 0x4445575452433031
REQUIRED = sum(1 << s for s in (1, 2, 3, 4, 5, 6, 7, 10, 11, 12, 13, 14, 15))
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from decode_dew_trace import unpack


def decode(data):
    result = unpack(data)
    result['pass_d1'] &= (int(result['mask'], 16) & REQUIRED) == REQUIRED
    return result


def prepare(payload, trace_va):
    if virt['payload_data'](payload, trace_va, 32) != struct.pack('<4Q', MAGIC, 0, 0, 0):
        raise ValueError('expected initialized D1 trace, not a baseline kernel')
    base, image, ba, entry = virt['build_image'](payload)
    va, _, off, size = struct.unpack_from('<4Q', payload, 16)
    tree = payload[off:off + size]
    if b'xiaomi,dew\0' not in tree or b'sweet-fbcon\0' in tree or b'msdc' in tree:
        raise ValueError('not a headless dew ADT')
    if base != 0x50000000 or ba + 0x4000 > 0x6ff00000:
        raise ValueError('unexpected D1 RAM window')
    ram = bytearray(image)
    ram[ba - base + 40:ba - base + 88] = bytes(48)  # no boot_args.Video
    return base, ram, virt['stub'](ba, entry), base + trace_va - va


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kernel', type=Path)
    parser.add_argument('payload', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    names = subprocess.check_output(['llvm-nm', '--defined-only', args.kernel], text=True)
    symbols = [int(line.split()[0], 16) for line in names.splitlines()
               if line.split()[-1:] == ['_dew_diag']]
    if len(symbols) != 1:
        raise SystemExit('missing unique _dew_diag: require DEVELOPMENT + dew 0097')
    payload = args.payload.read_bytes()
    _, _, off, size = struct.unpack_from('<4Q', payload, 16)
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        adt = d / 'virt.adt'
        adt.write_bytes(payload[off:off + size])
        if mkpayload.build(args.kernel, adt, 'cpus=1 -noprogress')[0] != payload:
            raise SystemExit('kernel or D1 boot arguments do not match payload')
        base, ram, stub, trace = prepare(payload, symbols[0])
        (d / 'ram').write_bytes(ram)
        (d / 'stub').write_bytes(stub)
        mon = str(d / 'qmp')
        pc = virt['STUB_PA']
        cmd = ['qemu-system-aarch64', '-M', 'virt,gic-version=3', '-cpu', 'cortex-a76',
               '-m', '1G', '-smp', '1', '-display', 'none', '-serial', 'none', '-no-reboot',
               '-qmp', f'unix:{mon},server,nowait',
               '-device', f'loader,file={d}/ram,addr={base:#x},force-raw=on',
               '-device', f'loader,file={d}/stub,addr={pc:#x},force-raw=on',
               '-device', f'loader,addr={pc:#x},cpu-num=0']
        with subprocess.Popen(cmd) as proc:
            try:
                time.sleep(20)
                if proc.poll() is not None:
                    raise SystemExit(f'QEMU exited early: {proc.returncode}')
                _, regs = virt['qmp'](mon, 'stop', 'info registers',
                                      pmemsave=(trace, 288, str(d / 'trace')))
                (out / 'regs.txt').write_text(regs)
                trace_data = (d / 'trace').read_bytes()
                (out / 'trace.bin').write_bytes(trace_data)
                result = decode(trace_data)
                print(result)
                (out / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
                return 0 if result['pass_d1'] else 1
            finally:
                proc.kill()


if __name__ == '__main__':
    raise SystemExit(main())
