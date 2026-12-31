/* ================================================================
   CD//e - network: Uthernet II (W5100), CoGS, FujiNet (SmartPort) and
   WiFi modem on a Super Serial Card. 65C02 version of the drivers of
   GS/OS95. One TCP connection at a time, no TLS needed.
   All data goes through nb[512]: hc()/hs() collect what is sent,
   gb() hands out what comes in, byte by byte.
   ================================================================ */
#include <string.h>
#include "cd2e.h"
#ifdef GS
#include "../gs/gs.h"
#endif

#pragma bss-name (push, "LOWBSS")
u8 nb[512];
#pragma bss-name (pop)
u16 nn, np;
u8 nerr, ncard, nabort;
u8 ipa[16];                     /* address, mask, gateway, DNS */
static u8 dip[4];
static u8 up;                   /* network is ready */
static u16 t_0;
static u8 closed;
static const char *hname;
static char dnsn[40];           /* the last name and its address */
/* after a change of the settings (this one is always in memory) */
void net_reset(void) { up = 0; dnsn[0] = 0; }

#pragma code-name (push, "OVNET")
#pragma rodata-name (push, "OVNETR")

static void t0set(void) { t_0 = ticks; }
/* n ticks gone, or Esc? */
static u8 late(u16 n)
{
    idle();
    if (nabort) { nerr = NE_ABRT; return 1; }
    if (ticks - t_0 >= n) { nerr = NE_TIME; return 1; }
    return 0;
}
static u8 slot(u8 s) { return io_slot = s << 4; }
static void __fastcall__ iw(u8 r, u8 v) { io_reg = r; io_wr(v); }
#define ROM(s,o) (*(volatile u8 *)(0xC000 + ((u16)(s) << 8) + (o)))

/* ---------------- Uthernet II: W5100, indirect bus, $C0n4-$C0n7 ---------------- */
#define S0 0x0400
#define S1 0x0500
static u16 sb;                  /* registers of the socket in use */
static u16 lport;

