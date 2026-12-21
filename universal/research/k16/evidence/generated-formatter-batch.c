
typedef __UINT64_TYPE__ u64;
typedef __UINT32_TYPE__ u32;
typedef __UINT8_TYPE__ u8;
typedef __UINTPTR_TYPE__ uptr;
typedef struct {u64 w[24];} V;
static V scalar(u64 x){return (V){{x}};}
static V load(const u64 *p,u32 n){V x={{0}};for(u32 i=0;i<n;i++)x.w[i]=p[i];return x;}
static void put(u64 *p,u32 n,V x){for(u32 i=0;i<n;i++)p[i]=x.w[i];}
static V field(V x,u32 off,u32 n){return load(x.w+off,n);}
static V with(V x,u32 off,u32 n,V f){put(x.w+off,n,f);return x;}
static V initial_zeroed_batch(u8 *b){for(u32 i=0;i<128u;i++)b[i]=0;return scalar((uptr)b);}
/* Intrinsic-equivalent specialized leaves: mode is existing contiguous u8 storage;
 * packed field semantics, typed caller and borrowed spans are pinned in MIR. */
static V slice_len(V s){return scalar(s.w[1]);}
static V sat_add(V l,V r){u64 n=l.w[0]+r.w[0];return scalar(n>0xffffffffu?0xffffffffu:n);}
static V array128_slice(V p){return (V){{*(const u64*)(uptr)p.w[0],128}};}
static V slice_get_range(V d,V r){
 if(r.w[0]>r.w[1]||r.w[1]>d.w[1])return scalar(0);
 return (V){{1,d.w[0]+r.w[0],r.w[1]-r.w[0]}};
}
static V str_as_bytes(V s){return s;}
static V copy_u8_slice(V d,V s,V unit){
 (void)unit;
 if(d.w[1]!=s.w[1])__builtin_trap();
 u8 *to=(u8*)(uptr)d.w[0];const u8 *from=(const u8*)(uptr)s.w[0];
 for(u32 i=0;i<d.w[1];i++)to[i]=from[i];
 return scalar(0);
}
static V str_is_empty(V s){return scalar(!s.w[1]);}
static V result_is_ok(V p){return scalar(!*(const u64*)(uptr)p.w[0]);}
static V not_lowered2(V a,V b){(void)a;(void)b;__builtin_trap();}

