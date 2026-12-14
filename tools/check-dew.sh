#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
flags=(--target=aarch64-linux-gnu -ffreestanding -mgeneral-regs-only -mstrict-align -fsyntax-only -DDEW)
clang "${flags[@]}" -DDEW_SYNTAX_ONLY mtkloader/mtkloader.c
if clang "${flags[@]}" mtkloader/mtkloader.c 2>&1 | grep -q 'dew: missing verified LK layout'; then echo 'dew: syntax OK; image blocked'; else exit 1; fi
