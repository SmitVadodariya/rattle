#define ALIGN 64u
typedef __UINT8_TYPE__ u8;
typedef __UINT32_TYPE__ u32;
typedef struct {_Alignas(ALIGN) u8 count;} Line;
_Static_assert(sizeof(void*)==4,"wasm32 probe");
_Static_assert(_Alignof(Line)==ALIGN && sizeof(Line)==ALIGN,"explicit source over-alignment and object extent");
_Static_assert(__builtin_offsetof(Line,count)==0,"semantic byte field offset");

typedef struct {u32 val,defined,id,off,n,kind;u8 bytes[1];} V;
typedef struct {u32 live,len,layout,init;volatile Line storage;} Region;
_Static_assert(_Alignof(Region)>=ALIGN,"containing region preserves over-alignment");
extern u32 aligned_address(volatile u8 *);
extern void source_reset(volatile u8 *);
extern void start_real_stdout(void);
extern u32 leave_real_stdout(u32);
static __attribute__((unused)) __attribute__((noreturn)) void die(void){__builtin_trap();}
static __attribute__((unused)) V num(u32 x){return (V){.val=x,.defined=1u};}
static __attribute__((unused)) V ptr(u32 i,u32 o,u32 n,u32 k){return (V){.defined=1u,.id=i,.off=o,.n=n,.kind=k};}
static __attribute__((unused)) V require(V v){if(!v.defined)die();return v;}
static __attribute__((unused)) Region* active(Region* r,V p){
 if(p.kind==0u||p.id>=8u||!r[p.id].live||r[p.id].len!=ALIGN||r[p.id].layout!=2u||p.off!=0u)die();
 return r+p.id;
}
static __attribute__((unused)) V record_view(Region* r,V p){(void)active(r,p);if(p.n!=ALIGN||p.kind!=2u)die();return p;}
static __attribute__((unused)) V byte_view(Region* r,V p){(void)record_view(r,p);return ptr(p.id,0,1,1);}
static __attribute__((unused)) volatile u8 *borrow(Region* r,V p){
 (void)record_view(r,p);
 Region *reg=active(r,p); if(!reg->init)die();
 return &reg->storage.count;
}
static __attribute__((unused)) V rd(Region* r,V p,u32 n,u32 agg){
 Region* z=active(r,p);
 if(!z->init||agg||n!=1u||p.n!=1u||p.kind!=1u)die();
 return num(z->storage.count);
}
static __attribute__((unused)) void wr(Region* r,V p,V v,u32 n,u32 agg){
 Region* z=active(r,p);
 if(!v.defined||v.kind!=0u)die();
 if(agg){(void)record_view(r,p);if(n!=ALIGN)die();z->storage.count=v.bytes[0];}
 else {if(n!=1u||p.n!=1u||p.kind!=1u)die();z->storage.count=(u8)v.val;}
 z->init=1u;
}

static V original_observer(void){
 V v[37]={0}; Region regions[8]={0}; unsigned budget __attribute__((unused))=1024u;
 (void)regions;
start_real_stdout();
v[2] = num(0u);
regions[0]=(Region){.len=64u,.layout=2u,.live=1u};
v[4] = ptr(0u, 0u, 64u, 2u);
regions[1]=(Region){.len=64u,.layout=2u,.live=1u};
v[5] = ptr(1u, 0u, 64u, 2u);
v[8] = (V){ .defined=1u, .bytes={(u8)num(37u).val} };
wr(regions, record_view(regions, require(v[4])), require(v[8]), 64u, 1u);
v[9] = (V){ .defined=1u, .bytes={(u8)num(143u).val} };
wr(regions, record_view(regions, require(v[5])), require(v[9]), 64u, 1u);
v[10] = record_view(regions, require(v[4]));
v[6] = num(aligned_address(borrow(regions, require(v[10]))));
v[11] = record_view(regions, require(v[5]));
v[7] = num(aligned_address(borrow(regions, require(v[11]))));
v[15] = num(require(v[6]).val % 64u);
v[12] = num(require(v[15]).val != num(0u).val);
if (require(v[12]).val) {
} else {
goto end6;
}
goto end5;
end6: ;
v[16] = num(require(v[7]).val % 64u);
v[13] = num(require(v[16]).val != num(0u).val);
if (require(v[13]).val) {
} else {
goto end4;
}
end5: ;
goto end3;
end4: ;
v[14] = num(require(v[6]).val == require(v[7]).val);
if (require(v[14]).val) {
} else {
goto end2;
}
end3: ;
v[3] = num(1u);
regions[1].live=0u;
regions[0].live=0u;
goto end0;
end2: ;
v[17] = record_view(regions, require(v[4]));
source_reset(borrow(regions, require(v[17])));
v[18] = num(0u);
v[21] = rd(regions, byte_view(regions, require(v[4])), 1u, 0u);
v[19] = num(require(v[21]).val != num(0u).val);
if (require(v[19]).val) {
} else {
goto end10;
}
goto end9;
end10: ;
v[22] = rd(regions, byte_view(regions, require(v[5])), 1u, 0u);
v[20] = num(require(v[22]).val != num(143u).val);
if (require(v[20]).val) {
} else {
goto end8;
}
end9: ;
v[3] = num(2u);
regions[1].live=0u;
regions[0].live=0u;
goto end0;
end8: ;
v[23] = record_view(regions, require(v[5]));
source_reset(borrow(regions, require(v[23])));
v[24] = num(0u);
v[27] = rd(regions, byte_view(regions, require(v[4])), 1u, 0u);
v[25] = num(require(v[27]).val != num(0u).val);
if (require(v[25]).val) {
} else {
goto end14;
}
goto end13;
end14: ;
v[28] = rd(regions, byte_view(regions, require(v[5])), 1u, 0u);
v[26] = num(require(v[28]).val != num(0u).val);
if (require(v[26]).val) {
} else {
goto end12;
}
end13: ;
v[3] = num(3u);
regions[1].live=0u;
regions[0].live=0u;
goto end0;
end12: ;
v[3] = num(0u);
regions[1].live=0u;
regions[0].live=0u;
end0: ;
v[1] = num(leave_real_stdout(require(v[3]).val));
return require(v[1]);
 die();
}

u8 rattle_lowered_main(void){return (u8)original_observer().val;}
