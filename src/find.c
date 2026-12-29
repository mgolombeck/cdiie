/* CD//e - address of the cover (overlay CD.FIND) */
#include <string.h>
#include "cd2e.h"
extern char hexid[9], cvurl[112];
extern const char hexd[];
extern u8 tabok;
void __fastcall__ fname(u8 c);
u8 body(void);
void __fastcall__ head2(const char *host);
extern u16 dzs, hst;
void __fastcall__ xaux(u16 a, u16 n, u8 dir);

#pragma code-name (push, "OVFIN")
#pragma rodata-name (push, "OVFINR")

/* letters and digits of s, everything else as '+' or %xx */
static void __fastcall__ hesc(const char *s)
{
    u8 c;
    while ((c = *s++))
        if ((c >= '0' && c <= '9') || (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z')) hc(c);
        else if (c >= 0xC0) { hs("%C3%"); hc(hexd[(c >> 4) - 4]); hc(hexd[c & 15]); }
        else hc('+');
}
/* the address of the picture to cvurl. Not found there, or no sensible answer:
   cvurl = "\1", the picture search is used (cover.c). dzs = what Deezer said */
void cv_find(void)
{
    static const char key[] = "\"cover_medium\":\"";
    static u8 k, n, t; int c;
    dzs = 0;
    for (t = 0; t < 2 && dzs != 200 && !nabort; ++t) {
        cvurl[0] = 0; k = n = 0; nerr = 0;
        if (!net_open("api.deezer.com")) continue;
        hs("GET /search/album?q="); hesc(artist); hs("+++"); hesc(album); hs("&limit=1");
        head2("api.deezer.com");
        if (body())
            while ((c = gb()) >= 0) {
                if (k == sizeof key - 1) {
                    if (c == '"') { cvurl[n] = 0; break; }
                    if (c != '\\' && n < 111) cvurl[n++] = c;
                } else if (c == key[k]) ++k;
                else k = c == '"';
            }
        net_close();
        dzs = hst;
    }
    if (!strncmp(cvurl, "https://", 8)) strcpy(cvurl, cvurl + 8);
    else { cvurl[0] = 1; cvurl[1] = 0; }
    if (!nabort) nerr = 0;
}
