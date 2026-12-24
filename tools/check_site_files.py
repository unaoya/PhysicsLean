"""組み立て済みの配信ディレクトリと、点検した公開用ファイルの一覧・中身を照合する。"""
from filecmp import cmp
import os
from pathlib import Path
import subprocess
import sys
from unicodedata import normalize


def paths(args):
    files = subprocess.check_output(["git", "ls-files", "-z", "--", *args])
    for raw in files.split(b"\0"):
        if raw:
            yield Path(os.fsdecode(raw))


def main():
    root = Path(sys.argv[1])
    if root.is_symlink() or not root.is_dir():
        raise SystemExit("配信フォルダが見つからないか、リンクになっています")
    expected = {}
    for src in paths(sys.argv[2:]):
        if src.parts[0] == "site":
            out = src.relative_to("site")
        elif src.parts[0] == "docs":
            if src.suffix == ".tex":
                continue
            out = Path("pdf") / src.name
        else:
            out = src
        key = normalize("NFC", str(out))
        if key in expected or key == ".nojekyll":
            raise SystemExit(f"配信先が重複しています　{out}")
        expected[key] = src
    if not (root / ".nojekyll").is_file() or (root / ".nojekyll").stat().st_size:
        raise SystemExit("空の .nojekyll がありません")
    count = len(expected)
    for item in root.rglob("*"):
        name = normalize("NFC", str(item.relative_to(root)))
        if item.is_symlink():
            raise SystemExit(f"配信対象にシンボリックリンクがあります　{name}")
        if item.is_dir() or name == ".nojekyll":
            continue
        source = expected.pop(name, None)
        if source is None:
            raise SystemExit(f"配信対象外のファイルです　{name}")
        if source.is_symlink() or not cmp(source, item, shallow=False):
            raise SystemExit(f"配信元と内容が異なります　{name}")
    if expected:
        raise SystemExit(f"配信物に欠落があります　{', '.join(sorted(expected))}")
    print(f"  公開用の {count} 本と .nojekyll を確認")


if __name__ == "__main__":
    main()
