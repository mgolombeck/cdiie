/* ================================================================
   CD//e - the drive: SCSI-2 (AppleCD 300 and later, most others) and
   Apple's own commands (AppleCD SC, SC Plus, 150). CDBs as the drive
   sees them on the bus (Apple CD-ROM SCSI Command Set).
   ================================================================ */
#include <string.h>
#include "cd2e.h"

#pragma bss-name (push, "LOWBSS")
u8 tm[NTMAX+1], ts[NTMAX+1], tf[NTMAX+1], tc[NTMAX+1];
static u8 cb[252];              /* answers of the drive */
#ifndef GS
char dname[41];
u8 lgop[LGN], lgr[LGN], lgx[LGN], lgy[LGN], lgz[LGN], lgp; u16 lgti[LGN];
#endif
#pragma bss-name (pop)
u8 t0, t1, trk, st, disc, ended, mode, ndrv, drv;
u8 rm, rs, am, as;
u8 cd_err, sense[18];
u8 demo;
#ifdef GS
char dname[41];
u8 lgop[LGN], lgr[LGN], lgx[LGN], lgy[LGN], lgz[LGN], lgp; u16 lgti[LGN];
#endif
static u16 sig;                 /* the disc that was there last */
static u8 plm;                  /* PLAY: 0 MSF, 1 it refuses that, 2 and $A5, too */
static u8 dslot[4], did[4], down[4], dhs[4];
static u8 stopped;              /* the motor was stopped */
u8 one;                         /* only this title is to be played */
static u16 dm0; static u16 dmp; /* demo: clock */

static u8 rfl[9], rfb[60];      /* RamFAST: parameter list; command and sense data */
static void cz(void) { memset(sc_cdb, 0, 12); }
/* the last commands and answers, for the panel "drive log" (key V):
   time, what, result, three bytes */
static u8 lga, lgt;
void __fastcall__ lgo(u8 op, u8 r)
{
    if (++lgp == LGN) lgp = 0;
    lgti[lgp] = ticks; lgop[lgp] = op; lgr[lgp] = r;
}
void __fastcall__ lg3(u8 a, u8 b, u8 c) { lgx[lgp] = a; lgy[lgp] = b; lgz[lgp] = c; }
/* the same through the firmware of a RamFAST (extended SmartPort calls READ $08
   and WRITE $09: any SCSI command; it asks for the sense data by itself) */