static void __fastcall__ wa(u16 a) { iw(5, a >> 8); iw(6, (u8)a); }
static u8 __fastcall__ w8(u16 a) { wa(a); return io_rd(7); }
static u16 __fastcall__ w16(u16 a) { u8 h; wa(a); h = io_rd(7); return ((u16)h << 8) | io_rd(7); }
static void __fastcall__ p8(u16 a, u8 v) { wa(a); iw(7, v); }
static void __fastcall__ p16(u16 a, u16 v) { wa(a); iw(7, v >> 8); iw(7, (u8)v); }
static void __fastcall__ pblk(u16 a, void *p, u16 n) { wa(a); w_ptr = (u16)p; w_n = n; w_blk_out(); }
static void __fastcall__ scmd(u8 c)
{
    u8 i = 0;
    p8(sb + 1, c);
    while (w8(sb + 1) && --i) ;
}
/* bytes received; read until two readings agree */
static u16 rsr(void)
{
    u16 a, b = w16(sb + 0x26);
    do { a = b; b = w16(sb + 0x26); } while (a != b);
    return a;
}
static u8 __fastcall__ uth_probe(u8 s)
{
    u8 i;
    slot(s);
    iw(4, 0x80);
#ifdef GS
    vblwait(); vblwait();
#endif
    for (i = 0; i < 200; ++i) ;
    iw(4, 3);
    if (io_rd(4) != 3) return 0;
    if (w16(0x17) != 0x07D0) return 0;
    pblk(9, cf.mac, 6);
    p16(0x1A, 0x0606);          /* 4 KB for socket 0, 2 KB for socket 1 */
    return 1;
}
static u8 __fastcall__ sopen(u8 m, u16 port)
{
    u8 r;
    if (w8(sb + 3)) { scmd(0x10); t0set(); while (ticks - t_0 < 6) { w8(sb + 3); tick(); } }
    p8(sb, m);
    p16(sb + 4, port);
    scmd(1);
    t0set();
    do { r = w8(sb + 3); if (r == 0x13 || r == 0x22) return 1; } while (!late(60));
    return 0;
}
/* n bytes of nb to the transmit memory of the socket, and off */
static void __fastcall__ ssend(u16 n)
{
    u16 mask = sb == S0 ? 0x0FFF : 0x07FF, base = sb == S0 ? 0x4000 : 0x5000;
    u16 w = w16(sb + 0x24), o = w & mask, k = mask + 1 - o;
    if (k > n) k = n;
    pblk(base + o, nb, k);
    if (n - k) pblk(base, nb + k, n - k);
    p16(sb + 0x24, w + n);
    scmd(0x20);
}
/* n bytes out of the receive memory to p */
static void __fastcall__ srecv(u8 *p, u16 n)
{
    u16 mask = sb == S0 ? 0x0FFF : 0x07FF, base = sb == S0 ? 0x6000 : 0x7000;
    u16 r = w16(sb + 0x28), o = r & mask, k = mask + 1 - o;
    if (k > n) k = n;
    wa(base + o); w_ptr = (u16)p; w_n = k; w_blk_in();
    if (n - k) { wa(base); w_ptr = (u16)(p + k); w_n = n - k; w_blk_in(); }
    p16(sb + 0x28, r + n);
    scmd(0x40);
}
/* a datagram to nb (the first 512 bytes). 0 = none in time */
static u16 __fastcall__ uwait(u16 tmo)
{
    u16 n, k;
    static u8 h[8];
    t0set();
    while (rsr() < 8) if (late(tmo)) return 0;
    srecv(h, 8);
    n = ((u16)h[6] << 8) | h[7];
    k = n > 512 ? 512 : n;
    srecv(nb, k);
    if (n > k) { p16(sb + 0x28, w16(sb + 0x28) + (n - k)); scmd(0x40); }
    return k;
}
static u8 *o_;                  /* place for the next DHCP option */
static void __fastcall__ dopt(u8 c, const void *p, u8 n)
{
    *o_++ = c; *o_++ = n; memcpy(o_, p, n); o_ += n;
}
static const u8 bcast[4] = {255,255,255,255};
static const u8 cookie[4] = {0x63,0x82,0x53,0x63};
static const u8 want[3] = {1,3,6};
static u8 srv[4], xid;
static void __fastcall__ dh_send(u8 type)
{
    memset(nb, 0, 300);
    nb[0] = 1; nb[1] = 1; nb[2] = 6;
    nb[4] = 'C'; nb[5] = 'D'; nb[6] = cf.mac[5]; nb[7] = xid;
    nb[10] = 0x80;              /* answer by broadcast */
    memcpy(nb + 28, cf.mac, 6);
    memcpy(nb + 236, cookie, 4);
    o_ = nb + 240;
    dopt(53, &type, 1);
    if (type == 3) { dopt(50, ipa, 4); dopt(54, srv, 4); }
    dopt(55, want, 3);
    dopt(12, "CDIIE", 5);
    *o_ = 255;
    pblk(sb + 0x0C, (void *)bcast, 4);
    p16(sb + 0x10, 67);
    ssend(300);
}
/* waits for answer t (2 offer, 5 acknowledge) */
static u8 __fastcall__ dh_get(u8 t)
{
    u16 n; u8 *p; u8 typ, tries = 6;
    while (tries--) {
        n = uwait(180);
        if (!n) return 0;
        if (n < 244 || nb[0] != 2 || nb[4] != 'C' || nb[5] != 'D' || nb[6] != cf.mac[5] || nb[7] != xid) continue;
        typ = 0;
        for (p = nb + 240; p < nb + n && *p != 255; ) {
            if (!*p) { ++p; continue; }
            if (*p == 53) typ = p[2];
            else if (*p == 1) memcpy(ipa + 4, p + 2, 4);
            else if (*p == 3) memcpy(ipa + 8, p + 2, 4);
            else if (*p == 6) memcpy(ipa + 12, p + 2, 4);
            else if (*p == 54) memcpy(srv, p + 2, 4);
            p += 2 + p[1];
        }
        if (typ == t) { memcpy(ipa, nb + 16, 4); return 1; }
    }
    return 0;
}
static u8 uth_dns(void);
static u8 dtry = 4;
/* Emulators such as GSSquared hand UDP and TCP to the sockets of their computer. DHCP
   gets no answer there, but no address is needed either: if a public name server
   answers, all is well. The address (169.254...) harms nobody in a real network */
