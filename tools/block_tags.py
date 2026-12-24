#!/usr/bin/env python3
# grh-lean の study/tools/block_tags.py を写して直したもの（ATTRIBUTION.md）。
"""文書（TeX）のブロックに付けたタグを読み、台帳を作り、検査する。

タグは、TeX の注釈の行で書く（PDF にもサイトにも出ない）。ブロックの頭と終わりに置く：

    %% BLOCK id=K3QF kind=interp role=main topic=short-rows-cancel
    %%   lean=chainReciprocalLogBound_add_sum_le uses=A7M2,Q9XD
    %%   basis=lean-statement collated=snap-20261205-1
    \\begin{interpretation}[…]\\label{int:…} … \\end{interpretation}
    %% END K3QF

欄（key=value。値を並べる時はコンマ。空白を入れない）：
  id       変わらない記号（4 文字。番号・置き場所・題が変わっても同じ。`new-id` で作る）
  kind     def / thm（定理・補題・命題・系）/ proof / interp（解釈）/ remark（Lean の事実の補足）/
           prose（地の文のひとまとまり）/ table / figure / box（確かさの箱など）/ link（つなぎ・道案内）
  role     main（その事柄の、詳しい説明の置き場所）/ summary（要約。main を指す）/ pointer（参照だけ）
           kind が def・thm・proof の時は、省いてよい
  topic    事柄（語彙は docs/doc-topics.tsv。公開していない。無ければ語彙の検査を飛ばす。コンマで複数）
  lean     触れている Lean の宣言（最後の成分の名前でよい。コンマで複数）
  uses     依存するブロックの id（コンマで複数）
  basis    paper-statement（論文の主張を読んだ）/ paper-proof（論文の証明を追った）/ lean-statement（主張を読んだ）/ lean-proof（証明を読んだ）/ lean-run（Lean を動かした）/
           hand-calc（手の計算）/ computer（計算機で確かめた）/ literature（ほかの文献で確かめた）/ reading（読み・見立て）/ guess（推測）/
           report（調査・作業の担当の報告による。書き手は Lean を読んでいない）
  collated 最後に Lean と照らした印

使い方：
  block_tags.py index <tex>... [--out 台帳.tsv]         台帳（TSV）を作る
  block_tags.py check <tex>... [--version grh-snapshot] [--topics docs/doc-topics.tsv]
                               [--changed <印のフォルダ>/statement-changed.tsv] [--lines 行-行 ...]
      検査：(1) id の重複、頭と終わりの対応 (2) 欄の値 (3) 同じ事柄の role=main が二つ以上
            (4) 語彙に無い事柄 (5) uses の行き先 (6) lean の名前が版に在るか
            (7) 主張が変わった宣言に触れているブロック (8) タグの付いていない環境
            (9) 手で書いた章・節の番号（「3 章」「5.2 節」など。\\ref で引くべきもの）
            (10) どのブロックにも入っていない本文の行（タグを付け始めた文書では、0 でなければならない。
                 見出しの行と空行のほかは、全部、どれか一つのブロックに入る。入れ子は不可）
      --lines を渡すと、(10) は、その行の範囲（両端を含む。いくつでも）の中だけを数える。
      タグを付け終えた範囲だけを確かめる時に使う。
  block_tags.py check <tex>... --style [--style-strict]
      書き方の目印（書き方の決まり writing-style.md。公開していない）を、文書ごとに数える。件数と、最初の数件（行、ブロックの id、前後の文字）を出す。
      既定では、目印として数を出すだけ（問題に数えない）。--style-strict を付けると、0 でないもの（参考のものを除く）を問題に数える。
      注釈（% から行末まで）、verbatim の中、\\lean・\\texttt・\\src・\\leanat・\\leanhead・\\label・\\ref・\\eqref・\\bref・\\url の引数の中は、見ない
      （(16) だけは、版の印が \\texttt の中に書かれるので、注釈と verbatim だけを除いて見る）。
      writing-style.md の 15 節の 4 の一覧と、(12)〜(20) が、この順に対応する。(21)〜(23) は、10 節の 2、13 節の 1、10 節の 1 の目印。
            (12) 式の中の日本語（$…$、\\(…\\)、\\[…\\]、equation・align・gather・multline・cases など。\\text{…} などの中も数える）
            (13) 定理・定義の環境の中の「割愛」「ここで」「なお、」「つまり」
            (14) 手で書いた付録の文字（付録 A など。\\section の題の中のものは別に数える）
            (15) 一人称（筆者・私の・私は・我々）
            (16) 本文の章の、版の記録（コミット・snap-20・grh 版では・以前の版・前の印。冒頭、「この文書について」、
                 題に「変更点」を含む付録の中のものは、参考として別に数える）
            (17) 式の中の \\ref・\\eqref・\\lean・\\bref
            (18) L 関数の引数の z・t・\\rho、\\zeta の z・\\rho、零点 $\\rho$、\\sigma \\in \\Phi、素数の意味の \\ell
            (19) kind と環境の食い違い（両方の向き。文書が \\newtheorem で足した環境も、見出しの名前で振り分ける）
            (20) 証明の段の番号の飛び・戻り（行の頭か \\textbf{ の直後の「(i)」「段 1」「(1)」。証明ごと、種類ごと。
                 始めは 1。場合の前置きの (0) は許す）
            (21) role=summary で三行を超えるブロック（参考：role=pointer で五行を超えるもの）
            (22) basis= が空のブロック
            (23) 参考：記号の表の字が、その定義のラベルより前に、式の中に出る所（字ごとの件数と最初の一件。
                 記号の表は、ラベルが sec:symbols で始まる節か、題が「記号の表」の節の表。無ければ飛ばす）
  block_tags.py new-id <tex>... [-n 個数]                まだ使っていない id を出す
  block_tags.py topics <tex>...                         事柄ごとに、ブロックを並べる（重複を見る）
  block_tags.py brefs <tex>...                          ブロックの id で引く参照（\\bref{ID}）の表を作る
      文書ごとに、隣に <文書>.brefs.tex を書く（作られるファイル。手で直さない）。文書の前文が、それを読む。
      渡した文書の全部のブロックが、どの文書からも引ける。出る文字は：
      ID には、見出しのラベル（sec:… など）も書ける（章・節の全体を指す時）。
        同じ文書の中：「定理~\\ref{ラベル}」の形（番号は TeX が付ける）。ラベルの無いブロックは、節の \\ref か、節の題
        別の文書：「『文書の題』の章『…』の定理『題』」の形（番号は書かない。題で指す）
      サイト（tex_to_html.py）は、同じ表を使い、別の文書への参照を、そのブロックの在るページへのリンクにする。
      \\brefs{ID} は、別の文書を指す時の短い形（文書の題を省く。文の中で、文書を先に名指ししてある時に使う）。
      check は、(11) \\bref の行き先が在るか、も見る。ブロックを足した・動かした・題を変えた後は、brefs を回し直す。
"""
import argparse
import collections
import csv
import hashlib
import os
import re
import sys