static u8 rf_cmd(void)
{
    u16 d = sp_disp; u8 e, p = 0xC0 | (sc_slot >> 4);
    memset(rfb, 0, 60);
    memcpy(rfb, sc_cdb, 12);
    rfl[0] = 4; rfl[1] = 0x80 | sc_id;
    rfl[2] = (u8)(u16)rfb; rfl[3] = (u16)rfb >> 8;
    rfl[4] = 0xFF;                              /* no tape buffer */
    rfl[5] = (u8)sc_max; rfl[6] = sc_max >> 8;
    rfl[7] = (u8)sc_buf; rfl[8] = sc_buf >> 8;
    sp_disp = ((u16)p << 8) + *(volatile u8 *)(((u16)p << 8) + 0xFF) + 3;
    sp_list = (u16)rfl; sp_cmd = sc_max ? 8 : 9;
    e = sp_call();
    sp_disp = d;                                /* (the FujiNet has its own) */
    if (!e && !rfb[12]) return 0;
    memcpy(sense, rfb + 12, 18);
    sc_stat = 2;
    return sense[0] ? 1 : 2;
}
/* command op with what is in sc_cdb, answer (max bytes) to cb. 0 = good */
static u8 __fastcall__ go(u8 op, u16 max)
{
    static u8 save[12];
    u8 r, k;
    sc_cdb[0] = op;
    memcpy(save, sc_cdb, 12);
    for (k = 0; k < 4; ++k) {
        sc_len = op < 0x20 ? 6 : op == 0xA5 ? 12 : 10;
        sc_buf = (u16)cb; sc_max = max;
        r = sc_hs == 3 ? rf_cmd() : scsi_cmd();
        if (r != 1) break;
        if (sc_hs == 3) {
            if ((sense[2] & 15) != 6) break;
        } else if ((sc_stat & 0x3E) == 8) {            /* busy */
            r = 20; while (r--) vblwait();
            r = 1;
        } else {                /* ask why, also to clear it */
            memset(sense, 0, 18);
            cz(); sc_cdb[0] = 3; sc_cdb[4] = 18; sc_len = 6;
            sc_buf = (u16)sense; sc_max = 18;
            scsi_cmd();
            r = 1;
            if ((sense[2] & 15) != 6) break;    /* 6: "attention", once more */
        }
        memcpy(sc_cdb, save, 12);
    }
    if ((r && (lgop[lgp] != op || lgr[lgp] != r)) || (op != 0x42 && op != 0xCC && op != 0xC2)) {
        lgo(op, r);
        if (r == 1) lg3(sense[2], sense[12], sense[13]);
        else { k = op == 0x47 ? 3 : op == 0xC8 ? 5 : 2; lg3(save[k], save[k + 1], save[k + 2]); }
    }
    return cd_err = r;
}
static u8 __fastcall__ gon(u8 op) { return go(op, 0); }        /* no answer expected */
static u8 __fastcall__ go0(u8 op) { cz(); return gon(op); }
static void spin(void) { cz(); sc_cdb[4] = 1; gon(0x1B); }
static u8 __fastcall__ bin(u8 b) { return (b >> 4) * 10 + (b & 15); }
static u8 __fastcall__ bcd(u8 b) { u8 h = 0; while (b >= 10) { b -= 10; h += 16; } return h | b; }

#define ROM(s,o) (*(volatile u8 *)(0xC000 + ((u16)(s) << 8) + (o)))
#define REG(s,o) (*(volatile u8 *)(0xC080 + ((u16)(s) << 4) + (o)))
#pragma code-name (push, "OVPAN")
/* all CD-ROM drives on all SCSI cards. Returns the number of cards */
u8 cd_scan(void)
{
    u8 s, i, cards = 0;
    ndrv = 0;
    for (s = 7; s; --s) {
        sc_hs = 0;
        if (s == cf.scsi) sc_hs = 2;            /* named in the settings */
        else {
            if (s == 3 || ROM(s,1) != 0x20 || ROM(s,3) || ROM(s,5) != 3 || ROM(s,7)) continue;
            /* RamFAST? Its configuration begins with "CVT" */
            sp_disp = 0xC000 + ((u16)s << 8) + ROM(s,0xFF) + 3;
            nb[0] = 0;
            rfl[0] = 3; rfl[1] = 0x80; rfl[2] = (u8)(u16)nb; rfl[3] = (u16)nb >> 8; rfl[4] = 1;
            sp_list = (u16)rfl; sp_cmd = 0;
            if (!sp_call() && nb[0] == 'C' && nb[1] == 'V' && nb[2] == 'T') { sc_hs = 3; sc_slot = s << 4; sc_own = 0; }
            else if (!(ROM(s,0xFB) & 2) || (REG(s,5) == 0xA2 && REG(s,6))) continue;   /* $A2: a CoGS */
        }
        if (sc_hs != 3 && !scsi_probe(s << 4)) continue;
        ++cards;
        for (i = 0; i < 8 && ndrv < 4; ++i) {
            if (sc_own == (u8)(1 << i)) continue;
            sc_id = i;
            cz(); sc_cdb[4] = 36;
            if (go(0x12, 36) || (cb[0] & 0x1F) != 5) continue;
            dslot[ndrv] = sc_slot; did[ndrv] = i; down[ndrv] = sc_own; dhs[ndrv] = sc_hs;
            ++ndrv;
        }
    }
    return cards;
}

