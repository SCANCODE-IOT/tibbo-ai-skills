/* Synthetic Cortex-M3 G2 integration probe, NOT a Zephyr application.
 * Two virtual machines on a closed Renode switch. No host interfaces.
 * Fixed packets are only test vectors for this peer, not a general network stack.
 * Each run uses fresh copies of the backing files. Never flash this probe. */
typedef unsigned int u32;
typedef unsigned char u8;
typedef volatile u32 *regs;
void reset(void);
__attribute__((section(".vectors"),used))
const u32 vectors[] = {0x20020000, (u32)&reset};
#define RAM ((regs)0x20000100)
#define GPIO ((regs)0x40020400)
#define ETH ((regs)0x40028000)
#define DMA ((regs)0x40029000)
#define RX ((regs)0x20001000)
#define TX ((regs)0x20001100)
#define R ((volatile u8 *)0x20002000)
#define T ((volatile u8 *)0x20003000)
#define SDA 512
#define SCL 256
#define MD 1024
/* Only for the synthetic client. The runner fills 4096 bytes below MSP. */
static void watermark(void){
    regs base=(regs)0x2001f000;
    unsigned i=0;
    while(i<1024 && base[i]==0xa5a5a5a5)i++;
    RAM[7]=4096-4*i;
}
static void pins(u32 value) {GPIO[5]=value;}
static void start(void){pins(SDA);pins(SDA|SCL);pins(SCL);pins(0);}
static void stop(void){pins(0);pins(SCL);pins(SCL|SDA);}
static int bit(int b){
    int d=b?SDA:0;
    pins(d); pins(d|SCL);
    int val=(GPIO[4]&SDA)!=0;
    pins(d);
    return val;
}
static int send8(unsigned v){
    for(int i=7;i>=0;i--) bit((v>>i)&1);
    return bit(1);
}
static unsigned saved(void){
    start();
    int err=send8(0xa0); err|=send8(32);
    start();err|=send8(0xa1);
    unsigned value=0;
    for(int i=0;i<8;i++)value=value*2+bit(1);
    bit(1);stop();
    return err?256:value;
}
static int save1(void){
    start();
    int err=send8(0xa0);err|=send8(32);err|=send8(1);
    stop();return err;
}
static void net_init(void){
    RX[1]=0x8000|1536; RX[2]=(u32)R; RX[3]=(u32)RX; RX[0]=0x80000000;
    TX[2]=(u32)T;TX[3]=(u32)TX;
    DMA[3]=(u32)RX;DMA[4]=(u32)TX;
    ETH[0]|=12;
    DMA[6]=0x2002;
}
static void word(unsigned n,u32 x){T[n]=x>>8;T[n+1]=x;}
static void dword(unsigned n,u32 x){word(n,x>>16);word(n+2,x);}
static u32 get(unsigned n){return (R[n]<<8)|R[n+1];}
static void copy_rx(int to,int from,int count){
    for(int i=0;i<count;i++)T[to+i]=R[from+i];
}
static void transmit(int n){
    TX[1]=n;TX[0]=0xb0200000;DMA[1]=1;
}
static void finish_frame(unsigned n){
    word(16,n-14);word(38,n-34);
    u32 sum=0;
    for(int i=14;i<34;i+=2) sum+=(T[i]<<8)|T[i+1];
    while(sum>>16)sum=(sum&65535)+(sum>>16);
    word(24,~sum);
    transmit(n);
}
/* Single isolated test lease. No relay, routing, forwarding or real clock. */
static void service(unsigned len){
    if(len<42 || R[6]==0xff || TX[0]>>31)return;
    for(int i=0;i<384;i++)T[i]=0;
    copy_rx(0,6,6); T[6]=2; T[11]=1;
    if(get(12)==0x806 && get(20)==1 && get(38)==0xc000 && get(40)==0x0201){
        copy_rx(12,12,8);word(20,2);T[22]=2;T[27]=1;
        dword(28,0xc0000201);copy_rx(32,22,10);transmit(60);return;
    }
    if(get(12)!=0x800||R[14]!=0x45||R[23]!=17||(get(20)&0x3fff))return;
    u32 port=get(36),n=0;
    if(get(38)+34>len||get(38)<8)return;
    len=get(38)+34;
    word(12,0x800);T[14]=0x45;T[22]=64;T[23]=17;
    dword(26,0xc0000201);copy_rx(30,26,4);word(34,port);word(36,get(34));
    if(port==67 && get(34)==68 && len>284 && R[42]==1 && R[44]==6 &&
       get(278)==0x6382 && get(280)==0x5363){
        int kind=0;
        for(unsigned pos=282;pos<len;){
            int tag=R[pos++]; if(tag==255)break;if(!tag)continue;
            if(pos>=len)return;
            unsigned bytes=R[pos++];if(pos+bytes>len)return;
            if(tag==53 && bytes==1)kind=R[pos];
            pos+=bytes;
        }
        if(kind!=1 && kind!=3)return;
        for(int i=0;i<6;i++)T[i]=0xff;
        dword(30,0xffffffff);T[42]=2;T[43]=1;T[44]=6;copy_rx(46,46,4);
        copy_rx(52,52,2);dword(58,0xc0000202);dword(62,0xc0000201);copy_rx(70,70,6);
        dword(278,0x63825363);word(282,0x3501);T[284]=kind==1?2:5;
        word(285,0x3604);dword(287,0xc0000201);word(291,0x3304);dword(293,3600);
        word(297,0x0104);dword(299,0xffffff00);word(303,0x0604);dword(305,0xc0000201);
        word(309,0x2a04);dword(311,0xc0000201);T[315]=255;n=342;
        RAM[2]|=kind==1?1:2;
    }else if(port==123 && len>=90 && (R[42]&7)==3){
        T[42]=(R[42]&0x38)|4;T[43]=1;T[44]=6;T[45]=0xec;
        dword(54,0x4c4f434c);dword(58,0xe0000000);copy_rx(66,82,8);
        dword(74,0xeed884e0);dword(82,0xeed884e0);n=90;
        RAM[2]|=4;
    }else if(port==53 && len>=69 && get(46)==1 && get(65)==1 && get(67)==1){
        const char *q="\004unit\004test";
        for(int i=0;i<11;i++)if(R[54+i]!=q[i])return;
        copy_rx(42,42,27);word(44,0x8180);word(48,1);dword(50,0);
        word(69,0xc00c);word(71,1);word(73,1);dword(75,60);
        word(79,4);dword(81,0xc0000201);n=85;RAM[2]|=8;
    }else return;
    finish_frame(n);
}
static void emit(unsigned stage){
    for(int i=0;i<384;i++)T[i]=0;
    for(int i=0;i<6;i++)T[i]=0xff;
    T[6]=2;T[11]=2;
    word(12,0x0800);T[14]=0x45;T[22]=64;T[23]=17;
    dword(26,stage<4?0:0xc0000202);
    dword(30,stage<4?0xffffffff:0xc0000201);
    int n=0;
    if(stage<4){
        word(34,68);word(36,67);
        T[42]=1;T[43]=1;T[44]=6;dword(46,0x01020304);
        word(52,0x8000);T[70]=2;T[75]=2;
        dword(278,0x63825363);word(282,0x3501);T[284]=stage+1;
        if(stage==2){
            word(285,0x3604);dword(287,0xc0000201);
            word(291,0x3204);dword(293,0xc0000202);T[297]=255;
        }else T[285]=255;
        n=342;
    }else if(stage==4){
        word(34,49152);word(36,123);
        T[42]=0x23;dword(82,0xe0000000);n=90;
    }else{
        word(34,49153);word(36,53);
        word(42,0x2345);word(44,0x0100);word(46,1);
        const char *q="\004unit\004test";
        for(int i=0;i<10;i++)T[54+i]=q[i];
        word(65,1);word(67,1);n=69;
    }
    finish_frame(n);
}
static int expected(unsigned stage){
    if(get(12)!=0x800 || R[23]!=17)return 0;
    if(stage<4)return get(36)==68 && R[284]==(stage==3?5:2)
        && get(46)==0x0102 && get(48)==0x0304 && get(58)==0xc000 && get(60)==0x0202;
    if(stage==5)return R[42]==0x24 && get(66)==0xe000 && get(82)==0xeed8 && get(84)==0x84e0;
    return get(42)==0x2345 && R[55]=='u' && get(44)==0x8180 &&
        get(81)==0xc000 && get(83)==0x0201;
}
void reset(void){
    int peer=RAM[0]==43;
    RAM[1]=0x54494235; RAM[2]=0; RAM[3]=0; RAM[4]=0; RAM[5]=0;
    if(!peer){
        GPIO[1]|=SDA|SCL;GPIO[5]=SDA|SCL;
        GPIO[0]=(GPIO[0]&~0x3f0000u)|0x50000;
        u32 value=saved();RAM[4]=value;
        if(value==255){
            value=RAM[6]?0:1;
            if(value)RAM[5]=save1();
        }
        if(value!=1){
            watermark();
            for(;;)__asm__ volatile("nop");
        }
    }
    net_init();
    if(peer){
        for(;;){
            if(RX[0]>>31)continue;
            unsigned len=(RX[0]>>16)&0x3fff;
            if(len<=1536)service(len);
            RX[0]=0x80000000;DMA[2]=1;
        }
    }
    emit(0);
    unsigned stage=1;
    while(stage<8){
        if(RX[0]>>31)continue;
        int match=expected(stage);
        RX[0]=0x80000000;DMA[2]=1;
        if(!match){RAM[5]++;continue;}
        RAM[2]=stage+1;
        if(stage<7)emit(stage+1);
        stage+=2;
    }
    watermark();
    int previous=1;
    for(;;){
        int up=!!(GPIO[4]&MD);
        if(previous && !up)RAM[3]++;
        previous=up;
    }
}