static u8 virt(void)
{
    static const u8 v[16] = {169,254,67,68, 255,255,0,0, 0,0,0,0, 1,1,1,1};
    u8 r;
    memcpy(ipa, v, 16);
    pblk(5, ipa + 4, 4);
    pblk(0x0F, ipa, 4);
    hname = "wsrv.nl"; dtry = 1;
    r = uth_dns();
    dtry = 4;
    return r;
}
static u8 dhcp(void)
{
    u8 i;
    static const u8 z[8];
    for (i = 0; i < 4 && !nabort; ++i) {
        if (i == 1 && virt()) return 1;
        sb = S1;
        pblk(1, (void *)z, 8);
        pblk(0x0F, (void *)z, 4);
        ++xid;
        if (!sopen(2, 68)) return 0;
        dh_send(1);
        if (!dh_get(2)) continue;
        dh_send(3);
        if (!dh_get(5)) continue;
        pblk(1, ipa + 8, 4);    /* gateway, mask, own address */
        pblk(5, ipa + 4, 4);
        pblk(0x0F, ipa, 4);
        return 1;
    }
    nerr = nabort ? NE_ABRT : NE_DHCP;
    return 0;
}
static u8 dnsa[4];
/* over names in a DNS answer */
static u8 * __fastcall__ dskip(u8 *p)
{
    while (*p) { if (*p >= 0xC0) return p + 2; p += *p + 1; }
    return p + 1;
}
static u8 uth_dns(void)
{
    u8 i, *p, *q; const char *s; u16 n, k;
    if (!strcmp(dnsn, hname)) { memcpy(dip, dnsa, 4); return 1; }
    sb = S1;
    for (i = 0; i < dtry; ++i) {
        ++xid;
        if (!sopen(2, 0xC100 + xid)) return 0;
        memset(nb, 0, 12);
        nb[0] = 'C'; nb[1] = xid; nb[2] = 1; nb[5] = 1;
        p = nb + 12; s = hname;
        do {
            q = p++;
            while (*s && *s != '.') *p++ = *s++;
            *q = p - q - 1;
        } while (*s++);
        *p++ = 0; *p++ = 0; *p++ = 1; *p++ = 0; *p++ = 1;
        pblk(sb + 0x0C, ipa + 12, 4);
        p16(sb + 0x10, 53);
        ssend(p - nb);
        n = uwait(150);
        if (nabort) return 0;
        if (n < 12 || nb[1] != xid) continue;
        if (nb[3] & 15) break;
        p = dskip(nb + 12) + 4;
        for (k = nb[7]; k && p < nb + n; --k) {
            p = dskip(p);
            if (p[1] == 1 && p[9] == 4) {
                memcpy(dip, p + 10, 4); memcpy(dnsa, dip, 4);
                strncpy(dnsn, hname, 39);
                return 1;
            }
            p += 10 + p[9];
        }
        break;
    }
    if (!nabort) nerr = NE_DNS;
    return 0;
}
static u8 uth_open(void)
{
    u8 r;
    if (!uth_dns()) return 0;
    sb = S0;
    if (!sopen(1, lport = (lport + 1) | 0xC000)) { nerr = NE_CONN; return 0; }
    pblk(sb + 0x0C, dip, 4);
    p16(sb + 0x10, 80);
    scmd(4);
    t0set();
    for (;;) {
        r = w8(sb + 3);
        if (r == 0x17 || r == 0x1C) return 1;
        if (!r) { nerr = NE_CONN; return 0; }
        if (late(900)) return 0;
    }
}
static u8 uth_send(void)
{
    sb = S0;
    t0set();
    while (w16(sb + 0x20) < nn) if (late(600)) return 0;
    ssend(nn);
    return 1;
}
static u16 uth_recv(void)
{
    u16 n; u8 r;
    sb = S0;
    t0set();
    for (;;) {
        r = w8(sb + 3);
        n = rsr();
        if (n) { if (n > 512) n = 512; srecv(nb, n); return n; }
        if (r != 0x17) return 0;
        if (late(1200)) return 0;
    }
}