static V placing_new(void);
static V count_none(void);
static V count_get(V p0);
static V options_new(void);
static V printer_new(V p0,u8 *batch);
static V fmt_new(V p0,V p1);
static V fmt_is_plain(V p0);
static V fmt_pad_integral(V p0,V p1,V p2,V p3);
static V fmt_write_str(V p0,V p1);
static V printer_write_str(V p0,V p1);
static V printer_close_hole(V p0,V p1,V p2);
static V placing_new(void){
V v[64]={0},store[64]={0}; (void)store;
v[0]=with(scalar(0u),0,1,scalar(0u));
return v[0];
__builtin_trap();
}
static V count_none(void){
V v[64]={0},store[64]={0}; (void)store;
v[0]=with(scalar(0u),0,1,scalar(0u));
return v[0];
__builtin_trap();
}
static V count_get(V p0){
V v[64]={0},store[64]={0}; (void)store;
v[0]=p0;
v[3]=field(v[0],0,1);
v[2]=scalar(v[3].w[0]==scalar(0u).w[0]);
if(v[2].w[0])
{
v[1]=scalar(0u);
}else{
v[5]=field(v[0],0,1);
v[4]=scalar(v[5].w[0]-scalar(1u).w[0]);
v[1]=with(scalar(1u),1,1,v[4]);
}
return v[1];
__builtin_trap();
}
static V options_new(void){
V v[64]={0},store[64]={0}; (void)store;
v[1]=placing_new();
v[2]=count_none();
v[3]=count_none();
v[4]=scalar(0u);
v[0]=with(with(with(with(with(with(with(scalar(0u),0,1,scalar(32u)),1,1,v[1]),2,1,scalar(0u)),3,1,scalar(0u)),4,2,v[4]),6,1,v[2]),7,1,v[3]);
return v[0];
__builtin_trap();
}
static V printer_new(V p0,u8 *batch){
V v[64]={0},store[64]={0}; (void)store;
v[0]=p0;
v[5]=with(scalar(0u),1,1,scalar(0u));
v[6]=options_new();
v[4]=with(with(scalar(0u),0,3,v[5]),3,8,v[6]);
v[2]=field(v[4],0,3);
v[3]=field(v[4],3,8);
v[7]=initial_zeroed_batch(batch);
v[8]=v[2];
v[9]=v[3];
v[10]=with(scalar(0u),1,1,scalar(0u));
v[1]=with(with(with(with(with(with(with(scalar(0u),0,1,v[7]),1,1,v[0]),2,1,scalar(0u)),3,1,scalar(0u)),4,3,v[8]),7,8,v[9]),15,2,v[10]);
return v[1];
__builtin_trap();
}
static V fmt_new(V p0,V p1){
V v[64]={0},store[64]={0}; (void)store;
v[0]=p0;
v[1]=p1;
v[3]=scalar((uptr)((u64*)(uptr)(v[0].w[0])));
v[2]=with(with(with(with(scalar(0u),0,1,v[3]),1,8,v[1]),9,1,scalar(0u)),10,1,scalar(0u));
return v[2];
__builtin_trap();
}
static V fmt_is_plain(V p0){
V v[64]={0},store[64]={0}; (void)store;
v[0]=p0;
v[7]=load(((u64*)(uptr)(v[0].w[0])+7u),1);
v[5]=count_get(v[7]);
v[8]=load(((u64*)(uptr)(v[0].w[0])+8u),1);
v[6]=count_get(v[8]);
v[4]=with(with(scalar(0u),0,2,v[5]),2,2,v[6]);
v[2]=field(v[4],0,2);
v[3]=field(v[4],2,2);
{
{
store[9]=scalar(0);v[9]=scalar((uptr)store[9].w);{
v[10]=v[2];
v[11]=v[3];
v[12]=load(((u64*)(uptr)(v[0].w[0])+5u),2);
v[13]=with(with(with(scalar(0u),0,2,v[10]),2,2,v[11]),4,2,v[12]);
put(((u64*)(uptr)(v[9].w[0])),6,v[13]);
v[23]=load(((u64*)(uptr)(v[9].w[0])),1);
switch(v[23].w[0]){
case 0u:{
break;}
default:{
goto L2;
break;}
}
v[23]=load(((u64*)(uptr)(v[9].w[0])+2u),1);
switch(v[23].w[0]){
case 0u:{
break;}
default:{
goto L2;
break;}
}
v[23]=load(((u64*)(uptr)(v[9].w[0])+4u),1);
switch(v[23].w[0]){
case 0u:{
break;}
default:{
goto L2;
break;}
}
}
goto L1;
} L2: ;
return scalar(0u);
} L1: ;
{
{
v[17]=load(((u64*)(uptr)(v[0].w[0])+9u),1);
v[14]=scalar(v[17].w[0]==scalar(0u).w[0]);
if(v[14].w[0])
{
}else{
goto L4;
}
v[18]=load(((u64*)(uptr)(v[0].w[0])+3u),1);
v[15]=scalar(!v[18].w[0]);
if(v[15].w[0])
{
}else{
goto L4;
}
v[19]=load(((u64*)(uptr)(v[0].w[0])+4u),1);
v[16]=scalar(!v[19].w[0]);
if(v[16].w[0])
{
}else{
goto L4;
}
v[1]=scalar(1u);
goto L3;
} L4: ;
v[1]=scalar(0u);
} L3: ;
return v[1];
__builtin_trap();
}
static V fmt_pad_integral(V p0,V p1,V p2,V p3){
V v[64]={0},store[64]={0}; (void)store;
v[0]=p0;
v[1]=p1;
v[2]=p2;
v[3]=p3;
v[7]=scalar((uptr)((u64*)(uptr)(v[0].w[0])));
v[6]=fmt_is_plain(v[7]);
if(v[6].w[0])
{
if(v[1].w[0])
{
v[9]=scalar((uptr)((u64*)(uptr)(v[0].w[0])));
v[8]=fmt_write_str(v[9],v[3]);
}else{
v[10]=scalar((uptr)((u64*)(uptr)(v[0].w[0])));
v[8]=not_lowered2(v[10],v[3]);
}
return v[8];
}else{
}
__builtin_trap();
}
static V fmt_write_str(V p0,V p1){
V v[64]={0},store[64]={0}; (void)store;
v[0]=p0;
v[1]=p1;
v[4]=load(((u64*)(uptr)(v[0].w[0])+9u),1);
v[3]=scalar(v[4].w[0]==scalar(0u).w[0]);
if(v[3].w[0])
{
v[11]=load(((u64*)(uptr)(v[0].w[0])),1);
v[6]=scalar((uptr)((u64*)(uptr)(v[11].w[0])));
v[5]=printer_write_str(v[6],v[1]);
return v[5];
}else{
}
__builtin_trap();
}
static V printer_write_str(V p0,V p1){
V v[64]={0},store[64]={0}; (void)store;
v[0]=p0;
v[1]=p1;
v[4]=load(((u64*)(uptr)(v[0].w[0])+2u),1);
v[5]=slice_len(v[1]);
v[3]=sat_add(v[4],v[5]);
{
{
v[8]=scalar((uptr)((u64*)(uptr)(v[0].w[0])));
v[7]=array128_slice(v[8]);
v[12]=load(((u64*)(uptr)(v[0].w[0])+2u),1);
v[11]=with(with(scalar(0u),0,1,v[12]),1,1,v[3]);
v[34]=field(v[7],1,1);
v[32]=field(v[7],0,1);
v[10]=with(with(scalar(0u),0,1,v[32]),1,1,v[34]);
v[6]=slice_get_range(v[10],v[11]);
v[35]=scalar(v[6].w[0]);
switch(v[35].w[0]){
case 1u:{
break;}
default:{
goto L2;
break;}
}
v[13]=field(v[6],1,2);
v[17]=str_as_bytes(v[1]);
v[34]=field(v[17],1,1);
v[32]=field(v[17],0,1);
v[16]=with(with(scalar(0u),0,1,v[32]),1,1,v[34]);
v[34]=field(v[13],1,1);
v[32]=field(v[13],0,1);
v[15]=with(with(scalar(0u),0,1,v[32]),1,1,v[34]);
v[19]=scalar(0u);
v[18]=copy_u8_slice(v[15],v[16],v[19]);
put(((u64*)(uptr)(v[0].w[0])+2u),1,v[3]);
v[20]=with(scalar(0u),1,1,scalar(0u));
return v[20];
} L2: ;
} 
__builtin_trap();
}
static V printer_close_hole(V p0,V p1,V p2){
V v[64]={0},store[64]={0}; (void)store;
v[0]=p0;
v[1]=p1;
v[2]=p2;
store[3]=scalar(0);v[3]=scalar((uptr)store[3].w);{
put(((u64*)(uptr)(v[3].w[0])),2,v[1]);
v[4]=options_new();
put(((u64*)(uptr)(v[0].w[0])+7u),8,v[4]);
{
{
v[8]=scalar((uptr)((u64*)(uptr)(v[3].w[0])));
v[6]=result_is_ok(v[8]);
if(v[6].w[0])
{
}else{
goto L2;
}
v[9]=str_is_empty(v[2]);
v[7]=scalar(!v[9].w[0]);
if(v[7].w[0])
{
}else{
goto L2;
}
v[10]=scalar((uptr)((u64*)(uptr)(v[0].w[0])));
v[5]=printer_write_str(v[10],v[2]);
goto L1;
} L2: ;
v[5]=load(((u64*)(uptr)(v[3].w[0])),2);
} L1: ;
put(((u64*)(uptr)(v[0].w[0])+15u),2,v[5]);
return scalar(0u);
}
__builtin_trap();
}

