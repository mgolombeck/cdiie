/* CD//e - picture of the cover (overlay CD.COVER) */
#include <string.h>
#include "cd2e.h"
void peek(void);
extern char hexid[9], cvurl[112];
extern const char hexd[];
extern u8 tabok;
void __fastcall__ fname(u8 c);
u8 body(void);
void __fastcall__ head2(const char *host);
extern u16 dzs, hst; extern char sb[64]; extern u8 sn;
void sc(char c); void __fastcall__ ss(const char *s); void __fastcall__ s2(u8 v);
void __fastcall__ xaux(u16 a, u16 n, u8 dir);

#ifdef GS
#include "../gs/gs.h"
#define SMALL "&w=80&h=80"
#define SW 80
#define BIG "&w=216&h=180"
#define BW 216
/* A CoGS keeps only some 25K of an answer for a slow reader and then loses bytes, and the big
   picture takes longer to decode than to come. So it is fetched in four strips, each small
   enough, and each has its own 16 colours. The number of the first line follows */
#define STRIP "&w=216&h=180&cx=0&cw=216&ch=45&cy="
extern u8 ncard;
static u8 top, strips;
#define DITH(y) dith_row(y)
/* GIF colours -> 16 colours (median cut) and the table for the dots. keep: four of
   Daniel's colours stay, the texts beside the disc need them */
static u8 lo[3], hi[3];
static u8 bxn[256];
static void __fastcall__ quant(u8 keep)
{
    static const u8 kc[4] = {0, 5, 12, 15};
    static u8 blo[16][3], bhi[16][3], ch[3];
    static u16 sum[3], num;
    static u8 *const cp[3] = {gr, gg, gb_};
    u8 cnt = 1, k, b, c, best, w, i, max = keep ? 12 : 15, *p; u16 v;
    memset(bxn, 0, 256);
    for (k = 0; k < 3; ++k) {
        p = cp[k]; blo[0][k] = 255; bhi[0][k] = 0; i = 0;
        do { if (p[i] < blo[0][k]) blo[0][k] = p[i]; if (p[i] > bhi[0][k]) bhi[0][k] = p[i]; } while (++i);
    }
    while (cnt < max) {
        best = 0; b = c = 0;                    /* the longest edge of all boxes */
        for (i = 0; i < cnt; ++i) for (k = 0; k < 3; ++k) {
            w = bhi[i][k] - blo[i][k];
            if (k == 2) w -= w >> 2; else if (k == 1 && w < 200) w += w >> 2;
            if (w > best) { best = w; b = i; c = k; }
        }
        if (best < 4) break;
        w = (blo[b][c] + bhi[b][c]) >> 1; p = cp[c]; i = 0;
        for (k = 0; k < 3; ++k) { blo[b][k] = blo[cnt][k] = 255; bhi[b][k] = bhi[cnt][k] = 0; }
        do if (bxn[i] == b) {
            k = b;
            if (p[i] > w) bxn[i] = k = cnt;
            for (c = 0; c < 3; ++c) { ch[0] = cp[c][i]; if (ch[0] < blo[k][c]) blo[k][c] = ch[0]; if (ch[0] > bhi[k][c]) bhi[k][c] = ch[0]; }
        } while (++i);
        ++cnt;
        idle();
    }
    for (b = c = 0; b < 16; ++b) {
        if (!b || (keep && (b == kc[1] || b == kc[2] || b == kc[3]))) {     /* 0 stays black: the edge of the screen */
            v = dapal[b];
            pr[b] = (u8)(v >> 8) * 17; pg_[b] = ((u8)v >> 4) * 17; pb[b] = ((u8)v & 15) * 17;
        } else {
            if (c >= cnt) c = 0;
            sum[0] = sum[1] = sum[2] = num = 0; i = 0;
            do if (bxn[i] == c) { sum[0] += gr[i]; sum[1] += gg[i]; sum[2] += gb_[i]; ++num; } while (++i);
            ++c;
            if (!num) num = 1;
            for (k = 0; k < 3; ++k) { v = sum[k] / num + 8; if (v > 255) v = 255; ch[k] = (u8)v >> 4; }
            pr[b] = ch[0] * 17; pg_[b] = ch[1] * 17; pb[b] = ch[2] * 17;
        }
        cpal[b] = (u16)(pr[b] & 15) << 8 | (pg_[b] & 0xF0) | (pb[b] & 15);
        idle();
    }
    i = 0;
    do { qmap(i); if (!(i & 7)) idle(); } while (++i);
}
#else
#define SMALL "&w=64&h=64"
#define SW 64
#define BIG "&w=98&h=180"
#define BW 98
#define DITH(y) dith_row(y)
#endif
#pragma code-name (push, "OVCOV")
#pragma rodata-name (push, "OVCOVR")

