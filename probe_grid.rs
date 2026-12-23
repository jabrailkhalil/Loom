#![forbid(unsafe_code)]
#![allow(dead_code)]
extern crate self as gpui;
use std::{hint::black_box, time::Instant};
#[derive(Clone, Copy, Default)] pub enum CornerCurve { #[default] Circular, Continuous }
#[derive(Clone, Copy)] pub struct DevicePixels(pub i32);
#[derive(Clone, Copy)] pub struct Size<T>{pub width:T,pub height:T}
pub fn size(width:DevicePixels,height:DevicePixels)->Size<DevicePixels>{Size{width,height}}
mod frame {
    use std::rc::Rc;
    use gpui::CornerCurve;
    pub struct Texture;
    pub struct Glyph;
    include!("read.rs");
}
mod base {include!("base.rs");}
mod head {include!("head.rs");}
const VIEW:Size<DevicePixels>=Size {width:DevicePixels(900),height:DevicePixels(1450)};
fn enc(op:u32,payload:&[f32])->Vec<u8> {
    let n=8+4*payload.len();
    let mut out=Vec::with_capacity(n);
    out.extend(op.to_le_bytes());
    out.extend((n as u32).to_le_bytes());
    for x in payload { out.extend(x.to_le_bytes()); }
    out
}
fn transforms(i:usize,mode:usize)->Vec<u8>{
    let sx=(1.+(i%31)as f32/35.) * if mode==2 && i%5==2 {-1.} else {1.};
    let k=if mode==2 && i%3==1 {0.037} else {0.};
    enc(11,&[sx,k,-k,sx,8.,-(((i*37)%974)as f32)])
}
macro_rules! inputs {($name:ident,$kind:ident)=>{
    fn $name(n:usize) -> $kind::List {
        let mut tiles=$kind::List::default();
        for j in 0..n {
            let mut item=[0.;16];
            item[..4].copy_from_slice(&[(j%16)as f32*32.,(j/16)as f32*29.,30.,27.]);
            tiles.push(3,&enc(3,&item),None,None,None,None).unwrap();
        }
        tiles.link(VIEW,1.).unwrap();
        tiles
    }
}}
inputs!(source_base,base);
inputs!(source_head,head);
macro_rules! pipeline {($name:ident,$kind:ident)=>{
    fn $name(frame:&mut $kind::List, tiles:&$kind::List, transform:&[u8], end:&[u8], retained:bool) {
        frame.clear();
        frame.push(11,transform,None,None,None,None).unwrap();
        if retained {
            frame.keep(tiles,0,tiles.items.len()).unwrap();
        } else {
            for j in 0..tiles.items.len() { frame.push(3,tiles.raw(j),None,None,None,None).unwrap(); }
        }
        frame.push(12,end,None,None,None,None).unwrap();
        frame.link(VIEW,1.).unwrap();
    }
}}
pipeline!(before,base);
pipeline!(after,head);
fn main() {
    let pop=enc(12,&[]);
    for n in [64,2048] {
        let b=source_base(n);
        let h=source_head(n);
        let mut x=base::List::default();
        let mut y=head::List::default();
        for mode in [1,2] {
            let frames:Vec<_>=(0..128).map(|i|transforms(i,mode)).collect();
            for frame in &frames {
                before(&mut x,&b,frame,&pop,false);
                for keep in [false,true] {
                    after(&mut y,&h,frame,&pop,keep);
                    assert_eq!(x.bytes(),y.bytes());
                    assert_eq!(x.items.len(),y.items.len());
                    for (l,r) in x.items.iter().zip(&y.items){
                        assert_eq!((l.world,l.end,l.split),(r.world,r.end,r.split));
                    }
                }
            }
            println!("GRID verified {n} mode {mode}");
            for retained in [true,false] {
                for iter in 0..20 {
                    let is_base=iter%4==0 || iter%4==3;
                    let count=1_048_576/n;
                    let start=Instant::now();
                    for i in 0..count {
                        let t=black_box(&frames[i%frames.len()]);
                        if is_base {
                            before(&mut x,&b,t,&pop,retained);
                            black_box(&x);
                        }else{
                            after(&mut y,&h,t,&pop,retained);
                            black_box(&y);
                        }
                    }
                    println!("BENCH {n} {mode} {retained} {} {}",if is_base {"base"} else {"head"},start.elapsed().as_nanos()/count as u128);
                }
            }
        }
    }
}