KINDS = {"def", "thm", "proof", "interp", "remark", "prose", "table", "figure", "box", "link"}
ROLES = {"main", "summary", "pointer", ""}
BASES = {"paper-statement", "paper-proof", "lean-statement", "lean-proof", "lean-run", "hand-calc", "computer", "literature", "reading", "guess", "report", ""}
ENV_KIND = {"definition": "def", "theorem": "thm", "lemma": "thm", "proposition": "thm", "corollary": "thm",
            "interpretation": "interp", "remark": "remark", "proof": "proof"}
# 題（[…]）を取らない環境（[…] が、題でなく、組版の選択肢であるもの）
UNTITLED_ENVS = {"enumerate", "itemize", "description", "tabular", "tabularx", "center", "figure", "table",
                 "align", "align*", "equation", "tikzpicture", "minipage", "Verbatim", "BVerbatim", "tcolorbox"}
# 検査 (8) で数える環境（行の頭の \begin{…}）。証明も、ブロックに入っていなければならない
ENV_BEGIN = re.compile(r"\\begin\{(" + "|".join(ENV_KIND) + r")\}")
ALPHABET = "0123456789ABCDEFGHJKLMNPQRSTUVWXYZ"   # I と O は使わない
HEAD = re.compile(r"^%% BLOCK\b(.*)$")
CONT = re.compile(r"^%%\s{2,}(\S.*)$")
END = re.compile(r"^%% END\s+(\S+)\s*$")
SECT = re.compile(r"^\\(section|subsection|subsubsection)\*?\{")
ENV_NAME = {"definition": "定義", "theorem": "定理", "lemma": "補題", "proposition": "命題", "corollary": "系",
            "interpretation": "解釈", "remark": "注意", "example": "例", "question": "問い", "observation": "観察"}
BREF = re.compile(r"\\brefs?\{([^}]*)\}")


def fields(text):
    d = {}
    for m in re.finditer(r"(\w[\w-]*)=(\S*)", text):
        d[m.group(1)] = m.group(2)
    return d


def braced(s, i):
    """s[i] == '{' から、対応する '}' までの中身。"""
    depth, j = 0, i
    while j < len(s):
        if s[j] == "{" and (j == 0 or s[j - 1] != "\\"):
            depth += 1
        elif s[j] == "}" and s[j - 1] != "\\":
            depth -= 1
            if depth == 0:
                return s[i + 1:j]
        j += 1
    return s[i + 1:]


def parse(path):
    """ブロックの一覧と、問題の一覧を返す。"""
    lines = open(path, encoding="utf-8").read().split("\n")
    blocks, problems, sec, cur = [], [], ["", "", ""], None
    seclab, last_label = ["", "", ""], ""
    i = 0
    while i < len(lines):
        ln = lines[i]
        m = SECT.match(ln)
        if m:
            lvl = ["section", "subsection", "subsubsection"].index(m.group(1))
            sec[lvl] = braced(ln, ln.index("{"))
            # 見出しのラベル：同じ行か、次の行に在るもの
            lm = re.search(r"\\label\{([^}]*)\}", ln) or (re.match(r"\s*\\label\{([^}]*)\}", lines[i + 1]) if i + 1 < len(lines) else None)
            seclab[lvl] = lm.group(1) if lm else ""
            for k in range(lvl + 1, 3):
                sec[k] = ""
                seclab[k] = ""
        m = HEAD.match(ln)
        if m:
            text, j = m.group(1), i + 1
            while j < len(lines) and CONT.match(lines[j]):
                text += " " + CONT.match(lines[j]).group(1)
                j += 1
            f = fields(text)
            if cur is not None:
                problems.append(f"{path}:{i + 1}: ブロック {cur['id']} が閉じる前に、次のブロックが始まった（入れ子は不可）")
            cur = {"id": f.get("id", ""), "kind": f.get("kind", ""), "role": f.get("role", ""),
                   "topic": f.get("topic", ""), "lean": f.get("lean", ""), "uses": f.get("uses", ""),
                   "basis": f.get("basis", ""), "collated": f.get("collated", ""),
                   "file": os.path.basename(path), "line": i + 1, "end": 0, "section": " / ".join(x for x in sec if x),
                   "label": "", "title": "", "body": [],
                   "sec_top": sec[0], "sec_in": next((x for x in reversed(sec) if x), ""),
                   "seclabel": next((x for x, t in zip(reversed(seclab), reversed(sec)) if t), ""),
                   "anchor": last_label, "env": ""}
            for k in f:
                if k not in cur:
                    problems.append(f"{path}:{i + 1}: 知らない欄 {k}")
            i = j
            continue
        m = END.match(ln)
        if m:
            if cur is None:
                problems.append(f"{path}:{i + 1}: 頭の無い END {m.group(1)}")
            else:
                if m.group(1) != cur["id"]:
                    problems.append(f"{path}:{i + 1}: END {m.group(1)} が、頭の id {cur['id']} と違う")
                cur["end"] = i + 1
                body = "\n".join(cur.pop("body"))
                lab = re.search(r"\\label\{([^}]*)\}", body)
                cur["label"] = lab.group(1) if lab else ""
                if lab:
                    cur["anchor"] = lab.group(1)
                ev = re.search(r"\\begin\{(" + "|".join(ENV_NAME) + r")\}", body)
                cur["env"] = ev.group(1) if ev else ""
                t = next((x for x in re.finditer(r"\\begin\{([\w*]+)\}\[", body) if x.group(1) not in UNTITLED_ENVS), None)
                if t:
                    cur["title"] = braced("{" + body[t.end():].split("\n")[0].replace("]", "}", 1), 0)[:60]
                cur["leanrefs"] = sorted(set(re.findall(r"\\lean(?:br|h)?\{([^}]*)\}", body)))
                cur["chars"] = len(body)
                blocks.append(cur)
                cur = None
            i += 1
            continue
        if cur is not None:
            cur["body"].append(ln)
        if not ln.startswith("%"):
            for lm in re.finditer(r"\\label\{([^}]*)\}", ln):
                last_label = lm.group(1)
        i += 1
    if cur is not None:
        problems.append(f"{path}:{cur['line']}: ブロック {cur['id']} が閉じていない")
    return blocks, problems, lines


