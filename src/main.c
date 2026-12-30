/* ================================================================
   CD//e - audio CD player for the 128 KB Apple IIe, double hi-res
   Screen by Daniel (8 Bit Shack), engine from GS/OS95. GPL v3.
   ================================================================ */
#include <string.h>
#include "cd2e.h"

#ifdef GS
#include "../gs/gs.h"
#define D_PAL d_pal();
#define LINE(y) ((y) < 4 ? 0 : ((y) - 4) >> 3)
#define FTICKS 4
#define FRAMES NF
#define PDX 104
#define PDY 106
#define MDRAW(s) m_draw(s)
#else
#define D_PAL
#define LINE(y) ((y) >> 3)
#define FTICKS 5
#define FRAMES 12
#define PDX 190
#define PDY 102
#define MDRAW(s) m_draw(s)
#endif
void net_reset(void);
void art_forget(void);

struct conf cf = { {'C','D','2',2}, 0, 0, 0, 1, 1, 1, {0,0,0,0,0,0},
    "freedb.dbpoweramp.com", "", 0 };

/* ---------------- files (ProDOS) ---------------- */
char path[40];
static u8 ppath[41];
static u8 fref;
static u8 mo[6], mr[8], mc_[2], mk_[12];
static u8 __fastcall__ call(u8 c, void *p) { mli_cmd = c; mli_pb = (u16)p; return mli(); }
static void pp(void) { ppath[0] = strlen(path); memcpy(ppath + 1, path, ppath[0]); }
static u8 fopen_x(void)
{
    mo[0] = 3; mo[1] = (u8)(u16)ppath; mo[2] = (u16)ppath >> 8; mo[3] = 0; mo[4] = 0x08;
    if (call(0xC8, mo)) return 0;
    fref = mo[5];
    return 1;
}
u8 fopen_r(void) { pp(); return fopen_x(); }
static u8 __fastcall__ mk(u8 dir)
{
    memset(mk_, 0, 12);
    mk_[0] = 7; mk_[1] = (u8)(u16)ppath; mk_[2] = (u16)ppath >> 8;
    mk_[3] = 0xC3; mk_[4] = dir ? 0x0F : 0x06; mk_[7] = dir ? 0x0D : 1;
    return call(0xC0, mk_);
}
/* a new file for size bytes; the old one goes. Not when the disk is nearly full */
u8 fopen_w(u16 size)
{
    u8 e;
    pp();
    mo[0] = 1; mo[1] = (u8)(u16)ppath; mo[2] = (u16)ppath >> 8;
    call(0xC1, mo);
    e = mk(0);
    if (e == 0x44 || e == 0x46) {               /* the folder is missing */
        ppath[0] = 4; mk(1); pp(); e = mk(0);
    }
    if (e || !fopen_x()) return 0;
    mr[0] = 2; mr[1] = fref; mr[2] = (u8)size; mr[3] = size >> 8; mr[4] = 0;
    size = 0;
    return 1;
}
static u16 __fastcall__ rw(u8 c, void *b, u16 n)
{
    u8 e;
    mr[0] = 4; mr[1] = fref; mr[2] = (u8)(u16)b; mr[3] = (u16)b >> 8; mr[4] = (u8)n; mr[5] = n >> 8;
    mr[6] = mr[7] = 0;
    e = call(c, mr);
    if (e && c == 0xCB) {                       /* disk full: no half file */
        fclose_();
        mo[0] = 1; call(0xC1, mo);
        return 0;
    }
    return mr[6] | ((u16)mr[7] << 8);
}
u16 __fastcall__ fread_(void *b, u16 n) { return rw(0xCA, b, n); }
u8 __fastcall__ fwrite_(void *b, u16 n) { return fref ? rw(0xCB, b, n) == n : 0; }
void fclose_(void) { if (!fref) return; mc_[0] = 1; mc_[1] = fref; call(0xCC, mc_); fref = 0; }

/* ---------------- overlays ----------------
   slot 1: 0 network, 1 panels; slot 2: 2 titles, 3 cover, 4 its address */
