/* CD//gs - gsgfx.s */
extern u8 bnk[3], am_bk, rc_sb, tx_y, tx_font, tx_col, tx_h, cl_c, cl_l, cl_inv, fl_y0, fl_y1;
extern u16 rc_src, rc_ss, rc_dst, rc_w, rc_h, tx_x, tx_w, tx_p, tx_off;
extern u8 gr[256], gg[256], gb_[256], pr[16], pg_[16], pb[16];
u8 gs_mem(void); void gs_free(void);
void rect(void); void scr_restore(void);
u8 __fastcall__ gwid(u8 c); void __fastcall__ cell(u8 c); void __fastcall__ fill(u8 v);
void __fastcall__ pal_put(u8 n); void __fastcall__ scb_set(u8 v);
void __fastcall__ qmap(u8 colour); void remap(void);
extern u16 dpal[16], cpal[16], dapal[16];
extern u8 ac_scc;
void __fastcall__ scc_init(u8 baud); void __fastcall__ scc_put(u8 c); void scc_rts(void);