def untagged_envs(lines, blocks):
    """タグの付いていない環境（定義・定理・解釈・注意・証明）の行。"""
    spans = [(b["line"], b["end"]) for b in blocks]
    out = []
    for n, ln in enumerate(lines, 1):
        m = ENV_BEGIN.match(ln)
        if m and not any(a <= n <= e for a, e in spans):
            out.append((n, ln[:70]))
    return out


def outside_lines(lines, blocks):
    """本文（\\begin{document} から \\end{document}）のうち、どのブロックにも入っていない行。
    見出し（\\section など）、\\appendix、\\maketitle、\\tableofcontents、空行、注釈だけの行は、数えない。"""
    spans = [(b["line"], b["end"]) for b in blocks]
    try:
        a = next(i for i, ln in enumerate(lines, 1) if ln.startswith("\\begin{document}"))
        z = next(i for i, ln in enumerate(lines, 1) if ln.startswith("\\end{document}"))
    except StopIteration:
        a, z = 0, len(lines) + 1
    skip = re.compile(r"^\s*$|^\s*%|^\\(section|subsection|subsubsection|appendix|maketitle|tableofcontents|part|newpage|clearpage|linenumbers|nolinenumbers)\b")
    out = []
    for n, ln in enumerate(lines, 1):
        if a < n < z and not skip.match(ln) and not any(x <= n <= e for x, e in spans):
            out.append((n, ln[:60]))
    return out


def lean_names(version):
    names = set()
    src = os.path.join(version, "src")
    pat = re.compile(r"^(?:@\[[^\]]*\]\s*)*(?:private |protected |noncomputable |public )*"
                     r"(?:theorem|lemma|def|abbrev|structure|class|inductive|instance|opaque)\s+([^\s:({\[]+)")
    for root, _, files in os.walk(src):
        for fn in files:
            if fn.endswith(".lean"):
                for ln in open(os.path.join(root, fn), encoding="utf-8", errors="replace"):
                    m = pat.match(ln)
                    if m:
                        names.add(m.group(1).split(".")[-1])
    return names


def new_ids(used, n, seed):
    out, k = [], 0
    while len(out) < n:
        h = hashlib.sha256(f"{seed}-{k}".encode()).digest()
        cand = "".join(ALPHABET[b % len(ALPHABET)] for b in h[:4])
        k += 1
        if cand not in used and cand not in out and not cand.isdigit():
            out.append(cand)
    return out


def doc_title(path):
    """文書の題（\\title の、最初の改行より前）。"""
    src = open(path, encoding="utf-8").read()
    m = re.search(r"\\title\{", src)
    if not m:
        return os.path.splitext(os.path.basename(path))[0]
    return re.split(r"\\\\", braced(src, m.end() - 1))[0].strip()


def sections(path):
    """ラベルの付いた見出しの一覧（ブロックと同じ形の辞書。kind は section。id はラベル）。"""
    lines = open(path, encoding="utf-8").read().split("\n")
    sec, out = ["", "", ""], []
    for i, ln in enumerate(lines):
        m = SECT.match(ln)
        if not m:
            continue
        lvl = ["section", "subsection", "subsubsection"].index(m.group(1))
        sec[lvl] = braced(ln, ln.index("{"))
        for k in range(lvl + 1, 3):
            sec[k] = ""
        labs = re.findall(r"\\label\{([^}]*)\}", ln + (lines[i + 1] if i + 1 < len(lines) and lines[i + 1].lstrip().startswith("\\label") else ""))
        for lab in labs:
            out.append({"id": lab, "kind": "section", "label": lab, "anchor": lab, "seclabel": lab, "title": "", "env": "",
                        "sec_top": sec[0], "sec_in": sec[lvl], "file": os.path.basename(path), "line": i + 1})
    return out


def bref_text(b, same, title, short=False):
    """\\bref{ID} の出す文字（TeX）。same：引く側と同じ文書か。title：ブロックの在る文書の題。"""
    name = ENV_NAME.get(b["env"], "") if b["kind"] in ("def", "thm", "interp", "remark") else \
        {"figure": "図", "table": "表"}.get(b["kind"], "")
    if same and b["kind"] == "section":
        return "\\ref{" + b["label"] + "}"
    if same:
        lab = b["label"]
        if lab and b["kind"] != "proof":
            if lab.startswith("eq:"):
                return "式~\\eqref{" + lab + "}"
            if lab.startswith("sec:") or lab.startswith("part:") or lab.startswith("app:"):
                return "\\ref{" + lab + "}"
            if lab.startswith("fig:"):
                name = "図"
            elif lab.startswith("tab:"):
                name = "表"
            return (name + "~" if name else "") + "\\ref{" + lab + "}"
        if b["seclabel"]:
            return "\\ref{" + b["seclabel"] + "}"
        return "節「" + b["sec_in"] + "」" if b["sec_in"] else "（" + b["id"] + "）"
    t = "" if short else "「" + title + "」"
    app = re.match(r"付録\s*(?:[A-Z]|\\theapp)\s*[：:]\s*(.*)$", b["sec_top"] or "")
    if app:      # 付録の題「付録 A：…」「付録 \theapp：…」は、文字を落として「付録「…」」と出す（文字は、相手の文書の数え方なので）
        t += ("の" if t else "") + "付録「" + app.group(1) + "」"
    elif b["sec_top"]:
        t += ("の" if t else "") + ("" if b["sec_top"].startswith("付録") or b["sec_top"] == "この文書について" or "前置き" in b["sec_top"] else "章") + "「" + b["sec_top"] + "」"
    if b["title"] and name:
        t += "の" + name + "「" + b["title"] + "」"
    elif b["sec_in"] and b["sec_in"] != b["sec_top"]:
        t += "の節「" + b["sec_in"] + "」"
    return t


