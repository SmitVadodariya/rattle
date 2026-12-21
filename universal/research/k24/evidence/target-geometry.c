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

__attribute__((export_name("size"))) unsigned geom_size(void){return sizeof(Line);}
__attribute__((export_name("alignment"))) unsigned geom_alignment(void){return _Alignof(Line);}
__attribute__((export_name("field"))) unsigned geom_field(void){return __builtin_offsetof(Line,count);}
