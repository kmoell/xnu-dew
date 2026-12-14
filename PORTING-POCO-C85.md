# POCO C85 port status

Target: Xiaomi POCO C85, codename `dew`, MediaTek MT6768. This is a porting workspace forked from `oosexgang/hakios-xnu-kernel`, branch `mtk`, commit `a962798418fa1ebaa06554a69955803860907c6b`.

## Verified

- Source device-tree artifact: `mt6768-devs/android_device_xiaomi_dew-kernel`, branch `lineage-23.2`, commit `aa3e63b0a84ba43222d10b80cba32eda538b747e`, `images/dtb/mt6768.dtb`, SHA-256 `be0f049a55a52689feac66cc84f3904fc66526a6dc067975a129c1a6eddbf4f2`.
- The device tree identifies MT6768, Cortex-A55 cores 0–5 and Cortex-A75 cores 6–7, GICv3 at `0x0c000000` / redistributor `0x0c040000`, MSDC0 eMMC at `0x11230000`, watchdog at `0x10007000`, UART at `0x11002000`, and display OVL0 at `0x1400b000`.
- CI successfully compiled the upstream XNU 8796.121.2 port for ARM64 and packaged the Mach-O kernel in XNUP. Artifact: `dew-kernel-only-not-flashable`, GitHub Actions run 49246608982. This is a kernel-only build, not a device-ready image.

## Not established for POCO C85

The upstream `mtk` bootloader and its constants are for Infinix Hot 20 (X6826B), not POCO C85. Do not run its loader or flash its images on C85. In particular, framebuffer base/pitch, panel dimensions, ramoops ranges, available DRAM, boot image load/chain addresses, marker/panic log memory, RAM layout, display setup, clock writes, partition configuration, touch controller and system image layout remain unknown for this handset. The checked-in upstream `mtkloader` and `xnu/files` still explicitly name and configure X6826B. Upstream RAM/addresses and PLL programming have not been qualified against C85 and must not be assumed safe.

## Next measurement

On C85, collect `adb shell getprop ro.product.device`, `adb shell cat /proc/iomem`, `adb shell wm size`, `adb shell cat /proc/cpuinfo`, `adb shell cat /sys/firmware/devicetree/base/model`, and `adb pull /sys/firmware/fdt c85.dtb` (if exposed; otherwise export `/sys/firmware/devicetree/base` with `dtc`). Keep stock `boot`, `vendor_boot`, `dtbo`, and firmware originals. Extract the matching `boot` and `vendor_boot` images and verify boot header/addresses before designing any chain loader. Read reserved-memory and ramoops nodes, display framebuffer node, CPU topology, GIC and storage nodes from the matching live DT. Verify display scanout and actual memory ranges in a reversible Android-side diagnostic before any XNU boot. A matching recovery route and bootloader unlock are required before any flashing experiment.

Only after these facts are recorded in a named C85 device config should the loader be parameterized and built. Kernel CI success proves compilation, not boot, hardware compatibility, or a successful C85 run.