/* Experimental frame and ASCII slice bridge, not a production struct ABI. */
static u32 admissible(V f){return (u32)fmt_is_plain(scalar((uptr)f.w)).w[0];}
__attribute__((export_name("packed_plain")))
u32 packed_plain(u32 depth,u32 plus,u32 alt,u32 width_above,u32 precision_above,u32 radix_some,u32 placing){
 if(plus>1||alt>1||radix_some>1||placing>7)__builtin_trap();
 V options=options_new();
 options.w[2]=plus;options.w[3]=alt;options.w[6]=width_above;options.w[7]=precision_above;
 options.w[4]=radix_some;options.w[1]=placing;
 V f=fmt_new(scalar(1),options);f.w[9]=depth;return admissible(f);
}
__attribute__((export_name("actual_plain_printer_batch")))
u32 actual_plain_printer_batch(u32 scratch,u32 text,u32 len,u32 tail,u32 tail_len,u32 start) {
 u32 limit=__builtin_wasm_memory_size(0)*65536u;
 if(scratch<196608u||scratch>limit-128u||start>128u||text<196608u||tail<196608u
    ||text>limit||tail>limit||len>limit-text||tail_len>limit-tail
    ||(len&&text<scratch+128u&&scratch<text+len)||(tail_len&&tail<scratch+128u&&scratch<tail+tail_len))
  __builtin_trap();
 for(u32 i=0;i<len;i++) if(((const u8*)(uptr)text)[i]>127u)__builtin_trap();
 for(u32 i=0;i<tail_len;i++) if(((const u8*)(uptr)tail)[i]>127u)__builtin_trap();
 V p=printer_new(scalar(1),(u8*)(uptr)scratch);
 p.w[2]=start;
 V f=fmt_new(scalar((uptr)p.w),field(p,7,8));
 V shown=fmt_pad_integral(scalar((uptr)f.w),scalar(1),scalar(0),(V){{text,len}});
 printer_close_hole(scalar((uptr)p.w),shown,(V){{tail,tail_len}});
 if(p.w[15])__builtin_trap();
 return (u32)p.w[2];
}
