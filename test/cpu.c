// 65C02 + Speicher des Apple IIe (128 KB) fuer die Tests. Ein-/Ausgabe der Karten ueber Rueckrufe.
#include <stdint.h>
#include <string.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint64_t u64;
u8 ram[2][65536], lc[2][2][4096], rom[65536], slotrom[2048];
u8 A,X,Y,S,P; u16 PC; u64 cyc; int stop_; u8 sw[64]; // 0 80store 1 ramrd 2 ramwrt 3 altzp 4 lcread 5 lcwrite 6 lcbank2 7 page2 8 hires 9 text
u8 keyb; int prew; u64 badw; u16 badpc;
typedef int (*iocb)(int addr,int val); iocb io_cb; typedef int (*trapcb)(int pc); trapcb trap_cb;
u8 traps[65536];
int joy[2]={99999,99999}, btn[2]; u64 jt0;
static u8 iord(u16 a){
  switch(a){
  case 0xC000: return keyb;
  case 0xC010: keyb&=127; return 0;
  case 0xC019: return (cyc%17030)<12480?0x80:0;     // IIe: Bit 7 = 0 waehrend der Bildluecke
  case 0xC070: jt0=cyc; return 0;
  case 0xC064: case 0xC065: return cyc-jt0<(u64)joy[a&1]?0x80:0;
  case 0xC061: case 0xC062: return btn[a-0xC061]?0x80:0;
  case 0xC054: sw[7]=0; return 0; case 0xC055: sw[7]=1; return 0;
  case 0xC056: sw[8]=0; return 0; case 0xC057: sw[8]=1; return 0;
  case 0xC050: sw[9]=0; return 0; case 0xC051: sw[9]=1; return 0;
  }
  if(a>=0xC080&&a<0xC090){ int n=a&15; sw[6]=!(n&8); int r=n&3; sw[4]=(r==0||r==3);
     if(n&1){ if(prew) sw[5]=1; prew=1; } else { sw[5]=0; prew=0; } return 0; }
  if(a>=0xC090&&a<0xC100) return io_cb?io_cb(a,-1):0xFF;
  return 0;
}
static void iowr(u16 a,u8 v){
  if(a<0xC010){ int n=(a>>1)&7,b=a&1; if(n==0)sw[0]=b; else if(n==1)sw[1]=b; else if(n==2)sw[2]=b; else if(n==4)sw[3]=b; else if(n==6)sw[10]=b; return; }
  if(a==0xC010){keyb&=127;return;}
  if(a>=0xC080&&a<0xC090){ prew=0; int n=a&15; sw[6]=!(n&8); int r=n&3; sw[4]=(r==0||r==3); if(!(n&1)) sw[5]=0; return; }
  if(a>=0xC090&&a<0xC100){ if(io_cb) io_cb(a,v); return; }
  iord(a);
}
static u8* mp(u16 a,int w){
  if(a<0x200) return &ram[sw[3]][a];
  if(a<0xC000){ int b=w?sw[2]:sw[1];
    if(sw[0]){ if(a>=0x400&&a<0x800) b=sw[7]; else if(a>=0x2000&&a<0x4000&&sw[8]) b=sw[7]; }
    return &ram[b][a]; }
  if(a>=0xD000){ if(a<0xE000) return &lc[sw[3]][sw[6]][a-0xD000]; return &ram[sw[3]][a]; }
  return 0;
}
u8 rd(u16 a){ if((a&0xF000)==0xC000){ if(a<0xC100) return iord(a); if(a<0xC800) return slotrom[a-0xC000]; return 0xFF; }
  if(a>=0xD000&&!sw[4]) return rom[a]; return *mp(a,0); }
void wr(u16 a,u8 v){ if((a&0xF000)==0xC000){ if(a<0xC100) iowr(a,v); return; }
  if(a>=0xD000&&!sw[5]){ badw++; badpc=PC; return; } *mp(a,1)=v; }
#define NZ(v) (P=(P&0x7D)|((v)&0x80)|((v)?0:2))
static u8 f(){ return rd(PC++); } static u16 f2(){ u16 l=f(); return l|f()<<8; }
static void push(u8 v){ ram[sw[3]][0x100+S--]=v; } static u8 pop(){ return ram[sw[3]][0x100+(++S)]; }
static u16 zw(u8 z){ return rd(z)|rd((u8)(z+1))<<8; }
static void adc(u8 v){ if(P&8){ int l=(A&15)+(v&15)+(P&1),h=(A>>4)+(v>>4); if(l>9){l+=6;h++;} P&=~0x41; if(~(A^v)&(A^(h<<4))&0x80)P|=0x40; if(h>9)h+=6; if(h>15)P|=1; A=(h<<4)|(l&15);NZ(A);}
  else{ int r=A+v+(P&1); P&=~0x41; if(r>255)P|=1; if(~(A^v)&(A^r)&0x80)P|=0x40; A=r; NZ(A);} }
