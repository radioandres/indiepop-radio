#!/bin/sh
# Instalación estándar: DESTDIR (raíz temporal) y PREFIX (/usr o /app).
set -eu
umask 022
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
ROOT="${DESTDIR:-}${PREFIX:-/usr}"
ID=uy.com.indiepopradio.Player
put() { install -D -m "${3:-644}" "$HERE/$1" "$ROOT/$2"; }

put indiepop-radio bin/indiepop-radio 755
for f in "$HERE"/indiepop/*.py; do put "indiepop/${f##*/}" "share/indiepop-radio/indiepop/${f##*/}"; done
put data/indie-pop-logo.png share/indiepop-radio/indie-pop-logo.png
for f in "$HERE"/data/fonts/*.ttf "$HERE"/data/fonts/OFL.txt; do put "data/fonts/${f##*/}" "share/indiepop-radio/fonts/${f##*/}"; done
for s in 16 22 24 32 48 64 128 256 512; do put "data/icons/$s.png" "share/icons/hicolor/${s}x$s/apps/$ID.png"; done
put "packaging/$ID.desktop" "share/applications/$ID.desktop"
put "packaging/$ID.metainfo.xml" "share/metainfo/$ID.metainfo.xml"