/* ---------------- CoGS: frames (code, length, payload) through $C0n0 ---------------- */
static u8 cg[16];               /* start of the last frame's payload */
static u8 cgop;
static u16 cgl;                 /* bytes of it still in the card */
static u16 cgt;                 /* time out, ticks */

static u8 __fastcall__ cg_probe(u8 s)
{
    slot(s);
    return io_rd(5) == 0xA2 && io_rd(6) && io_rd(1) != 0xFF;
}
static u8 __fastcall__ cp(u8 c)
{
    t0set();
    while (!(io_rd(1) & 0x40)) if (late(120)) return 0;
    iw(0, c);
    return 1;
}
static void __fastcall__ chdr(u8 op, u16 n) { cp(op); cp((u8)n); cp(n >> 8); }
static int cb(void)
{
    if (!(io_rd(1) & 0x80)) {
        t0set();
        while (!(io_rd(1) & 0x80)) if (late(cgt)) return -1;
    }
    return io_rd(0);
}
/* the next frame's head; everything but DATA is read, 16 bytes kept */
static u8 cframe(void)
{
    int c; u16 i;
    while (cgl) { if (cb() < 0) return 0; --cgl; }
    if ((c = cb()) < 0) return 0;
    cgop = c;
    if ((c = cb()) < 0) return 0;
    cgl = c;
    if ((c = cb()) < 0) return 0;
    cgl |= (u16)c << 8;
    if (cgop == 0x91) { if (cgl) { cg[0] = cb(); --cgl; } return 1; }
    for (i = 0; cgl; ++i, --cgl) {
        if ((c = cb()) < 0) return 0;
        if (i < 16) cg[i] = c;
    }
    return 1;
}
static const u8 cgerr[7] = {NE_CONN,NE_LINK,NE_DNS,NE_TIME,NE_CONN,NE_CONN,NE_CONN};
static void __fastcall__ cerr(u8 c) { nerr = c < 7 ? cgerr[c] : NE_CONN; }
/* frames until op comes. Other ones without end must not hold us: Esc, and four times cgt */
static u8 __fastcall__ cwait(u8 op)
{
    u16 t = ticks;
    do {
        t_0 = t;
        if (late(cgt << 2) || !cframe()) return 0;
        if (cgop == 0x93 && (!cg[0] || cg[0] == 0xFF)) { cerr(cg[1]); return 0; }
    } while (cgop != op);
    return 1;
}
/* what is left over from another program or connection, 255 frames at most */
static void cdrain(void) { u8 n = 0; while (--n && (io_rd(1) & 0x80) && cframe()) ; }
static u8 cg_start(void)
{
    cgl = 0; cgt = 120;
    iw(4, 8);                   /* the frame parser starts again */
    t0set(); while (ticks - t_0 < 2) tick();
    cdrain();
    chdr(0, 0);                 /* PING */
    if (!cwait(0x80)) { nerr = NE_CARD; return 0; }
    chdr(8, 0);                 /* NETINFO */
    if (!cwait(0x88)) return 0;
    if (cg[0] != 2) { nerr = NE_LINK; return 0; }
    memcpy(ipa, cg + 1, 15);
    return 1;
}
static u8 cg_open(void)
{
    u8 n = strlen(hname), i;
    cgt = 60;
    cdrain();
    if (nabort) return 0;
    cgt = 2400;
    chdr(0x10, n + 5);
    cp(0); cp(0); cp(80); cp(0); cp(n);
    for (i = 0; i < n; ++i) cp(hname[i]);
    if (!cwait(0x90)) return 0;
    if (cg[1]) { cerr(cg[1]); return 0; }
    return 1;
}
static u8 cg_send(void)
{
    u16 i; u8 k;
    for (k = 40; k; --k) {
        cgt = 600;
        chdr(0x11, nn + 1);
        cp(0);
        for (i = 0; i < nn; ++i) cp(nb[i]);
        if (!cwait(0x9A)) return 0;
        if (!cg[1]) return 1;
        if (cg[1] != 9) break;  /* 9: its buffer is full, the same bytes again */
        t0set(); while (ticks - t_0 < 6) idle();
    }
    cerr(cg[1]);
    return 0;
}
static u16 cg_recv(void)
{
    u16 i, n; int c;
    cgt = 1200;
    while (!cgl) {
        if (!cframe()) return 0;
        if (cgop == 0x92) return 0;
        if (cgop == 0x93) { cerr(cg[1]); return 0; }
        if (cgop == 0x91 && cg[0]) { while (cgl) { if (cb() < 0) return 0; --cgl; } }
    }
    n = cgl > 512 ? 512 : cgl;
    for (i = 0; i < n; ++i) { if ((c = cb()) < 0) return 0; nb[i] = c; }
    cgl -= n;
    return n;
}
static void cg_close(void)
{
    u8 e = nerr, a = nabort;
    nabort = 0; cgt = 60;
    if (!closed) { chdr(0x12, 1); cp(0); cwait(0x92); }
    nerr = e; nabort |= a;
}

