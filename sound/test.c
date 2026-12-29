/* ================================================================
   CD sound test for the Apple IIgs: is the way from the AppleCD 300
   over SCSI to the Ensoniq fast enough? ProDOS 8, 40 column text.
   ================================================================ */
#include <string.h>
typedef unsigned char u8; typedef unsigned int u16; typedef unsigned long u32;
#define BUF ((u8 *)0x8000)
#define SEC 2352U
extern u8 sc_slot, sc_id, sc_cdb[12], sc_len, sc_own, sc_hs, sc_stat, sc_hold; extern u16 sc_buf, sc_max, sc_cnt;
u8 __fastcall__ scsi_probe(u8 slot16); u8 scsi_cmd(void); u8 scsi_rest(void); void scsi_abort(void);
extern u16 xf_off, xf_cnt, fd_off, queued, gaps, clk, ticks; extern u8 xf_way, tail, stereo, fine, bige;
u8 xfer(void); void dma_go(void); u8 dma_end(void); void pd_on(void); void pd_off(void); void tick(void);
void snd_init(void); void snd_go(void); void snd_off(void); void snd_poll(void); void feed(void); u16 speed(void);
extern const signed char tone[1176];
static u8 dma(void) { dma_go(); return dma_end(); }

u8 cb[252], sense[18];
u8 tm[101], ts[101], tf[101], tc[101], t0, t1, trk;
u8 way, op, ok[3], playing, swdma, err; u16 kb[3], mhz;
u16 pgaps, psecs, pres, pkb;
static u8 slot; static char dname[25];
static const char *const wn[3] = {"Byte by byte", "Pseudo-DMA", "True DMA"};

/* ---- text ---- */
static u8 cx, cy;
static u8 *row(u8 y) { return (u8 *)(0x400 + (u16)(y & 7) * 128 + (y >> 3) * 40U); }
static void __fastcall__ at(u8 x, u8 y) { cx = x; cy = y; }
static void __fastcall__ p(const char *s) { u8 *r = row(cy) + cx; while (*s && cx < 40) { *r++ = *s++ | 0x80; ++cx; } }
static void clr(u8 a, u8 b) { while (a <= b) memset(row(a++), 0xA0, 40); }
static void __fastcall__ num(u16 v) { static char b[6]; u8 i = 5; b[5] = 0; do { b[--i] = '0' + v % 10; v /= 10; } while (v); p(b + i); }
static void __fastcall__ hex(u8 v) { static char b[3]; b[0] = "0123456789ABCDEF"[v >> 4]; b[1] = "0123456789ABCDEF"[v & 15]; p(b); }
static void __fastcall__ msg(const char *s) { clr(21, 22); at(0, 21); p(s); }
static u8 key(void) { u8 c = *(volatile u8 *)0xC000; if (!(c & 128)) return 0; *(volatile u8 *)0xC010 = 0; return c & 127; }

/* ---- drive ---- */
static void why(void)
{
    clr(22, 22); at(0, 22); p("Drive: error "); num(err);
    if (err == 1) { p(", sense "); hex(sense[2] & 15); p("/"); hex(sense[12]); p("/"); hex(sense[13]); }
}
/* command o, answer to b. hold: stop at the data (returns 4) */
static u8 go(u8 o, void *b, u16 max, u8 len, u8 hold)
{
    static u8 save[12]; u8 r, k;
    sc_cdb[0] = o; memcpy(save, sc_cdb, 12);
    for (k = 0; k < 5; ++k) {
        sc_len = len; sc_buf = (u16)b; sc_max = max; sc_hold = hold;
        r = scsi_cmd(); sc_hold = 0;
        if (r != 1) break;
        if ((sc_stat & 0x3E) == 8) { u16 t = ticks; while (ticks - t < 20) tick(); }
        else {
            memset(sense, 0, 18); memset(sc_cdb, 0, 12);
            sc_cdb[0] = 3; sc_cdb[4] = 18; sc_len = 6; sc_buf = (u16)sense; sc_max = 18;
            scsi_cmd();
            if ((sense[2] & 15) != 6) break;
        }
        memcpy(sc_cdb, save, 12);
    }
    memset(sc_cdb, 0, 12);
    return err = r;
}
static u8 scan(void)
{
    u8 s, i; volatile u8 *r;
    for (s = 7; s; --s) {
        r = (u8 *)(0xC000 + ((u16)s << 8));
        if (s == 3 || r[1] != 0x20 || r[3] || r[5] != 3 || r[7] || !(r[0xFB] & 2)) continue;
        sc_hs = 0;
        if (!scsi_probe(s << 4)) continue;
        for (i = 0; i < 8; ++i) {
            if (sc_own == (u8)(1 << i)) continue;
            sc_id = i; memset(sc_cdb, 0, 12); sc_cdb[4] = 36;
            if (go(0x12, cb, 36, 6, 0) || (cb[0] & 31) != 5) continue;
            memcpy(dname, cb + 8, 24);
            swdma = sc_hs == 1 && *(volatile u8 *)(0xC08C + sc_slot) & 0x40;
            return slot = s;
        }
    }
    return 0;
}
static u8 toc(void)
{
    u8 from = 0, n, *q; u16 len;
    go(0, cb, 0, 6, 0); if (err) return 0;
    do {
        sc_cdb[1] = 2; sc_cdb[6] = from; sc_cdb[8] = 252;
        if (go(0x43, cb, 252, 10, 0)) return 0;
        t0 = cb[2]; t1 = cb[3]; len = ((u16)cb[0] << 8) + cb[1] + 2;
        if (!t0 || t1 < t0 || t1 > 99 || len < 12) return 0;
        if (len > 252) len = 252;
        for (q = cb + 4; q + 8 <= cb + len; q += 8) {
            n = q[2] == 0xAA ? t1 + 1 : q[2];
            if (n > 100) continue;
            tc[n] = q[1] & 15; tm[n] = q[5]; ts[n] = q[6]; tf[n] = q[7];
            if (n > t1) return 1;
            from = n + 1;
        }
        if (from > t1) from = 0xAA;
    } while (1);
}
static u32 __fastcall__ lba(u8 t) { return (tm[t] * 60U + ts[t]) * 75UL + tf[t] - 150; }

