#[path="windows_span.rs"]
mod windows_span;
fn main(){
    let mut a=windows_span::Arena::reserve(1024).unwrap();
    let _=a.with_window(0,|w|{
        a.native_commit_through(65536).unwrap();
        w[0].set(7);
    });
}
