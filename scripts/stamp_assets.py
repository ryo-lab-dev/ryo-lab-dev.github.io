#!/usr/bin/env python3
"""HTML が読む自サイトの CSS / JS に、キャッシュ対策のパラメータ（?v=内容のハッシュ）を付ける。

- ファイルの中身から計算するので、手で更新しなくてよい。中身が変わったファイルだけ値が変わる。
- 改行コード（CRLF / LF）の違いは無視する（Windows と CI で同じ値になる）。
- 使い方:
    python scripts/stamp_assets.py          # HTML を書き換える（変えたファイルを表示）
    python scripts/stamp_assets.py --check  # 書き換えずに、古い・未付与があれば exit 1
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {"node_modules", "_worker", ".git", ".claude"}
# href="…css" / src="…js"（外部 URL・// 始まりは対象外。既存の ?… は置き換える）
REF = re.compile(r'(?P<attr>\b(?:href|src)=")(?P<path>(?!https?:|//|data:)[^"?#]+\.(?:css|js))(?:\?[^"#]*)?(?P<frag>#[^"]*)?"')


def file_hash(path: Path) -> str:
    data = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha1(data).hexdigest()[:8]


def stamp_text(html_path: Path, text: str) -> str:
    def repl(m: re.Match[str]) -> str:
        target = (html_path.parent / m.group("path")).resolve()
        if not target.is_file():
            return m.group(0)
        return f'{m.group("attr")}{m.group("path")}?v={file_hash(target)}{m.group("frag") or ""}"'

    return REF.sub(repl, text)


def html_files() -> list[Path]:
    return [p for p in sorted(ROOT.rglob("*.html")) if not SKIP_DIRS & set(p.relative_to(ROOT).parts)]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="書き換えずに、古い・未付与を報告する")
    args = parser.parse_args()

    changed: list[Path] = []
    for path in html_files():
        raw = path.read_bytes()
        text = raw.decode("utf-8")
        new = stamp_text(path, text)
        if new != text:
            changed.append(path)
            if not args.check:
                path.write_bytes(new.encode("utf-8"))

    for path in changed:
        print(path.relative_to(ROOT).as_posix())
    if args.check and changed:
        print("\n上のファイルの CSS / JS の ?v= が古いか未付与です。python scripts/stamp_assets.py を実行してください。", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
