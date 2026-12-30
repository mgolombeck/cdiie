# Changelog

All versions are for both programs, CD//e (Apple IIe) and CD//gs (Apple IIgs).

## 1.0.4 (29 December 2026)

Tested on a real Apple IIe and a real Apple IIgs with High-Speed SCSI Card, AppleCD 300 and Uthernet II.

- Fixed: a CD was reported as "not in the database" when the first title server only refused or sent an empty
  answer. The second server is now asked whenever the first one does not deliver.
- New messages: "Disc ... not in the database" with the number of the disc, and "Title servers do not answer"
  with the answers of both servers.
- Documentation: quick start, updating, the drive log line by line, this changelog.

## 1.0.3

- Fixed: with an AppleCD 300 (MATSHITA CR-8004) the music stopped, jumped or started again after 3 minutes and
  38 seconds. The drive refuses PLAY AUDIO MSF, and with the command used instead it plays only 16384 blocks.
  Now PLAY AUDIO TRACK/INDEX is used, as in GS/OS95.
- Known: after REW, FF or a click into the bar such a drive may make a short pause at the end of that title.

## 1.0.2

- While a CD is playing, the player only watches the drive and sends no commands of its own.
- The joystick counts only after it has stood still in the middle for two seconds.
- The drive log shows whether a button was pressed by key, joystick or mouse.

## 1.0.1

- Scratches and short errors no longer make the player think that the CD has been changed.

## 1.0 (29 December 2026)

- First release.