/* n sectors from a on: 4 = the data is waiting */
static u8 begin(u32 a, u16 n)
{
    u8 *q = (u8 *)&a;
    memset(sc_cdb, 0, 12);
    sc_cdb[2] = q[3]; sc_cdb[3] = q[2]; sc_cdb[4] = q[1]; sc_cdb[5] = q[0];
    if (op == 0xBE) { sc_cdb[7] = n >> 8; sc_cdb[8] = n; sc_cdb[9] = 0x10; }
    else { sc_cdb[8] = n >> 8; sc_cdb[9] = n; }
    return go(op, BUF, 0, 12, 1);
}
/* which command does the drive know? One sector, all of it must come */
static u8 findop(u32 a)
{
    static const u8 ops[2] = {0xD8, 0xBE}; u8 i, r; u16 j, le = 0, be = 0; int d;
    xf_way = 0; xf_off = 0; xf_cnt = SEC;
    for (i = 0; i < 2; ++i) {
        op = ops[i];
        if (begin(a, 1) != 4) continue;
        r = xfer();
        if (scsi_rest() || !r) continue;
        /* the high bytes of music move less than the low ones */
        for (j = 0; j < SEC - 4; j += 12) {
            d = (signed char)BUF[j + 1] - (signed char)BUF[j + 5]; le += (d < 0 ? -d : d) >> 2;
            d = (signed char)BUF[j] - (signed char)BUF[j + 4]; be += (d < 0 ? -d : d) >> 2;
        }
        bige = be < le;
        return 1;
    }
    op = 0; return 0;
}
/* does a fast way deliver the same as the slow one? INQUIRY both ways */
static u8 __fastcall__ same(u8 w)
{
    u8 r;
    memset(sc_cdb, 0, 12); sc_cdb[4] = 36;
    if (go(0x12, cb, 36, 6, 0)) return 0;
    memset(BUF, 0x55, 40);
    sc_cdb[4] = 36;
    if (go(0x12, BUF, 36, 6, 1) != 4) return 0;
    xf_off = 0; xf_cnt = 36; xf_way = w;
    if (w == 1) { pd_on(); r = xfer(); pd_off(); } else r = dma();
    if (!r) { scsi_abort(); return 0; }
    if (scsi_rest()) return 0;
    return !memcmp(cb, BUF, 36) && BUF[36] == 0x55;
}

/* KB (1000 bytes) a second for way w */
static void __fastcall__ measure(u8 w)
{
    u16 n, c0, t; u8 r = 1, k; u32 a = lba(trk);
    kb[w] = 0;
    if (w == 2) {
        c0 = clk; t = 0;
        for (n = 0; r && n < 300; n += 6) {
            if (begin(a + n, 6) != 4) { why(); return; }
            xf_off = 0; xf_cnt = SEC * 6; r = dma();
            if (!r) { scsi_abort(); return; }
            if (scsi_rest()) { why(); return; }
            snd_poll();
            if (!n) c0 = clk;           /* (the way to the place does not count) */
        }
        n -= 6;
    } else {
        if (begin(a, 301) != 4) { why(); return; }
        xf_way = w; xf_cnt = SEC / 4;
        if (w) pd_on();
        for (n = 0; r && n <= 300; ++n) {
            for (k = 0, xf_off = 0; r && k < 4; ++k, xf_off += SEC / 4) { r = xfer(); snd_poll(); }
            if (!n) c0 = clk;
        }
        n = 300;
        if (w) pd_off();
        if (!r) { scsi_abort(); return; }
    }
    t = clk - c0;                       /* 49.8 ms each */
    if (w != 2 && scsi_rest()) { why(); return; }
    if (t) kb[w] = (u32)n * SEC * 10 / (t * 498UL);
}