#pragma code-name (pop)
u8 __fastcall__ isdata(u8 t) { return tc[t] & 4; }
u16 __fastcall__ tsec(u8 t) { return tm[t] * 60U + ts[t]; }
u32 __fastcall__ tfrm(u8 t) { return tsec(t) * 75UL + tf[t]; }

/* the table of contents is in the overlay CD.FIND: ov(4) before cd_toc */
#pragma code-name (push, "OVFIN")
#pragma rodata-name (push, "OVFINR")
/* (ov(4) first) */
void cd_select(u8 d)
{
    u8 i, n = 0, c;
    drv = d; disc = mode = plm = 0; st = ST_STOP; stopped = 0;
    if (demo) { strcpy(dname, "DEMO - NO CD-ROM DRIVE"); return; }
    dname[0] = 0;
    if (!ndrv) return;          /* (slot 0 would be the language card) */
    sc_slot = dslot[d]; sc_id = did[d]; sc_own = down[d]; sc_hs = dhs[d];
    cz(); sc_cdb[4] = 36;
    if (!go(0x12, 36))
        for (i = 8; i < 32; ++i) {
            c = cb[i] & 127;
            if (i == 16 && n && dname[n - 1] != ' ') dname[n++] = ' ';
            if (c < 33) { if (!n || dname[n - 1] == ' ') continue; c = ' '; }
            dname[n++] = c;
        }
    while (n && dname[n - 1] == ' ') --n;
    dname[n] = 0;
    if (!memcmp(cb + 8, "SONY    CD-ROM CDU-8001", 23) || !memcmp(cb + 8, "SONY    CD-ROM CDU-8002", 23)) mode = 1;
}
void cd_eject(void)
{
    if (demo) { disc = !disc; if (disc) { ov(4); cd_toc(); } st = ST_STOP; dmp = 0; return; }
    if (!ndrv) return;
    cz(); gon(0x1E);          /* nobody holds the disc */
    cz();
    if (mode == 1) gon(0xC0);
    else { sc_cdb[4] = disc || mode == 2 ? 2 : 3; if (gon(0x1B) && !mode) { cz(); gon(0xC0); } }
    disc = lost = 0; sig = 0; st = ST_STOP; stopped = 0; ended = 0; rm = rs = 0;
    if (mode == 2) mode = 0;
}
static u8 toc2(void)
{
    u8 from = 0, *p, n; u16 len;
    do {
        cz(); sc_cdb[1] = 2; sc_cdb[6] = from; sc_cdb[8] = 252;
        if (go(0x43, 252)) return 0;
        t0 = cb[2]; t1 = cb[3];
        if (!t0 || t1 < t0 || t1 > 99) return 0;
        len = ((u16)cb[0] << 8) + cb[1] + 2;
        if (len > 252) len = 252;
        if (len < 12) return 0;
        for (p = cb + 4; p + 8 <= cb + len; p += 8) {
            n = p[2] == 0xAA ? t1 + 1 : p[2];
            if (n > NTMAX) continue;
            tc[n] = p[1] & 15; tm[n] = p[5]; ts[n] = p[6]; tf[n] = p[7];
            if (n > t1) return 1;
            from = n + 1;
        }
        if (from > t1) from = 0xAA;
    } while (1);
}
static u8 toc1(void)
{
    u8 t, i, n, *p;
    cz(); sc_cdb[8] = 4;                        /* first and last title */
    if (go(0xC1, 4)) return 0;
    t0 = bin(cb[0]); t1 = bin(cb[1]);
    if (!t0 || t1 < t0 || t1 > 99) return 0;
    cz(); sc_cdb[8] = 4; sc_cdb[9] = 0x40;      /* end of the disc */
    if (go(0xC1, 4)) return 0;
    t = t1 + 1;
    tm[t] = bin(cb[0]); ts[t] = bin(cb[1]); tf[t] = bin(cb[2]); tc[t] = 0;
    for (t = t0; t <= t1; t += n) {             /* beginnings, 50 at a time */
        n = t1 - t + 1; if (n > 50) n = 50;
        cz(); sc_cdb[5] = bcd(t); sc_cdb[8] = n << 2; sc_cdb[9] = 0x80;
        if (go(0xC1, n << 2)) return 0;
        for (i = 0, p = cb; i < n; ++i, p += 4) {
            tc[t + i] = p[0] & 15; tm[t + i] = bin(p[1]); ts[t + i] = bin(p[2]); tf[t + i] = bin(p[3]);
        }
    }
    return 1;
}
static const u16 dsec[10] = {2,250,488,790,1021,1480,1777,2391,2960,4468};
/* table of contents. 0 = no disc */
u8 cd_toc(void)
{
    u8 i; u16 s;
    if (demo) {
        t0 = 1; t1 = 9;
        for (i = 0; i < 10; ++i) { tm[i + 1] = dsec[i] / 60; ts[i + 1] = dsec[i] % 60; tf[i + 1] = tc[i + 1] = 0; }
        mode = 3; trk = 5;
        return disc = 1;
    }
    disc = 0;
    if (!ndrv) return 0;
    if (go0(0)) { st = ST_STOP; return 0; }
    if (mode != 1) {
        if (toc2()) mode = 2;
        else if (mode == 2) return 0;
    }
    if (mode != 2) {
        if (!toc1()) return 0;
        mode = 1;
    }
    if (trk < t0 || trk > t1) trk = t0;
    /* the same disc as before: perhaps it was never out, so it does not start by itself */
    s = tsec(t1 + 1) * 4 + tf[t1 + 1] + t1;
    lost |= s == sig; sig = s;
    return disc = 1;
}

