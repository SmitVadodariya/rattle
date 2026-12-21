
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


extern u64 write_directly_from_original_mir(u32,u32,u32);
extern u32 original_decimal_spell(u32,u32,u64);
static V output;
static u8 stream_buffer[1024], printer_buffer[128];
static u32 busy, initialized, ended;
static V unsupported0(void){__builtin_trap();}
static V unsupported1(V a){(void)a;__builtin_trap();}
static V unsupported2(V a,V b){(void)a;(void)b;__builtin_trap();}
static V atomic_store_release(V p,V value,V order){
 if(order.w[0]!=1||value.w[0]>0xffffffffu)__builtin_trap();
 /* Non-shared target memory: this is the original Release transition restricted
  * to one non-reentrant owner. Shared memory/threads are not a supported target. */
 __atomic_store_n((u64*)(uptr)p.w[0],value.w[0],__ATOMIC_RELEASE);return scalar(0);
}
static V atomic_load_acquire(V p,V order){
 if(order.w[0]!=2)__builtin_trap();
 return scalar(__atomic_load_n((const u64*)(uptr)p.w[0],__ATOMIC_ACQUIRE));
}
static V checked_word_sub(u64 a,u64 b){if(a<b)__builtin_trap();return scalar(a-b);}
static V zero_atomic(void){return scalar(0);}
static V byte_offset(u64 base,u64 idx){
 if(base<16u||base+idx>=(u64)__builtin_wasm_memory_size(0)*65536u)__builtin_trap();
 return scalar(base+idx);
}
static V load_u8_at(u64 p){return scalar(*(const u8*)(uptr)p);}
static V initialize_1024(u8* data){
 for(u32 i=0;i<1024u;i++)data[i]=0;
 return scalar((uptr)data);
}
static V mutex_new_narrow(V st){return with(scalar(0),1,4,st);}
static V own_token(V p){
 u64* state=(u64*)(uptr)p.w[0];
 if(!busy||*state!=0u)__builtin_trap();
 *state=1u;return scalar(0);
}
static V give_token(V p){
 u64* state=(u64*)(uptr)p.w[0];
 if(!busy||*state!=1u)__builtin_trap();
 *state=0u;return scalar(0);
}
static V try_guard_narrow(V p){
 if(*(const u64*)(uptr)p.w[0]!=0)return scalar(0);
 own_token(p);
 return (V){{1,p.w[0],p.w[0]+sizeof(u64)}};
}
static V option_guard_or_error(V opt,V err){
 (void)err;
 if(opt.w[0]==1)return (V){{0,opt.w[1],opt.w[2]}};
 return scalar(1);
}
static V array1024_slice(V p){return (V){{*(const u64*)(uptr)p.w[0],1024}};}
static V sat_sub_u32(V a,V b){return scalar(a.w[0]>b.w[0]?a.w[0]-b.w[0]:0);}
static V unwrap_slice(V x,V u){(void)u;if(x.w[0]!=1)__builtin_trap();return field(x,1,2);}
static V split_slice_u8(V s,V midpoint){
 if(midpoint.w[0]>s.w[1])__builtin_trap();
 return (V){{s.w[0],midpoint.w[0],s.w[0]+midpoint.w[0],s.w[1]-midpoint.w[0]}};
}
static V try_split_slice_u8(V s,V midpoint){
 return midpoint.w[0]<=s.w[1]?with(scalar(1),1,4,split_slice_u8(s,midpoint)):scalar(0);
}
static V take_slice(V p){
 u64* a=(u64*)(uptr)p.w[0];V x=load(a,2);a[0]=1;a[1]=0;return x;
}
static V slice_head(V bound,V span){
 if(bound.w[0]>span.w[1])__builtin_trap();
 return (V){{span.w[0],bound.w[0]}};
}
static V original_direct_write(V fd,V p){
 u64 *span=(u64*)(uptr)p.w[0];u32 n=(u32)span[1];
 u64 r=write_directly_from_original_mir((u32)fd.w[0],(u32)span[0],n);
 u32 final=(u32)r,status=(u32)(r>>32);
 if(final>n)__builtin_trap();
 span[0]+=n-final;span[1]=final;
 if(status==0)return scalar(0);
 if(status==65536u)return scalar(1); /* Err(None) */
 return (V){{1,1,status}}; /* Err(Some(Errno)) */
}

