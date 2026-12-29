# CD//e and CD//gs

An audio CD player for the 128K Apple IIe in double hi-res graphics, and for the Apple IIgs
in super hi-res. It drives a real
SCSI CD-ROM drive, looks up the titles on the Internet, and prints the album cover onto
the spinning disc.

| Apple IIe | Apple IIgs |
|---|---|
| ![CD//e](docs/preview.gif) | ![CD//gs](docs/preview_gs.gif) |

Screen design: Daniel (8 Bit Shack). The engine comes from the CD player of
[GS/OS95](https://github.com/mgolombeck/gsos95), rewritten for the 65C02.

**Version 1.0**, 29 December 2026. **Manuals:** [CD//e (PDF)](docs/CDIIE_User_Manual_v1.0.pdf) ·
[CD//gs (PDF)](docs/CDIIGS_User_Manual_v1.0.pdf). Finished disks: see the releases, or `disk/`.

CD//e runs on a real IIe with an Apple High-Speed SCSI Card, an
AppleCD 300 and an Uthernet II. The other cards have only been tested in the emulator
in `test/` so far, and so has the IIgs version.

## Features
- Play, pause, previous, next, 10 seconds back and forward, shuffle, repeat, program
- Artist, album, titles, year and genre from a CDDB server
- Album cover on the disc and on the whole screen
- Titles and covers are saved on disk and work offline afterwards
- Keyboard, mouse and joystick

## What you need
- An enhanced Apple IIe (65C02) with 128K, or an Apple IIgs with 512K of free memory
- A SCSI card:

  | Card | Found |
  |---|---|
  | Apple II High-Speed SCSI Card | by itself |
  | Apple II SCSI Card (Rev. C), and its clone GGLabs A2SCSI | by itself |
  | RamFAST, ROM 3.00 or later | by itself |
  | CMS SCSI II and others with an NCR 5380 at $C0n0 | choose the slot in the settings (O) |

- An AppleCD SC, SC Plus or 150, or a SCSI-2 drive such as the AppleCD 300.
  The sound comes from the drive's own audio output.
- For titles and covers: Uthernet II, CoGS, FujiNet, or a WiFi modem on a Super Serial
  Card (with RTS/CTS handshake)

No drive? Press D for a demonstration.

| ![Large cover](docs/manual/img/gs_cover.png) | ![Track list](docs/manual/img/gs_list.png) |
|---|---|

## Start
IIe: boot `disk/CDIIE_140K.po` or `disk/CDIIE_800K.po`. IIgs: boot `disk/CDIIGS_800K.po`. Or copy all files of the disk into a
folder on your hard disk and start `CD.SYSTEM` there. On the IIe the disk must stay in the drive.
Press ? for the keys. The manuals explain everything, `docs/README_DISK.txt` is a short version.

## Build
cc65 2.19 and Python 3 with Pillow:

    ./build.sh          # IIe
    gs/build.sh         # IIgs
    ./test/run.sh       # tests of both

If `loader.system` of cc65 is not found, give its path in the variable `LOADER`.
The tests need a C compiler, but no ROMs. The build takes the boot blocks and ProDOS from
the disk image that is already in `disk/`.

| Folder | Contents |
|---|---|
| `src/` | the program: C and 65C02 assembly, screen and disk builders |
| `gs/` | what is different on the IIgs: 65816 graphics, screen, mouse |
| `art/` | Daniel's disk with the screens and fonts |
| `tools/` | converters for the graphics |
| `test/` | IIe and IIgs emulators with SCSI and network cards, tests |
| `disk/` | finished disk images |
| `docs/` | the manuals; `DEVELOPMENT.md`: how it works inside |
| `docs/manual/` | makes the manuals: `shots.py gs`, `shots.py 2e`, `make_manual.py` (needs WeasyPrint) |
| `sound/` | CD sound test for the IIgs, see below |

## License
GPL v3, see `LICENSE`. ProDOS and the Apple fonts belong to Apple and are not covered by it.

## CD sound test for the IIgs

`disk/CDSOUND_800K.po` checks whether an IIgs can read an audio CD over SCSI and play it with the
Ensoniq. See `docs/README_SOUND.txt`. Only tested in the emulator so far.
