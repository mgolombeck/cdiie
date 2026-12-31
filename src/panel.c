/* CD//e - panels: track list, settings, help; start-up (overlay CD.PANEL) */
#include <string.h>
#include "cd2e.h"
extern u8 scr, rep, shuf, prog, ord[99], on, op, plist[99], pn, newart, newscsi, cards;
extern char sb[64]; extern u8 sn;
void __fastcall__ s2(u8 v); void sc(char c); void __fastcall__ ss(const char *s); void __fastcall__ sdec(u8 v); void __fastcall__ stime(u16 s);
u8 waitkey(void); u8 __fastcall__ inprog(u8 t); void __fastcall__ order(u8 first); void __fastcall__ start(u8 t);
u8 net_try(void); void tphide(void); void net_reset(void); u8 rnd8(void);

#ifdef GS
#include "../gs/gs.h"
#endif
/* ---------------- start-up picture ---------------- */
u16 splt;                       /* since when it is on the screen */
void __fastcall__ unpack(u8 pages);
#ifndef GS
u8 frames_load(void);
#pragma code-name (push, "OVPAN")
#pragma rodata-name (push, "OVPANR")
#else
#pragma code-name (push, "LC")
#endif
static u8 upg;
void ufill(void) { fread_(nb, 256); }
/* 256 bytes in lz_stk: IIgs to bank C; IIe to where the cover ($0800) and the LZW
   tables ($8E00) will be in the auxiliary memory: aux half, then main half */
static u16 upa(void) { return (u16)(upg < 16 ? upg + 0x08 : upg + 0x7E) << 8; }
void uflush(void)
{
    am_src = (u16)lz_stk; am_n = 256;
#ifdef GS
    am_bk = 2; am_dst = (u16)upg << 8;
#else
    am_dst = upa();
#endif
    aux_put(); ++upg; tick();
}
u8 __fastcall__ picture(const char *n)
{
    strcpy(path, n);
    if (!fopen_r()) return 0;
    upg = 0;
#ifdef GS
    unpack(128);
#else
    unpack(64);
#endif
    fclose_();
    return 1;
}
#ifndef GS
/* from there to the screen */
static void show(void)
{
    am_dst = (u16)lz_stk; am_n = 256;
    for (upg = 0; upg < 64; ++upg) {
        am_src = upa(); aux_get();
        if (upg < 32) *(volatile u8 *)0xC055 = 0;
        memcpy((u8 *)0x2000 + ((u16)(upg & 31) << 8), lz_stk, 256);
        *(volatile u8 *)0xC054 = 0;
        tick();
    }
}
#pragma rodata-name (pop)
#endif
#pragma code-name (pop)
#pragma code-name (push, "OVPAN")
#pragma rodata-name (push, "OVPANR")
#ifdef GS
#define BAUD3 "57600 (card: 115200)"
#else
#define BAUD3 "115200"
#endif
void peek(void);
static void conf_load(void)
{
    static struct conf c;
    strcpy(path, "CD.CONF");
    if (!fopen_r()) return;
    if (fread_(&c, sizeof c) == sizeof c && !memcmp(c.magic, cf.magic, 4)) cf = c;
    fclose_();
}
static void conf_save(void)
{
    strcpy(path, "CD.CONF");
    if (fopen_w(sizeof cf)) { fwrite_(&cf, sizeof cf); fclose_(); }
}