extern u8 OV1[], OV2[];
static u8 loaded[2] = {255, 255};
void peek(void);
static void die(void);
void __fastcall__ ov(u8 n)
{
#ifdef GS
    static const u8 bk[5] = {0,0,1,1,1};
    static const u16 ad[5] = {0xC000,0xE000,0xD900,0xE360,0xEDC0};
    u8 sl = n > 1;
    if (loaded[sl] == n) return;
    am_bk = bk[n]; am_src = ad[n]; am_dst = (u16)(sl ? OV2 : OV1); am_n = sl ? 0x0A60 : 0x2000;
    aux_get();
    loaded[sl] = n;
#else
    static const char *const nm[5] = {"CD.NET", "CD.PANEL", "CD.TITLE", "CD.COVER", "CD.FIND"};
    u8 *p = n < 2 ? OV1 : OV2, sl = n > 1; u16 k;
    if (loaded[sl] == n) return;
    strcpy(path, nm[n]);
    while (!fopen_r()) die();
    while ((k = fread_(p, 1024)) != 0) { p += k; idle(); }
    fclose_();
    loaded[sl] = n;
#endif
}

#ifdef GS
#include "../gs/ui.c"
#else
/* ---------------- text ---------------- */
static u16 __fastcall__ width(const char *s, u8 dbl)
{
    u16 w = 0; u8 c;
    while ((c = *s++)) {
        c = c >= 0xC0 ? fwid[c - 0x60] : c < 128 ? fwid[c - 32] : 7;
        w += dbl ? ((c + 1) & 0xFE) << 1 : c;
    }
    return w;
}
#define LEFT 0
#define CENTER 1
/* s in the field from cell col on, n cells wide, sh dots further right.
   dbl 1: Daniel's wide letters if they fit, else the normal ones */
static void __fastcall__ text(u8 col, u8 sh, u8 y, u8 n, u8 dbl, u8 how, const char *s)
{
    u16 w = width(s, dbl), f = n * 7U - sh;
    bl_col = col; bl_y = y; bl_n = n;
    tx_clear();
    if (dbl && w > f) { dbl = 0; w = width(s, 0); }
    tx_dbl = dbl;
    f = how && w < f ? sh + ((f - w) >> 1) : sh;
    if (dbl) while ((f + col * 7U & 3) != 2) ++f;   /* on Daniel's grid of four dots */
    tx_cell = f / 7; tx_sh = f % 7;
    while (*s && tx_cell < n - 1) { if (!(*s & 3)) peek(); tx_put(*s++); }
    peek();
    phide();
    tx_blit();
}
#pragma bss-name (push, "LOWBSS")
static char b[52];
#pragma bss-name (pop)
/* wide letters only; what does not fit is shown in turn, page pg of it */
static u8 pg, multi; static u16 pgt;
static void __fastcall__ wide(u8 col, u8 sh, u8 y, u8 n, u8 how, const char *s)
{
    static u8 at[6]; u8 k, m, cnt = 0, sp; u16 w, f = n * 7U - sh - 4;
    if (width(s, 1) > f) {
        multi = 1; k = 0;
        do {
            at[cnt++] = k;
            for (w = 0, sp = 0; s[k]; ++k) {            /* as many words as fit */
                b[0] = s[k]; b[1] = 0;
                w += width(b, 1);
                if (w > f) break;
                if (b[0] == ' ') sp = k + 1;
            }
            if (s[k] && sp) k = sp;
        } while (s[k] && cnt < 5);
        at[cnt] = k;
        m = pg % cnt;
        k = at[m + 1] - at[m];
        memcpy(b, s + at[m], k); b[k] = 0; s = b;
    }
    text(col, sh, y, n, 1, how, s);
}
#pragma bss-name (push, "LOWBSS")
char sb[64];
#pragma bss-name (pop)
u8 sn;
void sc(char c) { sb[sn++] = c; sb[sn] = 0; }
void __fastcall__ ss(const char *s) { while (*s && sn < 62) sc(*s++); }
void __fastcall__ s2(u8 v) { sc('0' + v / 10); sc('0' + v % 10); }
void __fastcall__ sdec(u8 v) { if (v >= 100) { sc('0' + v / 100); v %= 100; sc('0' + v / 10); } else if (v >= 10) sc('0' + v / 10); sc('0' + v % 10); }
void __fastcall__ stime(u16 s) { u8 m = s / 60; if (m > 99) sc('1'); s2(m % 100); sc(':'); s2(s % 60); }

/* ---------------- the player's screen ---------------- */
u8 scr;                  /* 0 player, else a panel is shown */
static u8 frame; static u16 ftime, ptime, mtime;
#pragma bss-name (push, "LOWBSS")
char mtext[48];
#pragma bss-name (pop)
static u8 mshown;               /* a message stands in the drive's line */
static u8 sel = 2;              /* chosen button */
static u8 barx;                 /* end of the bar, in half dots /2 */
u8 cards;

