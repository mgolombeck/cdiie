CD//e  -  audio CD player for the 128K Apple IIe          Version 1.0.10, 31 Dec 2026
==================================================================================
Screen design: Daniel (8 Bit Shack). Engine: from GS/OS95, rewritten for the 65C02.
License: GPL v3 (ProDOS and the fonts belong to their owners).
The complete manual: CDIIE_User_Manual_v1.0.10.pdf

NEEDS
  Enhanced Apple IIe (65C02) with 128K
  One of these SCSI cards (cards found by themselves unless noted):
    Apple II SCSI Card (Rev. C) and its clone GGLabs A2SCSI
    Apple II High-Speed SCSI Card
    RamFAST (ROM 3.00 or later), through its own firmware
    CMS SCSI II and other cards with an NCR 5380 at $C0n0: press O and
    choose the slot under "Other SCSI card". Do this only for such a card.
  AppleCD SC / SC Plus / 150, or any SCSI-2 drive (AppleCD 300, 600, ...)
  Headphones or speakers on the drive: the sound comes from there
  Optional, for titles and covers: Uthernet II, CoGS, FujiNet (SmartPort),
  or a WiFi modem on a Super Serial Card
  No drive? Press D for a demonstration.

START
  Boot CDIIE_140K.po or CDIIE_800K.po, or copy ALL files of the disk to a folder
  of your hard disk and start CD.SYSTEM there. Leave the disk in the drive: parts
  of the program are loaded when needed, titles and covers are saved in CDDB.

KEYS
  Left/Right, Return   choose and press a button      Space  play / pause
  S stop    E eject/load    P previous    N next      1-99   title number
  R / F  back / forward 10 seconds (F goes on into the next title)     Z shuffle      X repeat title / disc / off
  T track list and program    I titles and cover again    C cover, full screen
  A cover on the disc on/off    L next drive    O settings    ? help    Q quit
  V drive log: what was sent to the drive and what it said

MOUSE (AppleMouse card, any slot)
  Click the buttons. A click on the bar goes to that place in the title, on the
  disc: play/pause, on the title or TRACK: track list, on artist or album: cover,
  on the drive: settings, on the logo: help. In lists the first click chooses,
  the second plays or changes; a click at the bottom goes back.

JOYSTICK
  Left/right choose a button, button 0 presses it, button 1 is play/pause.
  Up/down: previous/next title. In lists: move, button 0 Return, button 1 back.
  It is recognized once it has been centered. Set the trim controls to the middle.

NETWORK
  The card is found by itself, the address comes from DHCP. O opens the settings,
  T there tests the connection. Esc stops waiting for the network.
  Without DHCP (GSSquared emulator) it helps itself after a few seconds.
  Modem slot and modem speed only matter for a WiFi modem.
  Modem: 9600 baud at first; hardware handshake (RTS/CTS) must be on.

COVERS
  Asked first: Deezer. If that gives nothing, a picture search (through wsrv.nl).
  The search may now and then show a wrong picture. If there is no cover, the line
  below "album:" says why, for example "No cover. Deezer: 403, search: 404".
  Press I to try again.

UPDATING
  On a hard disk replace ALL files except CD.CONF (settings) and the folder CDDB
  (saved titles and covers). The help (?) shows the version at the top right.

GOOD TO KNOW
  The big cover (C) is coarse at first, then the fine picture comes line by line.
  "Disc ... not in the database": neither title server knows this CD.
  "Title servers do not answer: 403, 503": they refused; press I later to try again.
  Drive log (V): with an AppleCD 300 one "$47 PLAY 05 24 00 REFUSED", followed by
  "$48 PLAY TITLE", is normal. The player then uses the command the drive knows.

TESTED ON REAL HARDWARE
  High-Speed SCSI Card, AppleCD 300 and Uthernet II; CoGS in an Apple IIgs; drive
  MATSHITA CR-8005. Everything else has run in an emulator only, so reports are very welcome.

PLEASE REPORT
  Which SCSI card and drive, and the exact text in the line below "album:".
  "Drive refused, sense 05/24/00" and the like is just what is needed.

BUILD (cc65 2.19, Python 3 with Pillow)
  src/mkassets.py makes screen, disc positions and font from Daniel's disk,
  build.sh the program, src/mkdisk.py the disk images. test/ has the
  emulator and the tests; the network simulators come from the GS/OS95 source.