/* 80 column text: s at column c, line l, n places wide */
static const char asc[] = "AAAAAAACEEEEIIIIDNOOOOOxOUUUUYPsaaaaaaaceeeeiiiidnooooo/ouuuuypy";
#ifdef GS
#define NAME " CD//gs"
static void __fastcall__ item(u8 c, u8 l, u8 n, const char *s, u8 inv)
{
    phide();
    cl_c = c; cl_l = l; cl_inv = (inv & 1) << 1 | inv >> 1;     /* 2: with one more row at the top */
    for (; n; --n) { cell(*s ? *s++ : ' '); ++cl_c; peek(); }
}
static void __fastcall__ head(const char *s)
{
    static const u16 pal[16] = {0,0x42A,0xBBB,0xFFF,0,0x42A,0xBBB,0xFFF,0,0x42A,0xBBB,0xFFF,0,0x42A,0xBBB,0xFFF};
    scr = 1; pvis = 0;
    fl_y0 = 0; fl_y1 = 199;
    fill(0);
    am_src = (u16)pal; pal_put(2);
    scb_set(0x82);
    fl_y1 = 13; fill(0x55);
    item(0, 0, 80, s, 1);
}
#else
#define NAME " CD//e"
static void __fastcall__ item(u8 c, u8 l, u8 n, const char *s, u8 inv)
{
    u8 *p = (u8 *)(0x400 + ((u16)(l & 7) << 7) + (l >> 3) * 40), v;
    tphide();
    for (; n; --n, ++c) {
        v = *s ? *s++ : ' ';
        if (v >= 0xC0) v = asc[v - 0xC0];
        if (inv & 1) { if (v >= 0x40 && v < 0x60) v -= 0x40; } else v |= 0x80;
        *(volatile u8 *)(c & 1 ? 0xC054 : 0xC055) = 0;
        p[c >> 1] = v;
    }
    *(volatile u8 *)0xC054 = 0;
}
static void __fastcall__ head(const char *s)
{
    u8 i;
    scr = 1;
    for (i = 0; i < 24; ++i) item(0, i, 80, "", 0);
    item(0, 0, 80, s, 1);
    *(volatile u8 *)0xC00F = 0;         /* small letters in inverse, too */
    *(volatile u8 *)0xC051 = 0;
}
#endif

