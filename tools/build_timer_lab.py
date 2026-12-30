"""用示例 A 生成浏览器改版所需的原生记录和校验值。仅限固定的单板、单页工程。"""
import base64
import hashlib
import json
from pathlib import Path
import sys
import zipfile
import zlib
from itertools import product

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent"))
import nativepatch as native
import boardreview

SITE = ROOT / "docs/watch"
CASE = ROOT / "cases/A/out"
R = [100, 22, 27, 33, 39, 47, 56, 68, 82, 120, 150, 180, 220]
C = [4.7, 1, 1.5, 2.2, 3.3, 6.8, 10]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def build():
    values = native.inventory(CASE)
    assert native.timing_parts(CASE, values) == ("R5", "R6", "C5")
    assert [values[k] for k in ("R5", "R6", "C5")] == ["100k", "100k", "4.7uF"]
    assert not boardreview.inspect(CASE, with_pins=False)["errors"]
    index, pcb, sch = native.files(CASE)
    entries = [index, pcb, sch, sch.with_name("Schematic1.ecfg"), sch.with_name("Schematic1.evar")]
    files = []
    with zipfile.ZipFile(SITE / "WishBoard-A.zip") as archive:
        assert sorted(archive.namelist()) == sorted(p.relative_to(ROOT).as_posix() for p in entries)
        for path in entries:
            name = path.relative_to(ROOT).as_posix()
            data = path.read_bytes()
            # 统一 Git 对文本文件的行尾处理，保留原始工程中的其他字节。
            from_zip = archive.read(name)
            assert data.replace(b"\r\n", b"\n") == from_zip.replace(b"\r\n", b"\n")
            data = from_zip
            item = {"name": name, "text": data.decode("utf8"), "hash": digest(data)}
            if path in (pcb, sch):
                original = data.splitlines(keepends=True)
                assert b"".join(original) == data
                updates = {}
                for ref, options, unit in [("R6", R[1:], "k"), ("C5", C[1:], "uF")]:
                    for value in options:
                        label = f"{value:g}{unit}"
                        changes = {ref: label}
                        undo = {ref: values[ref]}
                        block = native.rewrite(data, changes, undo)[0]
                        native.prove(data, block, changes, undo)
                        rows = block.splitlines(keepends=True)
                        assert len(rows) == len(original)
                        changed = [[i, b.decode("utf8")] for i, (a,b) in enumerate(zip(original,rows)) if a != b]
                        assert changed
                        updates[ref + "=" + label] = changed
                expected = {}
                for r, c in product(R, C):
                    edits = {k:v for k,v in (("R6", f"{r:g}k"), ("C5", f"{c:g}uF")) if v != values[k]}
                    rows = original.copy()
                    for ref, label in edits.items():
                        for i, line in updates[ref + "=" + label]:
                            assert rows[i] == original[i]
                            rows[i] = line.encode()
                    new = b"".join(rows)
                    # 两个器件同时更新时也要做整份文件的逆向核对。
                    if edits:
                        native.prove(data, new, edits, {k:values[k] for k in edits})
                    expected[f"{r:g}/{c:g}"] = digest(new)
                item.update(edits=updates, expected=expected)
            files.append(item)
    obj = dict(resistors=R, capacitors=C, files=files)
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()
    payload = base64.b64encode(zlib.compress(raw, 9)).decode()
    return '// 由 tools/build_timer_lab.py 从案例 A 生成，请勿手工修改。\nconst timerSource = "' + payload + '";\n'


if __name__ == "__main__":
    result = build()
    path = SITE / "timer-data.js"
    if "--check" in sys.argv:
        # Python 跨平台可能使用不同版本的 zlib，比较解压后的实际数据。
        def unpack(s):
            return zlib.decompress(base64.b64decode(s.split('"')[1]))
        assert unpack(path.read_text(encoding="utf8")) == unpack(result)
    else:
        path.write_text(result, encoding="utf8", newline="\n")
    print(f"示例 A 的 {len(R) * len(C)} 组标称值已核对原理图与 PCB 记录。")
