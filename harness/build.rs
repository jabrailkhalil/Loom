use std::{env, fs, path::PathBuf};

fn main() {
    const SOURCE: &str = "../source/Devkit/android/src/gpu.rs";
    println!("cargo:rerun-if-changed={SOURCE}");
    println!("cargo:rustc-check-cfg=cfg(has_stop_table)");
    let gpu = fs::read_to_string(SOURCE).unwrap();
    if let Some(start) = gpu.find("fn stop_resources(") {
        let function = gpu[start..].split_once("\n}").unwrap().0;
        let output = PathBuf::from(env::var_os("OUT_DIR").unwrap()).join("bindings.rs");
        fs::write(output, format!("{function}\n}}\n")).unwrap();
        println!("cargo:rustc-cfg=has_stop_table");
    }
}
