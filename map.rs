use std::{hint::black_box, time::Instant};
#[derive(Clone,Copy,Debug)] struct Transform {sx:f32, sy:f32, kx:f32, ky:f32, tx:f32, ty:f32}
type Area=[f32;4];
MAP_FUNCTIONS
fn main() {
    let mut state=0x8cadbded55u64;
    let mut rand=|| {state=state.wrapping_mul(6364136223846793005).wrapping_add(1); (state>>32) as u32};
    let mut checked=0;
    let mut signed_zeros=0;
    for i in 0..400000 {
        let mut val=||{let w=rand();match i%5 {0=>f32::from_bits(w),1=>[0.,-0.,f32::NAN,f32::INFINITY,f32::NEG_INFINITY,f32::MAX,-f32::MAX,f32::MIN_POSITIVE,1.,-1.][w as usize%10],_=>w as i32 as f32/8_000_000.}};
        let mut m=Transform{sx:val(),sy:val(),kx:0.,ky:0.,tx:val(),ty:val()};
        let mut a=[val(),val(),val(),val()];
        if i%3==0 {m.kx=val();m.ky=val();}
        if i%4!=0 {m.sx=m.sx.abs();m.sy=m.sy.abs();a[2]=a[2].abs();a[3]=a[3].abs();}
        let x=base(m,a);let y=head(m,a);
        assert_eq!(x,y,"{m:?} {a:?}");
        if x.map(|p|p.map(f32::to_bits))!=y.map(|p|p.map(f32::to_bits)) {signed_zeros+=1;}
        checked+=1;
    }
    println!("BOUNDS checked={checked} signed_zero_differences={signed_zeros}");
    let tiles:Vec<_>=(0..2048).map(|i|[(i%32) as f32*47.5-41.,(i/32) as f32*53.5-181.,45.,51.]).collect();
    for skew in [0.,0.07] {
        let m=Transform{sx:1.75,sy:0.875,kx:skew,ky:-skew,tx:87.45,ty:-22.3};
        for r in 0..12 {
            let start=Instant::now();
            let f=if r%4==0 || r%4==3 {base}else{head};
            let mut checksum=0.;
            for _ in 0..1200 {
                for &a in black_box(&tiles) {checksum+=black_box(f(black_box(m),a)).unwrap()[2];}
            }
            println!("MAP {skew} {} {} {}",if r%4==0 || r%4==3 {"base"}else{"head"},start.elapsed().as_nanos(),checksum);
        }
    }
}
