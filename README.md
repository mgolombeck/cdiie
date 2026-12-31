<div align="center">

# CD//e &nbsp;·&nbsp; CD//gs

### The audio CD player your Apple II never had

*Real CD-ROM drive · Titles from the Internet · The album cover on the spinning disc*

![Platform](https://img.shields.io/badge/platform-Apple%20IIe%20%7C%20Apple%20IIgs-6e5494)
![CPU](https://img.shields.io/badge/CPU-65C02%20%7C%2065C816-blue)
![System](https://img.shields.io/badge/runs%20on-ProDOS%208-informational)
![Version](https://img.shields.io/badge/version-1.0.10-brightgreen)
![Compiler](https://img.shields.io/badge/built%20with-cc65-orange)
![Network](https://img.shields.io/badge/network-Uthernet%20II%20%7C%20CoGS%20%7C%20FujiNet%20%7C%20WiFi%20modem-9cf)
[![License: GPL v3](https://img.shields.io/badge/license-GPLv3-blue.svg)](LICENSE)

| CD//e for the 128K Apple IIe | CD//gs for the Apple IIgs |
|:---:|:---:|
| <img src="docs/preview.gif" width="420" alt="CD//e in double hi-res, the disc is turning"> | <img src="docs/preview_gs.gif" width="420" alt="CD//gs in super hi-res, the disc is turning"> |
| double hi-res | super hi-res |

**[💾 Download](https://github.com/mgolombeck/cdiie/releases)** · **[📕 CD//e manual (PDF)](docs/CDIIE_User_Manual_v1.0.10.pdf)** · **[📘 CD//gs manual (PDF)](docs/CDIIGS_User_Manual_v1.0.10.pdf)** · **[🔧 How it works](docs/DEVELOPMENT.md)** · **[🐞 Report a problem](https://github.com/mgolombeck/cdiie/issues)**

</div>

---

Put an audio CD into the SCSI CD-ROM drive of your Apple II. The program reads the disc, goes to the
Internet through your network card, finds artist, album and titles, fetches the cover, **prints it onto
the disc on the screen** and lets it spin while the music plays. On a computer from the 1980s.

## Contents

- [Highlights](#highlights)
- [Screenshots](#screenshots)
- [What you need](#what-you-need)
- [Getting started](#getting-started) · [Updating](#updating)
- [Keys](#keys)
- [How well is it tested?](#how-well-is-it-tested) · [What is new](CHANGELOG.md)
- [Questions and answers](#questions-and-answers)
- [Building it yourself](#building-it-yourself)
- [Bonus: CD sound through the Ensoniq?](#bonus-cd-sound-through-the-ensoniq)
- [Credits](#credits) · [License](#license)

## Highlights

| | |
|---|---|
| 🎵 **A complete player** | Play, pause, previous, next, 10 seconds back and forward, any title by its number, shuffle, repeat, and a program of your own |
| 🌍 **Titles by themselves** | Artist, album, titles, year and genre from an Internet title server |
| 💿 **Cover on the disc** | The album cover is printed onto the turning disc, or shown in fine detail on the whole screen |
| 💾 **Works offline, too** | Everything found is saved on disk and is there at once the next time |
| 🔌 **Finds your hardware** | SCSI card, drive and network card are detected, in nearly every case without any settings |
| 🖱️ **Keyboard, mouse, joystick** | Click the bar to jump to any place in a title |
| ⚡ **No DMA needed** | With Apple's SCSI cards the program talks to the SCSI chip itself, so it gets along with accelerators that cannot do DMA |
| 🎬 **No drive? No problem** | Press <kbd>D</kbd> for a demonstration |

## Screenshots

| Apple IIe | Apple IIgs |
|:---:|:---:|
| <img src="docs/manual/img/2e_play.png" width="400" alt="Player on the Apple IIe"><br>Playing, with the cover on the disc | <img src="docs/manual/img/gs_play.png" width="400" alt="Player on the Apple IIgs"><br>Playing, with the cover on the disc |
| <img src="docs/manual/img/2e_cover.png" width="400" alt="Large cover on the Apple IIe"><br>The cover on the whole screen | <img src="docs/manual/img/gs_cover.png" width="400" alt="Large cover on the Apple IIgs"><br>The cover on the whole screen |
| <img src="docs/manual/img/2e_splash.png" width="400" alt="Start-up picture on the Apple IIe"><br>Daniel's start-up picture | <img src="docs/manual/img/gs_list.png" width="400" alt="Track list on the Apple IIgs"><br>Track list with a program |

<sub>The pictures come from the emulator in this repository. The CD “Expansion Slot” by “Vertical Sync” does not exist, and neither does its cover.</sub>

## What you need

| | CD//e | CD//gs |
|---|---|---|
| **Computer** | Enhanced Apple IIe (65C02) with 128K | Apple IIgs, ROM 01 or 03, 512K of free memory |
| **Disk** | 5.25" (140K), 3.5" (800K) or hard disk | 3.5" (800K) or hard disk |
| **Mouse** | AppleMouse card, optional | Built in |

**SCSI card**

| Card | Set-up |
|---|---|
| Apple II High-Speed SCSI Card | found by itself |
| Apple II SCSI Card (Rev. C) and its clone GGLabs A2SCSI | found by itself |
| RamFAST, ROM 3.00 or later | found by itself |
| CMS SCSI II and others with an NCR 5380 | choose its slot in the settings |

**CD-ROM drive:** AppleCD SC, SC Plus, 150 or 300, or another drive that knows the audio commands of SCSI-2.
Drives differ in the commands they accept. The player tries several, so there is nothing to set.

> [!IMPORTANT]
> The sound comes out of the **drive**, not out of the computer. Connect your headphones or speakers there.

**Network, for titles and covers (optional):** Uthernet II, CoGS, FujiNet, or a WiFi modem with hardware
handshake: on a Super Serial Card, on the IIgs also on the modem or printer port.

## Getting started

1. **Download** the ZIP for your computer from the [releases](https://github.com/mgolombeck/cdiie/releases), or take a disk image from here:

   | Image | For |
   |---|---|
   | [`CDIIE_140K.po`](disk/CDIIE_140K.po) | Apple IIe, 5.25" disk |
   | [`CDIIE_800K.po`](disk/CDIIE_800K.po) | Apple IIe, 3.5" disk |
   | [`CDIIGS_800K.po`](disk/CDIIGS_800K.po) | Apple IIgs, 3.5" disk |

2. **Start** your computer from it. Or copy all files into a folder of your hard disk and start `CD.SYSTEM`.
3. **Put in a CD** and press <kbd>Space</kbd>. That is all.

On the IIe leave the disk in the drive: parts of the program are loaded when they are needed.
On the IIgs set the slots of the SCSI and network cards to “Your Card” in the Control Panel.

### Updating

From a floppy or a disk image: use the new image. On a hard disk: replace **all** files except `CD.CONF` (your settings)
and the folder `CDDB` (saved titles and covers). <kbd>?</kbd> shows the version at the top right.
The [changelog](CHANGELOG.md) says what is new.

## Keys

| Key | | Key | |
|---|---|---|---|
| <kbd>Space</kbd> | Play / pause | <kbd>T</kbd> | Track list and program |
| <kbd>S</kbd> | Stop | <kbd>I</kbd> | Look up titles and cover again |
| <kbd>P</kbd> <kbd>N</kbd> | Previous / next title | <kbd>C</kbd> | Cover on the whole screen |
| <kbd>R</kbd> <kbd>F</kbd> | 10 seconds back / forward | <kbd>A</kbd> | Cover on the disc on / off |
| <kbd>1</kbd> … <kbd>99</kbd> | Title number | <kbd>L</kbd> | Next drive |
| <kbd>E</kbd> | Eject / load | <kbd>O</kbd> | Settings and network test |
| <kbd>Z</kbd> | Shuffle | <kbd>V</kbd> | Drive log |
| <kbd>X</kbd> | Repeat title / disc / off | <kbd>?</kbd> | Help |
| <kbd>←</kbd> <kbd>→</kbd> <kbd>Return</kbd> | Choose and press a button | <kbd>Q</kbd> | Quit, the music plays on |

The [CD//e manual](docs/CDIIE_User_Manual_v1.0.10.pdf) and the [CD//gs manual](docs/CDIIGS_User_Manual_v1.0.10.pdf) explain everything, with pictures.

## How well is it tested?

| | Real hardware | Emulator |
|---|:---:|:---:|
| **CD//e** with High-Speed SCSI Card, AppleCD 300, Uthernet II | ✅ | ✅ |
| **CD//e** with other SCSI cards, drives and network cards | not yet | ✅ |
| **CD//gs** with High-Speed SCSI Card, AppleCD 300, Uthernet II | ✅ | ✅ |
| **CoGS** network card in an Apple IIgs | ✅ | ✅ |
| CD-ROM drive MATSHITA CR-8005 | ✅ | ✅ |
| **CD//gs** with other SCSI cards, drives and network cards | not yet | ✅ |

**You have one of these machines? Please try it and [tell us](https://github.com/mgolombeck/cdiie/issues) how it went**,
good or bad. If the drive does something strange, press <kbd>V</kbd> at once and take a photo of the drive log.

## Questions and answers

<details>
<summary><b>The time runs, but I hear nothing</b></summary>

The CD is played by the drive itself. Connect headphones or speakers to the drive and turn up its volume control.
</details>

<details>
<summary><b>Does it need the Internet?</b></summary>

No. Without a network card it plays just as well, only without names and covers. What has been found once is
saved in the folder `CDDB` and works offline.
</details>

<details>
<summary><b>Which servers does it talk to?</b></summary>

`freedb.dbpoweramp.com` or `gnudb.gnudb.org` for the titles, `api.deezer.com` for the address of the cover, and
`wsrv.nl`, which makes the picture small enough for an Apple II. If Deezer does not know the album, `wsrv.nl` gets the
picture from a picture search (Bing). The manual says what each of them gets. All of
this is unencrypted. You can switch the network off in the settings.
</details>

<details>
<summary><b>Can I use it in an emulator?</b></summary>

Yes, with the demonstration (<kbd>D</kbd>). Most emulators have no CD-ROM drive with sound. In GSSquared the
Uthernet II works; it takes a few seconds longer there until the connection is up.
</details>

<details>
<summary><b>My CD is not in the database</b></summary>

“Disc … not in the database” means that neither title server knows it. It plays without names; they cannot be
typed in so far. “Title servers do not answer” says nothing about the CD: press <kbd>I</kbd> later to try again.
</details>

<details>
<summary><b>The music stops or starts again after 3 minutes and 38 seconds</b></summary>

That was a bug with the AppleCD 300, corrected in version 1.0.3. Please [update](#updating).
</details>

<details>
<summary><b>After FF or REW the music starts again several times</b></summary>

That was a bug with the drive MATSHITA CR-8005, corrected in version 1.0.6. Please [update](#updating).
</details>

<details>
<summary><b>The big cover stays coarse in its lower part</b></summary>

That was a bug with a CoGS card in the IIgs, corrected in version 1.0.10. Please [update](#updating). With another card
the network was too slow or the connection was lost: press <kbd>C</kbd> once more.
</details>

<details>
<summary><b>The names of the titles are cut off after 31 letters</b></summary>

Since version 1.0.8 they have up to 60 letters. Names that an earlier version has saved are looked up again as soon as
the CD is in the drive and there is a network.
</details>

<details>
<summary><b>The player hangs at “Connecting”</b></summary>

[Update](#updating) to version 1.0.7 or later. If it still happens, start again and press <kbd>O</kbd> while the
start-up picture is shown: the settings then open before any search. Choose your network card there, or “Off”.
</details>

<details>
<summary><b>My CoGS card is not found</b></summary>

Use version 1.0.5 or later. Earlier ones took the card for a disk drive. On the IIgs its slot must be set to
“Your Card” in the Control Panel.
</details>

<details>
<summary><b>The drive log says REFUSED. Is my drive broken?</b></summary>

No. An AppleCD 300 refuses the first command for playing (`$47 PLAY 05 24 00 REFUSED`), and the player then uses
another one (`$48 PLAY TITLE`). The manual explains the drive log line by line.
</details>

## Building it yourself

You need [cc65](https://cc65.github.io/) 2.19 and Python 3 with Pillow.

```sh
./build.sh          # Apple IIe
gs/build.sh         # Apple IIgs
./test/run.sh       # all tests of both versions
```

If `loader.system` of cc65 is not found, give its path in the variable `LOADER`. The build takes the boot blocks
and ProDOS from the disk image that is already in `disk/`.

The tests need a C compiler, but **no Apple ROMs**: the repository has its own small emulators of the IIe and
the IIgs, with SCSI card, CD-ROM drive, mouse, joystick, all four network cards and a tiny Internet. More than 900
checks run in them, from slow and stubborn drives to a full disk.

```mermaid
flowchart LR
    CD[("Audio CD")] --> DR["SCSI drive"]
    DR -->|sound| SP["Speakers"]
    DR <-->|commands and table of contents| P["CD//e or CD//gs"]
    P <-->|network card| T["Title server"]
    P <-->|network card| C["Cover search"]
    P --> SC["Screen: cover on the spinning disc"]
    P <--> F[("Folder CDDB: saved titles and covers")]
```

| Folder | Contents |
|---|---|
| [`src/`](src) | The program: C and 65C02 assembly, screen and disk builders |
| [`gs/`](gs) | What is different on the IIgs: 65816 graphics, screen, mouse |
| [`art/`](art) | Daniel's disk with the screens and fonts |
| [`tools/`](tools) | Converters for the graphics |
| [`test/`](test) | Emulators and tests |
| [`disk/`](disk) | Finished disk images |
| [`docs/`](docs) | Manuals, and [`DEVELOPMENT.md`](docs/DEVELOPMENT.md) about the inner workings |
| [`sound/`](sound) | The CD sound test, see below |

## Bonus: CD sound through the Ensoniq?

Could an Apple IIgs read the music itself over the SCSI cable and play it with its own sound chip? The disk
[`CDSOUND_800K.po`](disk/CDSOUND_800K.po) tries it: it measures how fast the data arrives and plays 30 seconds.
This is an experiment and has only run in the emulator so far.

> [!WARNING]
> Do not press <kbd>D</kbd> (true DMA) in this test if an AppleSqueezer is installed, the computer may hang.
> Read [`README_SOUND.txt`](docs/README_SOUND.txt) first.

## Credits

- **Daniel, 8 Bit Shack**: the idea, screen design, start-up pictures, and patient testing on a real IIe and a real
  IIgs. His photos of the drive log solved the riddle of the AppleCD 300
- **Marc Golombeck**: program, and testing on a real IIgs with a CoGS card
- The engine comes from the CD player of [GS/OS95](https://github.com/mgolombeck/gsos95) and was rewritten for the 65C02

## License

[GNU General Public License v3](LICENSE). ProDOS and the fonts belong to their owners and are not covered by it.
Apple, Apple IIe, Apple IIgs, AppleCD and ProDOS are trademarks of Apple Inc. This project has no connection with
Apple, Deezer or the other services named here.

<div align="center">

*Made for the Apple II, in 2026.*

</div>