static void sbc(u8 v){ adc(~v); }
static void cmp(u8 r,u8 v){ P=(P&~1)|(r>=v); u8 d=r-v; NZ(d); }
static void br(int c){ int8_t d=f(); if(c){ u16 o=PC; PC+=d; cyc+=1+((o^PC)>>8?1:0);} }
static u8 cy[256]={7,6,2,1,5,3,5,5,3,2,2,1,6,4,6,5,2,5,5,1,5,4,6,5,2,4,2,1,6,4,6,5,6,6,2,1,3,3,5,5,4,2,2,1,4,4,6,5,2,5,5,1,4,4,6,5,2,4,2,1,4,4,6,5,6,6,2,1,3,3,5,5,3,2,2,1,3,4,6,5,2,5,5,1,4,4,6,5,2,4,3,1,8,4,6,5,6,6,2,1,3,3,5,5,4,2,2,1,6,4,6,5,2,5,5,1,4,4,6,5,2,4,4,1,6,4,6,5,2,6,2,1,3,3,3,5,2,2,2,1,4,4,4,5,2,6,5,1,4,4,4,5,2,5,2,1,4,5,5,5,2,6,2,1,3,3,3,5,2,2,2,1,4,4,4,5,2,5,5,1,4,4,4,5,2,4,2,1,4,4,4,5,2,6,2,1,3,3,5,5,2,2,2,1,4,4,6,5,2,5,5,1,4,4,6,5,2,4,3,1,4,4,7,5,2,6,2,1,3,3,5,5,2,2,2,1,4,4,6,5,2,5,5,1,4,4,6,5,2,4,4,1,4,4,7,5};
static u8 asl(u8 v){P=(P&~1)|(v>>7);v<<=1;NZ(v);return v;} static u8 lsr(u8 v){P=(P&~1)|(v&1);v>>=1;NZ(v);return v;}
static u8 rol(u8 v){int c=P&1;P=(P&~1)|(v>>7);v=v<<1|c;NZ(v);return v;} static u8 ror(u8 v){int c=P&1;P=(P&~1)|(v&1);v=v>>1|c<<7;NZ(v);return v;}
static void dum(u16 a){ if(a>=0xC080&&a<0xC100) rd(a); }  // indizierte Schreibzugriffe lesen vorher (schlechtester Fall)
int run(u64 until){
 stop_=0;
 while(cyc<until&&!stop_){
  if(traps[PC]){ int r=trap_cb(PC); if(r==1){ PC=pop(); PC|=pop()<<8; PC++; } else if(r==2) continue; else if(r<0) return -2; }
  u16 pc0=PC; u8 o=f(),v; u16 a; cyc+=cy[o];
  switch(o&0x1F){ // gemeinsame Adressierung der ALU-Gruppe
  }
  int g=-1; // 0 ora 1 and 2 eor 3 adc 4 sta 5 lda 6 cmp 7 sbc
  if((o&3)==1&&o!=0x89){ g=o>>5; switch((o>>2)&7){case 0:a=zw((u8)(f()+X));break;case 1:a=f();break;case 2:a=PC++;break;case 3:a=f2();break;case 4:a=zw(f())+Y;if(g==4)dum(a);break;case 5:a=(u8)(f()+X);break;case 6:a=f2()+Y;if(g==4)dum(a);break;default:a=f2()+X;if(g==4)dum(a);} }
  else if((o&0x1F)==0x12){ g=o>>5; a=zw(f()); }
  if(g>=0){ if(g==4){wr(a,A);continue;} v=rd(a); switch(g){case 0:A|=v;NZ(A);break;case 1:A&=v;NZ(A);break;case 2:A^=v;NZ(A);break;case 3:adc(v);break;case 5:A=v;NZ(A);break;case 6:cmp(A,v);break;case 7:sbc(v);} continue; }
  if((o&7)==6&&(o&0xC0)!=0x80){ int k=o>>5; switch((o>>3)&3){case 0:a=f();break;case 1:a=f2();break;case 2:a=(u8)(f()+X);break;default:a=f2()+X;}
    v=rd(a); switch(k){case 0:v=asl(v);break;case 1:v=rol(v);break;case 2:v=lsr(v);break;case 3:v=ror(v);break;case 6:v--;NZ(v);break;case 7:v++;NZ(v);} wr(a,v); continue; }
  switch(o){
  case 0x10:br(!(P&0x80));break;case 0x30:br(P&0x80);break;case 0x50:br(!(P&0x40));break;case 0x70:br(P&0x40);break;
  case 0x90:br(!(P&1));break;case 0xB0:br(P&1);break;case 0xD0:br(!(P&2));break;case 0xF0:br(P&2);break;case 0x80:br(1);break;
  case 0x20:a=f2();PC--;push(PC>>8);push(PC);PC=a;break;case 0x60:PC=pop();PC|=pop()<<8;PC++;break;
  case 0x4C:PC=f2();break;case 0x6C:a=f2();PC=rd(a)|rd(a+1)<<8;break;case 0x7C:a=f2()+X;PC=rd(a)|rd(a+1)<<8;break;
  case 0x40:P=pop();PC=pop();PC|=pop()<<8;break;
  case 0x08:push(P|0x30);break;case 0x28:P=pop();break;case 0x48:push(A);break;case 0x68:A=pop();NZ(A);break;
  case 0xDA:push(X);break;case 0xFA:X=pop();NZ(X);break;case 0x5A:push(Y);break;case 0x7A:Y=pop();NZ(Y);break;
  case 0x18:P&=~1;break;case 0x38:P|=1;break;case 0x58:P&=~4;break;case 0x78:P|=4;break;case 0xB8:P&=~0x40;break;case 0xD8:P&=~8;break;case 0xF8:P|=8;break;
  case 0xAA:X=A;NZ(X);break;case 0x8A:A=X;NZ(A);break;case 0xA8:Y=A;NZ(Y);break;case 0x98:A=Y;NZ(A);break;case 0xBA:X=S;NZ(X);break;case 0x9A:S=X;break;
  case 0xE8:X++;NZ(X);break;case 0xC8:Y++;NZ(Y);break;case 0xCA:X--;NZ(X);break;case 0x88:Y--;NZ(Y);break;case 0x1A:A++;NZ(A);break;case 0x3A:A--;NZ(A);break;
  case 0x0A:A=asl(A);break;case 0x2A:A=rol(A);break;case 0x4A:A=lsr(A);break;case 0x6A:A=ror(A);break;
  case 0xA2:X=f();NZ(X);break;case 0xA6:X=rd(f());NZ(X);break;case 0xB6:X=rd((u8)(f()+Y));NZ(X);break;case 0xAE:X=rd(f2());NZ(X);break;case 0xBE:X=rd(f2()+Y);NZ(X);break;
  case 0xA0:Y=f();NZ(Y);break;case 0xA4:Y=rd(f());NZ(Y);break;case 0xB4:Y=rd((u8)(f()+X));NZ(Y);break;case 0xAC:Y=rd(f2());NZ(Y);break;case 0xBC:Y=rd(f2()+X);NZ(Y);break;
  case 0x86:wr(f(),X);break;case 0x96:wr((u8)(f()+Y),X);break;case 0x8E:wr(f2(),X);break;
  case 0x84:wr(f(),Y);break;case 0x94:wr((u8)(f()+X),Y);break;case 0x8C:wr(f2(),Y);break;
  case 0x64:wr(f(),0);break;case 0x74:wr((u8)(f()+X),0);break;case 0x9C:wr(f2(),0);break;case 0x9E:a=f2()+X;dum(a);wr(a,0);break;
  case 0xE0:cmp(X,f());break;case 0xE4:cmp(X,rd(f()));break;case 0xEC:cmp(X,rd(f2()));break;
  case 0xC0:cmp(Y,f());break;case 0xC4:cmp(Y,rd(f()));break;case 0xCC:cmp(Y,rd(f2()));break;
  case 0x89:v=f();P=(P&~2)|((A&v)?0:2);break;
  case 0x24:v=rd(f());goto bit;case 0x34:v=rd((u8)(f()+X));goto bit;case 0x2C:v=rd(f2());goto bit;case 0x3C:v=rd(f2()+X);
   bit:P=(P&0x3D)|(v&0xC0)|((A&v)?0:2);break;
  case 0x04:a=f();goto tsb;case 0x0C:a=f2();tsb:v=rd(a);P=(P&~2)|((A&v)?0:2);wr(a,v|A);break;
  case 0x14:a=f();goto trb;case 0x1C:a=f2();trb:v=rd(a);P=(P&~2)|((A&v)?0:2);wr(a,v&~A);break;
  case 0xEA:break;
  default: PC=pc0; return -1;
  }
 }
 return 0;
}
