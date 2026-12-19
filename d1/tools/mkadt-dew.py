#!/usr/bin/env python3
"""Headless Redmi 15C / POCO C85 diagnostic ADT: OUT.adt [--dump] [--qemu].
Only CPU0 is exposed. No storage, input, userland or display devices.
Physical layout is a packaging candidate, not authorization to boot a phone.
"""
import hashlib, os, struct, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adt  # noqa: E402

# p15apg recovery recorded normal memory 0x4d100000..0x6fffffff;
# reserve only the aligned inner window, below TEE at 0x70000000.
# A real handoff must independently validate the live DT reservations.
PHYS_BASE = 0x50000000
MEM_SIZE = 0x20000000
# Panic log buffer carved from the TOP of the managed range, exposed as
# /pram + /chosen/embedded-panic-log-size (see upstream mkadt.py comment).
PANIC_LOG_SIZE = 0x100000
# /arm-io children are relative to this; must not be 0 (serial_init bails)
SOC_BASE = 0x01000000

# Static vendor DT; CPU0 redistributor and timer confirmed by recovery.
GICD, GICD_SIZE = 0x0c000000, 0x40000
GICR, GICR_SIZE = 0x0c040000, 0x200000
VTIMER_INTID = 27
TIMEBASE = 13000000

A55_FREQ = 1701000000
DEW_ECID = 0x4445570000000001  # synthetic, not a device identifier
CHIP_ID = 0x8015

# QEMU virt (-M virt,gic-version=3 -cpu cortex-a76): GICD/GICR and the
# generic timer's CNTFRQ (the vtimer INTID is the standard 27 like dew).
QEMU_GICD, QEMU_GICR, QEMU_TIMEBASE = 0x08000000, 0x080a0000, 62500000

BOOT_MANIFEST_HASH = hashlib.sha384(b'dew boot manifest').digest()

u32 = lambda *v: struct.pack('<%dI' % len(v), *v)
u64 = lambda *v: struct.pack('<%dQ' % len(v), *v)
cstr = lambda s: s.encode() + b'\0'


def node(name, props=(), children=()):
    n = adt.Node()
    n.props = [('name', 0, cstr(name))] + [(k, 0, v) for k, v in props]
    n.children = list(children)
    return n


def build(seed=None, qemu=False):
    phys_base, mem_size = PHYS_BASE, MEM_SIZE
    # Panic log carved off the top so the kernel never allocates over it.
    panic_base = phys_base + mem_size - PANIC_LOG_SIZE
    mem_size -= PANIC_LOG_SIZE
    gicd, gicr, timebase = (QEMU_GICD, QEMU_GICR, QEMU_TIMEBASE) if qemu \
        else (GICD, GICR, TIMEBASE)
    seed = seed if seed is not None else os.urandom(64)
    phandle = iter(range(1, 1000))
    ph = lambda: ('AAPL,phandle', u32(next(phandle)))

    chosen = node('chosen', [
        ph(),
        ('dram-base', u64(phys_base)),
        ('dram-size', u64(mem_size)),
        ('random-seed', seed),
        ('debug-enabled', u32(1)),
        ('embedded-panic-log-size', u32(PANIC_LOG_SIZE)),
        ('firmware-version', cstr('dew-shim')),
        ('system-firmware-version', cstr('dew-shim')),
        # iBoot stand-ins carried over from the sweet port (same iOS
        # userland): mount -P 1 boot manifest, libimg4 crypto algorithm.
        ('boot-manifest-hash', BOOT_MANIFEST_HASH),
        ('crypto-hash-method', cstr('sha2-384')),
        # IOPlatformUUID from a synthetic ECID (not the phone's) + A11 chip-id.
        ('unique-chip-id', struct.pack('<Q', DEW_ECID)),
        ('chip-id', u32(CHIP_ID)),
        # Dev-fused, undemoted security tuple (same as sweet; see mkadt.py).
        ('certificate-production-status', u32(0)),
        ('effective-production-status-ap', u32(0)),
        ('certificate-security-mode', u32(1)),
        ('effective-security-mode-sep', u32(1)),
    ], [node('memory-map', [ph()])])

    # DT reg values and recovery MPIDRs are 0, 0x100, ..., 0x700.
    cpu = node('cpu0', [
        ph(), ('device_type', cstr('cpu')),
        ('compatible', cstr('mediatek,mt6768') + cstr('ARM,v8')),
        ('reg', u32(0)), ('cpu-id', u32(0)), ('cluster-id', u32(0)),
        ('cluster-type', u32(0)), ('die-cluster-id', u32(0)),
        ('cluster-core-id', u32(0)), ('l2-cache-id', u32(0)), ('l3-cache-id', u32(0)),
        ('state', cstr('running')), ('timebase-frequency', u32(timebase)),
        ('clock-frequency', u32(A55_FREQ)), ('peripheral-frequency', u32(timebase)),
        ('fixed-frequency', u32(timebase)),
    ])
    cpus = node('cpus', [ph(), ('#address-cells', u32(1)),
                         ('#size-cells', u32(0))], [cpu])

    gic = node('gic', [
        ph(),
        ('compatible', cstr('arm,gic-v3')),
        ('interrupt-controller', b''),
        ('virtual-timer-intid', u32(VTIMER_INTID if not qemu else 27)),
        ('reg', u64(gicd - SOC_BASE, 0x10000 if qemu else GICD_SIZE,
                    gicr - SOC_BASE, 0xf60000 if qemu else GICR_SIZE)),
    ])
    arm_io = node('arm-io', [
        ph(),
        ('device_type', cstr('dew-io')),
        ('compatible', cstr('dew-io') + cstr('arm-io')),
        ('#address-cells', u32(2)),
        ('#size-cells', u32(2)),
        ('ranges', u64(0, SOC_BASE, 0x100000000 - SOC_BASE)),
    ], [gic])

    pram = node('pram', [ph(), ('reg', u64(panic_base) + u64(PANIC_LOG_SIZE))])

    # Identity of the iPhone X userland + dew platform strings. The
    # kernel binary is the SWEET machine config, whose platform expert
    # matches 'xiaomi,sweet' — that string stays until the dew platform
    # patch replaces the match list.
    return node('device-tree', [
        ph(),
        ('compatible', cstr('D22AP') + cstr('iPhone10,3') + cstr('xiaomi,dew')
         + cstr('xiaomi,sweet') + cstr('mediatek,mt6768') + cstr('AppleARM')),
        ('model', cstr('iPhone10,3')),
        ('target-type', cstr('D22')),
        ('target-sub-type', cstr('D22AP')),
        ('manufacturer', cstr('Apple Inc.')),
        ('#address-cells', u32(2)),
        ('#size-cells', u32(2)),
    ], [chosen, cpus, arm_io, pram, node('defaults', [('pmap-max-asids', u32(0x4000))])])


if __name__ == '__main__':
    root = build(qemu='--qemu' in sys.argv)
    blob = adt.serialize(root)
    open(sys.argv[1], 'wb').write(blob)
    if '--dump' in sys.argv:
        adt.dump(adt.parse(blob)[0])
    print(f'{sys.argv[1]}: {len(blob)} bytes', file=sys.stderr)