/* order of play */
u8 rep, shuf, prog;      /* repeat 0 off, 1 title, 2 disc */
#pragma bss-name (push, "P3BSS")
u8 ord[99], plist[99];
#pragma bss-name (pop)
u8 on, op;      /* titles to play and the place in it */
u8 pn;        /* the program */
static u8 discgone;

static void d_time(void)
{
    if (scr) return;
    sn = 0;
    if (disc) { stime(rm * 60U + rs); ss(" / "); stime(tsec(trk + 1) - tsec(trk)); }
    else ss("--:-- / --:--");
    text(40, 5, 53, 28, 1, LEFT, sb);
}
static void d_bar(u8 all)
{
    u16 len, p; u8 x, c, k, a, b;
    if (scr) return;
    len = disc ? tsec(trk + 1) - tsec(trk) : 0;
    p = rm * 60U + rs;
    if (p > len) p = len;
    while (len > 480) { len >>= 1; p >>= 1; }   /* 133 steps of four dots */
    x = len ? (p * 133U) / len : 0;
    if (x == barx && !all) return;
    a = all ? 0 : x < barx ? x : barx; b = all ? 133 : x > barx ? x : barx;
    barx = x;
    /* dot 16, 20, 24 ... : one dot in four is dark blue */
    ln_c0 = 2 + (a * 4U) / 7; k = 2 + (b * 4U + 3) / 7; ln_c1 = k > 77 ? 77 : k;
    memset(ln_buf, 0, 80);
    for (c = 0; c < x; ++c) { p = 16 + c * 4U; ln_buf[p / 7] |= 1 << (p % 7); }
    ln_y0 = 155; ln_y1 = 165;
    phide(); ln_put();
}
/* the line above the bar: on the right as Daniel has it, or, if it is long, over the whole width */
static void __fastcall__ m_draw(const char *s)
{
    if (width(s, 1) > 53 * 7 - 4) wide(1, 0, 141, 78, CENTER, s);
    else { text(1, 0, 141, 25, 0, LEFT, ""); wide(26, 0, 141, 53, CENTER, s); }
}
static void d_drive(void)
{
    if (scr) return;
    mshown = 0;
    m_draw(ndrv || demo ? dname : cards ? "No CD-ROM drive found (D: demo)" : "No SCSI card (D: demo, O: settings)");
}
void __fastcall__ msg(const char *s)
{
    if (scr) return;
    pg = 0;
    strncpy(mtext, s, 47);
    m_draw(s);
    mshown = 1; mtime = ticks; pg = 0; pgt = ticks;
}
/* a file of the program is missing: ask for the disk */
static void die(void)
{
    u8 o = scr;
    scr = 0; msg("Insert the CD//e disk, press a key");
    while (!key()) tick();
    scr = o;
}
static void d_state(void)
{
    static const char *const stn[3] = {"Stopped", "Playing", "Paused"};
    if (scr) return;
    text(0, 0, 129, 27, 1, CENTER, (const char *)(disc ? (const char *)stn[st] : (const char *)"No disc"));
}
static void d_text(void)
{
    if (scr) return;
    multi = 0;
    wide(40, 5, 98, 39, LEFT, !disc ? "" : isdata(trk) ? "(data)" : titles[trk - t0]);
    wide(40, 5, 115, 39, LEFT, disc ? artist : "");
    wide(40, 5, 129, 39, LEFT, disc ? album : "");
}
static void d_track(void)
{
    if (scr) return;
    pg = 0; pgt = ticks;
    sn = 0;
    if (disc) { ss("TRACK "); sdec(trk); sc('/'); sdec(t1); }
    text(0, 0, 115, 27, 1, CENTER, sn ? sb : "");
    sn = 0;
    if (disc) { ss("Total "); stime(tsec(t1 + 1) - tsec(t0)); sb[sn - 3] = '.'; }
    text(40, 5, 70, 28, 1, LEFT, sn ? sb : "");
    d_text();
    d_time(); d_state(); d_bar(0);
}
static void d_mode(void)
{

    if (scr) return;
    sn = 0; sb[0] = 0;
    if (shuf) ss("SHUFFLE  ");
    if (prog) ss("PROGRAM  ");
    if (rep) ss(rep == 1 ? "REPEAT TITLE  " : "REPEAT DISC  ");
    if (!sn && genre[0] && disc) ss(genre);
    wide(40, 5, 84, 39, LEFT, sb);
}
static const u16 bx0[8], bx1[8];
static void __fastcall__ d_btn(u8 b)
{
    if (scr) return;
    ln_y0 = 178; ln_y1 = 186; ln_c0 = bx0[b] / 7; ln_c1 = bx1[b] / 7;
    memset(ln_buf + ln_c0, 0x7F, ln_c1 - ln_c0 + 1);
    ln_buf[ln_c0] = 0x7F << (u8)(bx0[b] % 7) & 0x7F;
    ln_buf[ln_c1] = 0x7F >> (6 - (u8)(bx1[b] % 7));
    phide(); ln_eor();
}
static void __fastcall__ choose(u8 b) { peek(); if (b == sel) return; d_btn(sel); sel = b; d_btn(sel); }
static void redraw(void)
{
    scr = 0; pvis = 0;
    *(volatile u8 *)0xC050 = 0;
    stash(1);
    disc_blit(frame);
    d_bar(1);
    d_track(); d_mode(); d_drive();
    d_btn(sel);
}

