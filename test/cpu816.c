// 65816 + memory of an Apple IIgs for the tests (16 MB, language card of bank 0, I/O by callbacks)
#include <stdint.h>
#include <string.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64;
u8 ram[256][65536], lc[2][2][4096], rom[65536], slotrom[2048];
u16 rA,rX,rY,rS,rD; u8 DB,PB,P,E=1; u16 PC; u64 cyc; int stop_; u8 sw[64];
u8 A,X,Y,S;  // copies for the test bench (emulation mode)
u8 keyb; int prew; u64 badw; u32 badpc; u8 c029=1,c034=6,c035=8,c036=0x80,c02d=0xFE;
typedef int (*iocb)(int,int); iocb io_cb; typedef int (*trapcb)(int); trapcb trap_cb; iocb gs_cb;
u8 traps[65536]; int joy[2]={99999,99999},btn[2]; u64 jt0,wild;
u8 owned[256]; int acc=1; static int slw,afr;   // acc: accelerator, slw: cycles at the speed of the slots
static u8 iord(u16 a){
  switch(a){
  case 0xC000: return keyb; case 0xC010: keyb&=127; return 0;
  case 0xC019: return (cyc%46667)>=34200?0x80:0;
  case 0xC029: return c029; case 0xC034: return c034; case 0xC035: return c035; case 0xC036: return c036; case 0xC02D: return c02d;
  case 0xC070: jt0=cyc; return 0;
  case 0xC064: case 0xC065: return (cyc-jt0)*10/28<(u64)joy[a&1]?0x80:0;
  case 0xC061: case 0xC062: return btn[a-0xC061]?0x80:0;
  case 0xC024: case 0xC027: case 0xC038: case 0xC039: case 0xC03A: case 0xC03B: case 0xC03C: case 0xC03D: case 0xC03E: case 0xC03F: return gs_cb(a,-1);
  }
  if(a>=0xC080&&a<0xC090){ int n=a&15; sw[6]=!(n&8); int r=n&3; sw[4]=(r==0||r==3); if(n&1){ if(prew) sw[5]=1; prew=1; } else { sw[5]=0; prew=0; } return 0; }
  if(a>=0xC090&&a<0xC100) return io_cb?io_cb(a,-1):0xFF;
  return 0;
}
static void iowr(u16 a,u8 v){
  switch(a){ case 0xC010: keyb&=127; return; case 0xC029: c029=v; return; case 0xC034: c034=v; return; case 0xC035: c035=v; return; case 0xC036: c036=v; return;
   case 0xC038: case 0xC039: case 0xC03A: case 0xC03B: case 0xC03C: case 0xC03D: case 0xC03E: case 0xC03F: gs_cb(a,v); return; }
  if(a<0xC010){ int n=(a>>1)&7,b=a&1; if(n<5) sw[n==4?3:n]=b; return; }
  if(a>=0xC080&&a<0xC090){ prew=0; int n=a&15; sw[6]=!(n&8); int r=n&3; sw[4]=(r==0||r==3); if(!(n&1)) sw[5]=0; return; }
  if(a>=0xC090&&a<0xC100){ if(io_cb) io_cb(a,v); return; }
  iord(a);
}
// $C029 bit 6 off: $E1/2000-9FFF is not in order, even and odd bytes are 16 KB apart. ram[] holds what the screen shows
static u16 lin(u16 o){ if(c029&0x40||o<0x2000||o>0x9FFF) return o; o-=0x2000; return 0x2000+(o<0x4000?o*2:(o-0x4000)*2+1); }
u8 rd(u32 a){ u8 b=a>>16; u16 o=a; if(b==0xE1) o=lin(o);
  if(b==0||b==0xE0){ if((o&0xF000)==0xC000){ if(o<0xC100){if(c036&0x80){cyc+=2;slw+=3;}return iord(o);} if(b==0){ if(o<0xC800) return slotrom[o-0xC000]; return 0xFF; } }
    if(b==0&&o>=0xD000){ if(!sw[4]) return rom[o]; if(o<0xE000) return lc[0][sw[6]][o-0xD000]; } }
  if(b>=0xE0) cyc+=2;
  return ram[b][o]; }
void wr(u32 a,u8 v){ u8 b=a>>16; u16 o=a; if(b==0xE1) o=lin(o);
  if(b==0||b==0xE0){ if((o&0xF000)==0xC000){ if(o<0xC100){if(c036&0x80){cyc+=2;slw+=3;}iowr(o,v);} return; }
    if(b==0&&o>=0xD000){ if(!sw[5]){badw++;badpc=PC;return;} if(o<0xE000){lc[0][sw[6]][o-0xD000]=v;return;} } }
  else if(b!=0xE1&&!owned[b]){ wild++; badpc=PB<<16|PC; }
  if(b>=0xE0) cyc+=2;
  ram[b][o]=v; }
