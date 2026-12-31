# How CD//e works inside

## Memory
Main memory:

| Address | Use |
|---|---|
| $0200, $0300 | LZW string buffer; order of play and program |
| $0400-$07FF | 80 column text of the panels; on the player's screen the text line being built (screen holes belong to the cards) |
| $0800-$0BFF | ProDOS file buffer |
| $0C00-$1FFF | network buffer, table of contents, titles, text line |
| $2000-$3FFF | screen |
| $4000-$94FF | program and variables |
| $9500-$B3DF | overlay 1: `CD.NET` or `CD.PANEL` |
| $B3E0-$BE3F | overlay 2: `CD.TITLE`, `CD.COVER` or `CD.FIND` |
| $BE40-$BEFF | C stack |
| $D400-$DFFF | language card: everything that reads auxiliary memory, SCSI |

Auxiliary memory: cover 64 x 64 at $0800, color table $1800, twelve positions of the disc
at $4000, LZW tables $8E00, GIF colors $BE00, the empty screen in the language card.
/RAM is taken out of the device list and given back at the end.

`ov(n)` in `main.c` loads an overlay. cc65 puts the string constants at the end of a file,
so code of an overlay needs a source file of its own. Room is tight: look at the map
(`build/cd.map`) before adding something.

## SCSI (`scsi.s`, `cd.c`)
- The program talks to the NCR 5380 itself, byte by byte with REQ/ACK, without DMA and
  without the card's firmware. High-Speed card: $C0nC is set to 0 and restored. Rev. C:
  only $C0nD is written, never $C0nC.
- RamFAST: its SmartPort calls READ $08 and WRITE $09 take any SCSI command.
- Cards with a 5380 that are not Apple's are only touched when their slot is chosen in
  the settings.
- After a jump the drive is left alone for a second (`wait_`): asked for its place too
  early, some stop searching and play from where the laser is. Then `cd_status` compares the
  place with the goal (`tgt`). If it plays elsewhere, `from1` sends it there again, each time
  in another way (`way`: pause, PLAY TRACK/INDEX, SEEK, stop and start). `test/tstur.py` has
  such drives.
- A running disc is never touched because of a doubtful answer (`cd_status`). At a scratch a drive
  may answer the question for its place with errors for a while, or say "not playing", and the
  music goes on. In plain playing it counts as stopped only after about eight seconds of that with
  a place that does not move (at the end twice, in a program four times), and as empty only after
  "no medium" three times. Corrections after a jump (`way`) are made only when it jumped while
  playing. The same disc coming back does not start by itself (`sig`), nor does one after a long
  time without sensible answers (`lost`). `test/tend.py` covers this.
- The CR-8004 in the AppleCD 300 refuses PLAY AUDIO MSF ($47, sense 05/24). PLAY AUDIO(10) ($45)
  works, but plays 16384 blocks (218 s) and then stops. So `from1` uses PLAY AUDIO TRACK/INDEX ($48)
  from the beginning of a title, as GS/OS95 does, else $A5, and $45 only to the end of the title
  (`part`). `plm` remembers what the drive refuses. `test/tlimit.py` has this drive.
- The CR-8005 plays at once after a jump into the middle of a title, but its answers do not fit (seen in a video;
  what it says exactly is not known yet). So such a jump is never repeated: after three seconds the drive is believed.
  If it says "paused" it gets a RESUME; if it names another place, `off` corrects it. Jumps to the beginning of a
  title are still checked (`k_`). `test/tff.py` has such drives.
- The names of the titles share one room (`titles`, 3111 bytes): `tl` bytes for each, 61 with up to 51 titles, else 31.
  `tit(t)` (sys.s) gives the address. `CDDB/T<id>` has version 2; version 1 (32 bytes, 31 letters) is read, but such
  names are looked up again. `test/tnames.py`.
- The frames of the disc (`mkassets.py`, `mkgs.py`) turn as a whole. The rings are round, so only their light turns.
- CoGS: a connection must be read at once, else the card loses bytes (some 25K are kept; CLOSED then has code 9, or the
  socket stays open). Decoding the 216 x 180 picture takes longer, so with `ncard == 2` the IIgs gets it in four strips
  of 45 lines (`STRIP` in cover.c, wsrv.nl crops with cx, cy, cw, ch after resizing), palettes 3 to 6, two tries each.
  The 98 x 180 picture of the IIe is small enough. `test/tbig.py`, `test/tbig2.py`.
