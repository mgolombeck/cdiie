CD SOUND TEST for the Apple IIgs  1.0  (28 Dec 2026)

Can the IIgs read an audio CD over the SCSI cable and play it with its own
Ensoniq sound chip? This little program finds out.

YOU NEED
  Apple IIgs, Apple II High-Speed SCSI Card, AppleCD 300 (or another drive that
  sends audio over SCSI), an audio CD. Start the computer from CDSOUND_800K.po.
  The sound comes out of the IIgs, not out of the drive.

WHAT TO DO
  1. Put in an audio CD and start the disk.
  2. Press R. The program measures how fast the sound data arrives.
     A CD needs 176 KB/s.
  3. Press P. It plays 30 seconds. Listen for gaps, clicks and noise.
  4. Take a photo of the screen when it has finished.

KEYS
  Left/Right  title        S  stereo or mono     Q  smooth or fast
  M  way of reading        D  measure true DMA   Esc  quit

TRUE DMA (D)
  NEVER with an AppleSqueezer: it cannot do DMA and the computer may hang.
  Only for an IIgs without one, and with the DMA switch of the card on.

GOOD TO KNOW
  The sound is 8 bit at 22 kHz. Stereo needs a stereo card.
  Any key stops the music. If the computer hangs: Control-Apple-Reset.
  Nothing is written to any disk.
  Tested only in an emulator so far, never on a real machine.
