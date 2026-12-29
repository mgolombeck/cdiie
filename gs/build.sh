#!/bin/sh
# Builds CD//gs, the version for the Apple IIgs, and its disk image. Same needs as ../build.sh
#   gs/build.sh         everything
#   gs/build.sh prog    program only
set -e
cd "$(dirname "$0")/.."; B=build/gs; mkdir -p $B build/art
if [ "$1" != prog ] || [ ! -f $B/GS.FRAMES ]; then
  [ -f build/art/SPLASH.SHR* ] 2>/dev/null || python3 tools/extract.py art/New2.po build/art > /dev/null
  python3 gs/mkgs.py > /dev/null
fi
cd src; B=../build/gs
ca65 -t apple2enh -D GS=1 -o $B/gfx.o ../gs/gsgfx.s
for f in scsi sys unpack; do ca65 -t apple2enh -D GS=1 -o $B/$f.o $f.s; done
for f in main cd net info titles cover panel find; do
  cc65 -t apple2enh -D GS=1 -Or -Cl -o $B/$f.s $f.c; ca65 -t apple2enh -o $B/$f.o $B/$f.s
done
ld65 -C ../gs/cdgs.cfg -o $B/CD.as -m $B/cd.map -Ln $B/cd.lbl $B/main.o $B/cd.o $B/net.o $B/info.o \
  $B/titles.o $B/cover.o $B/panel.o $B/find.o $B/gfx.o $B/scsi.o $B/sys.o $B/unpack.o apple2enh.lib
cp ../disk/CDIIE_800K.po $B/boot.po
python3 mkdisk.py ../disk/CDIIGS_800K.po 1600 CDIIGS $B/boot.po gs
