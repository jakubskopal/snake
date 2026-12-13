#!/bin/sh
# Fetch a datasheet for every chip on the board into toycpu/datasheets/ (the copies are
# committed; this refetches any that are missing). The drawings link the same addresses: modlib.DS.
# DM9368 is discontinued; its only copy online sits behind a page that refuses scripts,
# so open its link in a browser instead.
cd "$(dirname "$0")/../datasheets" || exit 1
TI=https://www.ti.com/lit/ds/symlink
while read chip url; do
  [ -s "$chip.pdf" ] || curl -sfL -A "Mozilla/5.0" -o "$chip.pdf" "$url" || echo "failed: $chip $url"
done <<LIST
74x00 $TI/sn74hc00.pdf
74x02 $TI/sn74hc02.pdf
74x04 $TI/sn74hc04.pdf
74x08 $TI/sn74hc08.pdf
74x10 $TI/sn74hc10.pdf
74x21 $TI/sn74hc21.pdf
74x27 $TI/sn74hc27.pdf
74x74 $TI/sn74hc74.pdf
74x86 $TI/sn74hc86.pdf
74x154 $TI/cd74hc154.pdf
74x157 $TI/sn74hc157.pdf
74x161 $TI/sn74hc161.pdf
74x189 https://eater.net/datasheets/74189.pdf
74x244 $TI/sn74hc244.pdf
74x283 $TI/cd74hc283.pdf
74x377 $TI/sn74hc377.pdf
555 $TI/ne555.pdf
28C64 https://ww1.microchip.com/downloads/en/DeviceDoc/doc0270.pdf
LIST
