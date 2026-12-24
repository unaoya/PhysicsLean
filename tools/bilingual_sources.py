"""日英の照合単位を原稿から作る。生成した HTML・PDF や作業記録は読み取らない。"""
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "翻訳"
JA = re.compile("[ぁ-んァ-ヶ一-龠]")
KEY = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")


def unique(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"キーの重複 {k}")
        obj[k] = v
    return obj


def read(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    except ValueError as e:
        raise ValueError(f"{path.name} を確認してください。{e}") from e


def validate(fields):
    if not isinstance(fields, dict) or any(
            not KEY.fullmatch(k) or k in ("constructor", "prototype") or not isinstance(v, str)
            for k, v in fields.items()):
        raise ValueError("欄には英数字のキーと文字列が必要です。")
    return fields


def glossary():
    terms = {}
    lines = (BOOK / "用語.tsv").read_text(encoding="utf-8-sig").splitlines()
    if not lines or not lines[0].startswith("日本語\tEnglish"):
        raise ValueError("用語.tsv の見出しを確認してください。")
    for n, line in enumerate(lines[1:], 2):
        if not line.strip() or line.startswith("#"):
            continue
        cells = [s.strip() for s in line.split("\t")]
        if len(cells) not in (2, 3) or not all(cells[:2]) or cells[0] in terms:
            raise ValueError(f"用語.tsv の {n} 行目に空欄か重複があります。")
        terms[cells[0]] = (cells + [""])[:3][1:]
    return terms


def tidy(arg):
    # 私的な TeX コメントは共有の対訳にも入れない。
    return "\n".join(re.split(r"(?<!\\)%", s)[0].rstrip() for s in arg).strip()


class Page(HTMLParser):
    """専用画面の本文とアクセシブル名、スクリプトの文字列候補。"""
    def __init__(self, text, scripts):
        super().__init__()
        self.values = []
        self.feed(re.sub(r"<(?:style|script)\b.*?</(?:style|script)>", "", text, flags=re.S))
        if scripts:
            for js in re.findall(r"<script[^>]*>(.*?)</script>", text, re.S):
                for token in re.findall(r'''"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'|\x60[^\x60\n]*\x60''', js):
                    self.handle_data(token[1:-1])

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k in {"alt", "title", "aria-label", "placeholder"} and v:
                self.handle_data(v)

    def handle_data(self, s):
        if JA.search(s):
            self.values.append(s.strip())


def inventory():
    units, deps, labels, warnings = {}, {}, {}, []

    def add(key, kind, title, location, ja, context=None):
        if not KEY.fullmatch(key) or key.lower() in used:
            raise ValueError(f"固定 ID が重複または不正です。{key}（{location}）")
        used.add(key.lower())
        if not validate(ja) or not all(x.strip() for x in ja.values()):
            raise ValueError(f"{key} に空の原文があります。")
        units[key] = dict(id=key, kind=kind, title=title, path=location, ja=ja,
                          context=context or {}, links={})

    def connect(a, b, way, back):
        if a not in units or b not in units:
            warnings.append(f"参照先を確認してください　{a} → {b}")
        elif a != b:
            for src, dest, relation in [(a,b,way), (b,a,back)]:
                links = units[src]["links"]
                if dest not in links:
                    links[dest] = relation
                elif links[dest] != relation:
                    links[dest] = "相互参照"

    used = set()
    for p in sorted((ROOT / "docs").glob("*.tex")):
        if p.name.startswith("_") or p.name.endswith(".brefs.tex"):
            continue
        if not (ROOT / "tools/block_tags.py").is_file():
            raise ValueError("TeX の照合には MathProjectTemplate の tools/block_tags.py が必要です。")
        import block_tags
        blocks, errors, lines = block_tags.parse(p)
        if errors:
            raise ValueError("\n".join(errors))
        if not blocks:
            warnings.append(f"{p.name} に固定 ID 付きの本文がありません。")
        headings = {}
        for line in lines:
            if line.startswith(r"\title{") or block_tags.SECT.match(line):
                name = block_tags.braced(line, line.index("{"))
                label = re.search(r"\\label\{([^}]+)\}", line)
                k = re.sub("[^a-zA-Z0-9_-]", "-", label[1]) if label else "heading-"+str(len(headings)+1)
                if k in headings:
                    raise ValueError(f"見出しのキーが重複 {k}")
                headings[k] = name
        if headings:
            doc = re.sub("[^a-zA-Z0-9_-]", "-", p.stem)
            if not doc.strip("-"):
                doc = sha256(unicodedata.normalize("NFC",p.stem).encode()).hexdigest()[:12]
            add("head-"+doc, "見出し", p.stem, f"docs/{p.name}", headings)
        for b in blocks:
            key = b["id"]
            body = tidy(lines[b["line"]:b["end"]-1])
            short = re.sub(r"\\[a-zA-Z]+(?:\{[^}]*\})?", "", body)
            title = b["title"] or next((s.strip()[:45] for s in short.splitlines() if JA.search(s)), b["topic"] or key)
            add(key, "ノート", title, f"docs/{p.name}   L{b['line']}", {"body":body},
                {k:b[k] for k in ("label","lean","uses") if b[k]})
            units[key]["section"] = b["section"]
            if b["label"]:
                tag = (p.stem, b["label"])
                if tag in labels:
                    raise ValueError(f"ラベルの重複 {b['label']}")
                labels[tag] = key
            deps[key] = (p.stem, b["uses"].split(",") + block_tags.BREF.findall(body),
                         re.findall(r"\\ref\{([^}]+)\}", body))
    for key, (doc, ids, refs) in deps.items():
        for target in filter(bool, ids):
            connect(key, target, "参照する", "ここを参照")
        for target in refs:
            if (doc, target) in labels:
                connect(key, labels[doc,target], "参照する", "ここを参照")

    # 新しい教材では、原稿の代わりに固定キー付きの日本語辞書も使える。
    for p in sorted((BOOK / "ja").glob("*.json")):
        fields = read(p)
        add(p.stem, "教材", fields.get("name", p.stem), f"翻訳/ja/{p.name}", fields)

    adapter = ROOT / "tools/lab_text.cjs"
    if adapter.exists():
        lab = ROOT / "animations/tensor-to-hodge/index.html"
        import note_experiments
        source = lab.read_text(encoding="utf-8")
        titles = note_experiments.titles(source)
        result = subprocess.run(["node", str(adapter)], input=source, text=True, capture_output=True, timeout=18)
        if result.returncode:
            raise ValueError("実験の読み出しに失敗しました。\n"+result.stderr[:500])
        data = json.loads(result.stdout)
        if list(titles.values()) != [e["name"] for e in data["entries"]]:
            raise ValueError("実験番号と題名が一致しません。")

        def screen(code, name, p, strings):
            # 共通画面の語句は挿入でほかの欄がずれないよう文字列単位で識別。
            fields = {"text."+sha256(s.encode()).hexdigest()[:12]:s for s in strings if JA.search(s)}
            if fields:
                add(code, "画面", name, str(p.relative_to(ROOT)), fields)

        screen("ui-player", "実験一覧・プレーヤーの共通文", lab, Page(source, False).values+data["ui"])
        for n, item in enumerate(data["entries"], 1):
            k = f"lab-{n:02}"
            add(k, "実験", item["name"], f"{lab.relative_to(ROOT)}#{n:02}", item["ja"], item["setup"])
            if item.get("id"):
                if not re.fullmatch("[a-z-]+", item["id"]):
                    raise ValueError("専用画面の識別子を確認してください。")
                p = ROOT / "animations" / item["id"] / "index.html"
                screen("ui-"+k, f"{n:02} の専用画面", p, Page(p.read_text(encoding="utf-8"), True).values)
                connect(k, "ui-"+k, "専用画面", "実験")
        for paper in read(ROOT / "animations/notes.json").values():
            for anchor, slot in paper["topics"].items():
                note = labels.get((paper["directory"], anchor), anchor)
                for n in slot.get("embed", []) + slot.get("see", []):
                    connect(note, f"lab-{n:02}", "実験", "ノート")
    return units, list(dict.fromkeys(warnings))

