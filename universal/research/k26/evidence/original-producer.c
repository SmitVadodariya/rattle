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

static __attribute__((unused)) __attribute__((noreturn)) void die(void){__builtin_trap();}
static __attribute__((unused)) V num(u32 x){return (V){.val=x,.defined=1u};}
static __attribute__((unused)) V ptr(u32 i,u32 o,u32 n,u32 k){return (V){.defined=1u,.id=i,.off=o,.n=n,.kind=k};}
static __attribute__((unused)) V require(V v){if(!v.defined)die();return v;}
static __attribute__((unused)) u32 ai(u32 i,u32 n){if(i>=n)die();return i;}
static __attribute__((unused)) u32 strict8(u32 a,u32 b){u32 q=a+b;if(q>255u)die();return q;}
static __attribute__((unused)) Region* active(Region* r,V p){
  if(p.kind==0u||p.id>=8u||!r[p.id].live||p.n==0u||p.off>r[p.id].len||p.n>r[p.id].len-p.off)die();
  return r+p.id;
}
static __attribute__((unused)) V place(Region* r,V p,u32 offset,u32 n,u32 kind,u32 field,u32 raw){
  Region* a=active(r,p);
  if(p.n!=n || offset>=n)die();
  if(p.kind!=kind&&!(raw&&kind==3u&&p.kind==2u&&a->layout==2u&&p.off==0u&&n==a->len))die();
  return ptr(p.id,p.off+offset,field?1u:n,field?1u:kind);
}
static __attribute__((unused)) V rd(Region* r,V p,u32 n,u32 aggregate){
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
static __attribute__((unused)) void wr(Region* r,V p,V v,u32 n,u32 aggregate){
  Region* a=active(r,p);
  if(n!=p.n || n>CAP || (aggregate ? p.kind==1u : p.kind!=1u) || !v.defined || v.kind!=0u)die();
  for(u32 j=0;j<n;j++){
    a->data[p.off+j]=aggregate ? v.bytes[j] : (u8)v.val;
    a->init|=1u<<(p.off+j);
  }
}
typedef struct { u8 field_0; u8 field_1; u8 field_2; u8 field_3; u8 field_4; } private_record;
_Static_assert(sizeof(private_record)==5 && _Alignof(private_record)==1,"admitted byte-record C layout");
_Static_assert(__builtin_offsetof(private_record,field_0)==0,"physical field offset");
_Static_assert(__builtin_offsetof(private_record,field_1)==1,"physical field offset");
_Static_assert(__builtin_offsetof(private_record,field_2)==2,"physical field offset");
_Static_assert(__builtin_offsetof(private_record,field_3)==3,"physical field offset");
_Static_assert(__builtin_offsetof(private_record,field_4)==4,"physical field offset");
V rooted_record_producer(void){
 V v[9]={0}; Region regions[8]={0}; unsigned budget __attribute__((unused))=1024u;
 (void)regions;
v[0] = (V){ .defined=1u, .bytes={(u8)num(0u).val, (u8)num(1u).val, (u8)num(2u).val, (u8)num(9u).val, (u8)num(4u).val} };
return require(v[0]);
 die();
}