static V stream_new(V p0,u8 *storage1024);
static V stream_enter(V p0);
static V stream_split(V p0,V p1);
static V stream_keep(V p0,V p1,V p2);
static V stream_write_pending(V p0,V p1);
static V stream_write_all(V p0,V p1);
static V stream_flush(V p0);
static V stream_start(V p0);
static V stream_stop(V p0);
static V printer_pass_on(V p0);
static V printer_finish(V p0);
static V mutex_lock(V p0);
static V mutex_try_lock(V p0);
static V mutex_deref_mut(V p0);
static V mutex_drop_guard(V p0);
static V enter_main(V p0);
static V leave_main(V p0);
static V stream_new(V p0,u8 *storage1024){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
v[4]=initialize_1024(storage1024);
v[3]=with(with(with(with(scalar(0u),0,1,scalar(0ULL)),1,1,v[4]),2,1,scalar(0u)),3,1,scalar(0u));
v[2]=mutex_new_narrow(v[3]);
v[5]=zero_atomic();
v[6]=zero_atomic();
v[7]=zero_atomic();
v[1]=with(with(with(with(with(scalar(0u),0,1,v[0]),1,5,v[2]),6,1,v[5]),7,1,v[6]),8,1,v[7]);
return v[1];
__builtin_trap();
}
static V stream_enter(V p0){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
{
for(;;){
slots[2]=scalar(0);v[2]=scalar((uptr)slots[2].w);{
v[3]=scalar((uptr)((u64*)(uptr)(v[0].w[0])+1u));
v[4]=mutex_lock(v[3]);
put(((u64*)(uptr)(v[2].w[0])),2,v[4]);
{
{
{
{
v[8]=scalar((uptr)((u64*)(uptr)(v[2].w[0])));
v[7]=mutex_deref_mut(v[8]);
v[9]=load(((u64*)(uptr)(v[7].w[0])),1);
v[5]=scalar(v[9].w[0]==scalar(0ULL).w[0]);
if(v[5].w[0])
{
}else{
goto L6;
}
goto L5;
} L6: ;
v[6]=unsupported1(v[0]);
if(v[6].w[0])
{
}else{
goto L4;
}
} L5: ;
v[10]=load(((u64*)(uptr)(v[2].w[0])),2);
return v[10];
} L4: ;
} 
v[11]=scalar((uptr)((u64*)(uptr)(v[0].w[0])+6u));
v[12]=scalar(1u);
v[13]=atomic_store_release(v[11],scalar(1u),v[12]);
v[15]=load(((u64*)(uptr)(v[2].w[0])),2);
v[14]=unsupported1(v[15]);
v[16]=scalar((uptr)((u64*)(uptr)(v[0].w[0])+6u));
v[17]=unsupported2(v[16],scalar(1u));
}
} 
} 
__builtin_trap();
}
static V stream_split(V p0,V p1){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
v[1]=p1;
v[3]=slice_len(v[1]);
v[6]=scalar((uptr)((u64*)(uptr)(v[0].w[0])+7u));
v[7]=scalar(2u);
v[5]=atomic_load_acquire(v[6],v[7]);
v[4]=scalar(v[5].w[0]==scalar(1u).w[0]);
if(v[4].w[0])
{
{
for(;;){
{
{
v[8]=scalar(scalar(0u).w[0]<v[3].w[0]);
if(v[8].w[0])
{
}else{
goto L4;
}
v[11]=v[3];
v[12]=slice_len(v[1]);
v[9]=scalar(v[11].w[0]<=v[12].w[0]);
if(v[9].w[0])
{
}else{
goto L4;
}
v[13]=checked_word_sub(v[3].w[0],scalar(1u).w[0]);
v[31]=field(v[1],1,1);
v[29]=field(v[1],0,1);
v[31]=checked_word_sub(v[31].w[0],v[13].w[0]);
v[31]=checked_word_sub(v[31].w[0],scalar(1u).w[0]);
v[35]=byte_offset(v[29].w[0],v[13].w[0]);
v[14]=load_u8_at(v[35].w[0]);
v[10]=scalar(v[14].w[0]!=scalar(10u).w[0]);
if(v[10].w[0])
{
}else{
goto L4;
}
v[3]=checked_word_sub(v[3].w[0],scalar(1u).w[0]);
goto L3;
} L4: ;
goto L1;
} L3: ;
} 
} L1: ;
}else{
}
slots[15]=scalar(0);v[15]=scalar((uptr)slots[15].w);{
v[16]=try_split_slice_u8(v[1],v[3]);
put(((u64*)(uptr)(v[15].w[0])),5,v[16]);
{
{
v[32]=load(((u64*)(uptr)(v[15].w[0])),1);
switch(v[32].w[0]){
case 1u:{
break;}
default:{
goto L6;
break;}
}
v[24]=load(((u64*)(uptr)(v[15].w[0])+3u),2);
v[23]=slice_len(v[24]);
v[20]=scalar(v[23].w[0]<scalar(1024u).w[0]);
if(v[20].w[0])
{
}else{
goto L6;
}
v[21]=load(((u64*)(uptr)(v[15].w[0])+1u),2);
v[22]=load(((u64*)(uptr)(v[15].w[0])+3u),2);
v[31]=field(v[21],1,1);
v[29]=field(v[21],0,1);
v[25]=with(with(scalar(0u),0,1,v[29]),1,1,v[31]);
v[31]=field(v[22],1,1);
v[29]=field(v[22],0,1);
v[26]=with(with(scalar(0u),0,1,v[29]),1,1,v[31]);
v[2]=with(with(scalar(0u),0,2,v[25]),2,2,v[26]);
goto L5;
} L6: ;
{
v[27]=v[1];
v[28]=slice_len(v[1]);
v[2]=split_slice_u8(v[27],v[28]);
goto L5;
} 
} L5: ;
}
return v[2];
__builtin_trap();
}
static V stream_keep(V p0,V p1,V p2){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
v[1]=p1;
v[2]=p2;
v[6]=slice_len(v[2]);
v[5]=scalar(v[6].w[0]==scalar(0u).w[0]);
if(v[5].w[0])
{
v[7]=with(scalar(0u),1,1,scalar(0u));
return v[7];
}else{
}
v[10]=load(((u64*)(uptr)(v[1].w[0])+3u),1);
v[11]=slice_len(v[2]);
v[9]=sat_add(v[10],v[11]);
v[8]=scalar(v[9].w[0]>scalar(1024u).w[0]);
if(v[8].w[0])
{
v[13]=scalar((uptr)((u64*)(uptr)(v[1].w[0])));
v[12]=stream_write_pending(v[0],v[13]);
v[40]=scalar(v[12].w[0]);
switch(v[40].w[0]){
case 0u:{
v[14]=field(v[12],1,1);
v[15]=v[14];
break;}
case 1u:{
v[16]=field(v[12],1,2);
v[17]=with(scalar(1u),1,2,v[16]);
return v[17];
break;}
default:{
__builtin_trap();
break;}
}
}else{
}
v[18]=load(((u64*)(uptr)(v[1].w[0])+3u),1);
v[19]=slice_len(v[2]);
v[4]=sat_add(v[18],v[19]);
v[23]=scalar((uptr)((u64*)(uptr)(v[1].w[0])+1u));
v[22]=array1024_slice(v[23]);
v[27]=load(((u64*)(uptr)(v[1].w[0])+3u),1);
v[26]=with(with(scalar(0u),0,1,v[27]),1,1,v[4]);
v[39]=field(v[22],1,1);
v[37]=field(v[22],0,1);
v[25]=with(with(scalar(0u),0,1,v[37]),1,1,v[39]);
v[21]=slice_get_range(v[25],v[26]);
v[32]=scalar(0u);
v[20]=unwrap_slice(v[21],v[32]);
v[39]=field(v[2],1,1);
v[37]=field(v[2],0,1);
v[30]=with(with(scalar(0u),0,1,v[37]),1,1,v[39]);
v[39]=field(v[20],1,1);
v[37]=field(v[20],0,1);
v[29]=with(with(scalar(0u),0,1,v[37]),1,1,v[39]);
v[33]=scalar(0u);
v[31]=copy_u8_slice(v[29],v[30],v[33]);
put(((u64*)(uptr)(v[1].w[0])+3u),1,v[4]);
v[34]=scalar((uptr)((u64*)(uptr)(v[0].w[0])+8u));
v[35]=scalar(1u);
v[36]=atomic_store_release(v[34],scalar(1u),v[35]);
v[3]=with(scalar(0u),1,1,scalar(0u));
return v[3];
__builtin_trap();
}
static V stream_write_pending(V p0,V p1){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
v[1]=p1;
slots[3]=scalar(0);v[3]=scalar((uptr)slots[3].w);{
{
{
{
{
v[8]=load(((u64*)(uptr)(v[1].w[0])+2u),1);
v[9]=load(((u64*)(uptr)(v[1].w[0])+3u),1);
v[6]=scalar(v[8].w[0]>=v[9].w[0]);
if(v[6].w[0])
{
}else{
goto L4;
}
goto L3;
} L4: ;
v[10]=load(((u64*)(uptr)(v[1].w[0])+3u),1);
v[7]=scalar(v[10].w[0]>scalar(1024u).w[0]);
if(v[7].w[0])
{
}else{
goto L2;
}
} L3: ;
v[11]=with(scalar(0u),1,1,scalar(0u));
return v[11];
} L2: ;
} 
v[16]=scalar((uptr)((u64*)(uptr)(v[1].w[0])+1u));
v[15]=array1024_slice(v[16]);
v[17]=load(((u64*)(uptr)(v[1].w[0])+3u),1);
v[14]=split_slice_u8(v[15],v[17]);
v[13]=field(v[14],0,2);
v[18]=load(((u64*)(uptr)(v[1].w[0])+2u),1);
v[12]=split_slice_u8(v[13],v[18]);
v[19]=field(v[12],2,2);
put(((u64*)(uptr)(v[3].w[0])),2,v[19]);
v[20]=scalar((uptr)((u64*)(uptr)(v[0].w[0])+8u));
v[21]=scalar(1u);
v[22]=atomic_store_release(v[20],scalar(2u),v[21]);
v[23]=load(((u64*)(uptr)(v[0].w[0])),1);
v[24]=scalar((uptr)((u64*)(uptr)(v[3].w[0])));
v[4]=original_direct_write(v[23],v[24]);
v[25]=load(((u64*)(uptr)(v[3].w[0])),2);
v[5]=slice_len(v[25]);
v[26]=scalar(v[5].w[0]==scalar(0u).w[0]);
if(v[26].w[0])
{
v[27]=scalar((uptr)((u64*)(uptr)(v[0].w[0])+8u));
v[28]=scalar(1u);
v[29]=atomic_store_release(v[27],scalar(0u),v[28]);
put(((u64*)(uptr)(v[1].w[0])+2u),1,scalar(0u));
put(((u64*)(uptr)(v[1].w[0])+3u),1,scalar(0u));
}else{
v[30]=scalar((uptr)((u64*)(uptr)(v[0].w[0])+8u));
v[31]=scalar(1u);
v[32]=atomic_store_release(v[30],scalar(1u),v[31]);
v[34]=load(((u64*)(uptr)(v[1].w[0])+3u),1);
v[33]=sat_sub_u32(v[34],v[5]);
put(((u64*)(uptr)(v[1].w[0])+2u),1,v[33]);
}
v[2]=v[4];
}
return v[2];
__builtin_trap();
}
static V stream_write_all(V p0,V p1){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
v[1]=p1;
slots[3]=scalar(0);v[3]=scalar((uptr)slots[3].w);{
slots[5]=scalar(0);v[5]=scalar((uptr)slots[5].w);{
v[7]=stream_enter(v[0]);
put(((u64*)(uptr)(v[3].w[0])),2,v[7]);
v[9]=scalar((uptr)((u64*)(uptr)(v[3].w[0])));
v[8]=mutex_deref_mut(v[9]);
v[4]=scalar((uptr)((u64*)(uptr)(v[8].w[0])));
v[49]=field(v[1],1,1);
v[47]=field(v[1],0,1);
v[11]=with(with(scalar(0u),0,1,v[47]),1,1,v[49]);
v[10]=stream_split(v[0],v[11]);
v[12]=field(v[10],0,2);
put(((u64*)(uptr)(v[5].w[0])),2,v[12]);
v[6]=field(v[10],2,2);
v[15]=load(((u64*)(uptr)(v[5].w[0])),2);
v[14]=slice_len(v[15]);
v[13]=scalar(v[14].w[0]>scalar(0u).w[0]);
if(v[13].w[0])
{
{
{
v[18]=load(((u64*)(uptr)(v[4].w[0])+3u),1);
v[16]=scalar(v[18].w[0]>scalar(0u).w[0]);
if(v[16].w[0])
{
}else{
goto L2;
}
v[20]=load(((u64*)(uptr)(v[5].w[0])),2);
v[19]=slice_len(v[20]);
v[17]=scalar(v[19].w[0]<scalar(1024u).w[0]);
if(v[17].w[0])
{
}else{
goto L2;
}
v[26]=scalar((uptr)((u64*)(uptr)(v[5].w[0])));
v[25]=take_slice(v[26]);
v[49]=field(v[25],1,1);
v[47]=field(v[25],0,1);
v[24]=with(with(scalar(0u),0,1,v[47]),1,1,v[49]);
v[23]=scalar((uptr)((u64*)(uptr)(v[4].w[0])));
v[21]=stream_keep(v[0],v[23],v[24]);
v[50]=scalar(v[21].w[0]);
switch(v[50].w[0]){
case 0u:{
v[27]=field(v[21],1,1);
v[28]=v[27];
break;}
case 1u:{
v[29]=field(v[21],1,2);
v[30]=with(scalar(1u),1,2,v[29]);
v[47]=scalar((uptr)((u64*)(uptr)(v[3].w[0])));
v[51]=mutex_drop_guard(v[47]);
return v[30];
break;}
default:{
__builtin_trap();
break;}
}
goto L1;
} L2: ;
} L1: ;
v[32]=scalar((uptr)((u64*)(uptr)(v[4].w[0])));
v[31]=stream_write_pending(v[0],v[32]);
v[50]=scalar(v[31].w[0]);
switch(v[50].w[0]){
case 0u:{
v[33]=field(v[31],1,1);
v[34]=v[33];
break;}
case 1u:{
v[35]=field(v[31],1,2);
v[36]=with(scalar(1u),1,2,v[35]);
v[47]=scalar((uptr)((u64*)(uptr)(v[3].w[0])));
v[51]=mutex_drop_guard(v[47]);
return v[36];
break;}
default:{
__builtin_trap();
break;}
}
v[38]=load(((u64*)(uptr)(v[0].w[0])),1);
v[39]=scalar((uptr)((u64*)(uptr)(v[5].w[0])));
v[37]=original_direct_write(v[38],v[39]);
v[50]=scalar(v[37].w[0]);
switch(v[50].w[0]){
case 0u:{
v[40]=field(v[37],1,1);
v[41]=v[40];
break;}
case 1u:{
v[42]=field(v[37],1,2);
v[43]=with(scalar(1u),1,2,v[42]);
v[47]=scalar((uptr)((u64*)(uptr)(v[3].w[0])));
v[51]=mutex_drop_guard(v[47]);
return v[43];
break;}
default:{
__builtin_trap();
break;}
}
}else{
}
v[49]=field(v[6],1,1);
v[47]=field(v[6],0,1);
v[46]=with(with(scalar(0u),0,1,v[47]),1,1,v[49]);
v[45]=scalar((uptr)((u64*)(uptr)(v[4].w[0])));
v[2]=stream_keep(v[0],v[45],v[46]);
v[47]=scalar((uptr)((u64*)(uptr)(v[3].w[0])));
v[51]=mutex_drop_guard(v[47]);
}
}
return v[2];
__builtin_trap();
}
static V stream_flush(V p0){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
slots[2]=scalar(0);v[2]=scalar((uptr)slots[2].w);{
v[3]=stream_enter(v[0]);
put(((u64*)(uptr)(v[2].w[0])),2,v[3]);
v[6]=scalar((uptr)((u64*)(uptr)(v[2].w[0])));
v[5]=mutex_deref_mut(v[6]);
v[4]=scalar((uptr)((u64*)(uptr)(v[5].w[0])));
v[1]=stream_write_pending(v[0],v[4]);
v[7]=scalar((uptr)((u64*)(uptr)(v[2].w[0])));
v[11]=mutex_drop_guard(v[7]);
}
return v[1];
__builtin_trap();
}
static V stream_start(V p0){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
v[1]=scalar((uptr)((u64*)(uptr)(v[0].w[0])+7u));
v[2]=scalar(1u);
v[3]=atomic_store_release(v[1],scalar(1u),v[2]);
return scalar(0u);
__builtin_trap();
}
static V stream_stop(V p0){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
v[2]=scalar((uptr)((u64*)(uptr)(v[0].w[0])+7u));
v[3]=scalar(1u);
v[4]=atomic_store_release(v[2],scalar(0u),v[3]);
v[1]=scalar(1000u);
{
for(;;){
v[6]=scalar((uptr)((u64*)(uptr)(v[0].w[0])+8u));
v[7]=scalar(2u);
v[5]=atomic_load_acquire(v[6],v[7]);
{
v[8]=v[5];
switch(v[8].w[0]){
case 1u:{
{
goto L3;
} 
break;}
case 2u:{
{
v[10]=scalar(v[1].w[0]>scalar(0u).w[0]);
if(v[10].w[0])
{
}else{
goto L5;
}
v[1]=checked_word_sub(v[1].w[0],scalar(1u).w[0]);
goto L3;
} L5: ;
break;}
default:{
break;}
}
{
return scalar(0u);
} 
} L3: ;
{
{
slots[11]=scalar(0);v[11]=scalar((uptr)slots[11].w);{
slots[13]=scalar(0);v[13]=scalar((uptr)slots[13].w);{
v[12]=scalar((uptr)((u64*)(uptr)(v[0].w[0])+1u));
v[14]=mutex_try_lock(v[12]);
put(((u64*)(uptr)(v[11].w[0])),3,v[14]);
v[24]=load(((u64*)(uptr)(v[11].w[0])),1);
switch(v[24].w[0]){
case 0u:{
break;}
default:{
v[21]=scalar((uptr)((u64*)(uptr)(v[11].w[0])));
v[25]=unsupported1(v[21]);
goto L8;
break;}
}
v[15]=load(((u64*)(uptr)(v[11].w[0])+1u),2);
put(((u64*)(uptr)(v[13].w[0])),2,v[15]);
v[19]=scalar((uptr)((u64*)(uptr)(v[13].w[0])));
v[18]=mutex_deref_mut(v[19]);
v[17]=scalar((uptr)((u64*)(uptr)(v[18].w[0])));
v[16]=stream_write_pending(v[0],v[17]);
v[21]=scalar((uptr)((u64*)(uptr)(v[13].w[0])));
v[25]=mutex_drop_guard(v[21]);
return scalar(0u);
}
}
} L8: ;
} 
v[20]=unsupported0();
} 
} 
__builtin_trap();
}
static V printer_pass_on(V p0){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
v[2]=scalar((uptr)((u64*)(uptr)(v[0].w[0])+4u));
v[1]=result_is_ok(v[2]);
if(v[1].w[0])
{
v[4]=load(((u64*)(uptr)(v[0].w[0])+1u),1);
v[8]=load((const u64*)(uptr)v[0].w[0],1);
v[13]=scalar(128u);
v[7]=with(with(scalar(0u),0,1,v[8]),1,1,v[13]);
v[10]=load(((u64*)(uptr)(v[0].w[0])+2u),1);
v[9]=with(scalar(0u),0,1,v[10]);
v[6]=slice_head(v[9],v[7]);
v[13]=field(v[6],1,1);
v[11]=field(v[6],0,1);
v[5]=with(with(scalar(0u),0,1,v[11]),1,1,v[13]);
v[3]=stream_write_all(v[4],v[5]);
put(((u64*)(uptr)(v[0].w[0])+4u),3,v[3]);
}else{
}
put(((u64*)(uptr)(v[0].w[0])+2u),1,scalar(0u));
return scalar(0u);
__builtin_trap();
}
static V printer_finish(V p0){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
v[2]=scalar((uptr)((u64*)(uptr)(v[0].w[0])));
v[3]=printer_pass_on(v[2]);
v[4]=load(((u64*)(uptr)(v[0].w[0])+3u),1);
if(v[4].w[0])
{
v[6]=load(((u64*)(uptr)(v[0].w[0])+1u),1);
v[5]=unsupported1(v[6]);
}else{
}
v[1]=load(((u64*)(uptr)(v[0].w[0])+4u),3);
return v[1];
__builtin_trap();
}
static V mutex_lock(V p0){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
v[3]=scalar((uptr)((u64*)(uptr)(v[0].w[0])));
v[2]=v[3];
v[4]=own_token(v[2]);
v[7]=scalar((uptr)((u64*)(uptr)(v[0].w[0])+1u));
v[6]=v[7];
v[5]=scalar((uptr)((u64*)(uptr)(v[6].w[0])));
v[1]=with(with(scalar(0u),0,1,v[2]),1,1,v[5]);
return v[1];
__builtin_trap();
}
static V mutex_try_lock(V p0){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
v[2]=try_guard_narrow(v[0]);
v[3]=scalar(0u);
v[1]=option_guard_or_error(v[2],v[3]);
return v[1];
__builtin_trap();
}
static V mutex_deref_mut(V p0){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
v[2]=load(((u64*)(uptr)(v[0].w[0])+1u),1);
v[1]=scalar((uptr)((u64*)(uptr)(v[2].w[0])));
return v[1];
__builtin_trap();
}
static V mutex_drop_guard(V p0){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
v[1]=scalar((uptr)((u64*)(uptr)(v[0].w[0])));
v[3]=load(((u64*)(uptr)(v[1].w[0])),1);
v[2]=give_token(v[3]);
return scalar(0u);
__builtin_trap();
}
static V enter_main(V p0){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
v[2]=scalar((uptr)output.w);
v[1]=scalar((uptr)((u64*)(uptr)(v[2].w[0])));
v[3]=stream_start(v[1]);
return scalar(0u);
__builtin_trap();
}
static V leave_main(V p0){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
v[3]=scalar((uptr)output.w);
v[2]=scalar((uptr)((u64*)(uptr)(v[3].w[0])));
v[4]=stream_stop(v[2]);
v[1]=v[0];
return v[1];
__builtin_trap();
}

