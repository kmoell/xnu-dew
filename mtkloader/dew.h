#pragma once
/* dew, mt6768-devs aa3e63b0: physical MMIO addresses from base DTB. */
#define BOARD_ID "dew"
#define XNU_CORES 1
#define XNU_CHECKPOINT 10
#define XNU_ROOT_EMMC 0
#define XNU_EXTRA_ARGS "cpus=1"
#define MENU_DEFAULT_XNU 0
/* No fallback to X6826B addresses. Even a syntax test cannot link. */
#ifndef DEW_SYNTAX_ONLY
#error "dew: missing verified LK layout, DRAM, panel and ramoops; no boot image"
#else
#define UNKNOWN(name) extern const uint64_t name
UNKNOWN(XNU_PHYS_BASE); UNKNOWN(XNU_MEM_SIZE); UNKNOWN(KERNEL_PA);
UNKNOWN(CHAIN_STUB_PA); UNKNOWN(MARKER_PA); UNKNOWN(PANIC_LOG_BASE);
UNKNOWN(PANIC_LOG_SIZE); UNKNOWN(RAMOOPS_CONSOLE); UNKNOWN(RAMOOPS_CONSOLE_SIZE);
UNKNOWN(RAMOOPS_PMSG); UNKNOWN(RAMOOPS_PMSG_SIZE); UNKNOWN(LK_FB_BASE);
UNKNOWN(LK_FB_SIZE); UNKNOWN(LK_FB_PITCH); UNKNOWN(PANEL_H);
#define PANEL_W 720u /* syntax-only console buffer width; not a measured pitch */
#undef UNKNOWN
#endif