#pragma code-name (pop)
#pragma rodata-name (pop)

/* After a jump the drive needs a moment to get there. It is left alone for that
   long (wait): asked too early, some stop where the laser just is and play from
   there. Then it must say that it is at the new place (tgt, seconds). If it plays
   somewhere else, it is sent there again, each time in another way (way). */
static u16 off;                 /* it plays there, but names a place that far away */
static u8 k_;                   /* it was sent to the beginning of a title */
static u8 part;                 /* it was told to play only a part: go on at once */
u8 seek, lost, quiet; static u8 bad, back, way, sm_, ss_, sf_; static u16 seekt, tgt, sd, wait_, last, qd;
static u8 from1(void);
static u8 more(void);
/* the title at whose beginning it has to stop */
static u8 upto(void) { u8 e = trk + 1; if (!one) while (e <= t1 && !isdata(e)) ++e; return e; }
static u16 at_;
/* is it at the place where it was told to stop? at_ = where it is */
static u8 finish(void)
{
    u16 e = tsec(upto());
    at_ = am * 60U + as;
    if (qd > at_ && qd < e + 3) at_ = qd;       /* (where it says it has stopped) */
    return at_ + 4 >= e;
}
/* A running disc is never touched because of a doubtful answer: at a scratch or
   between two titles a drive may refuse the question or say "not playing" for a
   while, and the music goes on. Like GS/OS95 the player only watches a disc that
   plays. It has stopped when it says so for about eight seconds and its place does
   not move (at the end twice, in a program four times). The disc is out when the drive says "no medium" three times.
   lost = no sensible answer for a long time: nothing starts by itself then. */
