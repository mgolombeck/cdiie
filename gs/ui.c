/* CD//gs - the player's screen in super hi-res (part of main.c).
   Daniel's picture; all places in dots of 320 x 200 */
#include "../build/gs/laygs.h"
#define WHITE 15
#define GREY 12
#define TX 166                  /* texts right of the labels */
static const u8 FH[3] = {17, 9, 8};
static u16 __fastcall__ width(const char *s, u8 f)
{
    u16 w = 0;
    tx_font = f;
    while (*s) w += gwid(*s++);
    return w;
}
#define LEFT 0
#define CENTER 1
/* s in the field at x,y, w dots wide. Font 0 is Daniel's; what does not fit is
   written in the small one, on the same line */
static void __fastcall__ text(u16 x, u8 y, u16 w, u8 f, u8 col, u8 how, const char *s)
{
    u16 n = width(s, f);
    tx_h = FH[f]; tx_off = 0;
    if (!f && n > w) { n = width(s, 1); tx_off = 7 * 160; }
    tx_col = col; tx_w = w;
    tx_clear();
    if (how && n < w) tx_p = (w - n) >> 1;
    while (*s) { if (!(*s & 3)) peek(); tx_put(*s++); }
    tx_x = x; tx_y = y;
    peek();
    phide();
    tx_blit();
}
static u8 pg, multi; static u16 pgt;
/* what does not fit in the small letters either is shown in turn, page pg of it */
static void __fastcall__ wide(u16 x, u8 y, u16 w, u8 f, u8 col, u8 how, const char *s)
{
    static char b[64]; static u8 at[6]; u8 k, m, cnt = 0, sp; u16 l;
    if (width(s, 1) > w && (f || width(s, 0) > w)) {
        multi = 1; k = 0;
        do {
            at[cnt++] = k;
            for (l = 0, sp = 0; s[k]; ++k) {
                l += gwid(s[k]);
                if (l > w) break;
                if (s[k] == ' ') sp = k + 1;
            }
            if (s[k] && sp) k = sp;
        } while (s[k] && cnt < 5);
        at[cnt] = k;
        m = pg % cnt;
        k = at[m + 1] - at[m];
        memcpy(b, s + at[m], k); b[k] = 0; s = b;
    }
    text(x, y, w, f, col, how, s);
}
char sb[64];
u8 sn;
void sc(char c) { sb[sn++] = c; sb[sn] = 0; }
void __fastcall__ ss(const char *s) { while (*s && sn < 62) sc(*s++); }
void __fastcall__ s2(u8 v) { sc('0' + v / 10); sc('0' + v % 10); }
void __fastcall__ sdec(u8 v) { if (v >= 100) { sc('0' + v / 100); v %= 100; sc('0' + v / 10); } else if (v >= 10) sc('0' + v / 10); sc('0' + v % 10); }
void __fastcall__ stime(u16 s) { u8 m = s / 60; if (m > 99) sc('1'); s2(m % 100); sc(':'); s2(s % 60); }

u8 scr;                         /* 0 player, 1 a panel, 2 the big cover */
static u8 frame; static u16 ftime, ptime, mtime;
static char mtext[48];
static u8 mshown;
static u8 sel = 2;
static u8 barx;                 /* bytes of the bar that are full */
u8 cards;
u8 rep, shuf, prog;
#pragma bss-name (push, "P3BSS")
u8 ord[99], plist[99];
#pragma bss-name (pop)
u8 on, op;
u8 pn;
static u8 discgone;
u16 dpal[16];                   /* the palette of the disc's lines */
u16 cpal[16];                   /* the one of the small cover */

