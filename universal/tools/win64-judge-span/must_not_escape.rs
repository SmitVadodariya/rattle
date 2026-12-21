#[path="windows_span.rs"]
mod windows_span;
fn main(){
    let a=windows_span::Arena::reserve(1024).unwrap();
    let _escaped=a.with_window(0,|w|w).unwrap();
}