#define M8 (E||P&0x20)
#define X8 (E||P&0x10)
#define F(b,c) (P=(P&~(b))|((c)?(b):0))
static void nz(u16 v,int e8){ if(e8){ F(0x80,v&0x80); F(2,!(v&0xFF)); } else { F(0x80,v&0x8000); F(2,!v); } }
static u8 f(){ return rd(PB<<16|PC++); } static u16 f2(){ u16 l=f(); return l|f()<<8; }
static void push(u8 v){ ram[0][rS]=v; rS--; if(E) rS=0x100|(rS&255); } static u8 pop(){ rS++; if(E) rS=0x100|(rS&255); return ram[0][rS]; }
static void push2(u16 v){ push(v>>8); push(v); } static u16 pop2(){ u16 l=pop(); return l|pop()<<8; }
static u16 rm(u32 a,int e8){ return e8?rd(a):rd(a)|rd((a&0xFFFFFF)+1)<<8; } static void wm(u32 a,u16 v,int e8){ wr(a,v); if(!e8) wr(a+1,v>>8); }
static u32 dp(u8 o,u16 i){ if(E&&!(rD&255)) return rD|((o+i)&255); return (u16)(rD+o+i); }
static u16 r0(u32 a){ return rd(a&0xFFFF)|rd((a+1)&0xFFFF)<<8; }
static u16 r0z(u8 o,u16 i){ return rd(dp(o,i))|rd(dp(o+1,i))<<8; }
static void fixx(){ if(X8){rX&=255;rY&=255;} if(E){P|=0x30;rS=0x100|(rS&255);} }
static void adc(u16 v){ if(M8){ v&=255; u16 a=rA&255; int r=a+v+(P&1); if(P&8){ int l=(a&15)+(v&15)+(P&1); if(l>9)l+=6; r=(a&0xF0)+(v&0xF0)+(l>15?16:0)+(l&15); if(r>0x9F)r+=0x60; } F(1,r>255); F(0x40,~(a^v)&(a^r)&0x80); rA=(rA&0xFF00)|(r&255); nz(rA,1); }
  else { int r=rA+v+(P&1); F(1,r>65535); F(0x40,~(rA^v)&(rA^r)&0x8000); rA=r; nz(rA,0);} }