#endif
/* ---------------- playing in order ---------------- */
u8 rnd8(void)
{
    static u16 r;
    r ^= ticks; if (!r) r = 0x6502;
    r ^= r << 7; r ^= r >> 9; r ^= r << 8;
    return r;
}
/* the order: program or all titles, shuffled or not. first = title to begin with */
void __fastcall__ order(u8 first)
{
    u8 t, i, j;
    on = 0;
    if (prog) { memcpy(ord, plist, pn); on = pn; }
    else for (t = t0; t <= t1; ++t) if (!isdata(t)) ord[on++] = t;
    op = 0;
    if (shuf) for (i = on; i > 1; --i) { j = rnd8() % i; t = ord[i - 1]; ord[i - 1] = ord[j]; ord[j] = t; }
    if (first) for (i = 0; i < on; ++i) if (ord[i] == first) {
        if (shuf) { ord[i] = ord[0]; ord[0] = first; } else op = i;
        break;
    }
}
/* plain playing lets the drive run through, without a gap between titles */
#define single() (shuf || prog || rep == 1)
/* the drive must know where to stop when that has changed */
static void limit(void)
{
    u8 o = one;
    if (!st) return;
    one = single();
    if (o != one) cd_jump(0);
}
static void perr(void)
{
    static const char hx[] = "0123456789ABCDEF";
    u8 i, v;
    sn = 0;
    ss(cd_err == 1 ? "Drive refused, sense " : cd_err == 2 ? "Drive does not answer" : "SCSI bus stopped");
    if (cd_err == 1) for (i = 0; i < 3; ++i) { v = sense[i ? 11 + i : 2]; if (i) sc('/'); sc(hx[v >> 4]); sc(hx[v & 15]); }
    msg(sb);
}
static void __fastcall__ play(u8 t)
{
    if (!disc) return;
    if (!cd_play(t, single()) && !isdata(t)) perr();
    d_track();
}
void __fastcall__ start(u8 t) { order(t); if (on) play(prog || shuf ? ord[op] : t); }
static void __fastcall__ step(signed char d)
{
    u8 was = st;
    if (!disc) return;
    if (d < 0 && was && (rm || rs > 2)) { play(trk); return; }
    if (single() && rep != 1 && on) {
        if (d > 0) { if (op + 1 < on) ++op; else if (rep == 2) op = 0; else return; }
        else if (op) --op;
        trk = ord[op];
    } else {
        if (d > 0) { if (trk < t1) ++trk; else if (rep == 2) trk = t0; else return; }
        else if (trk > t0) --trk;
    }
    if (was) play(trk);
    else { rm = rs = 0; d_track(); }
}
/* the drive stopped by itself */
static void next(void)
{
    ended = 0;
    if (rep == 1) { play(trk); return; }
    if (single()) {
        if (op + 1 < on) { ++op; play(ord[op]); return; }
        if (rep == 2) { order(0); play(ord[0]); return; }
    } else if (rep == 2) { play(t0); return; }
    trk = prog && pn ? plist[0] : t0;
    d_track();
}