/* ---------------- FujiNet: device NETWORK on a SmartPort ---------------- */
static u8 fl[8];                /* parameter list */
static u8 funit;
static u8 __fastcall__ fsp(u8 cmd, u8 n, u8 unit)
{
    fl[0] = n; fl[1] = unit; fl[2] = (u8)(u16)nb; fl[3] = (u16)nb >> 8;
    sp_cmd = cmd; sp_list = (u16)fl;
    return sp_call();
}
/* firmware of a disk */
static u8 __fastcall__ smart(u8 s) { return ROM(s,1) == 0x20 && !ROM(s,3); }
static u8 fn_probe(void)
{
    u8 s, i, n;
    for (s = 7; s; --s) {
        if (s == 3 || !smart(s) || ROM(s,7)) continue;
        sp_disp = 0xC000 + ((u16)s << 8) + ROM(s,0xFF) + 3;
        fl[4] = 0;
        if (fsp(0, 3, 0)) continue;
        n = nb[0]; if (n > 8) n = 8;
        for (i = 1; i <= n; ++i) {
            fl[4] = 3;
            if (!fsp(0, 3, i) && nb[21] == 0x11) { funit = i; return 1; }
        }
    }
    return 0;
}
static u8 __fastcall__ fctl(u8 c) { fl[4] = c; fl[5] = 1; return fsp(4, 4, funit); }
static u8 fstat(void) { fl[4] = 'S'; fl[5] = 1; return fsp(0, 4, funit); }
static void fn_close(void) { nb[0] = nb[1] = 0; fctl('C'); }
static u8 fn_open(void)
{
    u8 n;
    nb[1] = 0; nb[2] = 12; nb[3] = 0;
    strcpy((char *)nb + 4, "N:TCP://");
    strcat((char *)nb + 4, hname);
    strcat((char *)nb + 4, ":80/");
    n = strlen((char *)nb + 4);
    nb[0] = n + 3;
    if (fctl('O') || fstat() || (nb[3] >= 128 && nb[3] != 136)) { fn_close(); nerr = NE_CONN; return 0; }
    return 1;
}
static u8 __fastcall__ frw(u8 c, u16 n) { fl[4] = (u8)n; fl[5] = n >> 8; fl[6] = 1; return fsp(c, 5, funit); }
static u8 fn_send(void)
{
    if (frw(9, nn)) { nerr = NE_CONN; return 0; }
    return 1;
}
static u16 fn_recv(void)
{
    u16 n; u8 con;
    t0set();
    for (;;) {
        if (fstat()) { nerr = NE_CONN; return 0; }
        n = nb[0] | ((u16)nb[1] << 8); con = nb[2];
        if (n) {
            if (n > 512) n = 512;
            if (frw(8, n)) { nerr = NE_CONN; return 0; }
            return n;
        }
        if (!con) return 0;
        if (late(1200)) return 0;
    }
}

