#!/usr/bin/env python3
"""静的サイトの sitemap と HTML ファイルの整合性を検査する（sitemap の URL の実在、title、lastmod の形式、載せ忘れ）。"""

from __future__ import annotations

import argparse
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
import sys
from urllib.parse import unquote, urlparse
import xml.etree.ElementTree as ET


SITE_HOST = "ryo-lab.dev"
SITEMAP_NAMESPACE = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
# sitemap に載せない HTML（検索に出さないもの、所有権確認用のファイル）
SITEMAP_EXEMPT_PREFIXES = ("google",)


class TitleParser(HTMLParser):
    """HTML から title 要素のテキストを抽出する。"""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_title = False
        self.title_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "title":
            self.in_title = True

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self.in_title = False

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)

    @property
    def title(self) -> str:
        return " ".join(" ".join(self.title_parts).split())


class RobotsParser(HTMLParser):
    """HTML の robots メタタグに noindex があるかを調べる。"""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.noindex = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != "meta":
            return
        values = {name.lower(): (value or "") for name, value in attrs}
        if values.get("name", "").lower() == "robots" and "noindex" in values.get("content", "").lower():
            self.noindex = True


def resolve_site_path(root: Path, url_path: str) -> Path:
    """サイト内 URL のパスを対応するファイルパスに変換する。"""
    decoded_path = unquote(url_path)
    if not decoded_path.startswith("/") or "\\" in decoded_path:
        raise ValueError("URL パスが不正です")

    relative_path = decoded_path.lstrip("/")
    if not relative_path or relative_path.endswith("/"):
        relative_path += "index.html"

    target = (root / relative_path).resolve()
    try:
        target.relative_to(root.resolve())
    except ValueError as exc:
        raise ValueError("サイトルート外を参照しています") from exc
    return target


def check_site(root: Path) -> list[str]:
    errors: list[str] = []
    sitemap_path = root / "sitemap.xml"

    if not sitemap_path.is_file():
        return ["sitemap.xml が見つかりません"]

    try:
        sitemap = ET.parse(sitemap_path).getroot()
    except ET.ParseError as exc:
        return [f"sitemap.xml の XML 形式が不正です: {exc}"]

    if sitemap.tag != f"{SITEMAP_NAMESPACE}urlset":
        return ["sitemap.xml のルート要素が urlset ではありません"]

    seen_urls: set[str] = set()
    url_elements = sitemap.findall(f"{SITEMAP_NAMESPACE}url")
    if not url_elements:
        errors.append("sitemap.xml に URL がありません")

    for index, url_element in enumerate(url_elements, start=1):
        loc_element = url_element.find(f"{SITEMAP_NAMESPACE}loc")
        url = (loc_element.text or "").strip() if loc_element is not None else ""
        label = f"sitemap.xml の {index} 件目"

        if not url:
            errors.append(f"{label}: loc がありません")
            continue

        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.netloc != SITE_HOST:
            errors.append(f"{label}: サイト外または HTTPS 以外の URL です: {url}")
            continue
        if parsed.query or parsed.fragment:
            errors.append(f"{label}: loc に query または fragment が含まれています: {url}")

        lastmod_element = url_element.find(f"{SITEMAP_NAMESPACE}lastmod")
        lastmod = (lastmod_element.text or "").strip() if lastmod_element is not None else ""
        if lastmod:
            try:
                if date.fromisoformat(lastmod) > date.today():
                    errors.append(f"{label}: lastmod が未来の日付です: {url} ({lastmod})")
            except ValueError:
                errors.append(f"{label}: lastmod が YYYY-MM-DD 形式ではありません: {url} ({lastmod})")

        if url in seen_urls:
            errors.append(f"sitemap.xml に URL が重複しています: {url}")
            continue
        seen_urls.add(url)

        try:
            target = resolve_site_path(root, parsed.path)
        except ValueError as exc:
            errors.append(f"{label}: {url}: {exc}")
            continue

        if not target.is_file():
            errors.append(f"sitemap の URL に対応するファイルがありません: {url} -> {target.relative_to(root)}")
            continue

        if target.suffix.lower() in {".html", ".htm"}:
            try:
                parser = TitleParser()
                parser.feed(target.read_text(encoding="utf-8"))
                parser.close()
            except (OSError, UnicodeError) as exc:
                errors.append(f"HTML を読み取れません: {target.relative_to(root)}: {exc}")
                continue

            if not parser.title:
                errors.append(f"title が空、または存在しません: {target.relative_to(root)}")

    errors.extend(find_pages_missing_from_sitemap(root, seen_urls))
    return errors


def find_pages_missing_from_sitemap(root: Path, sitemap_urls: set[str]) -> list[str]:
    """公開している HTML のうち、sitemap に載っていないものを返す。"""
    errors: list[str] = []
    for path in sorted(root.rglob("*.html")):
        relative = path.relative_to(root)
        if any(part.startswith(".") or part == "node_modules" for part in relative.parts):
            continue
        if path.name.startswith(SITEMAP_EXEMPT_PREFIXES):
            continue

        url_path = relative.as_posix()
        if url_path.endswith("index.html"):
            url_path = url_path[: -len("index.html")]
        if f"https://{SITE_HOST}/{url_path}" in sitemap_urls:
            continue

        try:
            parser = RobotsParser()
            parser.feed(path.read_text(encoding="utf-8"))
            parser.close()
        except (OSError, UnicodeError) as exc:
            errors.append(f"HTML を読み取れません: {relative}: {exc}")
            continue
        if not parser.noindex:
            errors.append(f"sitemap に載っていない HTML があります（載せないなら noindex を付けてください）: {relative}")
    return errors


def check_promo(root: Path) -> list[str]:
    """promo/games.json（旧版アプリ向け）が promo/apps.json（正本）から作った内容と一致するか確認する。"""
    script = root / "scripts" / "build_promo_games.py"
    if not script.exists() or not (root / "promo" / "apps.json").exists():
        return []
    import subprocess

    result = subprocess.run([sys.executable, str(script), "--check"], capture_output=True, text=True)
    if result.returncode != 0:
        return [result.stdout.strip() or result.stderr.strip() or "promo の整合性検査に失敗しました"]
    return []


def check_asset_stamps() -> list[str]:
    """CSS / JS の ?v=（内容のハッシュ）が最新か。古ければ scripts/stamp_assets.py の実行を促す。"""
    import subprocess

    result = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("stamp_assets.py")), "--check"],
        capture_output=True, text=True, encoding="utf-8",
        env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"},
    )
    if result.returncode == 0:
        return []
    files = [line for line in result.stdout.splitlines() if line.strip()]
    return [f"{f}: CSS/JS の ?v= が古い・未付与です（python scripts/stamp_assets.py を実行）" for f in files]


def main() -> int:
    parser = argparse.ArgumentParser(description="sitemap と静的 HTML の整合性を検査します")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1],
                        help="サイトのルートディレクトリ（省略時はリポジトリルート）")
    args = parser.parse_args()

    root = args.root.resolve()
    errors = check_site(root)
    errors.extend(check_promo(root))
    errors.extend(check_asset_stamps())
    if errors:
        print(f"検査失敗: {len(errors)} 件")
        for error in errors:
            print(f"- {error}")
        return 1

    print("検査成功: sitemap の URL、参照先ファイル、HTML title、登録漏れに問題はありません")
    return 0


if __name__ == "__main__":
    sys.exit(main())