- `info_lookup` asks the second title server whenever the first one has not delivered. Only the answer 202
  means "not in the database"; anything else is `NE_SRV`, shown with both HTTP codes (`test/tsrv.py`).
- Key V shows the last commands and answers (`lgo`, `lg3`; `p_log` in `panel.c`), and whether a
  button was pressed by key, joystick or mouse.
- The joystick counts only after it has stood still in the middle for two seconds (`stick`): an
  empty socket may give any value, and "up" would start the title again.

## Network (`net.c`)
One TCP connection to port 80 at a time, no TLS. Data ports are always accessed with plain
absolute addresses, because indexed writes may read the register first.

A CoGS has disk firmware ($Cn01 = $20, $Cn03 = $00, ...). So it is looked for in every slot except 6 by its own
signature ($C0n5 = $A2, $C0n6 not 0), with reads only, and `cd_scan` skips it. The slot of the CD drive is left out. `test/tcogs.py` has such a card.

Frames that nobody asked for must not hold the search: `cwait` has a time limit and sees Esc, `cdrain` reads at most
255 frames (`test/thang.py`).

## Covers (`find.c`, `cover.c`)
Deezer gives the address of the picture, wsrv.nl turns it into a small GIF. If Deezer has
nothing, wsrv.nl fetches the preview of a picture search. The GIF is decoded line by line
and then printed onto the twelve positions of the disc.

## The IIgs version (`gs/`)
Built from the same sources with `GS` defined. The C code runs in emulation mode under
ProDOS 8; `gs/gsgfx.s` switches to native mode for its own work.

- Three whole banks from the Memory Manager. A: 16 positions of the disc, overlays.
  B: the same with the cover, the cover itself (80 x 80), overlays. C: Daniel's picture, the
  chosen buttons, the full bar, the fonts, LZW tables. The table is at the top of `gsgfx.s`.
- Overlay 1 is at $2000, so the program has $4000-$B3DF.
- Lines 28-103 use palette 1. When a cover is printed it gets twelve colours of its own
  (median cut in `cover.c`); 0, 5, 12 and 15 stay black, purple, grey and white for the texts.
- Panels: 640 mode, palette 2, 80 x 24 characters of 8 x 8 dots.
- Mouse: $C024/$C027 directly. Modem port: SCC 8530, polled, $C038-$C03B. Joystick: the
  loop is counted for 1 MHz, so $C036 is switched for that moment.
- Time outs of the SCSI driver go by the vertical blanking, not by counting.
- `gs/mkgs.py` makes everything from Daniel's MAINSHR and the fonts Future and Apple M.

## Clicks
`peek()` looks at buttons and keys and is also called while text is drawn and while the
drive is busy. Do not write a loop of more than about 50 ms without it.

## Tests
`a2e.py` with `cpu.c` (65C02, IIe) or `cpu816.c` (65816, IIgs; `GS=1`) is the emulator: memory, 5380 with a CD drive,
RamFAST, mouse, joystick and ProDOS calls. `test/sim/` has the network cards, taken from
GS/OS95.

## Ideas
Fixed IP address, typing in titles, scanning with sound, other languages.

## Start-up picture
Daniel's `SPLASH.A2FC` and `SPLASH.SHR` (on `art/New2.po`) are packed by `tools/pack.py` into
`CD.SPLASH` and `GS.SPLASH`; `src/unpack.s` unpacks them. The picture stays until everything is
loaded and the drives have been found, 2.5 seconds at least; a key ends the waiting. On the IIe
the player's screen (`CD.SCREEN`, packed, too) waits in auxiliary memory at $0800 and $8E00.

## Uthernet II in GSSquared

GSSquared passes the card's UDP and TCP sockets on to sockets of the host computer. A
broadcast to port 67 gets no answer there, so DHCP cannot work, whatever the slot. After the
first DHCP round without an offer `virt()` in `net.c` takes a link-local address and asks
1.1.1.1 for a name, once. If that answers the network is up, otherwise DHCP goes on.
`test/tvirt.py` covers this.

## CD sound test (`sound/`)

`sound/build.sh` builds `disk/CDSOUND_800K.po`: reads CD audio over SCSI (READ CD-DA $D8, else
$BE) and plays it with the Ensoniq. `da.s` has three ways of reading: handshake, pseudo-DMA of the
High-Speed card (DRQ is checked for every byte) and true DMA (two buffers, read and played at the
same time). Sound memory: a ring of two halves per side, oscillator pairs in swap mode; the
position is read from the halt bits, no interrupts. `src/scsi.s` is shared (`-D STREAM`).
`test/tsound.py` compares every sample that would be heard.