/* ---------------- WiFi modem on a Super Serial Card (6551) ---------------- */
static const u8 mbaud[3] = {0x1E, 0x1F, 0x10};  /* 9600, 19200, 115200 */
static void __fastcall__ mc(u8 c)
{
    u16 k = 20000;
#ifdef GS
    if (ac_scc) { scc_put(c); return; }
#endif
    while (!(io_rd(9) & 0x10) && --k) tick();
    iw(8, c);
}
static void rts(void)
{
#ifdef GS
    if (ac_scc) { scc_rts(); return; }
#endif
    iw(10, 0x0B);
}
static void __fastcall__ ms(const char *s) { rts(); while (*s) mc(*s++); }
static void __fastcall__ mwait(u8 n) { t0set(); ac_buf = (u16)nb; ac_max = 512; while (ticks - t_0 < n) { ac_rx(); tick(); } }
/* collects the modem's answer until one of the words is in it: 1 good, 2 bad, 0 time */
static u8 __fastcall__ manswer(const char *good, u16 tmo)
{
    u16 n = 0;
    t0set();
    do {
        ac_buf = (u16)(nb + n); ac_max = 256;
        n += ac_rx();
        nb[n] = 0;
        if (strstr((char *)nb, good)) return 1;
        if (strstr((char *)nb, "NO CARR") || strstr((char *)nb, "ERROR") || strstr((char *)nb, "BUSY") || strstr((char *)nb, "NO ANS")) return 2;
        if (n > 200) { memcpy(nb, nb + n - 20, 20); n = 20; }
    } while (!late(tmo));
    return 0;
}
static u8 md_probe(void)
{
    u8 s, i;
#ifdef GS
    /* the built-in ports: 2 modem (by itself), 1 printer (if chosen) */
    ac_scc = 0;
    s = cf.mslot ? cf.mslot : 2;
    if (s < 3 && !(*(volatile u8 *)0xC02D & (1 << s))) {
        ac_scc = s; ac_slot = 0;
        scc_init(cf.mbaud);
        for (i = 0; i < 2 && !nabort; ++i) {
            mwait(6);
            ms("AT\r");
            if (manswer("OK", 100) == 1) return 1;
        }
        ac_scc = 0;
        if (nabort || cf.mslot) return 0;
    }
#endif
    for (s = 7; s; --s) {
        if (s == 3 || (cf.mslot && s != cf.mslot)) continue;
#ifdef GS
        if (s < 3 && !(*(volatile u8 *)0xC02D & (1 << s))) continue;    /* no card */
#endif
        if (ROM(s,5) != 0x38 || ROM(s,7) != 0x18 || ROM(s,0x0B) != 1 || ROM(s,0x0C) != 0x31) continue;
        slot(s); ac_slot = io_slot;
        iw(9, 0);
        iw(11, mbaud[cf.mbaud]);
        iw(10, 0x0B);
        for (i = 0; i < 2 && !nabort; ++i) {
            mwait(6);
            ms("AT\r");
            if (manswer("OK", 100) == 1) return 1;
        }
    }
    return 0;
}
static u8 md_open(void)
{
    u8 r;
    mwait(3);
    ms("ATDT"); ms(hname); ms(":80\r");
    r = manswer("CONNECT", 2400);
    if (r == 1) { mwait(2); return 1; }
    if (r) nerr = NE_CONN; else ms("\r");
    return 0;
}
static u8 md_send(void)
{
    u16 i;
    rts();
    for (i = 0; i < nn; ++i) mc(nb[i]);
    return 1;
}
static u8 mend;
static u16 md_recv(void)
{
    u16 n;
    if (mend) return 0;
    t0set();
    for (;;) {
        ac_buf = (u16)nb; ac_max = 512;
        n = ac_rx();
        if (n) {
            if (n >= 12 && !memcmp(nb + n - 12, "NO CARRIER\r\n", 12)) {
                mend = 1; n -= 12;
                if (n >= 2 && nb[n - 1] == 10 && nb[n - 2] == 13) n -= 2;
            }
            return n;
        }
        if (late(900)) return 0;
    }
}
static void md_close(void)
{
    if (mend) return;
    mwait(66); ms("+++"); mwait(66); ms("ATH\r"); mwait(20);
}

