/* CD//gs - ADB mouse, read directly as GS/OS95 does (part of main.c) */
#define IO(a) (*(volatile u8 *)(a))
static u8 mlast, click, jok, jrep, jb, kq; static u16 mt, jt;
static signed int mdx, mdy;
void tphide(void) { phide(); }
/* buttons and keys, also while something is drawn or the drive is busy */
void peek(void)
{
    u8 a, b, n = 6;
    while (n-- && IO(0xC027) & 0x80) {
        if (IO(0xC027) & 2) { a = IO(0xC024); continue; }   /* out of step: this is Y */
        a = IO(0xC024); b = IO(0xC024);
        ms_page = 1;
        if (!(b & 0x80)) { if (!mlast && click < 9) ++click; mlast = 1; } else mlast = 0;
        a &= 127; mdx += a & 64 ? (int)a - 128 : a;
        b &= 127; mdy += b & 64 ? (int)b - 128 : b;
    }
    if (jok && IO(0xC061) & 0x80) jb = 1;
    b = IO(0xC000);
    if (!kq && b & 0x80 && b != 0x9B) kq = key();
}
static void mouse(void)
{
    int x, y;
    peek();
    if (!ms_page) return;
    if (scr == 2) return;
    if (mdx | mdy) {
        x = (int)px + mdx; y = (int)py + mdy; mdx = mdy = 0;
        if (x < 0) x = 0; else if (x > 319) x = 319;
        if (y < 0) y = 0; else if (y > 199) y = 199;
        if (x != px || y != py) { phide(); px = x; py = y; }
    }
    pshow();
}