/* ---------------- mouse and joystick ---------------- */
#ifdef GS
#include "../gs/input.c"
#else
static u8 mlast, click, jok, jrep, jold, jb, kq; static u16 mt, jt;
static u8 tsav; static u8 *tpos;        /* pointer on the text screen */
void tphide(void)
{
    if (!tpos) return;
    *(volatile u8 *)(tsav & 1 ? 0xC054 : 0xC055) = 0;
    *tpos = jold;
    *(volatile u8 *)0xC054 = 0;
    tpos = 0;
}
#define HOLE(a) (*(volatile u8 *)((a) + (ms_page & 7)))
/* buttons and keys, also while something is drawn or the drive is busy: a short
   click must not get lost. Called from text() and from the waiting loop in scsi.s */
void peek(void)
{
    u8 b;
    if (ms_page) {
        ms_call(0x14);
        b = HOLE(0x778) & 0x80;
        if (b && !mlast && click < 9) ++click;
        mlast = b;
    }
    if (jok && *(volatile u8 *)0xC061 & 0x80) jb = 1;
    b = *(volatile u8 *)0xC000;
    if (!kq && b & 0x80 && b != 0x9B) kq = key();
}
static void mouse(void)
{
    u16 x; u8 y;
    if (!ms_page || ticks == mt) return;
    mt = ticks;
    peek();
    x = (HOLE(0x478) | (u16)HOLE(0x578) << 8) << 1; y = HOLE(0x4F8);
    if (scr == 2) return;
    if (scr) {
        if (tpos && x == px && y == py) return;
        tphide();
        px = x; py = y; tsav = x / 7; y >>= 3;
        tpos = (u8 *)(0x400 + ((u16)(y & 7) << 7) + (y >> 3) * 40 + (tsav >> 1));
        *(volatile u8 *)(tsav & 1 ? 0xC054 : 0xC055) = 0;
        jold = *tpos; *tpos = 0x20;
        *(volatile u8 *)0xC054 = 0;
        return;
    }
    if (x != px || y != py) { phide(); px = x; py = y; }
    pshow();
}
#endif
/* the joystick as arrow keys, button 0 Return, button 1 Esc or play/pause */
static u8 stick(void)
{
    static u8 last, jn; u8 k = 0;
    if (ticks - jt < 3) return 0;
    jt = ticks;
    jread();
    /* There is one if it stands still in the middle for two seconds. An empty socket
       can give any value now and then, and "up" would start the title again */
    if (jx > 85 || jy > 85) jok = jn = 0;
    if (!jok) {
        if ((u8)(jx - 25) < 28 && (u8)(jy - 25) < 28 && (u8)(jx - jrep + 2) < 5) { if (++jn > 40) jok = 1; }
        else { jn = 0; jrep = jx; }
        return 0;
    }
    if (*(volatile u8 *)0xC061 & 0x80 || jb) k = 13;
    else if (*(volatile u8 *)0xC062 & 0x80) k = scr ? 27 : ' ';
    else if (jx < 18) k = 8; else if (jx > 60) k = 21;
    else if (jy < 18) k = 11; else if (jy > 60) k = 10;
    jb = 0;
    if (k != last) { last = k; jrep = 8; return k; }
    if (k == 13 || k == 27 || k == ' ') return 0;
    if (k && !--jrep) { jrep = 2; return k; }
    return 0;
}
#ifdef GS
/* a click on the player's screen as a key; 0x80 + n: button n */
static u8 where(void)
{
    u8 i;
    if (py >= 177) { for (i = 0; i < 8; ++i) if (px + 2 >= bx0[i] && px <= bx1[i] + 2) return 0x80 | i; return 0; }
    if (py >= 158) {
        if (st && py < 174) {
            u16 l = tsec(trk + 1) - tsec(trk), x = px < 6 ? 0 : px - 6;
            cd_goto((u32)l * x / 310);
        }
        return 0;
    }
    if (px < 112) return py > 26 && py < 106 ? ' ' : py > 112 ? 'T' : py < 20 ? '?' : 0;
    if (py > 146) return 'O';
    if (py > 110) return 'C';
    if (py > 94) return 'T';
    return py < 48 ? '?' : 0;
}
#else
static const u16 bx0[8] = {9,69,137,205,291,367,407,477};
static const u16 bx1[8] = {65,133,201,287,363,403,473,555};
/* a click on the player's screen as a key; 0x80 + n: button n */
static u8 where(void)
{
    u8 i;
    if (py >= 177) { for (i = 0; i < 8; ++i) if (px + 2 >= bx0[i] && px <= bx1[i] + 2) return 0x80 | i; return 0; }
    if (py >= 153) {                    /* the bar: to this place in the title */
        if (st && py < 168) {
            u16 l = tsec(trk + 1) - tsec(trk), x = px < 14 ? 0 : px - 14;
            cd_goto((u32)l * x / 532);
        }
        return 0;
    }
    if (px < 186) return py > 26 && py < 102 ? ' ' : py > 112 ? 'T' : py < 20 ? '?' : 0;
    if (py > 140) return 'O';
    if (py > 112) return 'C';
    if (py > 95) return 'T';
    return py < 45 ? '?' : 0;
}
#endif
static u8 src;                  /* 0 keyboard, 1 joystick, 2 mouse */
/* the next key: keyboard, joystick, mouse. On the text screen a click is 0x80 + line */
u8 inkey(void)
{
    u8 k = kq;
    kq = src = 0;
    if (!k) k = key();
    if (!k && (k = stick()) != 0) src = 1;
    if (!k && click) {
        --click; src = 2;
        k = !scr ? where() : scr == 2 ? 27 : 0x80 | LINE(py);
    }
    return k;
}

