Request: «сделай xnu для поко с85»; private GitHub build kmoell/xnu-dew.
See PORTING-POCO-C85.md for measurements and unknowns. Assumes 4G dew, not C85 5G.
Run 49246608982: xnu/apply.sh && xnu-deps/setup.sh, ./xnu-build.sh -j4 -k (workflow step 0; make exit not captured separately). Extracted XNUP parser verified Mach-O ARM64, 16231856 bytes. No root or boot wrapper.
Local NDK 27.2.12479018: bash tools/check-dew.sh exit 0. mtkloader/dew.h (-DDEW) intentionally blocks linking; -DDEW_SYNTAX_ONLY is only for clang syntax checks. Default scripts still target Infinix. No phone test. Next: match stock boot/vendor_boot header, live reserved-memory and iomem before changing the link script or enabling any hardware accesses.
