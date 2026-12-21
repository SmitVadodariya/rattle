// SPDX-License-Identifier: Apache-2.0
use super::*;
const DECOMMIT:u32=0x4000;
const FREE:u32=0x10000;

#[derive(Clone,Copy)]
struct PreparedHeap<'h>{base:usize,cells:&'h [Cell<u64>]}
impl<'h> PreparedHeap<'h>{
    fn range(self,wanted:Range<usize>)->&'h [Cell<u64>]{
        assert!(self.base<=wanted.start && wanted.end<=self.base+self.cells.len());
        &self.cells[(wanted.start-self.base)..(wanted.end-self.base)]
    }
}
struct Run<'h>(&'h [Cell<u64>]);
#[derive(Default)]
struct Meter{ticks:u64}
impl Meter{
    fn tick(&mut self,n:u64){self.ticks+=n;}
    fn too_wide(&self)->!{panic!("unexpected wide numeral")}
}
struct Machine<'h>{top:usize,heap:PreparedHeap<'h>,meter:Meter,header:Option<Header>,written:bool}
impl Machine<'_>{
    fn header(&self,_:Val)->Header{self.header.expect("copied verified native header")}
    fn heap_room(&self,end:usize){assert!(end<=self.heap.base+self.heap.cells.len());}
    fn commit(&mut self,header:Header,v:Val,_hash:u64,_youngest:usize)->Val{
        // Test-only publication: actual Linux Machine::commit is tested separately.
        self.heap.range(v.payload()-1..v.payload())[0].set(header.0);
        self.written=true;
        v
    }
}
include!("tracked_methods.inc");
fn put_header(a:&mut Arena,first:usize,header:Header){
    a.with_range(first-1..first,|s|s[0].set(header.0)).unwrap()
}
fn commit_hole(a:&mut Arena,start:usize){
    let pointer=a.base.as_ptr().wrapping_add(start*WORD_BYTES);
    assert_eq!(unsafe{VirtualAlloc(pointer.cast(),a.page,COMMIT,READ_WRITE)},pointer.cast());
}
fn drop_page(a:&mut Arena,start:usize){
    let pointer=a.base.as_ptr().wrapping_add(start*WORD_BYTES);
    assert_ne!(unsafe{VirtualFree(pointer.cast(),a.page,DECOMMIT)},0);
    assert_eq!(query(pointer.addr()).unwrap().state,RESERVE);
}

