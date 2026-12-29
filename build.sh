#!/bin/sh
# Builds the program and both disk images. Needs cc65 2.19 and Python 3 with Pillow.
#   ./build.sh          everything
#   ./build.sh prog     program only (after a first complete build)
set -e
cd "$(dirname "$0")"; B=build; mkdir -p $B/art
if [ "$1" != prog ] || [ ! -f $B/CD.DATA ]; then
  python3 tools/extract.py art/New2.po $B/art > /dev/null
  python3 tools/shr.py > /dev/null
  python3 src/mkassets.py
fi
cd src; B=../build
for f in gfx scsi sys unpack; do ca65 -t apple2enh -o $B/$f.o $f.s; done
for f in main cd net info titles cover panel find; do
  cc65 -t apple2enh -Or -Cl -o $B/$f.s $f.c; ca65 -t apple2enh -o $B/$f.o $B/$f.s
done
ld65 -C cd2e.cfg -o $B/CD.as -m $B/cd.map -Ln $B/cd.lbl $B/main.o $B/cd.o $B/net.o $B/info.o \
  $B/titles.o $B/cover.o $B/panel.o $B/find.o $B/gfx.o $B/scsi.o $B/sys.o $B/unpack.o apple2enh.lib
# boot blocks and PRODOS are taken from the image that is there
cp ../disk/CDIIE_800K.po $B/boot.po
python3 mkdisk.py ../disk/CDIIE_140K.po 280 CDIIE $B/boot.po
python3 mkdisk.py ../disk/CDIIE_800K.po 1600 CDIIE $B/boot.po