/* ---- screen ---- */
static void head(void)
{
    clr(0, 23);
    at(0, 0); p("CD SOUND TEST for the Apple IIgs     1.0");
    at(0, 2); p("Computer: "); num(mhz / 10); p("."); num(mhz % 10); p(" MHz");
    at(0, 3); p("Card:     ");
    if (!slot) p("no CD-ROM drive found");
    else { p(sc_hs == 1 ? "High-Speed" : "SCSI Rev. C"); p(", slot "); num(slot); if (sc_hs == 1) p(swdma ? ", DMA on" : ", DMA off"); }
    if (slot) { at(0, 4); p("Drive:    "); p(dname); }
    at(0, 23); p(slot ? "R read  P play  D DMA  Esc quit" : "P play a test tone  Esc quit");
}
static void body(void)
{
    u8 i;
    clr(5, 20);
    if (slot) {
        at(0, 5); p("Title:    ");
        if (t1) { num(trk); p(" of "); num(t1); if (tc[trk] & 4) p(" (data)"); } else p("no disc");
        if (op) { at(0, 6); p("Reading:  command "); hex(op); p(bige ? ", high byte first" : ", low byte first"); }
        at(0, 8); p("SPEED (a CD needs 176 KB/s)");
        for (i = 0; i < 3; ++i) {
            at(2, 9 + i); p(wn[i]); at(17, 9 + i);
            if (ok[i] == 2) p("does not work here");
            else if (kb[i]) { num(kb[i]); p(" KB/s"); if (kb[i] < 177) p("  too slow"); }
            else p("-");
            if (i == way) { at(0, 9 + i); p(">"); }
        }
    }
    at(0, 13); p("SOUND 22 kHz, 8 bit, ");
    p(stereo ? "stereo" : "mono"); p(fine ? ", smooth" : ", fast");
    if (psecs) {
        at(2, 14); p("Played ");  num(psecs); p(" s, interruptions: "); num(pgaps);
        at(2, 15); p("Time to spare: "); num(pres); p(" %");
        at(2, 16);
        p(!pgaps ? "Fast enough!" : stereo ? "Too slow. Try S for mono." : fine ? "Too slow. Try Q for fast." : "Too slow.");
    }
    at(0, 18); p(slot ? "Arrows title   M way of reading" : "");
    at(0, 19); p("S stereo/mono  Q quality");
}

/* ---- play ---- */
#define FULL (32768U - 294)
static u16 idle;
/* until there is room. 0 = key pressed */
static u8 room(void)
{
    u16 c = clk;
    while (queued > FULL) snd_poll();
    if (playing) idle += clk - c;
    return *(volatile u8 *)0xC000 & 128 ? 0 : 1;
}
static void play(void)
{
    u16 n, c0 = 0, left = 0, i; u8 r = 1, k, m, stop = 0; u32 a = 0;
    psecs = pgaps = pres = idle = 0; playing = 0;
    msg("Playing 30 seconds. Any key stops.");
    if (slot) a = lba(trk);
    else for (i = 0; i < SEC; ++i) BUF[i] = i & 1 ? tone[i >> 1] : 0;
    snd_off();
    gaps = 0; tail = 2; xf_way = way;
    if (slot && way == 2) {
        /* two buffers of three sectors: the card fills one, the other goes to the sound chip */
        xf_cnt = SEC * 3; xf_off = 0;
        if (begin(a, 3) != 4) { why(); return; }
        dma_go();
        for (n = 0, m = 1; m; ) {
            if (!dma_end()) { scsi_abort(); r = 0; ++gaps; break; }
            if (scsi_rest()) { why(); r = 0; break; }
            fd_off = xf_off; n += 3;
            m = n < 2250 && !stop;
            if (m) {
                if (begin(a + n, 3) != 4) { why(); r = 0; break; }
                snd_poll();
                xf_off ^= SEC * 3; xf_cnt = SEC * 3;
                dma_go();
            }
            for (k = 0; k < 3; ++k, fd_off += SEC) {
                if (!room()) stop = 1;
                feed();
                if (!playing && queued > FULL) { snd_go(); playing = 1; c0 = clk; }
            }
        }
    } else
    for (n = 0; n < 2250 && r && !stop; ) {
        if (slot && !left) {                    /* a new command */
            left = 2250;
            if (begin(a + n, left) != 4) { why(); r = 0; left = 0; break; }
            if (way == 1) pd_on();
        }
        if (slot) {
            if (!room()) stop = 1;
            xf_off = 0; xf_cnt = SEC / 2; r = xfer(); snd_poll();
            if (r) { xf_off = SEC / 2; r = xfer(); }
            if (!r) break;
            --left;
        }
        fd_off = 0;
        if (!room()) stop = 1;
        feed();
        if (!playing && queued > FULL) { snd_go(); playing = 1; c0 = clk; }
        ++n;
        if (slot && !left) { if (way == 1) pd_off(); if (scsi_rest()) { why(); r = 0; } }
    }
    i = clk - c0; pgaps = gaps;
    if (slot && left) { if (way == 1) pd_off(); scsi_abort(); if (!stop) ++pgaps; }
    if (playing) {
        psecs = (u32)i * 498 / 10000;
        if (i) pres = (u32)idle * 100 / i;
        if (!stop && r) {                       /* the rest, then silence */
            tail = 1;
            memset(BUF, 0, SEC); fd_off = 0;
            for (k = 0; k < 112; ++k) { while (queued > FULL) snd_poll(); feed(); }
        }
    }
    snd_off(); playing = 0;
    key();
    if (r) msg("");
}