#[test]
fn actual_wide_limbs_and_parts_with_separate_header_and_payload_readiness(){
    let f=include_bytes!("fixture.bin");
    let words=f.chunks(8).map(|s|{
        let mut little=[0;8];
        little[..s.len()].copy_from_slice(s);
        u64::from_le_bytes(little)
    }).collect::<Vec<_>>();
    let mut a=Arena::reserve(1<<19).unwrap();
    let addr=a.base.as_ptr().addr();
    let per_page=a.page/WORD_BYTES;
    let first=per_page;
    let end=first+words.len();
    let ready=first-2..end;
    let original_header=Header::new(Kind::Big,words.len(),0);
    let v=Val::object(first,Tag::Lit,0);
    let no=|_: Header,_:&[Cell<u64>]|panic!("unvalidated native limbs escaped gate");
    assert_eq!(a.with_wide_limbs(v,ready.clone(),no),Err::<(),_>(SpanError::Uncommitted),"cold header");
    assert_eq!(a.with_wide_limbs(Val::nat(1),ready.clone(),no),Err::<(),_>(SpanError::Header));
    assert_eq!(a.with_wide_limbs(Val::object(0,Tag::Lit,0),ready.clone(),no),Err::<(),_>(SpanError::Publication));
    assert!(extent_end(usize::MAX,1).is_none());
    assert_eq!(a.with_wide_limbs(v,Range{start:end,end:first},no),Err::<(),_>(SpanError::Publication));
    a.native_commit_through(first).unwrap();
    put_header(&mut a,first,original_header);
    assert_eq!(a.with_wide_limbs(v,ready.clone(),no),Err::<(),_>(SpanError::Uncommitted),"valid header, cold payload");
    assert_eq!(a.with_wide_limbs(v,first-2..end-1,no),Err::<(),_>(SpanError::Publication),"good pages would not make this declared live interval longer");

    a.native_commit_through(end+10).unwrap();
    assert_eq!(a.with_wide_limbs(v,ready.clone(),no),Err::<(),_>(SpanError::Header),"committed all-zero payload is not canonical");
    let wide_input=words.len()+8;
    let got=a.with_range(first-2..first+wide_input,|w|{
        let mut m=Machine{top:first-2,heap:PreparedHeap{base:first-2,cells:w},meter:Meter::default(),header:None,written:false};
        let got=m.wide(wide_input,|i|words.get(i).copied().unwrap_or(0));
        assert!(m.written);
        assert_eq!(m.meter.ticks,wide_input as u64 / 8);
        assert_eq!(got,v);
        got
    }).unwrap();
    assert_eq!(got,v);
    let read=|a:&Arena| a.with_wide_limbs(v,ready.clone(),|header,w|{
        assert_eq!(header.0,original_header.0);
        assert_eq!(w.as_ptr().addr(),addr+first*WORD_BYTES);
        assert_eq!(w.as_ptr().addr()%WORD_BYTES,0);
        let m=Machine{top:end,heap:PreparedHeap{base:first,cells:w},meter:Meter::default(),header:Some(header),written:false};
        let limbs=m.parts(v).0;
        assert_eq!(limbs.len(),words.len());
        assert!(limbs.iter().zip(&words).all(|(c,w)|c.get()==*w));
        let mut bytes=limbs.iter().flat_map(|x|x.get().to_le_bytes()).collect::<Vec<_>>();
        bytes.truncate(f.len());
        bytes
    });
    assert_eq!(read(&a).unwrap(),f);
    let wrong=[Header((original_header.0 & !255)|255),Header::new(Kind::Str,words.len(),0),Header::new(Kind::Big,0,0),Header::new(Kind::Big,words.len(),1)];
    for header in wrong{
        put_header(&mut a,first,header);
        assert_eq!(a.with_wide_limbs(v,ready.clone(),no),Err::<(),_>(SpanError::Header));
    }
    put_header(&mut a,first,original_header);

    // A high-water counter doesn't certify a currently present header word.
    drop_page(&mut a,0);
    assert_eq!(a.with_range(first..first+1,|w|w[0].get()),Ok(words[0]));
    assert_eq!(read(&a),Err(SpanError::Uncommitted));
    commit_hole(&mut a,0);
    put_header(&mut a,first,original_header);
    let gap=3*per_page;
    let gap_end=gap+per_page;
    assert!(first<gap && gap_end<end);
    drop_page(&mut a,gap);
    assert_eq!(read(&a),Err(SpanError::Uncommitted));
    assert_eq!(a.with_range(first..gap,|w|w[w.len()-1].get()),Ok(words[gap-first-1]));
    assert_eq!(a.with_range(gap_end..end,|w|w[0].get()),Ok(words[gap_end-first]));
    commit_hole(&mut a,gap);
    a.with_range(gap..gap_end,|w|w.iter().zip(&words[gap-first..gap_end-first]).for_each(|(c,x)|c.set(*x))).unwrap();
    let out=read(&a).unwrap();
    assert_eq!(out,f);
    assert_eq!(query(addr+a.committed).unwrap().state,RESERVE);
    drop(a);
    assert_eq!(query(addr).unwrap().state,FREE);
    std::fs::write(std::env::var_os("WIDE_OUTPUT").unwrap(),out).unwrap();
    println!("bounded_wide source_bytes={} real_parts={first}..{end} parts_count={} tracked_callers=2 exact_kind_and_aux=true malformed_headers=4 cold_header_and_payload_rejected=true short_publication_rejected=true zero_noncanonical_rejected=true verified_alignment=8 checked_overflow=true separate_header_hole=true separate_payload_hole={gap}..{gap_end} exact_source=true final_owner_free=true",f.len(),words.len());
}