/* ---------------- choice of the card ---------------- */
/* a slot with a disk or serial card in it is not touched */
static u8 __fastcall__ taken(u8 s)
{
    if (s == 3) return 0;       /* (the 80 column firmware hides it) */
    return smart(s) || (ROM(s,5) == 0x38 && ROM(s,7) == 0x18);
}
u8 net_start(void)
{
    u8 s, w = cf.net;
    nerr = nabort = 0;
    if (up) { if (ncard < 3 || ncard == 4) io_slot = ac_slot; return 1; }
    if (w == 5) { nerr = NE_CARD; return 0; }
    ncard = 0;
    /* CoGS: only reads, and in every slot but that of the CD drive: its firmware makes it look like a disk card */
    if (!w || w == 2)
        for (s = 7; s && !ncard; --s) if (s != 6 && (u8)(s << 4) != sc_slot && cg_probe(s)) ncard = 2;
    if (!ncard && (!w || w == 3) && fn_probe()) ncard = 3;
    if (!ncard && (!w || w == 1))
        for (s = 7; s && !ncard; --s) if (!taken(s) && uth_probe(s)) ncard = 1;
    if (!ncard && (!w || w == 4) && md_probe()) ncard = 4;
    if (!ncard) { if (!nabort) nerr = NE_CARD; return 0; }
    ac_slot = io_slot;
    if (ncard == 1) up = dhcp();
    else if (ncard == 2) up = cg_start();
    else up = 1;
    return up;
}

/* ---------------- one connection, port 80 ---------------- */
u8 __fastcall__ net_open(const char *host)
{
    hname = host;
    nn = np = 0; closed = mend = 0;
    nerr = 0;                   /* (an error of the connection before, Esc for instance, is not this one's) */
    switch (ncard) {
    case 1: return uth_open();
    case 2: return cg_open();
    case 3: return fn_open();
    default: return md_open();
    }
}
void hflush(void)
{
    u8 r;
    if (!nn || nerr) return;
    switch (ncard) {
    case 1: r = uth_send(); break;
    case 2: r = cg_send(); break;
    case 3: r = fn_send(); break;
    default: r = md_send();
    }
    nn = 0;
}
void __fastcall__ hc(u8 c) { if (nn == 512) hflush(); nb[nn++] = c; }
void __fastcall__ hs(const char *s) { while (*s) hc(*s++); }
/* the next byte, -1 at the end */
int gb(void)
{
    if (np >= nn) {
        if (closed || nerr) return -1;
        idle();
        switch (ncard) {
        case 1: nn = uth_recv(); break;
        case 2: nn = cg_recv(); break;
        case 3: nn = fn_recv(); break;
        default: nn = md_recv();
        }
        np = 0;
        if (!nn) { closed = 1; return -1; }
    }
    return nb[np++];
}
void net_close(void)
{
    switch (ncard) {
    case 1: sb = S0; scmd(8); scmd(0x10); break;
    case 2: cg_close(); break;
    case 3: fn_close(); break;
    default: md_close();
    }
    nn = np = 0;
}