static void rspeed(void)
{
    u8 i, best = 0;
    if (!op && !findop(lba(trk))) {
        msg("The drive sends no sound over SCSI.");
        if (err) why();
        return;
    }
    if (bige) fine = 0;
    for (i = 0; i < 2; ++i) {
        if (i && sc_hs != 1) { ok[i] = 2; break; }
        msg("Reading: "); p(wn[i]); p(" ...");
        if (i && !ok[i]) ok[i] = same(i) ? 1 : 2;
        if (ok[i] == 2) continue;
        measure(i);
        body();
        if (kb[i] > kb[best]) best = i;
    }
    if (kb[2] > kb[best]) best = 2;
    way = best; msg("");
}
static void rdma(void)
{
    if (!swdma) { msg("The DMA switch of the card is off."); return; }
    msg("DMA stops an AppleSqueezer! Go on? Y/N");
    while (!(err = key())) tick();
    msg("");
    if ((err & 0xDF) != 'Y') return;
    if (!op && !findop(lba(trk))) { msg("The drive sends no sound over SCSI."); return; }
    msg("Reading: True DMA ...");
    ok[2] = same(2) ? 1 : 2;
    if (ok[2] == 1) { measure(2); if (kb[2]) { way = 2; msg(""); } }
    else msg("");
}
void quit(void);
void main(void)
{
    u8 k; u16 i;
#define SW(a) (*(volatile u8 *)(a) = 0)
    __asm__("sei");
    SW(0xC00C); SW(0xC000); SW(0xC00F); SW(0xC051); SW(0xC054);
    *(volatile u8 *)0xC029 &= 0x7F;
    clr(0, 23); at(0, 0); p("CD SOUND TEST: one moment ...");
    snd_init();
    i = ticks; while (ticks - i < 20) { tick(); snd_poll(); }
    if (!clk) { at(0, 2); p("The sound chip does not answer."); while (!key()) ; quit(); }
    mhz = speed() / 15;                         /* loops of about 1330 cycles in 0.199 s */
    stereo = 1; fine = mhz > 60;
    scan();
    if (slot && toc()) { trk = t0; while (trk < t1 && tc[trk] & 4) ++trk; }
    head(); body();
    if (slot && !t1) msg("Put in an audio CD, then press a key.");
    do {
        do { tick(); snd_poll(); } while (!(k = key()));
        if (k > 96) k &= 0xDF;
        if (slot && !t1) { if (k != 27 && toc()) { trk = t0; msg(""); } body(); continue; }
        switch (k) {
        case 8: if (trk > t0) --trk; break;
        case 21: if (trk < t1) ++trk; break;
        case 'S': stereo ^= 1; break;
        case 'Q': if (!bige) fine ^= 1; break;
        case 'M': if (slot) do way = way == 2 ? 0 : way + 1; while (way && ok[way] != 1); break;
        case 'R': if (slot && !(tc[trk] & 4)) rspeed(); break;
        case 'D': if (slot && !(tc[trk] & 4)) rdma(); break;
        case 'P': if (slot) { if (tc[trk] & 4) break; if (!op || !kb[way]) rspeed(); if (!op) break; } play(); break;
        }
        body();
    } while (k != 27);
    snd_off(); snd_init();
    clr(0, 23);
    quit();
}
