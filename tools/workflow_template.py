"""非公開の数学プロジェクト用に、空の作業場所を新しいディレクトリに作る。"""
import argparse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
# 記録や過去の依頼をコピーしない。共通文書と空のひな形だけを指定する。
COMMON = (
    "AGENTS.md",
    "tools/relay.py",
    "tools/dashboard.py",
    "tools/dashboard.html",
    "tools/作業一覧.command",
    "tools/bilingual.py",
    "tools/bilingual_sources.py",
    "tools/bilingual.html",
    "翻訳/README.md",
    "翻訳/日英の照合.command",
    "作業/運用.md",
    "作業/ひな形/README.md",
    "作業/ひな形/共同対話.md",
    "作業/ひな形/連絡帳.md",
    "作業/ひな形/作業一覧.md",
    "作業/ひな形/議題.md",
    "作業/ひな形/個別の記録.md",
    "作業/ひな形/まとめ.md",
    "作業/ひな形/数学の問い.md",
)
BLANK = {
    "作業/課題.md": """# 課題一覧

[書き方](ひな形/作業一覧.md) ・ [依頼一覧](依頼.md) ・ [ダッシュボード](ダッシュボード.html)

| ID | 発見日 | 分野 | 課題 | 状態 | 解決を判断する目安 | 関連依頼 | 出典・確認の記録 |
|---|---|---|---|---|---|---|---|
""",
    "作業/連絡帳/README.md": """# 連絡帳

[投稿](投稿/) ・ [既読](既読/) ・ [書き方と返信](../ひな形/連絡帳.md)

同じプロジェクトのチャット間で要点を共有する。実際の連絡は手元に残す。
""",
    "作業/記録/共同対話/README.md": """# 共同対話の記録

[共同対話の進め方](../../ひな形/共同対話.md)を参照。日付と題ごとに議題、各自の記録、まとめを置く。
""",
    "作業/README.md": """# 研究の案内

[自動更新の使い方](ひな形/作業一覧.md)・[現在地](現在地.md)

[運用](運用.md)・[連絡帳](連絡帳/README.md)・[作業中](作業中.md)・[課題](課題.md)・[依頼](依頼.md)・[共同対話](記録/共同対話/README.md)

研究の目標、主題と資料、使う記号、原稿の場所、生成物、確認方法、共有先と公開範囲をここに記す。
記録・下書き・依頼履歴・試作は手元のフォルダで共有し、Git に含めない。

[下書き](下書き/README.md)・[教材設計](教材設計/README.md)・[ひな形](ひな形/)・[日英の照合](../翻訳/README.md)
""",
    "作業/作業中.md": """# 作業中

| 担当 | 内容 | 編集するものと生成先 | 開始 |
|---|---|---|---|
""",
    "作業/依頼.md": """# 依頼と報告

[現在地](現在地.md) ・ [ダッシュボード](ダッシュボード.html)　状態欄は初期値。以降の手番は連絡帳から集計する。

| ID | 日付 | 誰から → 誰へ | 依頼内容・完了の目安 | 状態 | 関連資料・報告 |
|---|---|---|---|---|---|
""",
    "作業/下書き/README.md": """# 数学の下書き

主題ごとのフォルダに[数学の問い](../ひな形/数学の問い.md)を置き、次回の入口をここに記す。
""",
    "作業/教材設計/README.md": """# 教材設計

読者の問い、学習目標、実際に試したこと、未解決の点、次に試す別例を残す。
""",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("destination", nargs="?", type=Path, help="新規に作るディレクトリ")
    mode.add_argument("--init-local", action="store_true", help="取得した共通ルールに空の手元用資料を補う")
    args = parser.parse_args()
    dest = ROOT if args.init_local else args.destination.expanduser().absolute()
    files = {name: body.encode() for name, body in BLANK.items()}
    for entry in ("chat", "claude-code", "codex"):
        files[f"作業/記録/{entry}/README.md"] = (
            f"# {entry} の記録\n\nYYYY-MM-DD.md に問い・進捗・次に確認することを記す。\n"
        ).encode()
    if not args.init_local:
        if dest.resolve().is_relative_to(ROOT):
            parser.error("元のプロジェクトの外を指定してください")
        files.update({name: (ROOT / name).read_bytes() for name in COMMON})
        files["翻訳/用語.tsv"] = "日本語\tEnglish\t使い分け\n".encode()
        files["writing-style.md"] = (
            "# 書き方\n\n出典の主張、解釈、計算で確認した範囲、推測を区別する。"
            "文体・記法・引用の決まりはこの研究の題材に合わせて補う。\n"
        ).encode()
        files["tools/workflow_template.py"] = Path(__file__).read_bytes()
        ignore = (ROOT / ".gitignore").read_text()
        start = ignore.index("# BEGIN local research")
        end = ignore.index("# END local research", start) + len("# END local research")
        files[".gitignore"] = (ignore[start:end] + "\n").encode()
        try:
            dest.mkdir(mode=0o700)
        except OSError as e:
            parser.error(f"新しいディレクトリを作れません。{e}")
    for name, data in files.items():
        path = dest / name
        if args.init_local and (path.exists() or path.is_symlink()):
            continue
        if not path.resolve().is_relative_to(dest.resolve()):
            parser.error("外部へのリンクを経由した作成を中止しました")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as f:
            f.write(data)
        if name.endswith(".command"):
            path.chmod(0o700)
    for name in ("投稿", "既読", "進捗"):
        folder = dest / "作業/連絡帳" / name
        if not folder.resolve().is_relative_to(dest.resolve()) or folder.is_symlink():
            parser.error("連絡帳の作成先を確認してください")
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    print(dest / "作業/README.md")


if __name__ == "__main__":
    main()
