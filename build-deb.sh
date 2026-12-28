#!/bin/sh
# Arma el .deb en una carpeta temporal: solo entra lo que la app necesita.
set -eu
umask 022
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
VERSION=2.1.1-1
OUT=${1:-"$HERE/indiepop-radio_${VERSION}_all.deb"}
STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT
chmod 755 "$STAGE"
DESTDIR="$STAGE" PREFIX=/usr sh "$HERE/install.sh"
install -D -m 644 "$HERE/packaging/copyright" "$STAGE/usr/share/doc/indiepop-radio/copyright"
mkdir -p "$STAGE/usr/share/man/man1" "$STAGE/DEBIAN"
gzip -9nc "$HERE/packaging/changelog" > "$STAGE/usr/share/doc/indiepop-radio/changelog.Debian.gz"
gzip -9nc "$HERE/packaging/indiepop-radio.1" > "$STAGE/usr/share/man/man1/indiepop-radio.1.gz"
SIZE=$(du -sk "$STAGE/usr" | cut -f1)
sed "s/@VERSION@/$VERSION/; s/@SIZE@/$SIZE/" "$HERE/packaging/control" > "$STAGE/DEBIAN/control"
(cd "$STAGE" && find usr -type f -exec md5sum {} + > DEBIAN/md5sums)
dpkg-deb --build --root-owner-group "$STAGE" "$OUT"