def bref_table(paths):
    """{id: (ブロック, 文書のファイル名, 文書の題)}。"""
    tab = {}
    for p in paths:
        title = doc_title(p)
        for b in sections(p) + parse(p)[0]:
            tab[b["id"]] = (b, os.path.basename(p), title)
    return tab


def write_brefs(paths):
    tab = bref_table(paths)
    for p in paths:
        me = os.path.basename(p)
        out = os.path.splitext(p)[0] + ".brefs.tex"
        with open(out, "w", encoding="utf-8") as f:
            f.write("% 作られるファイル（block_tags.py brefs）。手で直さない。\\bref{ID} の出す文字の表\n\\makeatletter\n")
            for i in sorted(tab):
                b, doc, title = tab[i]
                f.write("\\@namedef{bref@" + i + "}{" + bref_text(b, doc == me, title) + "}\n")
                if doc != me:   # \brefs：文書の題を省いた短い形（文の中で、文書を先に名指ししてある時に使う）
                    f.write("\\@namedef{brefs@" + i + "}{" + bref_text(b, False, title, short=True) + "}\n")
            f.write("\\makeatother\n")
        print(f"参照の表：{out}（ブロックと見出し {len(tab)}）")


# ---- 書き方の目印（check --style）。writing-style.md の 15 節の 4 ----

JA = re.compile(r"[\u3005\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uff66-\uff9f]")   # ひらがな・カタカナ・漢字
# 引数の中を見ない命令（Lean の名前、ファイルの名前、ラベル）。\leanhead は二つの引数の両方
MASK_CMDS = ["leanhead", "leanat", "leanbr", "leanh", "lean", "texttt", "src", "label", "eqref", "ref",
             "brefs", "bref", "url"]
MASK_CMD = re.compile(r"\\(" + "|".join(MASK_CMDS) + r")(?![A-Za-z])\*?\s*\{")
VERB_ENVS = ["verbatim", "verbatim*", "Verbatim", "BVerbatim", "lstlisting", "minted"]
# 式の環境（* つきも）。cases は、ふつう式の中に在るが、外に在っても式として数える
MATH_ENV = re.compile(r"\\begin\{((?:equation|align|alignat|gather|multline|flalign|eqnarray|displaymath|math|cases)\*?)\}")
MATH_START = re.compile(r"\$|\\[\[(]|\\begin\{")
THM_ENVS = {"definition", "theorem", "lemma", "proposition", "corollary"}
ROMAN = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7, "viii": 8, "ix": 9, "x": 10,
         "xi": 11, "xii": 12, "xiii": 13, "xiv": 14, "xv": 15}


def escaped(s, i):
    """s[i] の直前に、奇数個の \\ が在るか（\\$ のように、字そのものを表しているか）。"""
    k = i - 1
    while k >= 0 and s[k] == "\\":
        k -= 1
    return (i - 1 - k) % 2 == 1


def find_unescaped(s, tok, start):
    while True:
        j = s.find(tok, start)
        if j < 0 or not escaped(s, j):
            return j
        start = j + 1


TEXT_ARG = re.compile(r"\\(?:text[a-z]*|mbox|hbox)\s*\{")


def close_dollar(s, tok, start):
    """$ で始めた式を閉じる $ の位置。式の中の \\text{…} などの引数は飛ばす（その中の $…$ で閉じないように）。"""
    j = start
    while True:
        k = find_unescaped(s, tok, j)
        if k < 0:
            return k
        m = TEXT_ARG.search(s, j, k)
        if not m or escaped(s, m.start()):
            return k
        j = m.end() + len(braced(s, m.end() - 1))


def blank(chars, a, b):
    """chars[a:b] を空白にする（改行は残す。位置と行番号は変わらない）。"""
    for k in range(a, min(b, len(chars))):
        if chars[k] != "\n":
            chars[k] = " "


def masked_texts(src):
    """(注釈と verbatim を消した文字列, それに加えて MASK_CMDS の引数も消した文字列)。長さと行は src と同じ。"""
    ch = list(src)
    for env in VERB_ENVS:
        for m in re.finditer(r"\\begin\{" + re.escape(env) + r"\}", src):
            e = src.find("\\end{" + env + "}", m.end())
            blank(ch, m.end(), e if e >= 0 else len(src))
    for m in re.finditer(r"\\verb\*?([^A-Za-z\s])", src):
        e = src.find(m.group(1), m.end())
        blank(ch, m.end(), e if e >= 0 else m.end())
    s = "".join(ch)
    for m in re.finditer("%", s):
        if not escaped(s, m.start()):
            e = s.find("\n", m.start())
            blank(ch, m.start(), e if e >= 0 else len(s))
    cm = "".join(ch)
    for m in MASK_CMD.finditer(cm):
        if escaped(cm, m.start()):
            continue
        i = m.end() - 1
        inner = braced(cm, i)
        blank(ch, i + 1, i + 1 + len(inner))
        if m.group(1) == "leanhead":
            j = i + len(inner) + 2
            while j < len(cm) and cm[j] in " \t":
                j += 1
            if j < len(cm) and cm[j] == "{":
                inner2 = braced(cm, j)
                blank(ch, j + 1, j + 1 + len(inner2))
    return cm, "".join(ch)