/* letters and digits of s, everything else as '+' or %xx */
static void __fastcall__ hesc(const char *s)
{
    u8 c;
    while ((c = *s++))
        if ((c >= '0' && c <= '9') || (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z')) hc(c);
        else if (c >= 0xC0) { hs("%C3%"); hc(hexd[(c >> 4) - 4]); hc(hexd[c & 15]); }
        else hc('+');
}
/* ---- GIF, line by line ---- */
static u8 gy, big;
static u8 bitn; static u16 bitb;
static u8 blk;                  /* bytes left in the data block */
static u8 geof;
static u8 gbyte(void)
{
    int c;
    if (!blk) {
        c = gb();
        if (c <= 0) { geof = 1; return 0; }
        blk = c;
    }
    --blk;
    c = gb();
    if (c < 0) { geof = 1; return 0; }
    return c;
}
static u8 csz;
static u16 code(void)
{
    static u8 v; u16 r; u8 n;
    static const u16 msk[13] = {0,1,3,7,15,31,63,127,255,511,1023,2047,4095};
    /* bitb holds bitn (< 8) bits */
    r = bitb; n = bitn;
    if (n >= csz) { bitn = n - csz; bitb = r >> csz; return r & msk[csz]; }
    while (n < csz) {
        v = gbyte();
        if (geof) return 0;
        r |= (u16)v << n;       /* (what does not fit is still in v) */
        n += 8;
    }
    n -= csz;
    bitn = n;
    bitb = n ? v >> (8 - n) : 0;
    return r & msk[csz];
}
#ifdef GS
#define COVPUT am_bk = 1; am_dst = 0xC000 + gy * 80U; am_n = 80
#else
#define COVPUT am_dst = 0x0800 + ((u16)gy << 6); am_n = 64
#endif
static void row(void)
{
    if (big) {
#ifdef GS
        fl_y0 = fl_y1 = gy + top;
        DITH(fl_y0); scb_set(big);
#else
        DITH(gy);
#endif
    }
    else { am_src = (u16)nl; COVPUT; aux_put(); }
    ++gy;
}
#ifndef GS
static const signed char dth[4] = {-36, 12, 28, -20};
static u8 __fastcall__ nib4(u8 v, u8 k)
{
    int r = v + dth[k];
    if (r < 0) r = 0; else if (r > 255) r = 255;
    return (u8)r >> 4;
}
#endif
/* the answer is a GIF of w x h: decode it. 1 = complete */
static u8 __fastcall__ gif(u8 w, u8 h)
{
    static u16 clr, next, old, lim; static u8 i, n, x, f; u16 cd; int c;
#ifdef GS
    static u8 hd[13];
#else
    static u8 hd[13], rgb[3], q[4];
#endif
    geof = blk = 0; gy = 0;
    for (i = 0; i < 13; ++i) hd[i] = gb();
    if (nerr || hd[0] != 'G' || hd[1] != 'I' || hd[6] != w || hd[8] != h || !(hd[10] & 128)) return 0;
    n = (2 << (hd[10] & 7)) - 1; i = 0;
#ifdef GS
    memset(gr, 0, 256); memset(gg, 0, 256); memset(gb_, 0, 256);
    for (;;) { gr[i] = gb(); gg[i] = gb(); gb_[i] = gb(); if (!(i & 15)) idle(); if (i == n) break; ++i; }
    quant(!big);
    if (big) { am_src = (u16)cpal; pal_put(big); }
#else
    for (;;) {                      /* colours */
        for (x = 0; x < 3; ++x) rgb[x] = gb();
        for (x = 0; x < 4; ++x) { qr = nib4(rgb[0], x); qg = nib4(rgb[1], x); qb = nib4(rgb[2], x); q[x] = rgbq(); }
        q[0] |= q[1] << 4; q[2] |= q[3] << 4;
        am_n = 1;
        am_src = (u16)q; am_dst = 0xBE00 + i; aux_put();
        am_src = (u16)(q + 2); am_dst = 0xBF00 + i; aux_put();
        if (!(i & 15)) idle();
        if (i == n) break;
        ++i;
    }
#endif
    for (;;) {                  /* extensions, then the picture */
        c = gb();
        if (c == ',') break;
        if (c != '!') return 0;
        gb();
        while ((c = gb()) > 0) while (c--) gb();
    }
    for (i = 0; i < 9; ++i) f = gb();
    if (f & 128) { for (cd = 3U * (2 << (f & 7)); cd; --cd) gb(); }
    n = gb();
    if (n < 2 || n > 8) return 0;
    clr = lz_clr = 1 << n;
    csz = n + 1; lim = 2 << n; next = clr + 2; old = 0xFFFF; bitn = 0; bitb = 0; x = 0;
    while (gy < h) {
        cd = code();
        if (geof) return 0;
        if (cd == clr) { csz = n + 1; lim = 2 << n; next = clr + 2; old = 0xFFFF; continue; }
        if (cd == clr + 1) break;
        if (old == 0xFFFF) { lz_cur = cd; i = lz_walk(0); }
        else {
            if (cd < next) { lz_cur = cd; i = lz_walk(0); }
            else {              /* the string being defined right now */
                lz_cur = old; i = lz_walk(255);
                lz_stk[255] = lz_first;
            }
            if (next < 4096) {
                lz_cur = old; lz_put(next);
                if (++next == lim && csz < 12) { ++csz; lim <<= 1; }
            }
        }
        old = cd;
        do {
            nl[x] = lz_stk[i];
            if (++x == w) { row(); x = 0; idle(); if (gy >= h) break; }
        } while (++i);
    }
    return gy >= h;
}
#ifdef GS
#pragma code-name (push, "CODE")
#pragma rodata-name (push, "RODATA")
#endif
static void __fastcall__ cv_adr(const char *size)
{
    hs("/?url=ssl:");
    if (cvurl[0] == 1) {                /* picture search instead of an address */
        hs("tse1.mm.bing.net/th%3Fq%3D"); hesc(artist); hc('+'); hesc(album);
        hs("+album+cover%26w%3D250%26h%3D250%26c%3D7");
    } else hs(cvurl);
    hs(size);
#ifdef GS
    if (big && strips) { hc('0' + top / 100); hc('0' + top / 10 % 10); hc('0' + top % 10); }
#endif
    hs("&fit=fill&output=gif&n=1");
}
#ifdef GS
#pragma code-name (pop)
#pragma rodata-name (pop)
#endif
static u8 __fastcall__ cv_get(u8 w, u8 h, const char *size)
{
    u8 r = 0;
    if (!net_open("wsrv.nl")) return 0;
    hs("GET "); cv_adr(size);
    head2("wsrv.nl");
    if (body()) { tabok = 0; r = gif(w, h); }
    net_close();
    return r;
}
#ifdef GS
/* file G<id>: 4 bytes, the colours of the GIF, 80 x 80 dots */
static u8 __fastcall__ cvfile(u8 dir)
{
    u16 a; u8 k;
    for (k = 0; k < 3; ++k) if ((dir ? !fwrite_(k == 0 ? gr : k == 1 ? gg : gb_, 256) : fread_(k == 0 ? gr : k == 1 ? gg : gb_, 256) != 256)) return 0;
    for (a = 0xC000; a < 0xD900; a += 256) {
        am_bk = 1; am_n = 256;
        if (dir) { am_src = a; am_dst = (u16)lz_stk; aux_get(); if (!fwrite_(lz_stk, 256)) return 0; }
        else { if (fread_(lz_stk, 256) != 256) return 0; am_src = (u16)lz_stk; am_dst = a; aux_put(); }
        idle();
    }
    return 1;
}
u8 art_load(void)
{
    u8 h[4];
    fname('G');
    if (!fopen_r()) return 0;
    if (fread_(h, 4) == 4 && h[0] == 'G' && h[1] == 1 && cvfile(0)) { quant(1); haveart = tabok = 1; }
    fclose_();
    return haveart;
}
#else
u8 art_load(void)
{
    u8 h[4];
    fname('C');
    if (!fopen_r()) return 0;
    if (fread_(h, 4) == 4 && h[0] == 'C' && h[1] == 2) {
        xaux(0x0800, 4096, 0); xaux(0xBE00, 512, 0);
        haveart = tabok = 1;
    }
    fclose_();
    return haveart;
}
#endif
static void __fastcall__ code3(u16 v)
{
    if (!v) { ss("no answer"); return; }
    if (v == 200) { ss("nothing"); return; }
    sc('0' + v / 100); s2(v % 100);
}
/* 1 loaded; 0 not, the reason is on the screen (or in nerr) */
u8 art_fetch(void)
{
#ifdef GS
    static u8 h[4] = {'G', 1, 0, 0};
#else
    static u8 h[4] = {'C', 2, 0, 0};
#endif
    big = 0;
    if (!cv_get(SW, SW, SMALL)) {
        if (nabort) return 0;
        if (cvurl[0] != 1) { cvurl[0] = 1; nerr = 0; if (cv_get(SW, SW, SMALL)) goto ok; }
        if (!nerr) { sn = 0; ss("No cover. Deezer: "); code3(dzs); ss(", search: "); code3(hst); msg(sb); }
        return 0;
    }
ok:
    haveart = tabok = 1;
#ifdef GS
    fname('G');
    if (fopen_w(7172)) { if (fwrite_(h, 4)) cvfile(1); fclose_(); }
    return 1;
#endif
    fname('C');
    if (fopen_w(4612)) { fwrite_(h, 4); xaux(0x0800, 4096, 1); xaux(0xBE00, 512, 1); fclose_(); }
    return 1;
}
/* onto the disc, while it turns */
void art_print(void)
{
    u8 r;
    if (!tabok && !art_load()) return;
#ifdef GS
    am_src = (u16)dapal; remap();
    pr_begin();
    printed = 0;
    for (r = 0; r < 76; ++r) { pr_row(r); idle(); }
    memcpy(dpal, cpal, 32);
#else
    pr_begin();
    for (r = 0; r < 75; ++r) { pr_row(r); idle(); }
#endif
    printed = 1;
}
/* the whole screen: first from what is there, then a finer one from the net */
void art_big(void)
{
    u8 x; u16 u;
#ifdef GS
    if (tabok || art_load()) {
        am_src = (u16)cpal; pal_put(2);
        fl_y0 = 0; fl_y1 = 179; scb_set(2);
        for (gy = 0; gy < 180; ++gy) {
            am_bk = 1; am_dst = (u16)lz_stk; am_n = 80;
            am_src = 0xC000 + (gy * 4 / 9) * 80U; aux_get();
            for (x = 0, u = 0; x < 216; ++x, u += 95) nl[x] = lz_stk[u >> 8];
            dith_row(gy);
            peek();
        }
    }
    if (!cvurl[0]) return;
    strips = ncard == 2;
    big = 3; top = 0;                   /* 3..6: the palettes of the strips */
    if (!strips) cv_get(BW, 180, BIG);
    else do {
        if (!cv_get(BW, 45, STRIP) && !nabort) cv_get(BW, 45, STRIP);   /* once more */
        ++big; top += 45;
    } while (top < 180 && !nabort);
    big = top = 0;
}
#pragma code-name (pop)
#pragma rodata-name (pop)
#else
    if (tabok || art_load()) {
        for (gy = 0; gy < 180; ++gy) {
            am_dst = (u16)lz_stk; am_n = 64;
            am_src = 0x0800 + ((gy * 91U >> 8) << 6); aux_get();
            for (x = 0, u = 0; x < 98; ++x, u += 167) nl[x] = lz_stk[u >> 8];
            dith_row(gy);
        }
    }
    if (!cvurl[0]) return;
    big = 1;
    cv_get(BW, 180, BIG);
}
#endif
