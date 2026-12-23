pub fn check() {
    let ids = [1_u64, 42, 1 << 48, u64::MAX];
    let mut comparisons = 0;
    for mask in 0..16 {
        for code in 0..81 {
            let mut base = Table::<[u8]>::default();
            let mut edits = Edits::<[u8]>::default();
            let mut expected = std::collections::BTreeMap::new();
            for (i, id) in ids.into_iter().enumerate() {
                let item = (19, Rc::<[u8]>::from([i as u8, 41]));
                if mask & (1 << i) != 0 {
                    base.insert(id, item.clone());
                    expected.insert(id, item);
                }
                match (code / 3_usize.pow(i as u32)) % 3 {
                    1 => {
                        edits.0.insert(id, None);
                        expected.remove(&id);
                    }
                    2 => {
                        let item = (27, Rc::<[u8]>::from([i as u8, 83]));
                        edits.0.insert(id, Some(item.clone()));
                        expected.insert(id, item);
                    }
                    _ => {}
                }
            }
            for id in ids.into_iter().chain([0]) {
                let actual = edits.get(&base, id);
                let wanted = expected.get(&id);
                assert_eq!(actual, wanted, "lookup mismatch mask={mask} edits={code} key={id}");
                if let (Some((_, a)), Some((_, b))) = (actual, wanted) {
                    assert!(Rc::ptr_eq(a,b));
                }
                comparisons += 1;
            }
        }
    }
    assert_eq!(comparisons, 6480);
    println!("lookup oracle {comparisons} passed");
}
