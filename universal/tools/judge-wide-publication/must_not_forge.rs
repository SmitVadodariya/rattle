mod heap_placement;
mod room_bounds;
mod value;
mod windows_span;
fn main(){
    let _forged=windows_span::LiveWide {
        owner:std::rc::Weak::new(),
        generation:std::rc::Weak::new(),
        start:0,end:1,value:value::Val(0),header:value::Header(0),
    };
}
