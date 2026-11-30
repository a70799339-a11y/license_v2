//! T9 跨语言验签契约向量（cargo test 自动跑，CI/build.bat alltest 均覆盖）
//! 向量由 tests/gen_cross_vectors.py（Python 签发侧）确定性生成，详见 docs/10 类型契约章节。

#[test]
fn cross_language_contract_vectors() {
    let dir = format!("{}/tests/vectors", env!("CARGO_MANIFEST_DIR"));
    match license_core::check_contract_vectors(&dir) {
        Ok(n) => println!("契约向量 {n} 例全过（ok 必过 / mismatch 必拒）"),
        Err(e) => panic!("契约向量未达预期:\n{e}"),
    }
}
