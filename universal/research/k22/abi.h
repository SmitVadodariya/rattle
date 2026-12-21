/* No machine address enters/leaves this backend. Handles are owned, bounded views
 * of closed lexical frame regions. Every real load/store uses an initialized byte
 * region and an extent checked before accessing its physical Wasm linear memory.
 */
typedef __UINT8_TYPE__ u8;
typedef __UINT32_TYPE__ u32;
_Static_assert(sizeof(void*)==4 && sizeof(u8)==1 && sizeof(u32)==4,"wasm32 geometry");

#define CAP 16u
typedef struct {u32 val,defined,id,off,n,kind;u8 bytes[CAP];} V;
typedef struct {u32 live,len,layout,init;volatile u8 data[CAP];} Region;

static __attribute__((noreturn)) void die(void){__builtin_trap();}
static V num(u32 x){return (V){.val=x,.defined=1u};}
static V ptr(u32 i,u32 o,u32 n,u32 k){return (V){.defined=1u,.id=i,.off=o,.n=n,.kind=k};}
static V require(V v){if(!v.defined)die();return v;}
static u32 ai(u32 i,u32 n){if(i>=n)die();return i;}
static u32 strict8(u32 a,u32 b){u32 q=a+b;if(q>255u)die();return q;}
static Region* active(Region* r,V p){
  if(p.kind==0u||p.id>=8u||!r[p.id].live||p.n==0u||p.off>r[p.id].len||p.n>r[p.id].len-p.off)die();
  return r+p.id;
}
static V place(Region* r,V p,u32 offset,u32 n,u32 kind,u32 field,u32 raw){
  Region* a=active(r,p);
  if(p.n!=n || offset>=n)die();
  if(p.kind!=kind&&!(raw&&kind==3u&&p.kind==2u&&a->layout==2u&&p.off==0u&&n==a->len))die();
  return ptr(p.id,p.off+offset,field?1u:n,field?1u:kind);
}
static V rd(Region* r,V p,u32 n,u32 aggregate){
  Region* a=active(r,p);
  if(n!=p.n || n>CAP || (aggregate ? p.kind==1u : p.kind!=1u))die();
  V v={.defined=1u};
  for(u32 j=0;j<n;j++){
    if(!(a->init & (1u<<(p.off+j))))die();
    u8 x=a->data[p.off+j];
    if(aggregate)v.bytes[j]=x;else v.val=x;
  }
  return v;
}
static void wr(Region* r,V p,V v,u32 n,u32 aggregate){
  Region* a=active(r,p);
  if(n!=p.n || n>CAP || (aggregate ? p.kind==1u : p.kind!=1u) || !v.defined || v.kind!=0u)die();
  for(u32 j=0;j<n;j++){
    a->data[p.off+j]=aggregate ? v.bytes[j] : (u8)v.val;
    a->init|=1u<<(p.off+j);
  }
}
