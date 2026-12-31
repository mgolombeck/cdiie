/* CD//e - shared declarations */
#ifndef CD2E_H
#define CD2E_H
typedef unsigned char u8;
typedef unsigned int u16;
typedef unsigned long u32;

/* gfx.s */
extern u8 tx_cell, tx_sh, tx_dbl, tx_inv, bl_col, bl_y, bl_n;
extern u8 ln_buf[80], ln_y0, ln_y1, ln_c0, ln_c1;
extern u16 am_src, am_dst, am_n;
#ifdef GS
extern u8 nl[216];
#else
extern u8 nl[98];
#endif
extern u8 fwid[160], lz_first, lz_stk[256], qr, qg, qb;
extern u16 lz_cur, lz_clr;
void gfx_on(void); void gfx_off(void); void scr_clear(void);
void tx_clear(void); void __fastcall__ tx_put(u8 c); void tx_blit(void);
void ln_put(void); void ln_eor(void);
void __fastcall__ disc_blit(u8 f);
void aux_put(void); void aux_get(void);
void __fastcall__ stash(u8 dir);
void pr_begin(void); void __fastcall__ pr_row(u8 r);
void __fastcall__ dith_row(u8 y);
u8 rgbq(void);
void __fastcall__ lz_put(u16 code);
u8 __fastcall__ lz_walk(u8 top);

/* sys.s */
extern u16 ticks, mli_pb, sp_disp, sp_list, sp_cnt, ac_buf, ac_max, w_ptr, w_n;
extern u8 mli_cmd, io_slot, io_reg, sp_cmd, ac_slot;
void tick(void); void vblwait(void); u8 mli(void); u8 key(void);
u8 __fastcall__ io_rd(u8 r); void __fastcall__ io_wr(u8 v);
u8 sp_call(void); u16 ac_rx(void);
void w_blk_in(void); void w_blk_out(void);
u8 ram_off(void); void ram_on(void); void quit(void); void stackinit(void);

extern u8 ms_page, ms_a, jx, jy, pvis, py; extern u16 px;
void __fastcall__ ms_call(u8 entry); void jread(void); void pshow(void); void phide(void);

/* scsi.s */
extern u8 sc_slot, sc_id, sc_own, sc_hs, sc_cdb[12], sc_len, sc_stat;
extern u16 sc_buf, sc_max, sc_cnt;
u8 __fastcall__ scsi_probe(u8 slot16); u8 scsi_cmd(void); void scsi_bus_reset(void);

/* settings, file CD.CONF */
struct conf {
    u8 magic[4];
    u8 net;                 /* 0 auto, 1 Uthernet II, 2 CoGS, 3 FujiNet, 4 modem, 5 off */
    u8 mslot, mbaud;        /* modem: slot 0 = search; 0 9600, 1 19200, 2 38400?, see net.c */
    u8 autonet, autoplay, art;
    u8 mac[6];
    char server[40];
    char mail[40];
    u8 scsi;                /* slot of another card with a 5380 (CMS ...), 0 none */
};
extern struct conf cf;

/* disc and player (cd.c) */
#define ST_STOP 0
#define ST_PLAY 1
#define ST_PAUSE 2
#define NTMAX 100
extern u8 tm[NTMAX+1], ts[NTMAX+1], tf[NTMAX+1], tc[NTMAX+1];
extern u8 t0, t1, trk, st, disc, ended, mode, ndrv, drv;
extern u8 rm, rs;           /* time in the track */
extern u8 am, as;           /* place on the disc */
extern char dname[41];
extern u8 cd_err, sense[18];
u8 cd_scan(void); void cd_select(u8 d);
extern u8 seek, lost, quiet;
u8 cd_toc(void); void cd_status(void);
u8 __fastcall__ cd_play(u8 t, u8 single);
void cd_pause(void); void cd_stop(void); void cd_eject(void);
void __fastcall__ cd_jump(signed char seconds);
void __fastcall__ cd_goto(u16 seconds);
u8 __fastcall__ isdata(u8 t);
u16 __fastcall__ tsec(u8 t);
u32 __fastcall__ tfrm(u8 t);
extern u8 demo, one;
#ifdef GS
#define LGN 18
#else
#define LGN 13
#endif
extern u8 lgop[LGN], lgr[LGN], lgx[LGN], lgy[LGN], lgz[LGN], lgp; extern u16 lgti[LGN];
void __fastcall__ lgo(u8 op, u8 r); void __fastcall__ lg3(u8 a, u8 b, u8 c);

/* network (net.c) */
extern u8 nb[512];
extern u16 nn, np;
extern u8 nerr, ncard, nabort;
#define NE_CARD 1
#define NE_LINK 2
#define NE_DNS 3
#define NE_CONN 4
#define NE_TIME 5
#define NE_ABRT 6
#define NE_DHCP 7
#define NE_SRV 8                /* a server answered, but not as it should */
u8 net_start(void);
u8 __fastcall__ net_open(const char *host);
void __fastcall__ hc(u8 c); void __fastcall__ hs(const char *s);
void hflush(void);
int gb(void);
void net_close(void);
extern u8 ipa[16];

/* titles, cover (info.c) */
/* the names share one room: up to 51 titles with 60 letters each, more titles with 30 each */
#define TROOM 3111
extern char titles[TROOM];
extern u8 tl;                    /* bytes for a name */
char *__fastcall__ tit(u8 t);     /* name of the title t0..t1 (sys.s) */
extern char artist[41], album[41], genre[24];
extern u8 have, haveart, printed;
extern u8 discid[4];
void info_newdisc(void);
u8 info_load(void);
u8 info_lookup(void);
u8 art_load(void);
u8 art_fetch(void);
void cv_find(void);
extern char cvurl[112];
void art_print(void);
void art_big(void);
u8 frames_load(void);

/* files (main.c) */
extern char path[40];
u8 fopen_r(void); u8 fopen_w(u16 size); u16 __fastcall__ fread_(void *b, u16 n);
u8 __fastcall__ fwrite_(void *b, u16 n); void fclose_(void);

/* user interface (main.c) */
void __fastcall__ ov(u8 n);
void idle(void);
void __fastcall__ msg(const char *s);
#endif