def math_spans(s):
    """式の範囲 [(始め, 終わり)] と、閉じない式の始めの位置の一覧。検査 (12)・(17)・(18)・(23) で共有する。
    $…$、$$…$$、\\(…\\)、\\[…\\]、式の環境。\\$ は字。$…$ が空行（段落の切れ目）をまたぐ時は、閉じていないとみなす。
    外側の式だけを返す（\\[…\\] の中の cases などは、外側に含まれる）。"""
    out, bad, i = [], [], 0
    while True:
        m = MATH_START.search(s, i)
        if not m:
            break
        i = m.start()
        if escaped(s, i):
            i += 1
            continue
        if s[i] == "$":
            tok = "$$" if s.startswith("$$", i) else "$"
            j = close_dollar(s, tok, i + len(tok))
            if j < 0 or re.search(r"\n[ \t]*\n", s[i:j]):
                bad.append(i)
                i += len(tok)
                continue
            out.append((i, j + len(tok)))
            i = j + len(tok)
            continue
        if s[i + 1] in "[(":
            close = "\\]" if s[i + 1] == "[" else "\\)"
            j = find_unescaped(s, close, i + 2)
            if j < 0:
                bad.append(i)
                i += 2
                continue
            out.append((i, j + 2))
            i = j + 2
            continue
        me = MATH_ENV.match(s, i)
        if me:
            end = "\\end{" + me.group(1) + "}"
            j = s.find(end, me.end())
            if j < 0:
                bad.append(i)
                i = me.end()
                continue
            out.append((i, j + len(end)))
            i = j + len(end)
            continue
        i += 7
    return out, bad


def env_spans(s, names):
    """環境の範囲 [(名前, 始め, 終わり)]（\\begin の頭から \\end の終わりまで。同じ名前の入れ子も数える）。"""
    out = []
    for name in names:
        b, e = "\\begin{" + name + "}", "\\end{" + name + "}"
        stack = []
        for m in re.finditer(re.escape(b) + "|" + re.escape(e), s):
            if m.group(0) == b:
                stack.append(m.start())
            elif stack:
                out.append((name, stack.pop(), m.end()))
    return sorted(out, key=lambda x: x[1])


def theorem_kinds(cm):
    """前文の \\newtheorem を読み、{環境の名前: kind} を作る（見出しの名前で振り分ける）。ENV_KIND が土台。"""
    kinds = dict(ENV_KIND)
    pre = cm[:cm.find("\\begin{document}")] if "\\begin{document}" in cm else cm
    for m in re.finditer(r"\\newtheorem\*?\{([^}]*)\}\s*(?:\[[^\]]*\])?\s*\{", pre):
        disp = braced(pre, m.end() - 1)
        if "解釈" in disp:
            kinds[m.group(1)] = "interp"
        elif "定義" in disp:
            kinds[m.group(1)] = "def"
        elif any(w in disp for w in ("定理", "補題", "命題")) or disp.startswith("系"):
            kinds[m.group(1)] = "thm"
        elif "注意" in disp:
            kinds[m.group(1)] = "remark"
    return kinds


DECOR_BEFORE = re.compile(r"\\(?:math[a-z]+|operatorname|bar|hat|tilde|widehat|widetilde|overline|check|vec)\s*\{?\s*$")


def symbol_pattern(t):
    """記号の表の一列めの $…$ の中身から、(表示, 正規表現)。土台の字と最初の添字まで。読めなければ None。"""
    t = t.strip()
    m = re.match(r"(\\(?:mathrm|mathcal|mathbf|mathsf|mathfrak|mathbb|mathscr|operatorname|bar|hat|tilde|widehat"
                 r"|widetilde|overline|check|vec)\s*(?:\{[^{}]*\}|\\[A-Za-z]+|[A-Za-z])|\\[A-Za-z]+|[A-Za-z])", t)
    if not m:
        return None
    base, rest = m.group(1), t[m.end():]
    pat = re.escape(base)
    show = base
    ms = re.match(r"\s*_\s*(\{\s*)?(\\(?:mathrm|mathcal|mathbf|mathsf|operatorname)\s*\{[^{}]*\}|\\[A-Za-z]+|[A-Za-z0-9])", rest)
    if ms:
        pat += r"\s*_\s*\{?\s*" + re.escape(ms.group(2))
        show += "_" + ms.group(2)
    else:
        pat += r"(?!\s*_)"   # 添字の付いた形は、別の記号（形ごとに一つの意味）
    if base[0].isalpha():
        pat = r"(?<![\\A-Za-z])" + pat
    if show[-1].isalpha():
        pat += r"(?![A-Za-z])"
    return show, pat


def symbol_table(cm, lines):
    """記号の表（ラベルが sec:symbols で始まる節か、題が「記号の表」の節）の行を読む。
    [(表示, 正規表現, [定義のラベル])]。表が無ければ None。定義の列は、\\ref を含む最後の列。"""
    sl = cm.split("\n")
    start = None
    for n, ln in enumerate(sl):
        m = SECT.match(ln)
        if m and m.group(1) == "section":
            nxt = sl[n + 1] if n + 1 < len(sl) else ""
            if re.search(r"\\label\{sec:symbols", ln + nxt) or "記号の表" in braced(ln, ln.index("{")):
                start = n
                break
    if start is None:
        return None
    end = next((k for k in range(start + 1, len(sl)) if re.match(r"^\\section\*?\{", sl[k])), len(sl))
    text = "\n".join(sl[start:end])
    rows, seen = [], set()
    for row in re.split(r"\\\\", text):
        cells = [c for c in re.split(r"(?<!\\)&", row)]
        if len(cells) < 2:
            continue
        refcols = [c for c in cells[1:] if "\\ref{" in c]
        if not refcols:
            continue
        labs = re.findall(r"\\ref\{([^}]*)\}", refcols[-1])
        for mm in re.finditer(r"(?<!\\)\$([^$]+)\$", cells[0]):
            sp = symbol_pattern(mm.group(1))
            if sp and sp[0] not in seen:
                seen.add(sp[0])
                rows.append((sp[0], sp[1], labs))
    return rows, start + 1, end


