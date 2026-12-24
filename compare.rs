#[path = "original.rs"] mod original;
#[path = "updated.rs"] mod updated;

fn main() {
    let mut cases = 0;
    for (columns, rows) in [(1u32, 1u32), (1, 157), (37, 1), (65, 81), (24, 19), (245, 198), (17, 369)] {
        let data: Vec<_> = (0..columns*rows).map(|i| [i*37, i*91, i*53, i*17].map(|v| v as u8)).collect();
        for picture in [[0.,0.,60.,40.],[-31.,-13.,90.,70.],[12.,9.,30.,20.],[-80.,5.,81.,20.],
                        [70.,0.,60.,40.],[0.,80.,25.,50.],[-0.625,-210.125,60.125,250.5],
                        [59.125,39.375,20.25,68.875],[-0.875,-0.75,61.125,40.5]] {
            for sigma in [0.125, 0.62, 1.3, 2., 4.7, 18.] {
                for premultiplied in [false,true] {
                    let before = original::Shape::new([60.,40.],picture,sigma).unwrap();
                    let after = updated::Shape::new([60.,40.],picture,sigma).unwrap();
                    let a = original::blur(&data,(columns,rows),premultiplied,before).unwrap();
                    let b = updated::blur(&data,(columns,rows),premultiplied,after).unwrap();
                    assert_eq!((a.width,a.height,a.pixels.len()),(b.width,b.height,b.pixels.len()));
                    assert!(a.pixels == b.pixels,"{columns}x{rows}, {picture:?}, {sigma}, {premultiplied}");
                    let alpha_a = original::blur_last::<1>(&data,(columns,rows),premultiplied,before).unwrap();
                    let alpha_b = updated::blur_last::<1>(&data,(columns,rows),premultiplied,after).unwrap();
                    assert_eq!((alpha_a.width,alpha_a.height),(alpha_b.width,alpha_b.height));
                    assert!(alpha_a.pixels==alpha_b.pixels);
                    cases+=2;
                }
            }
        }
    }
    println!("Passed {cases} independent byte comparisons");
}