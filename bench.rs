#[path = "side.rs"] mod side;
fn main() {
    let mode=std::env::args().nth(1).unwrap();
    let (size, frame, sigma, count) = match mode.as_str() {
        "avatar" => ((108u32,108u32), [108.,108.], 0.128, 48),
        "grid" => ((900,680), [1800.,1360.], 8., 28),
        "crop" => ((100,4096), [100.,100.], 0.25, 30),
        _ => unreachable!(),
    };
    let picture=if mode=="crop" { [0.,-3996.,100.,4096.] } else { [0.,0.,frame[0],frame[1]] };
    let shape=side::Shape::new(frame,picture,sigma).unwrap();
    let data: Vec<_> = (0..size.0*size.1).map(|i| [i*37, i*91, i*53, i*17].map(|v| v as u8)).collect();
    let now=std::time::Instant::now();
    let mut hash=0;
    for _ in 0..count {
        let out=side::blur(std::hint::black_box(&data),size,true,shape).unwrap();
        hash=std::hint::black_box(out.pixels).iter().fold(0u64,|sum,&v| sum.wrapping_mul(31).wrapping_add(v as u64));
    }
    println!("{} {} {}",mode,hash,now.elapsed().as_micros()/count);
}