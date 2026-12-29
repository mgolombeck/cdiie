/* CD//e - titles from a CDDB server (overlay CD.TITLE) */
#include <string.h>
#include "cd2e.h"
extern char hexid[9], cvurl[112];
extern const char hexd[];
extern u8 tabok;
void __fastcall__ fname(u8 c);
u8 body(void);
void __fastcall__ head2(const char *host);
void __fastcall__ xaux(u16 a, u16 n, u8 dir);

static char cat[20], qid[10];
static char ln[96];             /* one line of an answer */
#pragma code-name (push, "OVTIT")
#pragma rodata-name (push, "OVTITR")
static void __fastcall__ hdec(u32 v)
{
    char b[11]; u8 i = 10;
    b[10] = 0;
    do { b[--i] = '0' + (u8)(v % 10); v /= 10; } while (v);
    hs(b + i);
}
/* a new disc is in the drive: its number, nothing known yet */
void info_newdisc(void)
{
    u8 t, i; u16 s, n = 0;
    for (t = t0; t <= t1; ++t) for (s = tsec(t); s; s /= 10) n += s % 10;
    s = tsec(t1 + 1) - tsec(t0);
    discid[0] = n % 255; discid[1] = s >> 8; discid[2] = s; discid[3] = t1 - t0 + 1;
    for (i = 0; i < 4; ++i) { hexid[i * 2] = hexd[discid[i] >> 4]; hexid[i * 2 + 1] = hexd[discid[i] & 15]; }
    have = haveart = 0;
    artist[0] = album[0] = genre[0] = 0;
    memset(titles, 0, sizeof titles);
    if (demo) { strcpy(titles[4], "SAMPLE SONG"); strcpy(artist, "SAMPLE ARTIST"); strcpy(album, "SAMPLE ALBUM"); have = 1; }
}

u8 info_load(void)
{
    u8 h[4];
    if (demo) return 0;
    fname('T');
    if (!fopen_r()) return 0;
    if (fread_(h, 4) == 4 && h[0] == 'T' && h[1] == 1) {
        fread_(artist, 41); fread_(album, 41); fread_(genre, 24);
        fread_(titles, (u16)discid[3] * TL);
        have = 1;
    }
    fclose_();
    return have;
}
static void info_save(void)
{
    static u8 h[4] = {'T', 1, 0, 0};
    fname('T');
    if (!fopen_w(110 + (u16)discid[3] * TL)) return;
    fwrite_(h, 4); fwrite_(artist, 41); fwrite_(album, 41); fwrite_(genre, 24);
    fwrite_(titles, (u16)discid[3] * TL);
    fclose_();
}

/* a line to ln, 0 at the end of the answer */
static u8 line(void)
{
    int c; u8 n = 0;
    while ((c = gb()) >= 0) {
        if (c == 10) { ln[n] = 0; return 1; }
        if (c != 13 && n < 95) ln[n++] = c;
    }
    ln[n] = 0;
    return n;
}
static void __fastcall__ hello(const char *srv)
{
    char *p = cf.mail;
    hs("&hello=");
    if (*p) { for (; *p; ++p) hc(*p == '@' ? '+' : *p); if (!strchr(cf.mail, '@')) hs("+a"); }
    else hs("cd2e+apple2e");
    hs("+CDIIE+1.0&proto=5");
    head2(srv);
}
/* text from *s is added to d (at most max characters), UTF-8 becomes Latin-1 */
static void __fastcall__ addt(char *d, const char *s, u8 max)
{
    u8 n = strlen(d), c, e;
    while ((c = *s++) && n < max) {
        if (c >= 0xC2 && (*s & 0xC0) == 0x80) {
            e = *s++;
            if (c == 0xC3) c = e | 0xC0;
            else if (c == 0xE2) { c = (*s == (char)0x99 || *s == (char)0x98) ? '\'' : (*s == (char)0x93 || *s == (char)0x94) ? '-' : '"'; ++s; }
            else if (c < 0xE0) c = '?';
            else { c = '?'; while ((*s & 0xC0) == 0x80) ++s; }
        }
        if (c < 32) continue;
        if (c >= 0x80 && c < 0xC0) c = c == 0x92 || c == 0x91 || c == 0xB4 ? '\'' : c == 0x96 || c == 0x97 ? '-' : '?';
        d[n++] = c;
    }
    d[n] = 0;
}
static u8 __fastcall__ query(const char *srv)
{
    u8 t, i; char *p, *q;
    if (!net_open(srv)) return 0;
    hs("GET /~cddb/cddb.cgi?cmd=cddb+query+"); hs(hexid);
    hc('+'); hdec(discid[3]);
    for (t = t0; t <= t1; ++t) { hc('+'); hdec(tfrm(t)); }
    hc('+'); hdec(tsec(t1 + 1));
    hello(srv);
    cat[0] = 0;
    if (body() && line()) {
        p = 0;
        if (!strncmp(ln, "200 ", 4)) p = ln + 4;
        else if (!strncmp(ln, "21", 2) && line() && ln[0] != '.') p = ln;
        if (p && (q = strchr(p, ' '))) {
            *q++ = 0; strncpy(cat, p, 19);
            for (i = 0; i < 9 && q[i] > ' '; ++i) qid[i] = q[i];
            qid[i] = 0;
        }
    }
    i = !nerr;
    net_close();
    return i ? (cat[0] ? 1 : 2) : 0;
}
static u8 __fastcall__ readt(const char *srv)
{
    static char dt[84];
    char *p; u8 n;
    if (!net_open(srv)) return 0;
    hs("GET /~cddb/cddb.cgi?cmd=cddb+read+"); hs(cat); hc('+'); hs(qid);
    hello(srv);
    dt[0] = 0;
    if (body() && line() && !strncmp(ln, "210", 3)) {
        while (line() && !(ln[0] == '.' && !ln[1])) {
            if (!strncmp(ln, "DTITLE=", 7)) addt(dt, ln + 7, 83);
            else if (!strncmp(ln, "DYEAR=", 6) && ln[6] != '0') addt(genre, ln + 6, 4);
            else if (!strncmp(ln, "DGENRE=", 7) && ln[7]) { if (genre[0]) addt(genre, "  ", 23); addt(genre, ln + 7, 23); }
            else if (!strncmp(ln, "TTITLE", 6)) {
                for (n = 0, p = ln + 6; *p >= '0' && *p <= '9'; ++p) n = n * 10 + *p - '0';
                if (*p == '=' && n < discid[3]) addt(titles[n], p + 1, TL - 1);
            }
        }
        have = 1;
        p = strstr(dt, " / ");
        if (p) { *p = 0; addt(album, p + 3, 40); } else addt(album, dt, 40);
        addt(artist, dt, 40);
    }
    net_close();
    return have;
}
/* titles from the Internet: 0 failed (nerr), 1 found, 2 not known there */
u8 info_lookup(void)
{
    static const char *srv; u8 k, r = 0;
    if (!net_start()) return 0;
    for (k = 0; k < 2; ++k) {
        nerr = 0;
        srv = k ? "gnudb.gnudb.org" : cf.server;
        r = query(srv);
        if (r || nabort) break;
    }
    if (r == 1) {
        artist[0] = album[0] = genre[0] = 0;
        memset(titles, 0, sizeof titles);
        r = readt(srv);
        if (r && !demo) info_save();
    }
    return r;
}

