
/* Mechanically lowered original @STD digest-pinned decimal code and actual
 * read-only-data initializer. Only an experimental WASM32 export ABI. */
typedef __UINT64_TYPE__ u64;
typedef __UINT32_TYPE__ u32;
typedef __UINT16_TYPE__ u16;
typedef __UINT8_TYPE__ u8;
typedef __UINTPTR_TYPE__ uptr;
static const u8 table[200]={48,48,48,49,48,50,48,51,48,52,48,53,48,54,48,55,48,56,48,57,49,48,49,49,49,50,49,51,49,52,49,53,49,54,49,55,49,56,49,57,50,48,50,49,50,50,50,51,50,52,50,53,50,54,50,55,50,56,50,57,51,48,51,49,51,50,51,51,51,52,51,53,51,54,51,55,51,56,51,57,52,48,52,49,52,50,52,51,52,52,52,53,52,54,52,55,52,56,52,57,53,48,53,49,53,50,53,51,53,52,53,53,53,54,53,55,53,56,53,57,54,48,54,49,54,50,54,51,54,52,54,53,54,54,54,55,54,56,54,57,55,48,55,49,55,50,55,51,55,52,55,53,55,54,55,55,55,56,55,57,56,48,56,49,56,50,56,51,56,52,56,53,56,54,56,55,56,56,56,57,57,48,57,49,57,50,57,51,57,52,57,53,57,54,57,55,57,56,57,57};
static u64 pairs(void){return (uptr)table;}
static u32 index_addr(u64 base,u64 idx,u32 limit){
 if(idx>=limit||base+(u64)limit>((u64)__builtin_wasm_memory_size(0)<<16))__builtin_trap();
 return (u32)(base+idx);
}
static u8 load_byte(u64 a){return *((const u8*)(uptr)a);}
static void store_byte(u64 a,u64 x){*(u8*)(uptr)a=(u8)x;}

static u64 spell(u64 p0,u64 p1,u64 p2);
static u64 put4(u64 p0,u64 p1,u64 p2);
static u64 put2(u64 p0,u64 p1,u64 p2);
static u64 spell(u64 p0,u64 p1,u64 p2){
u64 v[64]={p0,p1,p2},q[64]={0}; (void)q;
v[6]=v[1];q[6]=v[2];
v[4]=v[6];
v[5]=q[6];
{
for(;;){
v[7]=(u64)(v[5] >= 10000ULL);
if(v[7])
{
v[10]=v[4];
v[11]=(u64)(v[5] % 10000ULL);
v[9]=v[0];
v[12]=put4(v[9],v[10],v[11]);
v[5]=(u64)(v[5] / 10000ULL);
v[4]=(u32)(v[4] - 4ULL);
}else{
goto L1;
}
} 
} L1: ;
v[13]=(u64)(v[5] >= 100ULL);
if(v[13])
{
v[16]=v[4];
v[17]=(u64)(v[5] % 100ULL);
v[15]=v[0];
v[18]=put2(v[15],v[16],v[17]);
v[5]=(u64)(v[5] / 100ULL);
v[4]=(u32)(v[4] - 2ULL);
}else{
}
v[19]=(u64)(v[5] >= 10ULL);
if(v[19])
{
v[20]=v[0];
v[21]=put2(v[20],v[4],v[5]);
v[22]=(u32)(v[4] - 2ULL);
return v[22];
}else{
}
v[24]=(u8)v[5];
v[23]=(u8)(48ULL + v[24]);
v[25]=(u32)(v[4] - 1ULL);
v[32]=index_addr(v[0],v[25],48u);
store_byte(v[32],v[23]);
v[3]=(u32)(v[4] - 1ULL);
return v[3];
__builtin_trap();
}
static u64 put4(u64 p0,u64 p1,u64 p2){
u64 v[64]={p0,p1,p2},q[64]={0}; (void)q;
v[5]=(u64)(v[2] % 100ULL);
v[4]=v[0];
v[6]=put2(v[4],v[1],v[5]);
v[9]=(u32)(v[1] - 2ULL);
v[10]=(u64)(v[2] / 100ULL);
v[8]=v[0];
v[11]=put2(v[8],v[9],v[10]);
return 0ULL;
__builtin_trap();
}
static u64 put2(u64 p0,u64 p1,u64 p2){
u64 v[64]={p0,p1,p2},q[64]={0}; (void)q;
v[4]=(u32)v[2];
v[3]=(u32)(2ULL * v[4]);
v[6]=pairs();
v[7]=v[3];
v[19]=index_addr(v[6],v[7],200u);
v[5]=load_byte(v[19]);
v[8]=(u32)(v[1] - 2ULL);
v[19]=index_addr(v[0],v[8],48u);
store_byte(v[19],v[5]);
v[10]=pairs();
v[11]=(u32)(v[3] + 1ULL);
v[19]=index_addr(v[10],v[11],200u);
v[9]=load_byte(v[19]);
v[12]=(u32)(v[1] - 1ULL);
v[19]=index_addr(v[0],v[12],48u);
store_byte(v[19],v[9]);
return 0ULL;
__builtin_trap();
}

__attribute__((export_name("original_decimal_spell")))
u32 original_decimal_spell(u32 window,u32 end,u64 n){
 if(window<131072u||end<20u||end>48u||(u64)window+48u>((u64)__builtin_wasm_memory_size(0)<<16))__builtin_trap();
 return (u32)spell(window,end,n);
}
