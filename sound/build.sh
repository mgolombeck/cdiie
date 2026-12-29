#!/bin/sh
# Builds the CD sound test for the Apple IIgs: disk/CDSOUND_800K.po
set -e
cd "$(dirname "$0")"; B=../build/cdsound; mkdir -p $B
python3 mk.py
ca65 -t apple2enh -o $B/tone.o $B/tone.s
ca65 -t apple2enh -o $B/quit.o quit.s
ca65 -t apple2enh -D GS=1 -o $B/da.o da.s
ca65 -t apple2enh -D GS=1 -D STREAM=1 -o $B/scsi.o ../src/scsi.s
cc65 -t apple2enh -Or -Cl -o $B/test.s test.c; ca65 -t apple2enh -o $B/test.o $B/test.s
ld65 -C cdsound.cfg -o $B/CD.as -m $B/cd.map -Ln $B/cd.lbl $B/test.o $B/scsi.o $B/da.o $B/tone.o $B/quit.o apple2enh.lib
cd ../src
python3 mkdisk.py ../disk/CDSOUND_800K.po 1600 CDSOUND ../disk/CDIIE_800K.po sound