/* everything that goes on by itself: clock, turning disc, the drive.
   Called from every waiting loop of the network, too */
void idle(void)
{
    u8 a, b, c, d;
    static u8 in;
    tick();
    if (in) return;
    in = 1;
    mouse();
    if (st == ST_PLAY && !scr && ticks - ftime >= FTICKS) {
        ftime = ticks;
        if (++frame == FRAMES) frame = 0;
        if (px < PDX && py > 15 && py < PDY) phide();
        disc_blit(frame);
        if (ms_page) pshow();
    }
    if (disc && ticks - ptime >= (seek || quiet ? 24 : 50)) {
        ptime = ticks;
        a = trk; b = st; c = rs; d = rm;
        cd_status();
        if (!disc) discgone = 1;
        else if (ended) next();
        else if (a != trk) d_track();
        else {
            if (b != st) d_state();
            if (c != rs || d != rm) { d_time(); d_bar(0); }
        }
    }
    if (multi && !scr && ticks - pgt > 200) {
        pgt = ticks; ++pg;
        d_text(); d_mode();
        if (mshown) MDRAW(mtext); else d_drive();
    }
    if (nabort == 0 && (*(volatile u8 *)0xC000) == 0x9B) { *(volatile u8 *)0xC010 = 0; nabort = 1; }
    in = 0;
}

/* ---------------- titles and cover of the disc ---------------- */
void __fastcall__ p_net(u8 r);    /* panel.c */
static void __fastcall__ nmsg(u8 r) { ov(1); p_net(r); }
/* looks for the address of the cover, then the cover part is in memory */
static u8 find(void)
{
    ov(0);
    if (!net_start()) return 0;
    ov(4); cv_find(); ov(3);
    return !nabort;
}
static void cover(void)
{
    if (!cf.art || demo) return;
    ov(3);
    if (!haveart && !art_load()) {
        if (!have || (!artist[0] && !album[0])) return;
        msg("Looking for the cover...");
        if (!find()) { nmsg(0); return; }
        if (!art_fetch()) { if (nerr) nmsg(0); return; }
    }
    msg("Printing the disc...");
    art_print();
    D_PAL phide(); disc_blit(frame);
    d_drive();
}
static void lookup(void)
{
    static const char *const cn[5] = {"", "Uthernet II", "CoGS", "FujiNet", "Modem"};
    u8 r;
    msg("Connecting to the network...");
    ov(0); ov(2);
    if (!net_start()) { nmsg(0); return; }
    sn = 0; ss(cn[ncard]); ss(": looking up titles..."); msg(sb);
    r = info_lookup();
    if (r == 1) { d_track(); d_mode(); msg("Titles found"); }
    else nmsg(r);
}
/* a disc is there: read it, play it, get its names */
static void __fastcall__ newdisc(u8 playit)
{
    pn = prog = 0;
    ov(2); info_newdisc(); art_forget();
    trk = t0;
    cd_status();
    info_load();
    redraw();
    if (playit && !st) start(t0);
    if (printed) { frames_load(); D_PAL phide(); disc_blit(frame); }
    if (demo) return;
    if (!have && cf.autonet && cf.net != 5) lookup();
    nabort = 0;
    if (disc) cover();
}