/* what the drive is doing: st, trk, rm:rs, am:as. ended = it stopped by itself */
void cd_status(void)
{
    u8 was = st, x, t; u8 *p, *q; u16 d, w;
    if (!disc) return;
    if (demo) {
        if (st == ST_PLAY) {
            if (ticks - dm0 >= 60) { dm0 += 60; ++dmp; }
            d = tsec(trk + 1) - tsec(trk);
            if (dmp >= d) {
                if (one || trk == t1) { st = ST_STOP; dmp = 0; ended = 1; if (!one) trk = t0; }
                else { ++trk; dmp = 0; }
            }
        }
        rm = dmp / 60; rs = dmp % 60;
        d = tsec(trk) + dmp; am = d / 60; as = d % 60;
        return;
    }
    w = ticks - seekt;
    if (seek && w < wait_) return;
    if (stopped) {              /* motor off: only look whether the disc is still there */
        if (go0(0)) goto err;
        bad = 0;
        return;
    }
    cz();
    if (mode == 2) {
        sc_cdb[1] = 2; sc_cdb[2] = 0x40; sc_cdb[3] = 1; sc_cdb[8] = 16;
        if (go(0x42, 16)) goto err;
        x = cb[1] == 0x11 ? ST_PLAY : cb[1] == 0x12 ? ST_PAUSE : ST_STOP;
        t = cb[6]; p = cb + 9;                  /* place on the disc, then in the title */
        q = cb + 13;
    } else {
        sc_cdb[8] = 6;
        if (go(0xCC, 6)) goto err;
        x = (cb[0] == 0 || cb[0] == 2) ? ST_PLAY : cb[0] == 1 ? ST_PAUSE : ST_STOP;
        t = 0; p = q = cb + 3;                  /* stopped: only the place on the disc */
        cb[3] = bin(cb[3]); cb[4] = bin(cb[4]);
        if (x) {
            cz(); sc_cdb[8] = 9;
            if (go(0xC2, 9)) goto err;
            if (cb[1] == 0xAA) x = ST_STOP;
            for (t = 1; t < 9; ++t) cb[t] = bin(cb[t]);
            t = cb[1]; p = cb + 6; q = cb + 3;
        }
    }
    bad = 0;
    d = p[0] * 60U + p[1];
    if (lga != x || lgt != t || (seek && x)) { lga = x; lgt = t; lgo(0x42, x); if (x) lg3(t, p[0], p[1]); else lg3(cb[mode == 2], am, as); }
    if (seek) {
        if (!x && cb[mode == 2] == (mode == 2 ? 0x14 : 4)) ;    /* cannot be read there: more() */
        else if (x != st || d + 1 < tgt || d > tgt + 3 + w / 50) {
            if (!k_) {
                /* FF, REW, a click into the bar: the CR-8005 plays there at once, but its answers do
                   not fit. Sending it there again would only repeat the music */
                if (w < 180) return;
                if (x == ST_PAUSE && st == ST_PLAY) { cz(); sc_cdb[8] = 1; gon(0x4B); x = ST_PLAY; }
                if (x == ST_PLAY) off = tgt + w / 60 - d;
            } else {
                if (st == ST_PLAY && way < 5) {
                    if (sd == 0xFFFF) sd = d;
                    /* it plays on, but not there; or it does not play at all */
                    if (x == ST_PLAY ? d != sd && (d + 5 < tgt || (back && d > tgt)) && d - sd < 60 : w > (x ? 120 : 480)) {
                        ++way; from1();
                        return;
                    }
                }
                if (w < 600) return;
            }
        }
        seek = 0;
    }
    if (!x && was == ST_PLAY) {
        if (d != qd) { qd = d; quiet = 0; }
        if (++quiet < (finish() || part ? 2 : one ? 4 : 20)) return;
    }
    quiet = 0;
    st = x;
    if (x) {
        if (off && d - last > 3) {
            d += off;
            if (trk < t1 && d >= tsec(trk + 1)) ++trk;
            w = d - tsec(trk); q[0] = w / 60; q[1] = w % 60;
        } else {
            off = 0;
            if (t >= t0 && t <= t1) trk = t;
        }
        last = d; am = d / 60; as = d % 60; rm = q[0]; rs = q[1];
    } else {
        rm = rs = 0;
        if (was == ST_PLAY && !more()) { ended = 1; if (!one) trk = t0; }
    }
    return;
err:
    x = sense[12];
    lost = cd_err != 1 || (x != 0x3A && x != 0xB0);
    if (++bad < (lost ? 100 : 3)) return;
    disc = bad = seek = 0; st = ST_STOP; rm = rs = 0;
}

