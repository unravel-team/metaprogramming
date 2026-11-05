use std::{env, fs};

fn main() {
    println!("cargo:rerun-if-changed=VERSION");
    println!("cargo:rerun-if-env-changed=BUILD_VERSION");
    let base = fs::read_to_string("VERSION").expect("read VERSION");
    let version =
        env::var("BUILD_VERSION").unwrap_or_else(|_| format!("{}.0-unknown", base.trim()));
    println!("cargo:rustc-env=SCAFFOLD_VERSION={version}");
}