u8 waitkey(void)
{
    u8 k;
    nabort = 0;
    while (!(k = inkey())) { idle(); if (nabort) { nabort = 0; return 27; } }  /* (idle takes Esc) */
    return k;
}
u8 __fastcall__ inprog(u8 t) { u8 i; for (i = 0; i < pn; ++i) if (plist[i] == t) return i + 1; return 0; }
static void __fastcall__ sip(u8 *p) { sdec(p[0]); sc('.'); sdec(p[1]); sc('.'); sdec(p[2]); sc('.'); sdec(p[3]); }
u8 newart, newscsi;
void net_test(void)
{
    ov(0);
    net_reset();
    sn = 0;
    if (net_start()) {
        ss(ncard == 1 ? "Uthernet II" : ncard == 2 ? "CoGS" : ncard == 3 ? "FujiNet" : "Modem");
        ss(" ready");
        if (ncard < 3) { ss(", address "); sip(ipa); }
    } else { ss("Failed: "); ss(nerr == NE_CARD ? "no card found" : nerr == NE_LINK ? "no link" : nerr == NE_DHCP ? "no address (DHCP)" : "no answer"); }
    nabort = 0;
    ov(1);
}
void p_log(void); void p_tracks(void); void p_setup(void); void p_help(void); u8 init(void);
#ifdef GS
u8 __fastcall__ picture(const char *n);
#endif
extern u16 splt;
static void look(u8 first);
static void __fastcall__ panel(u8 n)
{
    ov(1);
    newart = 0;
    if (!n) p_tracks(); else if (n == 1) p_setup(); else if (n == 2) p_help(); else p_log();
    if (newscsi) {              /* (the search is in the same overlay) */
        newscsi = 0; demo = 0;
        cards = cd_scan(); ov(4); cd_select(0);
        redraw(); look(1);
        return;
    }
    limit();
    redraw();
    if (disc && newart) { if (cf.art) cover(); else if (printed) { frames_load(); D_PAL phide(); disc_blit(frame); } d_drive(); }
}
#pragma code-name (push, "OVCOV")
#pragma rodata-name (push, "OVCOVR")
static void p_cover(void)
{
#ifdef GS
    scr = 2; pvis = 0;
    fl_y0 = 0; fl_y1 = 199; fill(0); scb_set(0);
    sn = 0; ss(artist); if (album[0]) { ss(" / "); ss(album); }
    text(4, 182, 312, width(sb, 0) > 312, WHITE, CENTER, sb);
    art_big();
    click = 0;
    if (!nabort) waitkey();
    nabort = 0;
#else
    scr = 2;
    scr_clear();
    sn = 0; ss(artist); if (album[0]) { ss(" / "); ss(album); }
    pvis = 0;
    text(13, 0, 182, 54, 1, CENTER, sb);
    art_big();
    click = 0;
    if (!nabort) waitkey();
    nabort = 0;
#endif
}
#pragma code-name (pop)
#pragma rodata-name (pop)

/* ---------------- keys ---------------- */
static void __fastcall__ jump(signed char n)
{
    u8 t = trk;
    cd_jump(n);
    if (t != trk) d_track(); else { d_time(); d_bar(0); }
}
static void __fastcall__ press(u8 b)
{
    lgo(0xF0 | b, st); lg3(trk, src, 0);
    choose(b);
    switch (b) {
    case 0: jump(-10); break;
    case 1: step(-1); break;
    case 2: if (st == ST_PAUSE) { cd_pause(); d_state(); } else if (!st) start(trk); break;
    case 3: if (st) { cd_pause(); d_state(); } break;
    case 4: step(1); break;
    case 5: jump(10); break;
    case 6: cd_stop(); d_track(); break;
    case 7:
        ov(4); cd_eject();
        if (demo && disc) newdisc(0);
        else { d_track(); d_mode(); }
    }
}
static u8 num; static u16 numt;
static void __fastcall__ digit(u8 d)
{
    num = num * 10 + d; numt = ticks;
    sn = 0; ss("Title "); sdec(num); msg(sb);
    if (num * 10 > t1 || num > 9) { if (disc && num >= t0 && num <= t1) { prog = prog && inprog(num); d_mode(); start(num); } num = 0; d_drive(); }
}
static void look(u8 first)
{
    ov(4);
    if (!cd_toc()) return;
    newdisc(cf.autoplay && !first && !lost);
    discgone = lost = 0;
}