static void __fastcall__ titem(u8 t, u8 top, u8 cur)
{
    u8 r = t - top + 2, k = inprog(t), inv = t == cur;
    sn = 0; if (t < 10) sc(' '); sdec(t); sc('.');
    item(1, r, 4, sb, inv);
    sn = 0; ss(isdata(t) ? "(data)" : *tit(t) ? tit(t) : "Track");
    item(5, r, 60, sb, inv);
    sn = 0; sc(' '); stime(tsec(t + 1) - tsec(t));
    item(65, r, 7, sb, inv);
    sn = 0; sb[0] = 0; if (k) { ss("Prog "); sdec(k); }
    item(72, r, 8, sb, inv);
}
#define ROWS 19
void p_tracks(void)
{
    u8 cur = trk, top = t0, k, i, all = 1;
    head(NAME "   Track list");
    item(1, 22, 79, "Return: play    P: program on/off    C: clear program    Esc: back", 0);
    for (;;) {
        if (cur < top || cur >= top + ROWS) { top = t0 + (cur - t0) / ROWS * ROWS; all = 1; }
        if (all) for (i = 0; i < ROWS; ++i) {
            if (top + i <= t1) titem(top + i, top, cur);
            else item(0, i + 2, 80, "", 0);
        }
        all = 0;
        k = waitkey();
        if (k >= 0x96) k = 27;                  /* click on the lines at the bottom */
        if (k > 0x81 && k < 0x82 + ROWS && top + (k - 0x82) <= t1) {
            i = cur; cur = top + (k - 0x82);
            if (i == cur) k = 13;               /* second click: play */
            else { titem(i, top, cur); titem(cur, top, cur); continue; }
        }
        if (!disc || k == 27 || k == 'T' || k == 't') break;
        i = cur;
        if (k == 11 && cur > t0) --cur;
        else if (k == 10 && cur < t1) ++cur;
        else if (k == 8 && cur >= t0 + ROWS) cur -= ROWS;
        else if (k == 21) { cur = cur + ROWS > t1 ? t1 : cur + ROWS; }
        else if (k == 13) { prog = prog && inprog(cur); start(cur); break; }
        else if (k == 'c' || k == 'C') { pn = prog = 0; all = 1; continue; }
        else if ((k == 'p' || k == 'P') && !isdata(cur)) {
            i = inprog(cur);
            if (i) { memmove(plist + i - 1, plist + i, pn - i); --pn; } else plist[pn++] = cur;
            prog = pn != 0;
            if (cur < t1) ++cur;
            all = 1; continue;
        } else continue;
        if (cur >= top && cur < top + ROWS) { titem(i, top, cur); titem(cur, top, cur); }
    }
    if (st && prog) { order(0); for (i = 0; i < on; ++i) if (ord[i] == trk) op = i; }
}
static void __fastcall__ sitem(u8 i, u8 cur)
{
    static const char *const lab[9] = {"Network", "Modem slot", "Modem speed", "Titles automatically", "Play when a disc is inserted",
        "Cover on the disc", "Other SCSI card (CMS, 5380)", "Title server", "E-mail for the server"};
    static const char *const nets[6] = {"Automatic", "Uthernet II", "CoGS", "FujiNet", "WiFi modem", "Off"};
    static const char *const bds[3] = {"9600", "19200", BAUD3};
    static const char *const yn[2] = {"No", "Yes"};
    const char *v;
    sn = 0; sb[0] = 0;
    switch (i) {
    case 0: v = nets[cf.net]; break;
    case 1: if (cf.mslot) { sdec(cf.mslot); v = sb; } else v = "Automatic"; break;
    case 2: v = bds[cf.mbaud]; break;
    case 3: v = yn[cf.autonet]; break;
    case 4: v = yn[cf.autoplay]; break;
    case 5: v = yn[cf.art]; break;
    case 6: if (cf.scsi) { ss("Slot "); sdec(cf.scsi); v = sb; } else v = "None"; break;
    case 7: v = cf.server; break;
    default: v = cf.mail[0] ? cf.mail : "(none)";
    }
    item(2, i * 2 + 2, 30, lab[i], 0);
    item(34, i * 2 + 2, 42, v, i == cur ? 3 : 2);
}
static void __fastcall__ edit(u8 row, char *d)
{
    static char b[42]; u8 n, k;
    strcpy(b, d); n = strlen(b);
    for (;;) {
        b[n] = '_'; b[n + 1] = 0;
        item(34, row, 42, b, 3);
        k = waitkey();
        if (k == 27) return;
        if (k == 13) { b[n] = 0; strcpy(d, b); return; }
        if ((k == 8 || k == 127) && n) --n;
        else if (k > 32 && k < 127 && n < 38) b[n++] = k;
    }
}
/* key T */
static void __fastcall__ sip(u8 *p) { sdec(p[0]); sc('.'); sdec(p[1]); sc('.'); sdec(p[2]); sc('.'); sdec(p[3]); }
static void net_test(void)
{
    u8 r = net_try();
    sn = 0;
    if (r) {
        ss(ncard == 1 ? "Uthernet II" : ncard == 2 ? "CoGS" : ncard == 3 ? "FujiNet" : "Modem");
        ss(" ready");
        if (ncard < 3) { ss(", address "); sip(ipa); }
    } else { ss("Failed: "); ss(nerr == NE_CARD ? "no card found" : nerr == NE_LINK ? "no link" : nerr == NE_DHCP ? "no address (DHCP)" : "no answer"); }
}
void p_setup(void)
{
    u8 cur = 0, k, i, d, art = cf.art, sl = cf.scsi;
    head(NAME "   Settings");
    item(2, 22, 78, "Up/down: choose   Left/right: change   Return: edit text   Esc: save and back", 0);
    item(2, 23, 78, "T: test the network", 0);
    for (i = 0; i < 9; ++i) sitem(i, 0);
    for (;;) {
        k = waitkey(); i = cur;
        if (k == 0x96) k = 27; else if (k == 0x97) k = 'T';
        if (k > 0x81 && k < 0x94) {
            cur = ((k & 0x7F) - 2) >> 1; if (cur > 8) cur = 8;
            if (i == cur) k = cur > 6 ? 13 : 21; else k = 0;
        }
        if (k == 27) break;
        if (k == 11 && cur) --cur;
        else if (k == 10 && cur < 8) ++cur;
        else if (k == 't' || k == 'T') {
            item(2, 20, 78, "Connecting...", 0);
            net_test();
            nabort = 0;
            item(2, 20, 78, sb, 0);
            continue;
        }
        else if (k == 8 || k == 21) {
            d = k == 21;
            switch (cur) {
            case 0: cf.net = d ? (cf.net + 1) % 6 : cf.net ? cf.net - 1 : 5; net_reset(); break;
            case 1: cf.mslot = d ? (cf.mslot + 1) & 7 : (cf.mslot - 1) & 7; net_reset(); break;
            case 2: cf.mbaud = d ? (cf.mbaud + 1) % 3 : cf.mbaud ? cf.mbaud - 1 : 2; net_reset(); break;
            case 3: cf.autonet ^= 1; break;
            case 4: cf.autoplay ^= 1; break;
            case 5: cf.art ^= 1; break;
            case 6: cf.scsi = d ? (cf.scsi + 1) & 7 : (cf.scsi - 1) & 7; 
            }
        }
        else if (!k) ;
        else if (k == 13 && cur > 6) edit(cur * 2 + 2, cur == 7 ? cf.server : cf.mail);
        else continue;
        sitem(i, cur); sitem(cur, cur);
    }
    conf_save();
    newart = art != cf.art;
    newscsi = sl != cf.scsi;
}
void p_help(void)
{
    static const char *const h[18] = {
        " Space play / pause", "   S   stop", "   E   eject / load", "   P   previous title", "   N   next title",
        "   R   back 10 seconds", "   F   forward 10 seconds", " 1-9 0 title number", "   Z   shuffle",
        "   X   repeat title / disc / off", "   T   track list and program", "   I   look up titles and cover",
        "   C   cover on the whole screen", "   A   cover on the disc on / off", "   L   next CD-ROM drive", "   V   drive log",
        "   O   settings (network, titles)", "   Q   quit (the music plays on)"};
    u8 i, c, l;
    head(NAME "   Keys                                                   Version 1.0.10");
    for (i = 0; i < 18; ++i) {
        c = i < 9 ? 2 : 40; l = (i < 9 ? i : i - 9) * 2 + 2;
        item(c, l, 7, h[i], 3);
        item(c + 9, l, 29, h[i] + 7, 0);
    }
    item(2, 20, 78, "Arrows + Return: buttons.  Mouse, joystick: 0 = Return, 1 = pause, back", 0);
    item(2, 22, 78, "Screen: Daniel, 8 Bit Shack      Engine: GS/OS95", 0);
    waitkey();
}
static void __fastcall__ hx(u8 v) { static const char h[] = "0123456789ABCDEF"; sc(h[v >> 4]); sc(h[v & 15]); }
/* what was sent to the drive and what it said, the newest at the bottom */
void p_log(void)
{
    static const char *const bn[8] = {"REW", "PREV", "PLAY", "PAUSE", "NEXT", "FF", "STOP", "EJECT"};
    static const char *const sn_[3] = {"stopped", "playing", "paused"};
    u8 i, k = lgp; const char *w; u16 t;
    head(NAME "   Drive log");
    item(2, 2, 78, dname, 0);
    for (i = 0; i < LGN; ++i) {
        if (++k == LGN) k = 0;
        if (!lgop[k]) continue;
        t = ticks - lgti[k]; sn = 0; sc('-'); sdec(t / 60 > 255 ? 255 : t / 60); sc('.'); sc('0' + (u8)(t % 60) / 6);
        item(2, i + 3, 8, sb, 0);
        sn = 0;
        if (lgop[k] >= 0xF0) { ss(lgy[k] ? lgy[k] == 2 ? "MOUSE  " : "JOYSTICK  " : "KEY  "); ss(bn[lgop[k] & 7]); ss("  title "); sdec(lgx[k]); }
        else if (lgop[k] == 0x42 && lgr[k] < 3 && !(lgr[k] == 1 && lgy[k] > 99)) { ss("   is "); ss(sn_[lgr[k]]); if (lgr[k]) { ss("  title "); sdec(lgx[k]); } else { ss("  code "); hx(lgx[k]); } ss("  at "); s2(lgy[k]); sc(':'); s2(lgz[k]); }
        else {
            ss("   $"); hx(lgop[k]);
            w = lgop[k] == 0x47 || lgop[k] == 0xC8 ? " PLAY " : lgop[k] == 0x4B || lgop[k] == 0xCA ? " PAUSE " : lgop[k] == 0x48 ? " PLAY TITLE " : lgop[k] == 0x2B ? " SEEK " : lgop[k] == 0x43 || lgop[k] == 0xC1 ? " CONTENTS " : " ";
            ss(w); hx(lgx[k]); sc(' '); hx(lgy[k]); sc(' '); hx(lgz[k]);
            ss(!lgr[k] ? "  ok" : lgr[k] == 1 ? "  REFUSED" : lgr[k] == 2 ? "  NO ANSWER" : "  STUCK");
        }
        item(12, i + 3, 60, sb, 0);
    }
    item(2, 22, 78, "Something went wrong? Take a photo of this screen at once. Any key: back", 0);
    waitkey();
}
u8 init(void)
{
#ifndef GS
    u8 i;
    if (!picture("CD.SPLASH")) return 0;
    show();
    splt = ticks;
    if (!frames_load() || !picture("CD.SCREEN")) return 0;
    for (i = 7; i; --i) {               /* AppleMouse card */
        u8 *p = (u8 *)(0xC000 + ((u16)i << 8));
        if (p[5] == 0x38 && p[7] == 0x18 && p[0x0B] == 1 && p[0x0C] == 0x20 && p[0xFB] == 0xD6) {
            ms_page = 0xC0 | i;
            ms_call(0x19);                              /* InitMouse */
            ms_a = 1; ms_call(0x12);                    /* SetMouse: on, no interrupts */
            *(u8 *)0x478 = *(u8 *)0x578 = 0;            /* 0..279, 0..191 */
            *(u8 *)0x4F8 = 279 & 255; *(u8 *)0x5F8 = 1;
            ms_a = 0; ms_call(0x17);
            *(u8 *)0x478 = *(u8 *)0x578 = 0; *(u8 *)0x4F8 = 191; *(u8 *)0x5F8 = 0;
            ms_a = 1; ms_call(0x17);
            *(u8 *)(0x478 + i) = 70; *(u8 *)(0x578 + i) = 0;    /* on PLAY */
            *(u8 *)(0x4F8 + i) = 168; *(u8 *)(0x5F8 + i) = 0;
            ms_call(0x16);
            break;
        }
    }
#endif
    conf_load();
    if (!cf.mac[0] && !cf.mac[5]) {     /* a private address, once and for all */
        cf.mac[0] = 2; cf.mac[1] = 'C'; cf.mac[2] = 'D';
        cf.mac[3] = rnd8(); cf.mac[4] = *(u8 *)0x4E ^ rnd8(); cf.mac[5] = *(u8 *)0x4F ^ rnd8();
        if (!cf.mac[5]) cf.mac[5] = 1;
    }
    cards = cd_scan();
    /* from a fast disk: at least 2.5 seconds, or until a key is pressed */
    while (ticks - splt < 150 && !(*(volatile u8 *)0xC000 & 0x80)) vblwait();
    if ((*(volatile u8 *)0xC000 | 32) != ('o' | 0x80)) *(volatile u8 *)0xC010 = 0;    /* O: see main */
#ifndef GS
    show();
    stash(0);
#endif
    return 1;
}

/* why the network has not delivered, or r = 2: the disc is not known */
extern u16 hst, dzs; extern char hexid[9];
static void __fastcall__ code3(u16 v) { sc('0' + v / 100); sc('0' + v / 10 % 10); sc('0' + v % 10); }
void __fastcall__ p_net(u8 r)
{
    static const char *const e[8] = {"", "No network card: offline", "Network: no link", "Network: name not found",
        "Network: server refused", "Network: no answer", "Stopped", "Network: no address (DHCP)"};
    sn = 0; sb[0] = 0;
    if (r == 2) { ss("Disc "); ss(hexid); ss(" not in the database"); }
    else if (nerr == NE_SRV) { ss("Title servers do not answer: "); code3(dzs); ss(", "); code3(hst); }
    else ss(e[nerr]);
    msg(sb);
}