static void cmp(u16 r,u16 v,int e8){ if(e8){r&=255;v&=255;} F(1,r>=v); nz(r-v,e8); }
static void lda(u16 v){ if(M8) rA=(rA&0xFF00)|(v&255); else rA=v; nz(rA,M8); }
static void br(int c){ int8_t d=f(); if(c){PC+=d;cyc++;} }
static u16 rmw(int k,u16 v,int e8){ int t=e8?0x80:0x8000,c=P&1; switch(k){case 0:F(1,v&t);v<<=1;break;case 1:F(1,v&t);v=v<<1|c;break;case 2:F(1,v&1);v=(e8?v&255:v)>>1;break;case 3:F(1,v&1);v=(e8?v&255:v)>>1|(c?t:0);break;case 6:v--;break;case 7:v++;} if(e8)v&=255; nz(v,e8); return v; }
int run(u64 until){
 stop_=0;
 #define DBA(x) ((u32)DB<<16|(u16)(x))
 u64 cl=cyc;
 while(cyc<until&&!stop_){
  if(!(c036&0x80)) cyc+=(cyc-cl)*18/10; if(acc>1&&cyc>cl){ int d=(int)(cyc-cl)-slw; if(d<0)d=0; d+=afr; cyc=cl+slw+d/acc; afr=d%acc; } slw=0; cl=cyc;      // 1 MHz
  if(traps[PC]&&(PB==0||PB==0xE1)&&!(PB==0xE1&&PC)){ A=rA;X=rX;Y=rY;S=rS; if(PB==0&&!E) return -3; u8 pb0=PB; int r=trap_cb(PB<<16|PC); if(pb0==0){ rA=(rA&0xFF00)|A; rX=X; rY=Y; rS=0x100|S; if(r==1){PC=pop2()+1;} else if(r<0) return -2; if(r==1||r==2) continue; } else { if(r<0) return -2; continue; } }
  u16 pc0=PC; u8 o=f(); u16 v; u32 a; cyc+=3; int m8=M8,x8=X8;
  int g=-1;
  if((o&3)==1||(o&0x1F)==0x12||((o&3)==3&&(o&0x1F)!=0x0B&&(o&0x1F)!=0x1B)){
    if(o==0x89){ v=m8?f():f2(); F(2,!((rA&v)&(m8?255:65535))); continue; }
    g=o>>5; int im=0; cyc+=m8?1:2;
    switch(o&0x1F){
    case 0x01:a=DBA(r0z(f(),rX));cyc+=2;break; case 0x03:a=(u16)(rS+f());break; case 0x05:a=dp(f(),0);break;
    case 0x07:{u8 z=f();a=r0z(z,0)|rd((u16)(rD+z+2))<<16;cyc+=3;}break; case 0x09:im=1;break; case 0x0D:a=DBA(f2());break; case 0x0F:a=f2();a|=f()<<16;break;
    case 0x11:a=((u32)DB<<16)+r0z(f(),0)+rY;cyc+=2;break; case 0x12:a=DBA(r0z(f(),0));cyc+=2;break; case 0x13:a=((u32)DB<<16)+r0((u16)(rS+f()))+rY;break;
    case 0x15:a=dp(f(),rX);break; case 0x17:{u8 z=f();a=(r0z(z,0)|rd((u16)(rD+z+2))<<16)+rY;cyc+=3;}break; case 0x19:a=((u32)DB<<16)+f2()+rY;break;
    case 0x1D:a=((u32)DB<<16)+f2()+rX;break; default:a=f2();a|=f()<<16;a+=rX; }
    a&=0xFFFFFF;
    if(g==4){ if(im){PC=pc0;return -1;} wm(a,rA,m8); continue; }
    v=im?(m8?f():f2()):rm(a,m8);
    switch(g){case 0:lda(rA|v);break;case 1:lda(m8?rA&v&255:rA&v);break;case 2:lda(rA^v);break;case 3:adc(v);break;case 5:lda(v);break;case 6:cmp(rA,v,m8);break;case 7:if(P&8)return -1;adc(~v);}
    continue; }
  if((o&7)==6&&(o&0xC0)!=0x80){ int k=o>>5; switch((o>>3)&3){case 0:a=dp(f(),0);break;case 1:a=DBA(f2());break;case 2:a=dp(f(),rX);break;default:a=((u32)DB<<16)+f2()+rX;} cyc+=3; wm(a,rmw(k,rm(a,m8),m8),m8); continue; }
  #define RB(r,e) (e)
  switch(o){
  case 0x10:br(!(P&0x80));break;case 0x30:br(P&0x80);break;case 0x50:br(!(P&0x40));break;case 0x70:br(P&0x40);break;case 0x90:br(!(P&1));break;case 0xB0:br(P&1);break;case 0xD0:br(!(P&2));break;case 0xF0:br(P&2);break;case 0x80:br(1);break;
  case 0x82:v=f2();PC+=v;break;
  case 0x20:v=f2();push2(PC-1);PC=v;cyc+=3;break;case 0x60:PC=pop2()+1;cyc+=3;break;
  case 0x22:v=f2();{u8 b=f();push(PB);push2(PC-1);PB=b;PC=v;}cyc+=5;break;case 0x6B:PC=pop2()+1;PB=pop();cyc+=3;break;
  case 0x4C:PC=f2();break;case 0x5C:v=f2();PB=f();PC=v;break;case 0x6C:PC=r0(f2());break;case 0x7C:a=(u16)(f2()+rX);PC=rd(PB<<16|a)|rd(PB<<16|(u16)(a+1))<<8;break;case 0xFC:v=f2();push2(PC-1);a=(u16)(v+rX);PC=rd(PB<<16|a)|rd(PB<<16|(u16)(a+1))<<8;break;case 0xDC:a=f2();PC=r0(a);PB=rd((u16)(a+2));break;
  case 0x08:push(E?P|0x30:P);break;case 0x28:P=pop();if(E)P|=0x30;fixx();break;
  case 0x48:if(m8)push(rA);else push2(rA);break;case 0x68:lda(m8?pop():pop2());break;
  case 0xDA:if(x8)push(rX);else push2(rX);break;case 0xFA:rX=x8?pop():pop2();nz(rX,x8);break;case 0x5A:if(x8)push(rY);else push2(rY);break;case 0x7A:rY=x8?pop():pop2();nz(rY,x8);break;
  case 0x8B:push(DB);break;case 0xAB:DB=pop();nz(DB,1);break;case 0x4B:push(PB);break;case 0x0B:push2(rD);break;case 0x2B:rD=pop2();nz(rD,0);break;
  case 0xF4:push2(f2());break;case 0xD4:push2(r0(dp(f(),0)));break;case 0x62:v=f2();push2(PC+v);break;
  case 0x18:P&=~1;break;case 0x38:P|=1;break;case 0x58:P&=~4;break;case 0x78:P|=4;break;case 0xB8:P&=~0x40;break;case 0xD8:P&=~8;break;case 0xF8:P|=8;break;
  case 0xC2:P&=~f();fixx();break;case 0xE2:P|=f();fixx();break;case 0xFB:{int c=P&1;F(1,E);E=c;fixx();}break;case 0xEB:rA=rA>>8|rA<<8;nz(rA,1);break;
  case 0xAA:rX=x8?rA&255:rA;nz(rX,x8);break;case 0x8A:lda(rX);break;case 0xA8:rY=x8?rA&255:rA;nz(rY,x8);break;case 0x98:lda(rY);break;case 0x9B:rY=rX;nz(rY,x8);break;case 0xBB:rX=rY;nz(rX,x8);break;
  case 0xBA:rX=x8?rS&255:rS;nz(rX,x8);break;case 0x9A:rS=E?0x100|(rX&255):rX;break;case 0x5B:rD=rA;nz(rD,0);break;case 0x7B:rA=rD;nz(rA,0);break;case 0x1B:rS=rA;fixx();break;case 0x3B:rA=rS;nz(rA,0);break;
  case 0xE8:rX++;if(x8)rX&=255;nz(rX,x8);break;case 0xC8:rY++;if(x8)rY&=255;nz(rY,x8);break;case 0xCA:rX--;if(x8)rX&=255;nz(rX,x8);break;case 0x88:rY--;if(x8)rY&=255;nz(rY,x8);break;
  case 0x1A:lda(rA+1);break;case 0x3A:lda(rA-1);break;
  case 0x0A:case 0x2A:case 0x4A:case 0x6A:{u16 r=rmw(o>>5,rA,m8);rA=m8?(rA&0xFF00)|r:r;}break;
  #define LDR(r,x) r=(x);nz(r,x8)
  case 0xA2:LDR(rX,x8?f():f2());break;case 0xA6:LDR(rX,rm(dp(f(),0),x8));break;case 0xB6:LDR(rX,rm(dp(f(),rY),x8));break;case 0xAE:LDR(rX,rm(DBA(f2()),x8));break;case 0xBE:LDR(rX,rm(((u32)DB<<16)+f2()+rY,x8));break;
  case 0xA0:LDR(rY,x8?f():f2());break;case 0xA4:LDR(rY,rm(dp(f(),0),x8));break;case 0xB4:LDR(rY,rm(dp(f(),rX),x8));break;case 0xAC:LDR(rY,rm(DBA(f2()),x8));break;case 0xBC:LDR(rY,rm(((u32)DB<<16)+f2()+rX,x8));break;
  case 0x86:wm(dp(f(),0),rX,x8);break;case 0x96:wm(dp(f(),rY),rX,x8);break;case 0x8E:wm(DBA(f2()),rX,x8);break;case 0x84:wm(dp(f(),0),rY,x8);break;case 0x94:wm(dp(f(),rX),rY,x8);break;case 0x8C:wm(DBA(f2()),rY,x8);break;
  case 0x64:wm(dp(f(),0),0,m8);break;case 0x74:wm(dp(f(),rX),0,m8);break;case 0x9C:wm(DBA(f2()),0,m8);break;case 0x9E:wm(((u32)DB<<16)+f2()+rX,0,m8);break;
  case 0xE0:cmp(rX,x8?f():f2(),x8);break;case 0xE4:cmp(rX,rm(dp(f(),0),x8),x8);break;case 0xEC:cmp(rX,rm(DBA(f2()),x8),x8);break;
  case 0xC0:cmp(rY,x8?f():f2(),x8);break;case 0xC4:cmp(rY,rm(dp(f(),0),x8),x8);break;case 0xCC:cmp(rY,rm(DBA(f2()),x8),x8);break;
  case 0x24:v=rm(dp(f(),0),m8);goto bit;case 0x34:v=rm(dp(f(),rX),m8);goto bit;case 0x2C:v=rm(DBA(f2()),m8);goto bit;case 0x3C:v=rm(((u32)DB<<16)+f2()+rX,m8);
   bit:F(0x80,v&(m8?0x80:0x8000));F(0x40,v&(m8?0x40:0x4000));F(2,!((rA&v)&(m8?255:65535)));break;
  case 0x04:a=dp(f(),0);goto tsb;case 0x0C:a=DBA(f2());tsb:v=rm(a,m8);F(2,!((rA&v)&(m8?255:65535)));wm(a,v|rA,m8);break;
  case 0x14:a=dp(f(),0);goto trb;case 0x1C:a=DBA(f2());trb:v=rm(a,m8);F(2,!((rA&v)&(m8?255:65535)));wm(a,v&~rA,m8);break;
  case 0x54:case 0x44:{u8 d=f(),s=f();int k=o==0x54?1:-1;DB=d; do{ wr(d<<16|rY,rd(s<<16|rX)); rX+=k;rY+=k; if(X8){rX&=255;rY&=255;} cyc+=7; }while(rA--); }break;
  case 0xEA:break; case 0x42:f();break;
  default: PC=pc0; return -1;
  }
 }
 A=rA;X=rX;Y=rY;S=rS;
 return 0;
}
void put_regs(void){ rA=A;rX=X;rY=Y;rS=0x100|S; }