#ifdef GS
static u8 __fastcall__ load(const char *n, u8 bank, u16 a)
{
    u16 k;
    strcpy(path, n);
    if (!fopen_r()) return 0;
    am_bk = bank;
    while ((k = fread_(nb, 512)) != 0) { am_src = (u16)nb; am_dst = a; am_n = k; aux_put(); a += k; tick(); }
    fclose_();
    return 1;
}
static u8 gs_start(void)
{
    static const char *const nm[5] = {"CD.NET", "CD.PANEL", "CD.TITLE", "CD.COVER", "CD.FIND"};
    static const u8 bk[5] = {0,0,1,1,1};
    static const u16 ad[5] = {0xC000,0xE000,0xD900,0xE360,0xEDC0};
    static const char no[] = "CD//gs needs an Apple IIgs with 512K free memory. Press a key.";
    u8 i;
    if (!gs_mem()) {
        for (i = 0; no[i]; ++i) (i < 40 ? (u8 *)0x628 : (u8 *)0x6A8)[i % 40] = no[i] | 0x80;
        while (!key()) ;
        return 0;
    }
    scr = 1;
    if (!picture("GS.SPLASH")) return 0;        /* stays until everything is ready */
    gfx_on();                                   /* shows bank C */
    splt = ticks;
    if (!load("GS.SCREEN", 2, 0)) return 0;
    am_bk = 2; am_src = 0x7E00; am_dst = (u16)dapal; am_n = 32; aux_get();
    px = 100; py = 188;
    for (i = 0; i < 5; ++i) if (!load(nm[i], bk[i], ad[i])) return 0;
    if (!load("GS.FRAMES", 0, 0)) return 0;
    return 1;
}
#endif
void main(void)
{
    u8 k; u16 tt;
    stackinit();
#ifdef GS
    if (!gs_start()) goto out2;
#else
    ram_off();
    scr = 1;
    gfx_on();
#endif
    ov(1);
    if (!init()) goto out;
    ov(4); cd_select(0);
    redraw();
    look(1);
    tt = ticks;
    for (;;) {
        idle();
        nabort = 0;
        if (discgone) { discgone = 0; d_track(); d_mode(); d_bar(0); tt = ticks; }
        if (!disc && ndrv && ticks - tt > 120) { tt = ticks; look(0); }
        if (mshown && ticks - mtime > 300) d_drive();
        if (num && ticks - numt > 90) { k = num; num = 0; if (disc && k >= t0 && k <= t1) { prog = prog && inprog(k); d_mode(); start(k); } d_drive(); }
        k = inkey();
        if (!k) continue;
        if (k & 0x80) { press(k & 7); if (k == 0x87) tt = ticks; continue; }
        if (k >= 'a' && k <= 'z') k -= 32;
        if (k >= '0' && k <= '9') { digit(k - '0'); continue; }
        switch (k) {
        case 8: choose((sel - 1) & 7); break;
        case 21: choose((sel + 1) & 7); break;
        case 13: press(sel); break;
        case ' ': press(st == ST_PLAY ? 3 : 2); break;
        case 'S': press(6); break;
        case 'E': press(7); tt = ticks; break;
        case 11: case 'P': press(1); break;
        case 10: case 'N': press(4); break;
        case 'R': press(0); break;
        case 'F': press(5); break;
        case 'Z':
            shuf ^= 1;
            goto mode_;
        case 'X':
            rep = (rep + 1) % 3;
        mode_:
            d_mode();
            if (st) order(trk);
            limit();
            break;
        case 'T': if (disc) panel(0); break;
        case 'I': if (disc && !demo) { lookup(); nabort = 0; if (have) cover(); } break;
        case 'C':
            if (disc && !demo) {
                ov(0); ov(3);
                if (!cvurl[0] && have) { msg("Looking for the cover..."); find(); }
                p_cover(); redraw();
            }
            break;
        case 'A':
            cf.art ^= 1;
            if (cf.art) cover(); else if (printed) { msg("Loading..."); frames_load(); D_PAL phide(); disc_blit(frame); }
            d_drive();
            break;
        case 'L':
            if (ndrv > 1) { ov(4); cd_select((drv + 1) % ndrv); redraw(); look(1); }
            break;
        case 'D':
            if (!ndrv) { demo = 1; ov(4); cd_select(0); ov(4); cd_toc(); newdisc(0); trk = 5; d_track(); }
            break;
        case 'O': panel(1); break;
        case '?': case '/': case 'H': panel(2); break;
        case 'V': panel(3); break;
        case 'Q': goto out;
        }
    }
out:
    gfx_off();
#ifdef GS
out2:
    gs_free();
#else
    ram_on();
#endif
    quit();
}
