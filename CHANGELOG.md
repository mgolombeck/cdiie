# Changelog

All versions are for both programs, CD//e (Apple IIe) and CD//gs (Apple IIgs).

## 1.0.10 (31 December 2026)

(1.0.9 was not published.)

- IIgs with a CoGS card: the big cover (C) often stayed coarse in its lower part. The card keeps only a part of an
  answer for a slow reader and loses the rest. The picture now comes in four small strips, each one is tried twice.
  As every strip has 16 colours of its own, the picture also has more colours.
- The big cover was not fetched again at all, once a connection had ended with an error or with Esc (IIe and IIgs).
- IIgs: the screen beside the big cover is always black, and there are no loose dots beside the disc.

## 1.0.8 (31 December 2026)

- The whole disc turns now, also the inner part and the light on the outer edge.
- Names of titles have up to 60 letters instead of 31 (30 on discs with more than 51 titles). Names saved by an
  earlier version are looked up once more, as soon as such a CD is in the drive and there is a network.
- The screens with text: the keys stand in two columns, bolder letters on the IIgs, nothing touches the title bar.

## 1.0.7 (31 December 2026)

- Fixed: "Connecting to the network" could stay for ever, and no key worked, when a CoGS card kept sending something
  else. The search now always ends, and Esc stops it.
- New: O pressed during the start-up picture opens the settings before any search for the network.

## 1.0.6 (30 December 2026)

Tested on real hardware, in addition to the list below: CoGS card in an Apple IIgs, drive MATSHITA CR-8005.

- Fixed: with an AppleCD drive MATSHITA CR-8005 the music started again two or three times after FF, REW or a click
  into the bar, and the time stood still for up to ten seconds. The drive had played the right place at once, but its
  answers did not fit, and the player sent it there again and again.

## 1.0.5 (30 December 2026)

- Fixed: a real CoGS card was not found ("no card found"). It also works as a disk drive, and the player left
  slots with disk cards alone when it looked for network cards.
- The search for CD-ROM drives does not touch a CoGS card any more.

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