/* a piece of bank C to the screen: w bytes, h rows from byte x, line y */
static void __fastcall__ piece(u16 src, u8 x, u8 y, u8 w, u8 h)
{
    if (!w) return;
    rc_sb = bnk[2]; rc_ss = 160; rc_src = src + x; rc_dst = 0x2000 + y * 160U + x; rc_w = w; rc_h = h;
    rect();
}
void __fastcall__ disc_blit(u8 f)
{
    rc_sb = bnk[printed]; rc_ss = 40; rc_src = f * (NR * 40U); rc_dst = 0x2000 + 28 * 160 + 11;
    rc_w = 40; rc_h = NR;
    rect();
}
static void d_pal(void)
{
    if (scr) return;
    am_src = (u16)(printed ? dpal : dapal);
    pal_put(1);
    fl_y0 = 28; fl_y1 = 28 + NR - 1; scb_set(1);
}
static void d_time(void)
{
    if (scr) return;
    sn = 0;
    if (disc) { stime(rm * 60U + rs); ss(" / "); stime(tsec(trk + 1) - tsec(trk)); }
    else ss("--:-- / --:--");
    text(TX, 51, 154, 0, WHITE, LEFT, sb);
}
static void d_bar(u8 all)
{
    u16 len, p; u8 x;
    if (scr) return;
    len = disc ? tsec(trk + 1) - tsec(trk) : 0;
    p = rm * 60U + rs;
    if (p > len) p = len;
    while (len > 400) { len >>= 1; p >>= 1; }
    x = len ? (p * 155U) / len : 0;
    if (x == barx && !all) return;
    barx = x;
    phide();
    piece(0x8C00, 3, 158, x, 16);
    piece(158 * 160U, 3 + x, 158, 155 - x, 16);
}
static void d_drive(void)
{
    const char *s = ndrv || demo ? dname : cards ? "No CD-ROM drive found (D: demo)" : "No SCSI card found (D: demo, O: settings)";
    if (scr) return;
    mshown = 0;
    if (width(s, 2) < 206) { text(4, 150, 108, 1, GREY, LEFT, ""); text(112, 150, 204, 2, GREY, CENTER, s); }
    else wide(4, 150, 312, 1, GREY, CENTER, s);
}
static void m_draw(const char *s)
{
    if (width(s, 1) < 206) { text(4, 150, 108, 1, WHITE, LEFT, ""); wide(112, 150, 204, 1, WHITE, CENTER, s); }
    else wide(4, 150, 312, 1, WHITE, CENTER, s);
}
void __fastcall__ msg(const char *s)
{
    if (scr) return;
    pg = 0;
    strncpy(mtext, s, 47);
    m_draw(s);
    mshown = 1; mtime = ticks; pg = 0; pgt = ticks;
}
static void die(void)
{
    u8 o = scr;
    scr = 0; msg("Insert the CD//gs disk, press a key");
    while (!key()) tick();
    scr = o;
}
static void d_state(void)
{
    static const char *const stn[3] = {"Stopped", "Playing", "Paused"};
    if (scr) return;
    text(10, 133, 98, 0, WHITE, LEFT, (const char *)(disc ? (const char *)stn[st] : (const char *)"No disc"));
}
static void d_text(void)
{
    if (scr) return;
    multi = 0;
    wide(TX, 95, 154, 0, WHITE, LEFT, !disc ? "" : isdata(trk) ? "(data)" : titles[trk - t0]);
    wide(TX, 111, 154, 0, WHITE, LEFT, disc ? artist : "");
    wide(TX, 127, 154, 0, WHITE, LEFT, disc ? album : "");
}
static void d_track(void)
{
    if (scr) return;
    pg = 0; pgt = ticks;
    d_time(); d_state(); d_bar(0);
    sn = 0;
    if (disc) { ss("TRACK "); sdec(trk); sc('/'); sdec(t1); }
    text(10, 115, 102, 0, WHITE, LEFT, sn ? sb : "");
    sn = 0;
    if (disc) { ss("Total "); stime(tsec(t1 + 1) - tsec(t0)); sb[sn - 3] = '.'; }
    text(TX, 69, 154, 0, WHITE, LEFT, sn ? sb : "");
    d_text();
}
static void d_mode(void)
{
    if (scr) return;
    sn = 0; sb[0] = 0;
    if (shuf) ss("SHUFFLE  ");
    if (prog) ss("PROGRAM  ");
    if (rep) ss(rep == 1 ? "REPEAT TITLE" : "REPEAT DISC");
    if (!sn && genre[0] && disc) ss(genre);
    wide(TX, 86, 154, 1, GREY, LEFT, sb);
}
static void __fastcall__ d_btn(u8 b)
{
    u8 x = bx0[b] >> 1;
    if (scr) return;
    phide();
    piece(b == sel ? 0x8000 : 178 * 160U, x, 178, (bx1[b] >> 1) - x + 1, 19);
}
static void __fastcall__ choose(u8 b)
{
    u8 o = sel;
    peek();
    if (b == o) return;
    sel = b; d_btn(o); d_btn(b);
}
static void redraw(void)
{
    scr = 0; pvis = 0;
    scr_restore();
    d_pal();
    disc_blit(frame);
    d_bar(1);
    d_track(); d_mode(); d_drive();
    d_btn(sel);
}
