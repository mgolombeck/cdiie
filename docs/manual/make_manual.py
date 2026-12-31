#!/usr/bin/env python3
# The two user manuals as PDF. Needs weasyprint; pictures: shots.py gs, shots.py 2e
#   make_manual.py  ->  ../CDIIE_User_Manual_v1.0.10.pdf, ../CDIIGS_User_Manual_v1.0.10.pdf
import os,re,sys
from weasyprint import HTML
os.chdir(os.path.dirname(os.path.abspath(__file__)))
VER='1.0.10'; DATE='31 December 2026'
def build(GS):
    P='CD//gs' if GS else 'CD//e'; I='gs_' if GS else '2e_'
    g=lambda a,b='':a if GS else b                       # text for the IIgs / the IIe
    fig=lambda n,c,w='',x='':'<figure class="%s"><div class="scr"><img src="img/%s%s.png">%s</div><figcaption>%s</figcaption></figure>'%(w,I,n,x,c)
    pair=lambda a,b:'<div class="pair">%s%s</div>'%(a,b)
    k=lambda *a:' '.join('<kbd>%s</kbd>'%x for x in a)
    def table(head,rows,cls=''):
        return '<table class="%s"><thead><tr>%s</tr></thead><tbody>%s</tbody></table>'%(cls,''.join('<th>%s</th>'%h for h in head),''.join('<tr>%s</tr>'%''.join('<td>%s</td>'%c for c in r) for r in rows))
    note=lambda t,s:'<div class="note"><b>%s</b> %s</div>'%(t,s)
    H=[]; toc=[]; n=[0,0]
    def h1(t,go=0): n[0]+=1; n[1]=0; i='c%d'%n[0]; toc.append((1,i,n[0],t)); H.append('<h1 id="%s" class="%s"><span>%d</span>%s</h1>'%(i,'go' if go else '',n[0],t))
    def h2(t): n[1]+=1; i='c%d-%d'%tuple(n); toc.append((2,i,'',t)); H.append('<h2 id="%s">%s</h2>'%(i,t))
    p=lambda *t:H.extend('<p>%s</p>'%x for x in t)
    ol=lambda *t:H.append('<ol>%s</ol>'%''.join('<li>%s</li>'%x for x in t))
    ul=lambda *t:H.append('<ul>%s</ul>'%''.join('<li>%s</li>'%x for x in t))
    A=H.append

    h1('Welcome')
    p('%s turns your %s into the front panel of an audio CD player. It controls a real SCSI CD-ROM drive, looks up the names of artist, album and titles on the Internet, and prints the album cover onto the disc that spins on the screen.'%(P,g('Apple IIgs','128K Apple IIe')))
    A(fig('play','%s playing. The cover has been printed onto the turning disc.'%P,'mid'))
    h2('What it can do')
    ul('Play, pause, stop, previous and next title, 10 seconds back and forward, any place in a title with a mouse click',
       'Shuffle, repeat a title or the disc, and a program of your own',
       'Artist, album, titles, year and genre from an Internet title server',
       'The album cover on the disc, and a large one on the whole screen',
       'Everything found is saved on disk and is there again without a network',
       'Keyboard, mouse and joystick',
       'A demonstration that needs no drive at all')
    h2('Where the sound comes from')
    p('The drive plays the CD by itself, and <b>the sound comes out of the drive</b>: from its headphone socket or its audio output at the back. The computer only tells it what to do. If you hear nothing, look at the drive first, not at the computer.')
    h2('How well it is tested')
    if GS: p('CD//gs has been tested on real Apple IIgs computers with an Apple II High-Speed SCSI Card, the CD-ROM drives AppleCD 300 and MATSHITA CR-8005, and the network cards Uthernet II and CoGS. All other cards and drives named in this manual have so far been tested only in an emulator. If you use one of them, please tell us how it went, see page <a class="pg" href="#c-report"></a>.')
    else: p('CD//e has been tested on real computers with an Apple II High-Speed SCSI Card, the drives AppleCD 300 and MATSHITA CR-8005, and an Uthernet II. Everything else named here has run only in an emulator so far. If you use it, please tell us how it went, see page <a class="pg" href="#c-report"></a>.')

    h1('Quick start')
    p('If your SCSI card and your drive are already working, this page is all you need. Everything is explained in detail later.')
    ol('Connect headphones or speakers to the <b>CD-ROM drive</b>, not to the computer.',
       'Switch on the drive, then the computer, and start it from the %s disk.'%P,
       'Wait for the player to appear. It finds the SCSI card, the drive and the network card by itself.',
       'Put in an audio CD. If there is a network card, the names of the titles and the cover appear after a while.',
       'Press %s. The music plays and the disc turns.'%k('Space'))
    A(table(['The most important keys',''],[[k('Space'),'Play and pause'],[k('N')+' '+k('P'),'Next and previous title'],[k('T'),'List of all titles'],[k('I'),'Look for names and cover again'],[k('C'),'The cover on the whole screen'],[k('O'),'Settings and network test'],[k('V'),'Drive log, if something goes wrong'],[k('?'),'All keys, and the version of the program'],[k('Q'),'Quit. The music plays on']]))
    p('No drive at hand? Press %s for a demonstration.'%k('D'))

    h1('What you need')
    h2('The computer')
    if GS: ul('An Apple IIgs, ROM 01 or ROM 03','512K of free memory. The program asks for three banks of 64K; if they are not there it says so and stops','An accelerator is fine. CD//gs does not use DMA itself, so it also works with the AppleSqueezer. (A card that does use DMA by itself, such as the RamFAST, does not work with an AppleSqueezer.)')
    else: ul('An <b>enhanced</b> Apple IIe with a 65C02 processor','128K of memory, that is, an Extended 80-Column Text Card in the auxiliary slot','A colour monitor is nice, but not necessary')
    if not GS: A(note('Attention:','The program uses the auxiliary memory. The /RAM disk is switched off while it runs, and what was stored there is lost. Save such files on a disk first.'))
    h2('SCSI card')
    A(table(['Card','What to do'],[
        ['Apple II High-Speed SCSI Card','Nothing, it is found by itself. The DMA switch may be on or off'],
        ['Apple II SCSI Card (Rev. C)<br>GGLabs A2SCSI (a copy of it)','Nothing, it is found by itself'],
        ['RamFAST','Nothing, but its ROM must be version 3.00 or later'],
        ['CMS SCSI II and other cards with an NCR 5380 chip','Choose its slot under “Other SCSI card” in the settings, see page <a class="pg" href="#c-set"></a>. Do this only for such a card']]))
    p('The card can be in any slot except 3.'+g(' On the IIgs, set this slot to “Your Card” in the Control Panel (Control-Apple-Esc, Slots).'))
    h2('CD-ROM drive')
    ul('AppleCD SC, AppleCD SC Plus and AppleCD 150','AppleCD 300 and other drives that understand the audio commands of SCSI-2','Up to four drives, on one card or on several. Key %s goes from one to the next'%k('L'))
    p('Drives do not all understand the same commands for playing. The AppleCD 300 (it calls itself MATSHITA CD-ROM CR-8004), for example, refuses the most common one. %s notices this and uses another command, so you do not have to set anything.'%P)
    h2('For titles and covers: a network card')
    p('This is optional. Without it %s plays just as well, only without names and pictures.'%P)
    A(table(['Card','Notes'],[
        ['Uthernet II','Any free slot. Gets its address from your router (DHCP)'],
        ['CoGS','Any slot except 6. It may also be your disk drive. Set up its network with its own software first'],
        ['FujiNet','On the SmartPort. Set up its network with its own software first'],
        ['WiFi modem',g('On the modem port, the printer port, or on a Super Serial Card. ','On a Super Serial Card. ')+'Hardware handshake (RTS/CTS) must be on']]))

    h1('Connecting everything',1)
    ol('Switch off the computer and the drive.',
       'Put the SCSI card into its slot and connect the drive. Every device on the cable needs its own SCSI number (ID), and none may have the number of the card, which is normally 7. The last device on the cable needs a terminator.',
       'Connect headphones, an amplifier or powered speakers to the <b>drive</b>. Turn up the volume control of the drive, if it has one.',
       'If you have a network card, put it into a free slot and connect the network cable.',
       'Switch on the drive first, then the computer.')
    if GS: p('Open the Control Panel with Control-Apple-Esc and look at “Slots”. The slots with the SCSI card and the network card must be set to “Your Card”.')

    h1('Starting '+P,1)
    h2('From the finished disk')
    if GS: p('<code>CDIIGS_800K.po</code> is an image of an 800K ProDOS disk. Use it in an emulator or a disk emulator as it is, or write it to a real 3.5-inch disk, for example with ADTPro. Start the computer from it, and the program runs.')
    else: p('There are two images with the same contents. <code>CDIIE_140K.po</code> is for a 5.25-inch disk, <code>CDIIE_800K.po</code> for a 3.5-inch disk. Use them in an emulator or a disk emulator as they are, or write them to a real disk, for example with ADTPro. Start the computer from it, and the program runs.')
    h2('From a hard disk')
    ol('Make a new folder, for example <code>CDPLAYER</code>.','Copy <b>all</b> files of the disk into it, also the empty folder <code>CDDB</code>. Only <code>PRODOS</code> is not needed.','Start <code>CD.SYSTEM</code> in that folder'+g(', from ProDOS 8 or by a double-click in the Finder. In the second case the IIgs changes to ProDOS 8.','.'))
    if GS: p('Everything is loaded at the start. After that the disk is only needed to save titles and covers.')
    else: A(note('Leave the disk in the drive.','CD//e loads parts of itself when they are needed. If the disk is missing you will read “Insert the CD//e disk, press a key”.'))
    h2('What happens then')
    A(pair(fig('splash','The start-up picture'),fig('ready','Ready: the disc has been read')))
    ol('The start-up picture by Daniel appears while the program loads and looks for the drive.',
       'If a CD is in the drive, its table of contents is read. You see the number of titles and the total time.',
       'If you have played this CD before, the names and the cover come from the disk. Otherwise the program goes to the network, finds the names, then the cover, and prints it onto the disc. This takes a while. A key that you press meanwhile is obeyed when the search is over; %s stops the search.'%k('Esc'),
       'Press %s and the music starts.'%k('Space'))
    p('The program does not start playing by itself at this point. But when you put in another CD later, it does. You can change that in the settings.','If the drive is already playing when you start the program, the music goes on and the screen joins in.')
    h2('No drive? Press D')
    p('When no drive is found, %s starts a demonstration with a disc that does not exist. All buttons work, but there is no sound, and nothing is looked up.'%k('D'))
    A(fig('demo','The demonstration','small'))

    h1('The screen')
    A('<a id="c-screen"></a>')
    xy=[(45,5),(8,17),(92,31),(92,40),(96,46.5),(96,54.5),(96,62.5),(96,70.5),(33 if GS else 30,78 if GS else 75.5),*(((1.8,63),(1.8,71.5)) if GS else ((2.8,62),(5,69.5))),(50,84.5),(2.5,90)]
    A(fig('play','The parts of the screen. With a mouse you can click most of them.','',''.join('<i style="left:%s%%;top:%s%%">%d</i>'%(x,y,j+1) for j,(x,y) in enumerate(xy))))
    A(table(['','What it shows','A click there'],[
        [1,'Logo','Help'],[2,'The disc. It turns while the CD is playing','Play or pause'],
        [3,'Time in this title / length of the title',''],[4,'Length of the whole CD, minutes and seconds',''],
        [5,'Year and genre. When a special order of play is on: SHUFFLE, PROGRAM, REPEAT TITLE or REPEAT DISC',''],
        [6,'Name of the title','Track list'],[7,'Artist','Large cover'],[8,'Album','Large cover'],
        [9,'Name of the drive. Messages appear here, too, for about five seconds','Settings'],
        [10,'Number of the title / number of titles','Track list'],[11,'Playing, Paused, Stopped or No disc','Track list'],
        [12,'How far the title has got','Go to this place'],[13,'The eight buttons. The chosen one is '+g('blue','white'),'Press the button']],'num'))
    p('If a name is too long for its line, '+g('it is written in smaller letters, and if that is not enough, ')+'its parts are shown one after the other.')

    h1('Playing a CD')
    h2('The buttons')
    p('Choose a button with %s and %s and press it with %s. Every button also has a key of its own, which is quicker.'%(k('←'),k('→'),k('Return')))
    A(table(['Button','Key','What it does'],[
        ['REW',k('R'),'10 seconds back, at most to the beginning of the title'],
        ['PREV',k('P')+' or '+k('↑'),'To the beginning of this title. In the first two seconds of a title: to the title before'],
        ['PLAY',k('Space'),'Plays, or goes on after a pause'],
        ['PAUSE',k('Space'),'Stops for a moment. PAUSE or PLAY goes on'],
        ['NEXT',k('N')+' or '+k('↓'),'To the next title'],
        ['FF',k('F'),'10 seconds forward. At the end of a title it goes on into the next one'],
        ['STOP',k('S'),'Stops the disc'],
        ['EJECT',k('E'),'Opens the drive. If it is empty and can do so, it is loaded']],'btn'))
    A(fig('pause','Paused, with the button PAUSE chosen','small'))
    p('After a jump the drive needs a moment to find the place. The time on the screen already shows where it is going. After REW, FF or a click into the bar some drives, among them the AppleCD 300, may make a short pause at the end of that title.')
    h2('Choosing a title directly')
    p('Type its number. If a second digit is possible, %s waits a moment for it: on a CD with 15 titles press %s quickly for title 12, or press %s and wait one and a half seconds for title 1.'%(P,k('1','2'),k('1')))
    p('With the mouse you can also click into the bar to go to any place in the title.')
    h2('Shuffle and repeat')
    ul('%s switches <b>shuffle</b> on and off. Every title is played once, in random order.'%k('Z'),'%s changes the <b>repeat</b>: first the title, then the whole disc, then off.'%k('X'))
    A(fig('mode','REPEAT DISC is on. It is shown where year and genre were.','small'))
    p('Shuffle, repeat and program can be combined. At the end of the CD, or of your program, the music stops, unless repeat is on.')
    h2('Track list and program')
    p('%s opens the list of all titles, with up to 60 letters for each name (30 on discs with more than 51 titles).'%k('T'))
    A(fig('list','The track list with a program of %s titles'%g('three','four'),'mid'))
    A(table(['Key','What it does'],[[k('↑','↓'),'Go to another title'],[k('←','→'),'One page back or forward, on CDs with many titles'],[k('Return'),'Play this title'],[k('P'),'Put the title into the program, or take it out again'],[k('C'),'Clear the program'],[k('Esc')+' or '+k('T'),'Back to the player']]))
    p('A <b>program</b> is your own selection. Press %s on the titles in the order in which you want to hear them; “Prog 1”, “Prog 2” and so on show the order. Go back and press %s. If you start a title that is not in the program, the program is switched off. It is forgotten when you change the CD.'%(k('P'),k('Space')))
    p('Titles marked “(data)” on mixed CDs contain computer data. They are left out.')
    h2('Changing the CD')
    p('Press %s, change the CD and close the drive. The new disc is noticed within a few seconds and starts to play, if “Play when a disc is inserted” is on. If you open the drive with its own button and put the <b>same</b> disc back in, press %s to start it.'%(k('E'),k('Space')))
    h2('Leaving the program')
    p('%s ends the program and goes back to ProDOS. <b>The music plays on.</b> Press %s first if you do not want that.'%(k('Q'),k('S')))

    h1('Titles and covers')
    h2('How the names are found')
    p('A normal audio CD does not contain any names. %s calculates a number from the lengths of its titles and asks a title server on the Internet for it. If the first server does not answer or does not know the CD, a second one is asked.'%P)
    p('With the names of the artist and the album it then looks for the cover, first at Deezer. If that finds nothing, an Internet picture search is asked. This finds more, but now and then it shows the wrong picture.')
    h2('The keys')
    A(table(['Key','What it does'],[[k('I'),'Look up the names and the cover again, for example after a network problem'],[k('C'),'Show the cover on the whole screen. It is fetched from the Internet each time. Any key goes back'],[k('A'),'Cover on the disc on or off']]))
    A(pair(fig('cover','%s: the cover on the whole screen'%'C'),fig('plain','%s: the disc without the cover'%'A')))
    p('The large cover appears in two steps: first at once, but coarse, made from the picture on the disc, then line by line from the Internet with all details.'+g(' With a CoGS card the fine picture comes in four parts, with a short pause before each.','')+' %s stops it.'%k('Esc'))
    h2('Saved on your disk')
    p('Names and the cover for the disc are saved in the folder <code>CDDB</code>. The next time you put in this CD they are there at once, even without a network. Only the large cover needs the network every time.',
      'If a CD is not in the database, the player shows “Disc … not in the database” with the number of the CD, and plays it without names. Names cannot be typed in.')
    h2('What is sent to the Internet')
    p('Your router\'s Internet address is visible to every server that is asked, as always. Apart from that %s sends only this, without encryption:'%P)
    A(table(['Server','What it gets'],[
        ['<code>freedb.dbpoweramp.com</code>, then<br><code>gnudb.gnudb.org</code>','The number of the CD, the starting points of its titles, and the e-mail address from the settings. If you leave that empty, the word “cd2e” is sent instead'],
        ['<code>api.deezer.com</code>','Artist and album'],
        ['<code>wsrv.nl</code>','The address of the picture, or artist and album for the picture search (Bing). It makes the picture small enough for the Apple']]))
    p('If you do not want any of this, set “Network” to “Off” in the settings.')

    h1('Settings')
    A('<a id="c-set"></a>')
    p('%s opens the settings. %s choose a line, %s change it. In the last two lines press %s, type the text, and press %s again. %s saves everything and goes back.'%(k('O'),k('↑','↓'),k('←','→'),k('Return'),k('Return'),k('Esc')))
    A(fig('set','The settings. The network test has just been successful.','mid'))
    A(table(['Setting','What it means'],[
        ['Network','<b>Automatic</b> finds the card by itself and is right in nearly all cases. Choose a card here if you have more than one, or <b>Off</b> to stay offline'],
        ['Modem slot','Only for a WiFi modem. <b>Automatic</b> '+g('tries the built-in modem port first, then the Super Serial Cards. Choose 1 for the printer port','finds the Super Serial Card with the modem')],
        ['Modem speed','Only for a WiFi modem: 9600, 19200 or '+g('57600 (115200 on a Super Serial Card)','115200')+'. The modem must be set to the same speed. The other cards have no speed to set'],
        ['Titles automatically','<b>Yes:</b> names and cover are looked up for every new CD. <b>No:</b> only when you press %s'%k('I')],
        ['Play when a disc is inserted','<b>Yes:</b> a new CD starts by itself. Not for the CD that is already in the drive when the program starts'],
        ['Cover on the disc','The same as key %s'%k('A')],
        ['Other SCSI card','Normally <b>None</b>. Only for a CMS SCSI II or another card with an NCR 5380 chip: its slot. The drives are searched again when you go back'],
        ['Title server','The first server that is asked. If you type another one, it must speak the same language (CDDB)'],
        ['E-mail for the server','May stay empty. Some title servers want to know who is asking']],'wide'))
    p('%s tests the network and shows the result below the settings.'%k('T'),'The settings are stored in the file <code>CD.CONF</code>. Delete this file to get the original settings back.')

    h1('Network cards')
    h2('Uthernet II')
    p('The card is found in any free slot. It asks the router for an address (DHCP). If no router answers after a few seconds, the program helps itself with an address of its own; this makes the emulator GSSquared work. A fixed address cannot be set.')
    h2('CoGS and FujiNet')
    p('Both cards look after the network themselves. Connect them to your network with their own software first. '+P+' then uses this connection.')
    h2('WiFi modem')
    ul('The modem must understand the usual commands: <code>AT</code>, <code>ATDT</code> with a name and a port, <code>+++</code> and <code>ATH</code>.','Connect it to your WiFi with a terminal program first and save its settings.','Switch on hardware handshake (RTS/CTS) in the modem. Without it, letters get lost.','Start with 9600 baud. If that works, try a higher speed on both sides.')
    if GS: p('A modem on the built-in modem port is found by itself. For the printer port choose 1 under “Modem slot”. In the Control Panel the port must be set to its built-in function, not to “Your Card”.')
    h2('Testing the network')
    p('Press %s for the settings, then %s. The answer is, for example, “Uthernet II ready, address 192.168.1.23”. If it begins with “Failed:”, see page <a class="pg" href="#c-msg"></a>.'%(k('O'),k('T')))

    h1('Mouse and joystick',1)
    h2('Mouse')
    p(g('The mouse of the IIgs works at once. The pointer appears as soon as you move it.','You need an AppleMouse card, in any slot. The pointer appears by itself.')+' Click a button to press it. The table on page <a class="pg" href="#c-screen"></a> shows what else can be clicked.','In the track list and the settings the first click chooses a line, the second one plays the title or changes the setting. A click on the line at the bottom goes back.')
    h2('Joystick')
    A(table(['Joystick','Player','Lists'],[['Left, right','Choose a button','Change, or turn the page'],['Up, down','Title before, next title','Choose a line'],['Button 0','Press the chosen button','Same as '+k('Return')],['Button 1','Play or pause','Back']]))
    p('The joystick is switched on when it has stood still in the middle for two seconds. Do not touch it when you start the program. If the buttons move by themselves, turn the two trim controls until it is centred.')

    h1('Files and disk space',1)
    F=[['PRODOS','The operating system. Only on the start-up disk'],['CD.SYSTEM','Starts the program'],['CD','The program']]
    F+=[['GS.SPLASH, GS.SCREEN, GS.FRAMES','Start-up picture, screen, positions of the turning disc']] if GS else [['CD.SPLASH, CD.SCREEN, CD.DATA','Start-up picture, screen, positions of the turning disc']]
    F+=[['CD.PANEL, CD.NET, CD.TITLE, CD.COVER, CD.FIND','Parts of the program: lists and settings, network, titles, cover'],['CD.CONF','Your settings. It is made when you leave the settings for the first time'],['CDDB','Folder for names and covers. <code>T</code> and a number: names, <code>%s</code> and a number: cover'%g('G','C')]]
    A(table(['File','What it is for'],[['<code>%s</code>'%a.replace(', ','</code>, <code>'),b] for a,b in F]))
    p('A typical CD with names and cover needs about %s on the disk. '%g('8.5K','6K')+g('An 800K disk has room for about 70 CDs.','The 140K disk has room for about five CDs, the 800K disk for about 100. If you have many CDs, use the 800K disk or a hard disk.')+' When the disk is full, nothing is damaged: the program simply does not save any more and asks the Internet again the next time.')
    p('To make room, delete files in the folder <code>CDDB</code>, but keep the folder itself.')
    h2('Updating to a new version')
    p('With a floppy disk or a disk image, use the new image. To keep your saved names and settings, copy the files in the folder <code>CDDB</code> and the file <code>CD.CONF</code> from the old disk to the new one.',
      'On a hard disk, replace <b>all</b> files <b>except</b> <code>CD.CONF</code> and the folder <code>CDDB</code>. Parts of different versions do not fit each other. Then press %s in the player: the version is at the top right.'%k('?'))

    h1('If something does not work')
    h2('Messages')
    A('<a id="c-msg"></a>')
    A(table(['Message','What to do'],[
        [g('No SCSI card found','No SCSI card'),'Is the card in its slot?'+g(' Is the slot set to “Your Card” in the Control Panel?')+' For a CMS or similar card, choose its slot under “Other SCSI card” in the settings'],
        ['No CD-ROM drive found','The card is there, but no drive answers. Was the drive switched on before the computer? Check the cable, the terminator and the SCSI number'],
        ['No disc','Put in an audio CD. After closing the drive wait a few seconds'],
        ['Drive refused, sense …','The drive did not accept a command. The three numbers say why, see below'],
        ['Drive does not answer','Is the drive still on? Check the cable, then start the program again'],
        ['SCSI bus stopped','The transfer broke off. Check cable and terminator, switch everything off and on again'],
        ['No network card: offline','No card was found. If you have one, choose it under “Network” in the settings and press %s'%k('T')],
        ['Network: no link','The network cable is not plugged in, or the card is not connected to the WiFi'],
        ['Network: no address (DHCP)','The router did not give an address. Is the cable plugged in? Is DHCP on in the router?'],
        ['Network: name not found','The Internet connection or the name server of the router does not work'],
        ['Network: server refused<br>Network: no answer','The server is not available. Try again later with %s'%k('I')],
        ['Disc … not in the database','Neither title server knows this CD. It plays, but without names'],
        ['Title servers do not answer: 403, 503','The two servers were reached but refused, or sent nothing useful. This says nothing about the CD. The numbers are their answers, 000 means none. Try again later with %s'%k('I')],
        ['No cover. Deezer: …, search: …','Both searches failed. The words or numbers say what the servers answered: “nothing” is no result, “no answer” a network problem, a number such as 403 or 404 a refusal. Try again with %s'%k('I')]]+
        ([] if GS else [['Insert the CD//e disk, press a key','Put the program disk back into the drive from which you started it']])+
        ([['CD//gs needs an Apple IIgs with 512K free memory','Other programs or a large RAM disk use the memory. Make the RAM disk smaller in the Control Panel and restart']] if GS else []),'wide'))
    p('Common “sense” numbers: beginning with 02 the drive is not ready, 03 the disc cannot be read (clean it), 05 the drive does not know the command.')
    h2('Other problems')
    A(table(['What happens','What to do'],[
        ['The time runs, but there is no sound','The sound comes from the drive. Connect headphones or speakers there and turn up its volume control'],
        ['The names or the cover are wrong','Different CDs can have the same number, and the picture search can make mistakes. The names cannot be changed. %s switches off the cover'%k('A')],
        ['The music stops or starts again after 3 minutes and 38 seconds, or after FF and REW','You are using a version before 1.0.6. Update the program'],
        ['The large cover stays coarse','The fine picture did not come. Press %s once more%s'%(k('C'),g('. Up to version 1.0.8 this happened often with a CoGS card. Update the program',''))],
        ['Names end after 31 letters','They were saved by a version before 1.0.8. Put in the CD while the network is connected, and they are looked up again'],
        ['The player hangs at “Connecting”','Start again and press %s while the start-up picture is shown. The settings then open before any search. Choose your network card, or “Off”. It also helps to start without a CD in the drive'%k('O')],
        ['The names come on one Apple but not on another','Each disk has its own folder <code>CDDB</code>. One computer may show names that it saved earlier, while the other has to ask the server. Press %s, or copy the files from <code>CDDB</code>%s'%(k('I'),g('. The covers of the IIe version cannot be used, the names can','. The covers of the IIgs version cannot be used, the names can'))],
        ['The music stops in the middle','Some drives stop at the end of a title or at a scratch. The player waits about eight seconds and then goes on by itself. If it does not, take a photo of the drive log'],
        ['The buttons move by themselves','The joystick is not centred, see “Joystick”']]+([] if GS else [['Coloured edges on the letters','This is normal for double hi-res graphics on a colour monitor']]),'wide'))
    h2('The drive log')
    p('%s shows the last things that were sent to the drive, and what it answered; the newest is at the bottom. The number on the left says how many seconds ago it was.'%k('V'))
    A(fig('log','The drive log after NEXT: the key, the commands, and then the drive at its new place','mid'))
    A(table(['In the log','What it means'],[
        ['KEY, MOUSE, JOYSTICK','You pressed a button, and with what. If JOYSTICK appears although you did not touch it, the joystick is not centred'],
        ['is playing title 3 at 01:20','The drive is playing, with title and time'],
        ['is stopped code 13','The drive has stopped: 13 at the end of what it was told to play, 14 after an error, 15 nothing is being played'],
        ['$47 PLAY, $48 PLAY TITLE, $45, $A5','Commands to play'],
        ['$43 CONTENTS','The table of contents is read'],
        ['ok','The drive did it'],
        ['REFUSED','The drive does not know the command or cannot do it now. The three numbers say why. One <code>$47 PLAY 05 24 00 REFUSED</code> followed by <code>$48 PLAY TITLE … ok</code> is <b>normal</b> with an AppleCD 300'],
        ['NO ANSWER','Nothing answered. This is normal at the start, when all SCSI numbers are tried']],'wide'))
    p('But if the drive does something strange, press %s at once and take a photo of the screen. It shows a programmer what went wrong.'%k('V'))
    h2('Reporting a problem')
    A('<a id="c-report"></a>')
    p('Reports are welcome on the GitHub page of the project, under “Issues”. Please tell us:')
    ul('the version, it is at the top right of the help screen (%s)'%k('?'),g('ROM version, memory and accelerator of your IIgs','which Apple IIe and which accelerator, if you have one'),'SCSI card and drive; the name of the drive is above the bar; network card','the exact words of the message, and a photo of the drive log')

    h1('What has changed',1)
    A(table(['Version','Changes'],[
        ['1.0.10','CoGS card in the IIgs: the big cover comes completely, every time'],
        ['1.0.8','The whole disc turns, names have up to 60 letters, clearer text screens'],
        ['1.0.7','The search for the network always ends. O during the start-up picture opens the settings first'],
        ['1.0.6','After FF, REW or a click into the bar the music no longer starts again'],
        ['1.0.5','A CoGS card is found although it also works as a disk drive'],
        ['1.0.4','The second title server is asked, too, and unknown CDs and servers that do not answer have different messages'],
        ['1.0.1 to 1.0.3','AppleCD 300: the music no longer stops after 3 minutes and 38 seconds'],
        ['1.0','First release']],'num'))

    h1('Using an emulator',1)
    p('Most emulators have no CD-ROM drive with sound. You can still look at the program with the demonstration, key %s.'%k('D'))
    p('In GSSquared the Uthernet II works in any slot. The network test takes a few seconds longer there, because the emulator does not answer the question for an address.')

    h1('Credits and licence',1)
    p('Screen design and start-up picture: Daniel, 8 Bit Shack<br>Program: Marc Golombeck<br>The engine comes from the CD player of GS/OS95.')
    p('%s is free software under the GNU General Public License, version 3. You may use it, pass it on and change it under the conditions of that licence. It comes without any warranty. The full text is in the file <code>LICENSE</code>.'%P,
      'ProDOS and the fonts belong to their owners and are not covered by this licence. Apple, Apple IIe, Apple IIgs, AppleCD and ProDOS are trademarks of Apple Inc. All other names belong to their owners. This program has no connection with Apple, Deezer or the other services named here.',
      'The pictures in this manual were made in an emulator. '+g('','The text screens are drawn with a similar font. ')+'The CD “Expansion Slot” by “Vertical Sync” does not exist, and neither does its cover.')
    h1('All keys at a glance')
    A('<div class="ref">'+table(['Key','Player'],[[k('Space'),'Play / pause'],[k('S'),'Stop'],[k('P')+' '+k('↑'),'Previous title'],[k('N')+' '+k('↓'),'Next title'],[k('R'),'10 seconds back'],[k('F'),'10 seconds forward'],[k('1')+' … '+k('99'),'Title number'],[k('E'),'Eject / load'],[k('←','→')+' '+k('Return'),'Choose and press a button'],[k('Z'),'Shuffle'],[k('X'),'Repeat title / disc / off']])
      +table(['Key','More'],[[k('T'),'Track list and program'],[k('I'),'Look up names and cover again'],[k('C'),'Cover on the whole screen'],[k('A'),'Cover on the disc on / off'],[k('L'),'Next drive'],[k('O'),'Settings'],[k('V'),'Drive log'],[k('?')+' or '+k('H'),'Help'],[k('D'),'Demonstration (only without a drive)'],[k('Esc'),'Stop waiting for the network; back'],[k('Q'),'Quit, the music plays on']])+'</div>')
    A(fig('help','The same list in the program: press %s'%k('?'),'mid'))

    T=''.join('<li class="l%d"><a href="#%s"><b>%s</b> %s</a></li>'%x for x in toc if x[0]==1)
    css='''
@page{size:A4;margin:24mm 22mm 22mm 22mm;@bottom-left{content:"%s User Manual";font:9pt "Source Sans 3";color:#666}@bottom-right{content:counter(page);font:9pt "Source Sans 3";color:#666}}
@page:first{margin:0;background:#000;@bottom-left{content:none}@bottom-right{content:none}}
body{font:11pt/1.45 "Source Sans 3";color:#1b1b1f}
.cover{height:297mm;color:#fff;page-break-after:always;position:relative}
.cover img{position:absolute;top:32mm;left:22mm;width:166mm;image-rendering:pixelated}
.cover h5{position:absolute;top:%s;left:22mm;margin:0;font:700 46pt/1 Bitter}.cover p{position:absolute;top:%s;left:22mm;font-size:15pt;line-height:1.5;margin:0;color:#ddd}
.cover small{position:absolute;bottom:18mm;left:22mm;font-size:10.5pt;color:#bbb}
.toc{page-break-after:always}.toc h4{font:700 22pt Bitter;margin:0 0 8mm}.toc ul{list-style:none;padding:0;margin:0}.toc li{margin:0 0 3mm;font-size:12pt}
.toc a{color:inherit;text-decoration:none}.toc a::after{content:leader(".") target-counter(attr(href),page);color:#555}.toc b{display:inline-block;width:9mm;color:%s}
h1{font:700 22pt/1.2 Bitter;margin:0 0 5mm;page-break-before:always;bookmark-level:1}h1 span{color:%s;margin-right:5mm}
h1.go{page-break-before:auto;page-break-after:avoid;margin-top:13mm}
h2{font:700 13.5pt/1.3 Bitter;margin:7mm 0 2mm;page-break-after:avoid;bookmark-level:2}
p{margin:0 0 2.6mm;orphans:3;widows:3}ul,ol{margin:0 0 3mm;padding-left:6mm}li{margin-bottom:1.3mm}
figure{margin:4mm auto 5mm;text-align:center;page-break-inside:avoid;width:142mm}figure.small{width:92mm}figure.mid{width:106mm}table{page-break-inside:avoid}table.wide{page-break-inside:auto}.btn td:first-child{width:22mm;font-weight:600}.btn td:nth-child(2){width:26mm;white-space:nowrap}
.scr{position:relative;line-height:0}.scr img{width:100%%;image-rendering:pixelated;border:1.6mm solid #000;box-sizing:border-box}
.scr i{position:absolute;width:5.4mm;height:5.4mm;margin:-2.7mm 0 0 -2.7mm;border-radius:50%%;background:#ffd23f;color:#000;font:700 9pt/5.4mm "Source Sans 3";text-align:center}
figcaption{font-size:9.5pt;line-height:1.35;color:#555;margin-top:1.6mm}
.pair{display:flex;gap:6mm;page-break-inside:avoid}.pair figure{width:80mm;margin:3mm 0 4mm}
table{border-collapse:collapse;width:100%%;margin:2mm 0 4mm;font-size:10.2pt;line-height:1.38}thead{display:table-header-group}tr{page-break-inside:avoid}
th{text-align:left;font-weight:700;border-bottom:.5mm solid #1b1b1f;padding:1mm 3mm 1mm 0}td{border-bottom:.2mm solid #ccc;padding:1.3mm 3mm 1.3mm 0;vertical-align:top}
td:first-child{width:34%%}.num td:first-child{width:7mm;font-weight:700}.num td:last-child{width:30mm}.wide td:first-child{width:52mm;font-weight:600}
kbd{font:600 8.8pt "Source Sans 3";border:.25mm solid #777;border-radius:1mm;padding:.1mm 1.4mm;background:#f4f4f4;white-space:nowrap}
code{font:9.6pt "Anonymous Pro"}.note{border:.3mm solid %s;padding:2.5mm 4mm;margin:3mm 0 4mm;page-break-inside:avoid}
a.pg{color:inherit;text-decoration:none}a.pg::before{content:target-counter(attr(href),page)}
.ref{display:flex;gap:8mm}.ref table{width:79mm}.ref td:first-child{width:27mm}
'''%((P,)+(('178mm','200mm') if GS else ('190mm','212mm'))+(('#4b2bb5',)*3 if GS else ('#1f3fd0',)*3))
    html='<html lang="en"><head><meta charset="utf-8"><title>%s User Manual, version %s</title><meta name="author" content="Marc Golombeck"><style>%s</style></head><body><div class="cover"><img src="img/%splay.png"><h5>%s</h5><p>The audio CD player for the %s<br>User Manual</p><small>Version %s, %s<br>Program: Marc Golombeck. Screen design: Daniel, 8 Bit Shack</small></div><div class="toc"><h4>Contents</h4><ul>%s</ul></div>%s</body></html>'%(P,VER,css,I,P,g('Apple IIgs','128K Apple IIe'),VER,DATE,T,''.join(H))
    out='../%s_User_Manual_v%s.pdf'%(g('CDIIGS','CDIIE'),VER)
    HTML(string=html,base_url='.').write_pdf(out,optimize_images=True); print(out,os.path.getsize(out))
build(False); build(True)