def style_checks(path, blocks, strict):
    """書き方の目印 (12)〜(23) を数えて出す。strict の時は、0 でないもの（参考を除く）の問題の一覧を返す。"""
    src = open(path, encoding="utf-8").read()
    lines = src.split("\n")
    name = os.path.basename(path)
    cm, full = masked_texts(src)
    starts = [0]
    for ln in lines:
        starts.append(starts[-1] + len(ln) + 1)

    def lineno(pos):
        lo, hi = 0, len(starts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if starts[mid] <= pos:
                lo = mid
            else:
                hi = mid - 1
        return lo + 1

    blk = {}
    for b in blocks:
        for n in range(b["line"], b["end"] + 1):
            blk[n] = b["id"]

    def item(pos, width=24):
        n = lineno(pos)
        ctx = src[max(starts[n - 1], pos - width):pos + width].replace("\n", " ")
        return (n, blk.get(n, "-"), ctx)

    try:
        doc_a = next(i for i, ln in enumerate(lines, 1) if ln.startswith("\\begin{document}"))
        doc_z = next(i for i, ln in enumerate(lines, 1) if ln.startswith("\\end{document}"))
    except StopIteration:
        doc_a, doc_z = 0, len(lines) + 1
    body = lambda n: doc_a < n < doc_z
    spans, bad = math_spans(full)
    spans = [(x, y) for x, y in spans if body(lineno(x))]
    res = []   # (番号, 題, 件の一覧, 参考か)

    # (12) 式の中の日本語：式ごとに一件
    it = []
    for x, y in spans:
        m = JA.search(full, x, y)
        if m:
            it.append(item(m.start()))
    res.append((12, "式の中の日本語", it, False))

    # (13) 定理・定義の環境の中の説明の目印
    it = []
    for env, x, y in env_spans(full, sorted(THM_ENVS)):
        for m in re.compile("割愛|ここで|なお、|つまり").finditer(full, x, y):
            if lineno(m.start()) not in {n for n, _, _ in it}:   # 一行に一件
                it.append(item(m.start()))
    res.append((13, "定理・定義の環境の中の「割愛」「ここで」「なお、」「つまり」", sorted(set(it)), False))

    # (14) 手で書いた付録の文字（見出しの題の中は別）
    it, head = [], []
    for m in re.finditer(r"付録\s*[A-Z](?![A-Za-z])", full):
        n = lineno(m.start())
        if body(n):
            (head if SECT.match(lines[n - 1]) else it).append(item(m.start()))
    res.append((14, "本文の、手で書いた付録の文字", it, False))
    res.append((14, "参考：見出しの題の中の、手で書いた付録の文字", head, True))

    # (15) 一人称
    it = [item(m.start()) for m in re.finditer("筆者|私の|私は|我々", full) if body(lineno(m.start()))]
    res.append((15, "一人称（筆者・私の・私は・我々）", it, False))

    # (16) 本文の章の、版の記録。冒頭・「この文書について」・変更点の付録は、参考として別に数える
    first_sec = next((i for i, ln in enumerate(lines, 1) if ln.startswith("\\section{")), len(lines) + 1)
    appx = next((i for i, ln in enumerate(lines, 1) if ln.startswith("\\appendix")), 0)
    excl, cur = set(), False
    for n, ln in enumerate(lines, 1):
        m = SECT.match(ln)
        if m and m.group(1) == "section":
            title = braced(ln, ln.index("{"))
            cur = (ln.startswith("\\section*") and title.strip() == "この文書について") or \
                  (bool(appx) and n > appx and "変更点" in title)
        if n < first_sec or cur:
            excl.add(n)
    it, ref = [], []
    for m in re.finditer(r"コミット|snap-20|grh\s*版では|以前の版|前の印", cm):
        n = lineno(m.start())
        if body(n):
            (ref if n in excl else it).append(item(m.start()))
    res.append((16, "本文の章の、版の記録", it, False))
    res.append((16, "参考：冒頭・「この文書について」・変更点の付録の中の、版の記録", ref, True))

    # (17) 式の中の参照
    it = []
    for x, y in spans:
        for m in re.compile(r"\\(?:eqref|ref|leanbr|leanh|lean|brefs|bref)\{").finditer(full, x, y):
            it.append(item(m.start()))
    res.append((17, "式の中の \\ref・\\eqref・\\lean・\\bref", it, False))

    # (18) L 関数の引数の字、素点の σ、素数の ℓ（種類ごと）
    pats = [("L(z/t/\\rho)", r"(?<![A-Za-z\\])L'?\(\s*(?:z|t|\\rho)\b"),
            ("\\zeta(z/\\rho)", r"\\zeta\(\s*(?:z|\\rho)\b"),
            ("零点 $\\rho$", r"零点\s*(?:の\s*)?\$\s*\\rho\b"),
            ("\\sigma\\in\\Phi", r"\\sigma\s*\\in\s*\\Phi"),
            ("素数の \\ell", r"\\ell(?![A-Za-z])(?!\s*_\s*\{?\s*\\tau)")]
    for lab, pat in pats:
        it = [item(m.start()) for m in re.finditer(pat, full) if body(lineno(m.start()))]
        res.append((18, "字：" + lab, it, False))

    # (19) kind と環境の食い違い（両方の向き）
    kinds = theorem_kinds(cm)
    cml = cm.split("\n")
    it = []
    for b in blocks:
        txt = "\n".join(cml[b["line"] - 1:b["end"]])
        have = {kinds[e] for e in re.findall(r"\\begin\{([A-Za-z*]+)\}", txt) if e in kinds}
        if b["kind"] in set(ENV_KIND.values()) and b["kind"] not in have:
            it.append((b["line"], b["id"], f"kind={b['kind']} なのに、その環境が無い（在る環境：{','.join(sorted(have)) or 'なし'}）"))
        for k in sorted(have - {b["kind"]}):
            it.append((b["line"], b["id"], f"kind={b['kind']} のブロックに、{k} の環境が在る"))
    res.append((19, "kind と環境の食い違い", it, False))

    # (20) 証明の段の番号の飛び・戻り
    step = re.compile(r"(?:^[ \t]*|\\textbf\{\s*|\\item\s*\[\s*)(?:段\s*\(?\s*(\d+)\s*\)?|\((\d+)\)|\(([ivx]+)\))", re.M)
    it = []
    for env, x, y in env_spans(full, ["proof"]):
        seqs = collections.defaultdict(list)
        for m in step.finditer(full, x, y):
            if m.group(1):
                seqs["段 N"].append((int(m.group(1)), m.start()))
            elif m.group(2):
                seqs["(N)"].append((int(m.group(2)), m.start()))
            elif m.group(3) in ROMAN:
                seqs["(i)"].append((ROMAN[m.group(3)], m.start()))
        for kind, seq in seqs.items():
            nums = [v for v, _ in seq]
            prev = None
            for v, pos in seq:
                # 始めは 1（場合の前置きの (0) も許す）。その後は、一つずつ増える
                if (prev is None and v > 1) or (prev is not None and v != prev + 1):
                    n, bid, _ = item(pos)
                    what = f"始めが {v}" if prev is None else f"{prev} の次が {v}"
                    it.append((n, bid, f"{kind} の並び {nums}：{what}（証明は {lineno(x)} 行から）"))
                prev = v
    res.append((20, "証明の段の番号の飛び・戻り", it, False))

    # (21) 長い summary（参考：長い pointer）
    def nlines(b):
        return sum(1 for ln in lines[b["line"]:b["end"] - 1] if ln.strip() and not ln.lstrip().startswith("%"))
    it = [(b["line"], b["id"], f"topic={b['topic']}、{nlines(b)} 行") for b in blocks if b["role"] == "summary" and nlines(b) > 3]
    ref = [(b["line"], b["id"], f"topic={b['topic']}、{nlines(b)} 行") for b in blocks if b["role"] == "pointer" and nlines(b) > 5]
    res.append((21, "role=summary で三行を超えるブロック", it, False))
    res.append((21, "参考：role=pointer で五行を超えるブロック", ref, True))

    # (22) basis の無いブロック
    it = [(b["line"], b["id"], f"kind={b['kind']}") for b in blocks if not b["basis"]]
    res.append((22, "basis= が空のブロック", it, False))

    # (23) 参考：定義の前に使われている記号
    tab = symbol_table(cm, lines)
    sym_out = []
    if tab is None:
        sym_note = "記号の表が無い（飛ばした）"
    else:
        rows, ta, tz = tab
        labline = {}
        for n, ln in enumerate(cml, 1):
            for m in re.finditer(r"\\label\{([^}]*)\}", ln):
                labline.setdefault(m.group(1), n)
        nolab = 0
        for show, pat, labs in rows:
            ls = [labline[l] for l in labs if l in labline]
            if not ls:
                nolab += 1
                continue
            dl = min(ls)
            rx = re.compile(pat)
            hits = []
            for x, y in spans:
                if lineno(x) >= dl:
                    break
                if ta <= lineno(x) <= tz:
                    continue
                # 飾りの中の字（\mathcal{P} の P など）は、別の記号
                hits += [h.start() for h in rx.finditer(full, x, y)
                         if not (show[0].isalpha() and DECOR_BEFORE.search(full, max(0, h.start() - 16), h.start()))]
            if hits:
                sym_out.append((show, dl, len(hits), item(hits[0])))
        sym_note = f"表の字 {len(rows)}（定義のラベルがこの文書に無いもの {nolab}）のうち、定義より前に式に出るもの {len(sym_out)}"

    # 出す
    print(f"== 書き方の目印（--style）：{name}" + (f"（閉じない式の始め {len(bad)}）" if bad else ""))
    for num, title, its, isref in res:
        print(f"   ({num}) {title}：{len(its)}")
        for n, bid, ctx in its[:4]:
            print(f"      {n} [{bid}]: {ctx}")
    print(f"   ({23}) 参考：定義より前に使われている記号：{sym_note}")
    for show, dl, cnt, (n, bid, ctx) in sym_out[:60]:
        print(f"      ${show}$（定義 {dl} 行）：{cnt} 件。最初 {n} [{bid}]: {ctx}")
    if len(sym_out) > 60:
        print(f"      …ほか {len(sym_out) - 60} 字")
    out = []
    if strict:
        for num, title, its, isref in res:
            if its and not isref:
                out.append(f"{name}: 書き方の目印 ({num}) {title} が {len(its)} 件")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["index", "check", "new-id", "topics", "brefs"])
    ap.add_argument("tex", nargs="+")
    ap.add_argument("--out")
    ap.add_argument("--version")
    ap.add_argument("--topics", default="docs/doc-topics.tsv")
    ap.add_argument("--changed")
    ap.add_argument("-n", type=int, default=10)
    ap.add_argument("--lines", nargs="+", default=[], help="(10) を数える行の範囲（例：79-127 150-1515）")
    ap.add_argument("--style", action="store_true", help="check：書き方の目印 (12)〜(23) を数える")
    ap.add_argument("--style-strict", action="store_true", help="check：書き方の目印で 0 でないもの（参考を除く）を問題に数える")
    a = ap.parse_args()

    allb, probs, per = [], [], {}
    for p in a.tex:
        b, pr, lines = parse(p)
        allb += b
        probs += pr
        per[p] = (b, lines)

    if a.cmd == "brefs":
        write_brefs(a.tex)
        return

    if a.cmd == "new-id":
        used = {b["id"] for b in allb}
        print("\n".join(new_ids(used, a.n, len(used))))
        return

    if a.cmd == "index":
        cols = ["id", "kind", "role", "topic", "label", "title", "lean", "uses", "basis", "collated", "file", "line", "chars", "section"]
        out = open(a.out, "w", encoding="utf-8", newline="") if a.out else sys.stdout
        w = csv.writer(out, delimiter="\t", lineterminator="\n")
        w.writerow(cols)
        for b in allb:
            w.writerow([b.get(c, "") for c in cols])
        if a.out:
            out.close()
            print(f"台帳：{a.out}（ブロック {len(allb)}）")
        return

    if a.cmd == "topics":
        by = collections.defaultdict(list)
        for b in allb:
            for t in filter(None, b["topic"].split(",")):
                by[t].append(b)
        for t in sorted(by):
            mains = [b for b in by[t] if b["role"] == "main"]
            print(f"{t}（main {len(mains)}、ほか {len(by[t]) - len(mains)}）")
            for b in sorted(by[t], key=lambda b: (b["role"] != "main", b["file"], b["line"])):
                print(f"   {b['role'] or '-':8} {b['id']} {b['kind']:7} {b['file']}:{b['line']} {b['chars']:6}字 {b['title'] or b['label']}")
        return

    # check
    ids = collections.Counter(b["id"] for b in allb)
    for i, c in ids.items():
        if c > 1 or not i:
            probs.append(f"id の重複または空：{i!r}（{c} 回）")
    for b in allb:
        w = f"{b['file']}:{b['line']} {b['id']}"
        if b["kind"] not in KINDS:
            probs.append(f"{w}: kind={b['kind']!r} は語彙に無い")
        if b["role"] not in ROLES:
            probs.append(f"{w}: role={b['role']!r} は語彙に無い")
        if b["basis"] not in BASES:
            probs.append(f"{w}: basis={b['basis']!r} は語彙に無い")
        if b["kind"] in ("interp", "prose", "table", "figure") and not b["role"]:
            probs.append(f"{w}: kind={b['kind']} なのに role が無い")
        if b["kind"] in ("interp", "prose", "table", "figure") and b["role"] != "pointer" and not b["topic"]:
            probs.append(f"{w}: topic が無い")
        for u in filter(None, b["uses"].split(",")):
            if u not in ids:
                probs.append(f"{w}: uses={u} の行き先が無い")
    # \bref の行き先は、渡した文書のほか、同じフォルダの、タグの付いた文書の全部から探す（一つの文書だけを検査する時のため）
    sib = set(a.tex)
    for p in a.tex:
        d = os.path.dirname(os.path.abspath(p))
        sib |= {os.path.join(d, f) for f in os.listdir(d) if f.endswith(".tex") and not f.endswith(".brefs.tex")
                and os.path.abspath(os.path.join(d, f)) not in {os.path.abspath(q) for q in a.tex}
                and "\n%% BLOCK " in open(os.path.join(d, f), encoding="utf-8").read()}
    seclabs = {x["id"] for p in sib for x in sections(p)} | {b["id"] for p in sib - set(a.tex) for b in parse(p)[0]}
    for p, (b, lines) in per.items():
        for n, ln in enumerate(lines, 1):
            if ln.startswith("%"):
                continue
            for m in BREF.finditer(ln):
                if "#" not in m.group(1) and m.group(1) not in ids and m.group(1) not in seclabs:
                    probs.append(f"{os.path.basename(p)}:{n}: \\bref{{{m.group(1)}}} の行き先が無い（タグの付いた文書の中に、その id のブロックも見出しも無い）")
    vocab = None
    if os.path.exists(a.topics):
        vocab = {r[0] for r in csv.reader(open(a.topics, encoding="utf-8"), delimiter="\t") if r and not r[0].startswith("#")}
    mains = collections.defaultdict(list)
    for b in allb:
        for t in filter(None, b["topic"].split(",")):
            if vocab is not None and t not in vocab:
                probs.append(f"{b['file']}:{b['line']} {b['id']}: 事柄 {t} が語彙（{a.topics}）に無い")
            if b["role"] == "main":
                mains[t].append(b)
    for t, bs in sorted(mains.items()):
        if len(bs) > 1:
            probs.append(f"事柄 {t} の main が {len(bs)} つ：" + "、".join(f"{b['id']}（{b['file']}:{b['line']}）" for b in bs))
    if a.version:
        names = lean_names(a.version)
        for b in allb:
            for n in filter(None, b["lean"].split(",")):
                if n.split(".")[-1] not in names:
                    probs.append(f"{b['file']}:{b['line']} {b['id']}: lean={n} が {a.version} に無い")
    if a.changed and os.path.exists(a.changed):
        changed = {r[0].split(".")[-1] for r in csv.reader(open(a.changed, encoding="utf-8"), delimiter="\t") if r}
        hit = []
        for b in allb:
            touched = {n.split(".")[-1] for n in filter(None, b["lean"].split(","))} | {n.split(".")[-1] for n in b.get("leanrefs", [])}
            c = sorted(touched & changed)
            if c:
                hit.append(f"   {b['id']} {b['kind']:7} {b['file']}:{b['line']} {b['title'] or b['label']} ← {', '.join(c[:4])}")
        print(f"== 主張が変わった宣言に触れているブロック：{len(hit)}")
        print("\n".join(hit[:200]))
    for p, (b, lines) in per.items():
        un = untagged_envs(lines, b)
        total = sum(1 for ln in lines if ENV_BEGIN.match(ln))
        print(f"== {os.path.basename(p)}：ブロック {len(b)}、環境 {total} のうちタグの無いもの {len(un)}")
        out = outside_lines(lines, b)
        if a.lines:
            rng = [tuple(int(x) for x in r.split("-")) for r in a.lines]
            out = [(n, s) for n, s in out if any(lo <= n <= hi for lo, hi in rng)]
            print(f"   （--lines {' '.join(a.lines)} の中だけを数える）")
        print(f"   どのブロックにも入っていない本文の行：{len(out)}" + ("".join(f"\n      {n}: {t}" for n, t in out[:8]) if b and out else ""))
        if b and out:
            probs.append(f"{os.path.basename(p)}: ブロックの外に、本文の行が {len(out)} 行在る（区切りが読み取れない）")
        hand = []
        for n, ln in enumerate(lines, 1):
            if ln.startswith("%"):
                continue
            for m in re.finditer(r"(?<![\w.}])(\d+(?:\.\d+)*)\s*(章|節)(?!立て)", ln):
                ctx = ln[max(0, m.start() - 22):m.end() + 6]
                if "その文書" in ln[max(0, m.start() - 60):m.start()] or "もう一つの文書" in ln[max(0, m.start() - 80):m.start()] or "主不等式の証明」" in ln[max(0, m.start() - 40):m.start()]:
                    kind = "別の文書"
                else:
                    kind = "この文書"
                hand.append((n, kind, ctx))
        own = [h for h in hand if h[1] == "この文書"]
        print(f"   手で書いた章・節の番号：この文書を指すもの {len(own)}、別の文書を指すもの {len(hand) - len(own)}")
        for n, kind, ctx in own[:12]:
            print(f"      {n}: …{ctx}…")
    if a.style or a.style_strict:
        for p, (b, lines) in per.items():
            probs += style_checks(p, b, a.style_strict)
    print(f"== 問題：{len(probs)}")
    for x in probs[:200]:
        print("  " + x)
    sys.exit(1 if probs else 0)


if __name__ == "__main__":
    main()