static V ptr(void){return scalar((uptr)output.w);}
static void before(u32 require_started){
 if(busy||ended||initialized!=require_started)__builtin_trap();
 busy=1;
}
static u32 result_status(V r){
 if(r.w[0]==0)return 0;
 if(r.w[0]!=1||r.w[1]>1)__builtin_trap();
 return r.w[1]?(u32)r.w[2]:65536u;
}
static u32 done(V r){
 if(output.w[1]!=0||output.w[2]!=0||output.w[8]==2)__builtin_trap();
 busy=0;return result_status(r);
}
static void external(u32 p,u32 n){
 u64 ceiling=(u64)__builtin_wasm_memory_size(0)*65536u;
 if(p<196608u||p+(u64)n>ceiling)__builtin_trap();
}
__attribute__((export_name("start_real_stdout")))
void start_real_stdout(void){
 before(0);output=stream_new(scalar(1),stream_buffer);
 enter_main(scalar(0));initialized=1;done(scalar(0));
}
__attribute__((export_name("write_real_stream")))
u32 write_real_stream(u32 offset,u32 len){
 external(offset,len);before(1);return done(stream_write_all(ptr(),(V){{offset,len}}));
}
__attribute__((export_name("flush_real_stream")))
u32 flush_real_stream(void){before(1);return done(stream_flush(ptr()));}
__attribute__((export_name("leave_real_stdout")))
u32 leave_real_stdout(u32 status){
 if(status>255u)__builtin_trap();
 before(1);V r=leave_main(scalar(status));ended=1;done(scalar(0));return (u32)r.w[0];
}
__attribute__((export_name("stream_state")))
u64 stream_state(void){
 if(busy||!initialized)__builtin_trap();
 return output.w[8]|(output.w[4]<<8)|(output.w[5]<<24)|(output.w[7]<<48);
}
__attribute__((export_name("real_printer_hole")))
u32 real_printer_hole(u32 digits,u32 digits_len,u32 suffix,u32 suffix_len) {
 external(digits,digits_len);external(suffix,suffix_len);before(1);
 if(digits_len>128u||suffix_len>128u-digits_len)__builtin_trap();
 for(u32 i=0;i<digits_len;i++)if(((const u8*)(uptr)digits)[i]>127u)__builtin_trap();
 for(u32 i=0;i<suffix_len;i++)if(((const u8*)(uptr)suffix)[i]>127u)__builtin_trap();
 V p=printer_new(ptr(),printer_buffer);
 V f=fmt_new(scalar((uptr)p.w),field(p,7,8));
 V status=fmt_pad_integral(scalar((uptr)f.w),scalar(1),scalar(0),(V){{digits,digits_len}});
 printer_close_hole(scalar((uptr)p.w),status,(V){{suffix,suffix_len}});
 return done(printer_finish(scalar((uptr)p.w)));
}
