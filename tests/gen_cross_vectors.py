#!/usr/bin/env python3
"""T9 跨语言验签契约向量生成器（Python 签发侧）。

生成 client/src-tauri/license-core/tests/vectors/ 下的契约用例：
  baseline / unicode / null_empty / float_common  → 预期 ok（两端规范化一致）
  float_exp / int_big                             → 预期 mismatch（跨语言断点实证，
                                                    即 docs/10「payload 字段类型契约」禁浮点/超大整数的依据）

用法：
  python3 tests/gen_cross_vectors.py           # 重新生成向量（确定性：同密钥同 payload → 同签名）
  python3 tests/gen_cross_vectors.py --check   # 重生成到临时目录与已提交向量逐字节比对 + Python 侧自验

⚠️ TEST 密钥对只用于签发本目录测试向量（任何人可验、无任何生产效力），严禁复用。
"""
import json
import os
import shutil
import sys
import tempfile

# ⚠️ TEST-ONLY 密钥对（签发契约测试向量）——绝非生产签名密钥，禁止用于任何真实授权
TEST_PRIV_HEX = "1e7564a58fd778c7e166e9d6b90463b5c49ba435cc08b90c9f58bf17e6328686"
TEST_PUB_HEX = "f5a0915c03991f2c94fa8d223b77fa76c75541bd1272fe75f4112cd5733c9bf7"

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VEC_DIR = os.path.join(REPO, "client", "src-tauri", "license-core", "tests", "vectors")
BACKEND = os.path.join(REPO, "backend")
sys.path.insert(0, BACKEND)

# license_crypto 经 .database 导入链要求 DATABASE_URL（engine 惰性建连不触库）——
# 纯签名向量生成不需要真库，给导入护栏即可；与生产签发同源不可改复制
os.environ.setdefault("DATABASE_URL", "postgresql://127.0.0.1/cross_vectors_import_guard")
from app.license_crypto import canonical_payload  # noqa: E402  与生产签发同源


def _sign(payload: dict) -> str:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    priv = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(TEST_PRIV_HEX))
    return priv.sign(canonical_payload(payload)).hex()


CASES = [
    ("baseline.json", "ok", "常规字段（字符串/整数/布尔/数组）", {
        "code": "LIC-2026-TEST01", "hotel_name": "契约测试店", "plan": "基础版",
        "issued_at": "2026-11-30", "expire_at": "2027-11-30",
        "max_devices": 10, "features": ["ai", "report"], "active": True, "grace_hours": 72,
    }),
    ("unicode.json", "ok", "Unicode：中文键/中文值/emoji（含代理对）两端原样 UTF-8 一致", {
        "酒店名称": "契约测试店·乙", "备注": "跨语言 🎉 emoji钥匙 🔑 中文混排",
        "状态": "生效中", "标签": ["华东", "🏢"], "等级": 3,
    }),
    ("null_empty.json", "ok", "空值边界：null/空串/空数组/空对象/零值/false 均一致", {
        "a_null": None, "b_empty_str": "", "c_empty_list": [], "d_empty_dict": {},
        "e_zero": 0, "f_false": False, "g_list": [None, "", 0], "h_nested": {"x": None},
    }),
    ("float_common.json", "ok", "常见浮点两端最短往返一致（仍属契约禁用类型，仅作行为实证）", {
        "a": 1.5, "b": -0.25, "c": 0.1, "d": 2.0,
    }),
    ("float_exp.json", "mismatch", "浮点形态断点实证：1e-5 两端序列化不一致（Python 1e-05 / Rust 0.00001），1e-7 同理（1e-07 / 1e-7）——契约禁止浮点的依据", {
        "a": 1e-5, "b": 1e-7,
    }),
    ("int_big.json", "mismatch", "超大整数断点：>u64 在 Rust 侧解析降级 f64——整数须限 64 位内的实证", {
        "a": 2 ** 64,
    }),
]


def build(out_dir: str) -> list:
    os.makedirs(out_dir, exist_ok=True)
    manifest_cases = []
    for fname, expect, desc, payload in CASES:
        doc = {
            "payload": payload,
            "signature": _sign(payload),
            "algorithm": "ed25519",
            "public_key": TEST_PUB_HEX,
        }
        with open(os.path.join(out_dir, fname), "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)
            f.write("\n")
        manifest_cases.append({"file": fname, "expect": expect, "desc": desc})
    manifest = {
        "note": "跨语言验签契约向量（TEST 密钥，无生产效力）；expect=ok 必须验签通过，mismatch 必须验签失败",
        "cases": manifest_cases,
    }
    with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return manifest_cases


def self_verify(out_dir: str) -> bool:
    """Python 签发侧自验：同源 canonical 复核签名（ok/mismatch 语义只在跨语言侧体现，
    Python 同源自验一律应通过——签名确为本载荷所签）"""
    from app.license_crypto import verify_license
    ok_all = True
    for fname, _expect, _desc, payload in CASES:
        with open(os.path.join(out_dir, fname), encoding="utf-8") as f:
            doc = json.load(f)
        good = verify_license(doc["payload"], doc["signature"], doc["public_key"]) \
            and doc["payload"] == payload
        print(f"  [{'PASS' if good else 'FAIL'}] py-self {fname}")
        ok_all = ok_all and good
    return ok_all


def main() -> int:
    if "--check" in sys.argv:
        tmp = tempfile.mkdtemp(prefix="xcvec_")
        try:
            build(tmp)
            diffs = []
            for fname in sorted(os.listdir(tmp)):
                a = open(os.path.join(tmp, fname), "rb").read()
                b_path = os.path.join(VEC_DIR, fname)
                if not os.path.exists(b_path):
                    diffs.append(f"{fname}: 已提交向量缺失")
                    continue
                if open(b_path, "rb").read() != a:
                    diffs.append(f"{fname}: 与重生成结果不一致")
            ok_self = self_verify(tmp)
            if diffs or not ok_self:
                for d in diffs:
                    print(f"  [FAIL] {d}")
                print("RESULT_JSON:" + json.dumps({"ok": False, "diffs": diffs, "py_self": ok_self},
                                                  ensure_ascii=False))
                return 1
            print(f"✓ 契约向量 {len(CASES)} 例确定性一致 + Python 签发侧自验全过")
            print("RESULT_JSON:" + json.dumps({"ok": True, "cases": len(CASES)}, ensure_ascii=False))
            return 0
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    build(VEC_DIR)
    print(f"✓ 已生成 {len(CASES)} 例契约向量 → {os.path.relpath(VEC_DIR, REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
