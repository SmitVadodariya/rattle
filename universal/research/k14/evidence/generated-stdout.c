
/* Generated from the authenticated MIR by lower.py. Not a public Rattle ABI. */
typedef __UINT32_TYPE__ u32;
typedef __INT32_TYPE__ i32;
typedef __UINT64_TYPE__ u64;
typedef struct {u32 w[8];} V;
extern i32 write_linux_stdout_boundary(u32 fd,u32 start,u32 len);
static V scalar(u32 a){return (V){{a}};}
static V with(V base,u32 off,u32 n,V v) {
 if(off+n>8)__builtin_trap();
 for(u32 i=0;i<n;i++)base.w[off+i]=v.w[i];
 return base;
}
static V field(V base,u32 off,u32 n) {
 V out={{0}};
 if(off+n>8)__builtin_trap();
 for(u32 i=0;i<n;i++)out.w[i]=base.w[off+i];
 return out;
}
static u32 checked_sub(u32 a,u32 b){if(a<b)__builtin_trap();return a-b;}
/* Pinned core::slice::element specializes to 1-byte u8; typed pointer provenance
 * is confined to the sole exported bounded span. One-past extent is allowed. */
static V element_u8(V ptr,V index){
 if(ptr.w[0]+index.w[0]<ptr.w[0])__builtin_trap();
 return scalar(ptr.w[0]+index.w[0]);
}

