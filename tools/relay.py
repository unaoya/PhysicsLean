"""手元の作業/連絡帳を読む・書く。アプリの起動、外部通信、投稿内容の実行は行わない。"""
import argparse
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import re
import secrets
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / "作業" / "連絡帳"
POSTS = BOARD / "投稿"
SEEN = BOARD / "既読"
USERS = ("chat", "claude-code", "codex")
TARGETS = (*USERS, "all")
JST = timezone(timedelta(hours=9))
KEY = re.compile(r"(\d{8}-\d{4}(\d{2})?)_(chat|claude-code|codex)_(chat|claude-code|codex|all)_[a-zA-Z0-9-]{1,32}")


def prepare():
    for folder in (BOARD.parent, BOARD, POSTS, SEEN):
        if folder.is_symlink():
            raise ValueError(f"連絡帳にはリンクでないフォルダが必要です。{folder.name}")
        folder.mkdir(mode=0o700, exist_ok=True)


def parties(key):
    m = KEY.fullmatch(key)
    if not m or m[3] == m[4]:
        raise ValueError(f"投稿のファイル名を確認してください。{key}")
    datetime.strptime(m[1], "%Y%m%d-%H%M%S" if m[2] else "%Y%m%d-%H%M")
    return m[3], m[4]


def publish(path, text):
    # 完成済みの一通だけを見せる。同時に同じ名前で書かれても上書きしない。
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8") as f:
        f.write(text)
        f.flush()
        os.link(f.name, path)


def addressed(key, user):
    sender, target = parties(key)
    return sender != user and target in (user, "all")


def receipt(key, user):
    return SEEN / f"{user}_{key}.md"


def has_read(key, user):
    file = receipt(key, user)
    return not file.is_symlink() and file.is_file()


def load(key):
    parties(key)
    file = POSTS / f"{key}.md"
    if file.is_symlink() or not file.is_file():
        raise ValueError(f"投稿が見つかりません。{key}")
    lines = file.read_text(encoding="utf-8-sig").strip().splitlines()
    if not lines or not lines[0].startswith("# ") or not lines[0][2:].strip():
        raise ValueError(f"1 行目に「# 題名」が必要です。{key}")
    parent = None
    if len(lines) > 1 and re.match(r"^返信先[:：]", lines[1]):
        parent = lines[1][4:].strip().removesuffix(".md")
        parties(parent)
    if len(lines) < (3 if parent else 2):
        raise ValueError(f"投稿の本文が空です。{key}")
    return lines, parent


def index(user=None, history=False):
    count = 0
    for file in sorted(POSTS.glob("*.md"), reverse=True):
        key = file.stem
        try:
            if user and (not addressed(key, user) or has_read(key, user)):
                continue
            lines, parent = load(key)
            readers = [u for u in USERS if addressed(key, u) and has_read(key, u)]
            print(key, lines[0][2:], f"（返信先 {parent}）" if parent else "")
            if history:
                print("  既読", "、".join(readers) or "なし")
            count += 1
        except (ValueError, OSError) as exc:
            print(f"要確認 {file.name}　{exc}", file=sys.stderr)
    print("未読" if user else "投稿", f"{count} 件")


def post(args):
    parent = args.key if args.action == "reply" else None
    if parent:
        lines, _ = load(parent)
        if not addressed(parent, args.user):
            raise ValueError("自分宛または全員宛の投稿に返信できます。")
        target = "all" if args.all else parties(parent)[0]
        if args.all and parties(parent)[1] != "all":
            raise ValueError("個別の連絡を全員宛に広げることはできません。")
        title = lines[0][2:]
    else:
        target, title = args.target, args.title.strip()
    if args.user == target or not title or len(title.splitlines()) != 1:
        raise ValueError("宛先と題名を確認してください。")
    body = (args.body if args.body is not None else sys.stdin.read()).strip()
    if not body:
        raise ValueError("本文を入力してください。")
    if args.step:
        from dashboard import validate_steps
        validate_steps(args.step)
        body = "\n".join("進捗: " + step for step in args.step) + "\n\n" + body
    stamp = datetime.now(JST).strftime("%Y%m%d-%H%M%S")
    key = f"{stamp}_{args.user}_{target}_{secrets.token_hex(5)}"
    ref = f"返信先: {parent}\n" if parent else ""
    publish(POSTS / f"{key}.md", f"# {title}\n{ref}\n{body}\n")
    print(key)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("status", help="依頼・連絡・照合をまとめて更新")
    for cmd, help_text in (("inbox", "未読の題名"), ("list", "全件と既読状況"),
                           ("show", "一通の本文"), ("seen", "読んだことを記録"),
                           ("post", "新規投稿"), ("reply", "元の投稿者に返信")):
        p = commands.add_parser(cmd, help=help_text)
        if cmd not in ("show", "list"):
            p.add_argument("user", choices=USERS)
        if cmd in ("seen", "show", "reply"):
            p.add_argument("key", type=lambda k: k.removesuffix(".md"))
        if cmd == "post":
            p.add_argument("target", choices=TARGETS)
            p.add_argument("title")
        if cmd == "reply":
            p.add_argument("--all", action="store_true", help="全員宛の投稿に全員宛で返信")
        if cmd in ("post", "reply"):
            p.add_argument("--step", action="append", help="依頼番号 | 状態 | 次担当 | 次の内容 | 対象の翻訳ID（省略可）")
            p.add_argument("--body", help="省略時は標準入力を使う")
    args = parser.parse_args()
    try:
        prepare()
        sys.path.insert(0, str(ROOT / "tools"))
        import dashboard
        if args.action == "status":
            dashboard.summary(dashboard.refresh())
            return
        if args.action == "inbox":
            index(args.user)
        elif args.action == "list":
            index(history=True)
        elif args.action == "show":
            print("\n".join(load(args.key)[0]))
        elif args.action == "seen":
            if not addressed(args.key, args.user):
                raise ValueError("自分宛または全員宛の投稿だけ既読にできます。")
            load(args.key)
            try:
                publish(receipt(args.key, args.user), datetime.now(JST).isoformat(timespec="minutes") + "\n")
            except FileExistsError:
                if not has_read(args.key, args.user):
                    raise
            print("既読", args.key)
        else:
            post(args)
        dashboard.notify()
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