/* from m:s:f on; to the end of title trk (one) or to the next data title or the end */
static u32 a_, b_;
#ifdef GS
#pragma code-name (push, "LC")          /* (there is room) */
#endif
static void lba(void) { u8 *p = (u8 *)&a_; cz(); sc_cdb[2] = p[3]; sc_cdb[3] = p[2]; sc_cdb[4] = p[1]; sc_cdb[5] = p[0]; }
static u8 from1(void)
{
    u8 e = upto(), r;
    seek = 1; seekt = ticks; sd = 0xFFFF; wait_ = way < 3 ? 60 << way : way < 6 ? 240 : 60;
    part = 0; off = 0;
    k_ = sf_ == tf[trk] && tgt == tsec(trk);
    if (stopped) { spin(); stopped = 0; }
    if (mode == 2) {
        a_ = tgt * 75UL + sf_ - 150;
        if (way < 6) {
            if (way) go0(0);
            if (st == ST_PLAY || way) go0(0x4B);
        }                       /* PAUSE: not out of the running play */
        if (way == 3 || way == 5) {                             /* SEEK ends a play, too */
            lba();
            gon(0x2B);
        }
        if (way == 4) { go0(0x1B); spin(); }
        if (!plm && !(way == 2 && k_)) {             /* PLAY AUDIO MSF */
            cz();
            sc_cdb[3] = sm_; sc_cdb[4] = ss_; sc_cdb[5] = sf_;
            sc_cdb[6] = tm[e]; sc_cdb[7] = ts[e]; sc_cdb[8] = tf[e];
            r = gon(0x47);
            if (r != 1 || (sense[12] && sense[12] != 0x20 && sense[12] != 0x24)) goto done;
            plm = 1;
        }
        /* The CR-8004 of the AppleCD 300 refuses that. From the beginning of a title:
           PLAY AUDIO TRACK/INDEX, as GS/OS95 does */
        if (k_) {
            cz();
            sc_cdb[4] = trk; sc_cdb[5] = 1; sc_cdb[7] = e - 1; sc_cdb[8] = 99;
            r = gon(0x48);
            if (r != 1) goto done;
        }
        /* from anywhere else: PLAY AUDIO with block numbers, 12 bytes, or 10. With the short one
           that drive plays 16384 blocks (218 s) and no more, so only to the end of the title */
        if (plm == 1) {
            b_ = tfrm(e) - 150 - a_;
            lba();
            sc_cdb[7] = (u8)(b_ >> 16); sc_cdb[8] = (u16)b_ >> 8; sc_cdb[9] = (u8)b_;
            r = gon(0xA5);
            if (r != 1) goto done;
            plm = 2;
        }
        b_ = tfrm(trk + 1) - 150 - a_;
        if (b_ > 16383) b_ = 16383;
        lba();
        sc_cdb[7] = (u16)b_ >> 8; sc_cdb[8] = (u8)b_;
        r = gon(0x45);
        part = 1;
    } else {
        if (way > 1 && way < 6) go0(0xCB);                     /* STOP at once */
        cz();                   /* where to stop, then search and play, stereo */
        sc_cdb[5] = bcd(tm[e]); sc_cdb[6] = bcd(ts[e]); sc_cdb[7] = bcd(tf[e]); sc_cdb[9] = 0x40;
        gon(0xCB);
        cz();
        sc_cdb[1] = 0x19;
        sc_cdb[5] = bcd(sm_); sc_cdb[6] = bcd(ss_); sc_cdb[7] = bcd(sf_); sc_cdb[9] = 0x40;
        r = gon(0xC8);
    }
done:
    seekt = ticks;
    return !r;
}
#ifdef GS
#pragma code-name (pop)
#endif
void peek(void);
static u8 __fastcall__ from(u8 m, u8 s, u8 f)
{
    u8 k, w;
    sm_ = m; ss_ = s; sf_ = f; tgt = m * 60U + s; way = 0;
    back = last > tgt;
    if (st != ST_PLAY) way = 6;                 /* started, not jumped: no second thoughts */
    for (k = 0; k < 8; ++k) {
        if (from1()) {
            st = ST_PLAY; ended = bad = quiet = 0;
            return 1;
        }
        /* refused, or no answer because it is still busy: once more in a moment,
           but not without a disc or beyond its end */
        if (cd_err == 1 && (sense[12] == 0x3A || sense[12] == 0xB0 || sense[12] == 0x21)) break;
        if (cd_err == 1 && (sense[2] & 15) != 2 && way < 5) ++way;
        for (w = 0; w < 25; ++w) { vblwait(); peek(); }
    }
    seek = 0;
    return 0;
}
u8 __fastcall__ cd_play(u8 t, u8 single)
{
    if (!disc) return 0;
    if (!single) while (t <= t1 && isdata(t)) ++t;
    if (t < t0 || t > t1 || isdata(t)) return 0;
    trk = t; one = single; rm = rs = 0;
    if (demo) { st = ST_PLAY; dm0 = ticks; dmp = 0; ended = 0; return 1; }
    am = tm[t]; as = ts[t];
    return from(tm[t], ts[t], tf[t]);
}
void cd_pause(void)
{
    u8 on = st == ST_PLAY;
    if (!st) return;
    if (!demo) {
        cz();
        if (mode == 2) { sc_cdb[8] = !on; if (gon(0x4B)) return; }
        else { sc_cdb[1] = on ? 0x10 : 0; if (gon(0xCA)) return; }
    }
    dm0 = ticks;
    st = on ? ST_PAUSE : ST_PLAY;
}
void cd_stop(void)
{
    if (!disc) return;
    if (!demo) {
        if (mode == 2) { go0(0x1B); stopped = 1; }
        else go0(0xCB);
    }
    dmp = 0;
    st = ST_STOP; ended = seek = 0; rm = rs = 0;
}
static u16 jto;                 /* place in the title for cd_goto */
void __fastcall__ cd_goto(u16 s) { jto = s; cd_jump(127); }
/* seconds forward or back, not beyond the title */
void __fastcall__ cd_jump(signed char n)
{
    u16 p, a, e; u8 paused = st == ST_PAUSE;
    if (!st) return;
    a = tsec(trk); e = tsec(trk + 1);
    p = am * 60U + as;
    if (n == 127) { p = a + jto; n = 0; }
    if (p < a) p = a;
    if (n < 0) p = p - a > (u8)-n ? p + n : a;
    else {
        p += n;
        if (p + 2 >= e) {
            if (n && !one && trk < t1 && !isdata(trk + 1)) { ++trk; a = e; if (p < a) p = a; }
            else p = e > a + 3 ? e - 3 : a;
        }
    }
    rm = (p - a) / 60; rs = (p - a) % 60;
    if (demo) { dmp = p - a; dm0 = ticks; return; }
    am = p / 60; as = p % 60;
    if (p == a) from(tm[trk], ts[trk], tf[trk]); else from(am, as, 0);
    if (paused && st == ST_PLAY) cd_pause();
}
/* The drive stopped by itself, but not at the end: some stop between two titles
   (a setting of theirs), or it was a scratch. Go on; 0 = it was the end, or it
   does not get over that place */
static u8 more(void)
{
    static u16 lres; static u8 nres;
    u16 p;
    if (finish()) return 0;
    p = at_;
    if (p - lres > 12) nres = 0; else if (++nres > 5) { nres = 0; return 0; }
    lres = p;
    if (p + 4 >= tsec(trk + 1)) return cd_play(trk + 1, 0);
    p += nres * 2 + 1;
    return from(p / 60, p % 60, 0);
}
