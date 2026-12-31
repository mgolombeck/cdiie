/* ================================================================
   CD//e - titles (CDDB over HTTP) and the picture of the cover
   Titles: freedb protocol. Cover: Deezer search -> address of the
   picture -> wsrv.nl turns it into a small GIF, all without TLS.
   Everything found is kept in the folder CDDB: T<id> titles, C<id> cover.
   ================================================================ */
#include <string.h>
#include "cd2e.h"

#pragma bss-name (push, "LOWBSS")
char titles[TROOM];
#ifndef GS                      /* (no room there on the IIgs) */
char artist[41], album[41], genre[24];
#endif
#pragma bss-name (pop)
#ifdef GS
char artist[41], album[41], genre[24];
#endif
#pragma bss-name (push, "P3BSS")
u8 tl;
#pragma bss-name (pop)
u8 have, haveart, printed;
u8 discid[4];
char hexid[9];
const char hexd[] = "0123456789abcdef";
u8 tabok;                /* the colours of the small cover are in $BE00 */
char cvurl[112];         /* address of the picture without https:// */

/* ---- always in memory ---- */
void __fastcall__ fname(u8 c) { strcpy(path, "CDDB/x"); path[5] = c; strcpy(path + 6, hexid); }
/* over the head of an HTTP answer; 0 unless the status is 200 */
u16 hst, dzs;                   /* status of the last answer, 0 none; Deezer's */
u8 body(void)
{
    int c; u8 n = 0, i = 0;
    hst = 0;
    while ((c = gb()) >= 0) {
        if (i < 12) { if (i > 8) hst = hst * 10 + c - '0'; ++i; }
        if (c == 10) { if (!n) return hst == 200; n = 0; }
        else if (c != 13) n = 1;
    }
    return 0;
}
u8 __fastcall__ query(const char *srv); u8 __fastcall__ readt(const char *srv);
/* titles from the Internet: 0 failed (nerr), 1 found, 2 not known there. The second server
   is asked whenever the first one has not delivered. hst, dzs: what they said */
u8 info_lookup(void)
{
    const char *srv; u8 k, r = 0, q;
    for (k = 0; k < 2 && !nabort; ++k) {
        nerr = 0; dzs = hst; hst = 0;
        srv = k ? "gnudb.gnudb.org" : cf.server;
        q = query(srv);
        if (q == 2) r = 2;
        else if (q && readt(srv)) return 1;
    }
    return nabort ? 0 : r;
}
void __fastcall__ head2(const char *host)
{
    hs(" HTTP/1.0\r\nHost: "); hs(host);
    /* word for word what GS/OS95 sends: the servers are known to answer that */
    hs("\r\nUser-Agent: GSOS95/2.18 (Apple IIgs)\r\n\r\n");
    hflush();
}
void __fastcall__ xaux(u16 a, u16 n, u8 dir)
{
    u16 k;
    for (; n; n -= k, a += k) {
        k = n > 256 ? 256 : n;
        am_n = k;
        if (dir) { am_src = a; am_dst = (u16)lz_stk; aux_get(); if (!fwrite_(lz_stk, k)) return; }
        else { if (fread_(lz_stk, k) != k) return; am_src = (u16)lz_stk; am_dst = a; aux_put(); }
        idle();
    }
}
void art_forget(void) { cvurl[0] = 0; tabok = 0; }
u8 frames_load(void)
{
#ifdef GS
    printed = 0;            /* Daniel's disc is still in memory */
    return 1;
#else
    strcpy(path, "CD.DATA");
    if (!fopen_r()) return 0;
    xaux(0x4000, 19800, 0); xaux(0x1800, 2048, 0);
    fclose_();
    printed = 0;
    return 1;
#endif
}