static V writedirect(V p0,V p1,V *residual);
static V writeonce(V p0,V p1);
static V iowrite(V p0,V p1);
static V iodecode(V p0);
static V linuxwrite(V p0,V p1);
static V startfor(V p0,V p1);
static V asptr(V p0);
static V slicelen(V p0);
static V splitat(V p0,V p1);
static V writedirect(V p0,V p1,V *residual){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
slots[1]=p1;
{
for (;;) {
v[3]=field(slots[1],0,2);
v[5]=slicelen(v[3]);
v[4]=scalar(v[5].w[0]==scalar(0u).w[0]);
if (v[4].w[0])
{
v[6]=with(scalar(0u),1,1,scalar(0u));
*residual=slots[1];
return v[6];
} else {
}
slots[7]=scalar(0);{
v[22]=field(v[3],1,1);
v[20]=field(v[3],0,1);
v[8]=with(with(scalar(0u),0,1,v[20]),1,1,v[22]);
v[9]=writeonce(v[0],v[8]);
slots[7]=with(slots[7],0,3,v[9]);
{
{
v[23]=scalar(slots[7].w[0]);
switch(v[23].w[0]) {
case 0u:{
v[11]=field(slots[7],1,1);
switch(v[11].w[0]) {
case 0u:{
v[14]=scalar(0u);
v[13]=with(scalar(1u),1,2,v[14]);
*residual=slots[1];
return v[13];
break;}
default:{
v[15]=field(slots[7],1,1);
slots[17]=scalar(0);{
v[18]=splitat(v[3],v[15]);
slots[17]=with(slots[17],0,4,v[18]);
v[22]=field(slots[17],3,1);
v[20]=field(slots[17],2,1);
v[16]=with(with(scalar(0u),0,1,v[20]),1,1,v[22]);
slots[1]=with(slots[1],0,2,v[16]);
}
goto L2;
break;}
}
break;}
case 1u:{
v[23]=scalar(slots[7].w[1]);
switch(v[23].w[0]) {
case 1u:{
v[12]=field(slots[7],2,1);
switch(v[12].w[0]) {
case 4u:{
goto L2;
break;}
default:{
v[10]=field(slots[7],1,2);
goto L3;
break;}
}
break;}
default:{
v[10]=field(slots[7],1,2);
goto L3;
break;}
}
break;}
default:{
__builtin_trap();
break;}
}
} L3: ;
v[19]=with(scalar(1u),1,2,v[10]);
*residual=slots[1];
return v[19];
} L2: ;
}
}
} 
__builtin_trap();
}
static V writeonce(V p0,V p1){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
v[1]=p1;
slots[3]=scalar(0);{
v[13]=field(v[1],1,1);
v[11]=field(v[1],0,1);
v[4]=with(with(scalar(0u),0,1,v[11]),1,1,v[13]);
v[6]=iowrite(v[0],v[4]);
slots[3]=with(slots[3],0,2,v[6]);
v[14]=scalar(slots[3].w[0]);
switch(v[14].w[0]) {
case 0u:{
v[7]=field(slots[3],1,1);
v[2]=with(scalar(0u),1,1,v[7]);
break;}
case 1u:{
v[5]=field(slots[3],1,1);
switch(v[5].w[0]) {
case 9u:{
v[8]=slicelen(v[1]);
v[2]=with(scalar(0u),1,1,v[8]);
break;}
default:{
v[9]=field(slots[3],1,1);
v[10]=with(scalar(1u),1,1,v[9]);
v[2]=with(scalar(1u),1,2,v[10]);
break;}
}
break;}
default:{
__builtin_trap();
break;}
}
}
return v[2];
__builtin_trap();
}
static V iowrite(V p0,V p1){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
v[1]=p1;
v[7]=field(v[1],1,1);
v[5]=field(v[1],0,1);
v[4]=with(with(scalar(0u),0,1,v[5]),1,1,v[7]);
v[3]=linuxwrite(v[0],v[4]);
v[2]=iodecode(v[3]);
return v[2];
__builtin_trap();
}
static V iodecode(V p0){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
v[2]=scalar((i32)v[0].w[0]<(i32)scalar(0u).w[0]);
if (v[2].w[0])
{
v[5]=scalar(0u-v[0].w[0]);
v[4]=scalar(v[5].w[0]&65535u);
v[3]=with(scalar(0u),0,1,v[4]);
v[1]=with(scalar(1u),1,1,v[3]);
} else {
v[6]=scalar(v[0].w[0]);
v[1]=with(scalar(0u),1,1,v[6]);
}
return v[1];
__builtin_trap();
}
static V linuxwrite(V p0,V p1){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
v[1]=p1;
v[3]=asptr(v[1]);
v[4]=slicelen(v[1]);
v[6]=startfor(v[3],v[4]);
v[5]=v[6];
v[2]=scalar((u32)write_linux_stdout_boundary(v[0].w[0],v[5].w[0],v[4].w[0]));
return v[2];
__builtin_trap();
}
static V startfor(V p0,V p1){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
v[1]=p1;
v[3]=scalar(v[1].w[0]==scalar(0u).w[0]);
if (v[3].w[0])
{
v[4]=scalar(1u);
return v[4];
} else {
}
v[2]=v[0];
return v[2];
__builtin_trap();
}
static V asptr(V p0){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
v[2]=field(v[0],0,1);
v[1]=v[2];
return v[1];
__builtin_trap();
}
static V slicelen(V p0){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
v[1]=field(v[0],1,1);
return v[1];
__builtin_trap();
}
static V splitat(V p0,V p1){
V v[64]={0},slots[64]={0}; (void)slots;
v[0]=p0;
v[1]=p1;
v[3]=field(v[0],0,1);
v[4]=field(v[0],1,1);
v[5]=element_u8(v[3],v[1]);
v[7]=with(with(scalar(0u),0,1,v[3]),1,1,v[1]);
v[14]=field(v[7],1,1);
v[12]=field(v[7],0,1);
v[6]=with(with(scalar(0u),0,1,v[12]),1,1,v[14]);
v[10]=v[5];
v[11]=scalar(checked_sub(v[4].w[0],v[1].w[0]));
v[9]=with(with(scalar(0u),0,1,v[10]),1,1,v[11]);
v[14]=field(v[9],1,1);
v[12]=field(v[9],0,1);
v[8]=with(with(scalar(0u),0,1,v[12]),1,1,v[14]);
v[2]=with(with(scalar(0u),0,2,v[6]),2,2,v[8]);
return v[2];
__builtin_trap();
}

/* The private test ABI packs status in the high 32 and bytes-left in the low
 * half. A semantic variant, not the still-untested memory layout of the
 * language's Result<(),Option<Errno>>. Neither bytes nor errno are rewritten. */
__attribute__((export_name("write_directly_from_original_mir")))
u64 write_directly_from_original_mir(u32 fd, u32 pos, u32 len){
 V left={0};
 V input={{pos,len}};
 u64 end=(u64)pos+len;
 if(len!=0 && (pos==0 || end>((u64)__builtin_wasm_memory_size(0)*65536u))) __builtin_trap();
 V result=writedirect(scalar(fd),input,&left);
 if(left.w[1]>len || left.w[0]!=pos+(len-left.w[1]))__builtin_trap();
 u32 status;
 if(result.w[0]==0) { status=0; if(left.w[1]!=0)__builtin_trap(); }
 else if(result.w[0]==1 && result.w[1]==0)status=65536u;
 else if(result.w[0]==1 && result.w[1]==1 && result.w[2]>=1 && result.w[2]<=65535u)status=result.w[2];
 else __builtin_trap();
 return ((u64)status<<32)|left.w[1];
}
