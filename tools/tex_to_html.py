# grh-lean の study/tools/tex_to_html.py を写して直したもの（ATTRIBUTION.md）。
"""TeX の文書（docs の様式）から、セクションごとに分けた HTML のページを作る。PDF と同じソースから作るための道具。

使い方：python3 -P -s tools/tex_to_html.py <文書.tex> <出力のフォルダ> [--edition 版] [--source-url URL] [--pdf 相対パス] [--home 相対パス]
例：python3 -P -s tools/tex_to_html.py docs/mainproof.tex study/site/mainproof --edition grh-snapshot \\
      --source-url https://github.com/<利用者>/<リポジトリ>/blob/main/grh-refactored/src/ --pdf ../../notes/mainproof.pdf

- 定理の番号：--thm-level 1 で、\\subsection ごとの通し（「部.章.番号」）。既定は \\section ごと。
  前文に \\counterwithout{definition}{section} が在れば、文書全体の通し（「番号」だけ）。
- ページの分け方：\\section（章）ごとに一枚（章の冒頭の文と、セクションの一覧）、\\subsection（セクション）ごとに一枚。
  ページの名前は、見出しのラベルから作る（sec:seesaw → sec-seesaw.html）。ラベルの無い見出しは、番号から（s-4-4.html）。
  index.html は、題、断り書き、\\section* の部分、全体の目次。
- 番号は、TeX と同じ決まりで数え直す（.aux は読まない）：章・セクション・小節の番号、定理環境の番号（sgkthm.sty の決まり：
  全部の環境が一つのカウンタを共有し、章ごとに 1 から。「章.番号」）、番号つきの式、図。付録は A, B, …。
  だから、PDF と HTML で番号が一致する。
- \\ref・\\eqref は、行き先のページへのリンクにする（文字は番号）。
- \\lean{名前} は、--edition の宣言の表で一つに決まれば、--source-url の下のソースの行へのリンクにする。
  \\src{パス:行} と \\leanhead{宣言}{場所} の場所も、ファイルがあればリンクにする。
- 図（tikzpicture）は、一つずつ lualatex で PDF にし、pdftocairo で SVG にして埋める（中身が同じなら作り直さない）。
- 本文の変換は pandoc（--mathjax）。pandoc が扱えない所（定理環境の番号、Lean の名前、enumerate の番号の形、図）は、
  先に目印に置き換えて、後で HTML に戻す。
- \\bref{ID}（ブロックの id で引く参照。block_tags.py）：同じ文書の中は \\ref と同じ。別の文書は、そのブロックの在るページへのリンク。
読むだけの道具ではない：出力のフォルダの中の *.html と fig-*.svg、style.css、anchors.tsv（ラベル → ページ）を作り直す（ほかのファイルは触らない）。
"""
import argparse
import hashlib
import html
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

THM = {"definition": "定義", "example": "例", "remark": "注意", "question": "問い", "observation": "観察", "interpretation": "解釈",
       "exercise": "演習", "theorem": "定理", "proposition": "命題", "lemma": "補題", "corollary": "系", "proposition*": "命題"}
KIND_CLASS = {"definition": "def", "example": "ex", "remark": "ex", "question": "ex", "observation": "ex", "interpretation": "ex",
              "exercise": "ex", "theorem": "thm", "proposition": "thm", "lemma": "thm", "corollary": "thm", "proposition*": "thm"}


def braced(s, i):
    """s[i] == '{' のとき、対応する '}' までの中身と、その次の位置。"""
    assert s[i] == "{", s[i:i + 30]
    d, j = 0, i
    while j < len(s):
        c = s[j]
        if c == "\\":
            j += 2
            continue
        if c == "{":
            d += 1
        elif c == "}":
            d -= 1
            if d == 0:
                return s[i + 1:j], j + 1
        j += 1
    raise ValueError("閉じ括弧が無い：" + s[i:i + 60])


def bracketed(s, i):
    """s[i] == '[' のとき、対応する ']' までの中身（{} の中の ] は数えない）と、その次の位置。"""
    d, j = 0, i + 1
    while j < len(s):
        c = s[j]
        if c == "\\":
            j += 2
            continue
        if c == "{":
            d += 1
        elif c == "}":
            d -= 1
        elif c == "]" and d == 0:
            return s[i + 1:j], j + 1
        j += 1
    raise ValueError("] が無い")


class Conv:
    def __init__(self, a):
        self.thm_level = getattr(a, "thm_level", 0)
        self.a = a
        self.tok = {}        # 目印 -> HTML
        self.n = 0
        self.labels = {}     # ラベル -> (番号の文字列, 種類)
        self.figs = []
        self.graph = None
        if a.edition:
            from depgraph import Graph
            self.graph = Graph(a.edition, drop_shared_proofs=True)
            self.root = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), a.edition, "src")

    def put(self, htm):
        self.n += 1
        k = f"ZZTOK{self.n}ZZ"
        self.tok[k] = htm
        return k

    # ---- Lean の名前と場所
    def lean_link(self, name):
        code = "<code>" + html.escape(name) + "</code>"
        if self.graph and self.a.source_url:
            try:
                r = self.graph.resolve(name)
                url = self.a.source_url + self.graph.module(r).replace(".", "/") + ".lean#L" + str(self.graph.decls[r]["line"])
                return f'<a class="lean" href="{url}">{code}</a>'
            except Exception:
                pass
        return f'<span class="lean">{code}</span>'

    def src_link(self, txt):
        m = re.match(r"\s*((?:New|Lib)/[\w/]+\.lean)(?::(\d+))?", txt)
        shown = '<span class="src">' + html.escape(txt.strip()) + "</span>"
        if m and self.graph and self.a.source_url and os.path.exists(os.path.join(self.root, m.group(1))):
            return f'<a class="srclink" href="{self.a.source_url}{m.group(1)}{"#L" + m.group(2) if m.group(2) else ""}">{shown}</a>'
        return shown

    # ---- 図
    def tikz(self, body, preamble):
        body = re.sub(r"\\ref\{([^}]*)\}", lambda m: self.labels.get(m.group(1), ("??",))[0], body)
        h = hashlib.sha1(body.encode()).hexdigest()[:12]
        name = f"fig-{h}.svg"
        out = os.path.join(self.a.out, name)
        if not os.path.exists(out):
            libs = "".join(re.findall(r"\\usetikzlibrary\{[^}]*\}", preamble))
            src = ("\\documentclass[tikz,border=6pt]{standalone}\n\\usepackage[haranoaji]{luatexja-preset}\n"
                   "\\usepackage{amsmath,amssymb}\n" + libs + "\n\\begin{document}\n" + body + "\n\\end{document}\n")
            with tempfile.TemporaryDirectory() as d:
                open(os.path.join(d, "f.tex"), "w", encoding="utf-8").write(src)
                r = subprocess.run(["lualatex", "-interaction=nonstopmode", "f.tex"], cwd=d, capture_output=True)
                if not os.path.exists(os.path.join(d, "f.pdf")):
                    print("図を作れなかった：", r.stdout.decode(errors="replace")[-400:])
                    return "<p>[図]</p>"
                r2 = subprocess.run(["pdftocairo", "-svg", os.path.join(d, "f.pdf"), out], capture_output=True)
                if r2.returncode or not os.path.exists(out):
                    print("図を SVG にできなかった：", r2.stderr.decode(errors="replace")[-300:])
                    return "<p>[図]</p>"
        self.figs.append(name)
        return f'<div class="figure"><img src="{name}" alt="図"></div>'

    # ---- 前処理：番号を数え、目印に置き換える
    def pre(self, body, preamble):
        # Verbatim を先に守る
        def verb(m):
            return "\n\n" + self.put("<pre><code>" + html.escape(m.group(1).strip("\n")) + "</code></pre>") + "\n\n"
        body = re.sub(r"\\begin\{Verbatim\}(?:\[[^\]]*\])?\n(.*?)\\end\{Verbatim\}", verb, body, flags=re.S)
        body = re.sub(r"(?<!\\)%.*", "", body)                       # コメント
        # セルの中で改行するための、一列の入れ子の tabular
        body = re.sub(r"\\begin\{tabular\}\[[tbc]\]\{@\{\}[lcr]@\{\}\}(.*?)\\end\{tabular\}",
                      lambda m: re.sub(r"\\\\\s*", " ZZBRZZ ", m.group(1)), body, flags=re.S)
        body = body.replace("\\maketitle", "").replace("\\linenumbers", "").replace("\\tableofcontents", "")
        # longtable（ページをまたぐ表）は、HTML では普通の表にする：頭と足の指定を外し、足の罫線を表の終わりへ移す
        def longtable(m):
            spec, inner = m.group(1), m.group(2)
            inner = re.sub(r"\\endfirsthead|\\endhead|\\endlastfoot", "", inner)
            inner = re.sub(r"\\bottomrule\s*\\endfoot", "", inner)
            inner = inner.replace("\\endfoot", "")
            # 表の途中の見出しの行（\multicolumn{n}{…}{題}）は、一列めに題を置いた行にする（pandoc が、列の指定つきの形を読めない）
            inner = re.sub(r"\\multicolumn\{(\d+)\}\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}\{((?:[^{}]|\{[^{}]*\})*)\}",
                           lambda mm: mm.group(2) + " &" * (int(mm.group(1)) - 1), inner)
            return "\\begin{center}\\small\n\\begin{tabular}" + spec + inner + "\\bottomrule\n\\end{tabular}\n\\end{center}"
        body = re.sub(r"\\begin\{longtable\}(\{(?:[^{}]|\{[^{}]*\})*\})(.*?)\\end\{longtable\}", longtable, body, flags=re.S)
        # 一回目：番号と、ラベルの表
        sec = [0, 0, 0]
        appendix = False
        thm = eq = fig = 0
        cur = ""            # 今の番号（ラベルが環境の外にあるとき用）
        pat = re.compile(r"\\appendix\b|\\(section|subsection|subsubsection)(\*?)\{|\\begin\{(" + "|".join(re.escape(k) for k in THM) +
                         r"|equation|figure)\}|\\label\{([^}]*)\}")
        secnum = lambda: (chr(64 + sec[0]) if appendix else str(sec[0]))  # noqa: E731
        self.secs = []      # (level, 番号, 位置)
        for m in pat.finditer(body):
            if m.group(0).startswith("\\appendix"):
                appendix, sec = True, [0, 0, 0]
            elif m.group(1):
                lv = ["section", "subsection", "subsubsection"].index(m.group(1))
                if m.group(2):
                    cur = ""
                else:
                    sec[lv] += 1
                    for k in range(lv + 1, 3):
                        sec[k] = 0
                    if lv <= self.thm_level:
                        thm = 0
                    cur = ".".join([secnum()] + [str(x) for x in sec[1:lv + 1]])
                self.secs.append((m.start(), lv, "" if m.group(2) else cur))
            elif m.group(3):
                e = m.group(3)
                if e == "equation":
                    eq += 1
                    cur = str(eq)
                elif e == "figure":
                    fig += 1
                    cur = str(fig)
                elif e != "proposition*":
                    thm += 1
                    cur = (str(thm) if self.thm_level < 0 else
                           ".".join([secnum()] + [str(x) for x in sec[1:self.thm_level + 1]] + [str(thm)]))
                self.secs.append((m.start(), "env", cur if e != "proposition*" else ""))
            else:
                self.labels.setdefault(m.group(4), (cur, ""))
        # \setcurrentlabel{文字}\label{L}：\ref{L} は、その文字を出す（番号の無い所に、名前で付けたラベル）
        for m in re.finditer(r"\\setcurrentlabel\{([^}]*)\}\s*\\label\{([^}]*)\}", body):
            self.labels[m.group(2)] = (m.group(1), "")
        # 番号の無い節（\section*{題}\label{L}）：\ref{L} は、題の「：」の前を出す
        for m in re.finditer(r"\\section\*\{([^{}]*)\}\s*\\label\{([^}]*)\}", body):
            self.labels[m.group(2)] = (re.split("[：:]", m.group(1))[0], "")
        nums = {p: (lv, num) for p, lv, num in self.secs}

        # 二回目：置き換え
        out, i = [], 0
        tok = re.compile(r"\\(section|subsection|subsubsection)\*?\{|\\begin\{(" + "|".join(re.escape(k) for k in THM) +
                         r")\}|\\end\{(" + "|".join(re.escape(k) for k in THM) + r")\}|\\begin\{tikzpicture\}|\\begin\{figure\}(?:\[[^\]]*\])?|\\end\{figure\}"
                         r"|\\caption\{|\\begin\{equation\}|\\label\{([^}]*)\}|\\(eq)?ref\{([^}]*)\}|\\leanhead\{|\\(lean|src|leanh|srch)\{([^}]*)\}"
                         r"|\\leanat\{|\\begin\{enumerate\}\[([^\]]*)\]|\\begin\{(itemize|description)\}\[[^\]]*\]|\\appendix\b|\\renewcommand\{\\thesection\}\{[^}]*\{[^}]*\}\}")
        envno = 0
        pending_eq = None
        while True:
            m = tok.search(body, i)
            if not m:
                out.append(body[i:])
                break
            out.append(body[i:m.start()])
            g = m.group(0)
            i = m.end()
            if m.group(1):
                title, i = braced(body, m.end() - 1)
                lv, num = nums[m.start()]
                k = self.put(f'<span class="secno" data-lv="{lv}">{num}</span>')
                out.append(f"\n\n\\{m.group(1)}{{{k} {title}}}\n\n")
            elif m.group(2):
                e = m.group(2)
                title = ""
                if body[i:i + 1] == "[":
                    title, i = bracketed(body, i)
                envno += 1
                num = nums[m.start()][1]
                out.append(f"\n\nZZENVB{envno}ZZ {e} ZZNUM{num}ZZ {title} ZZENVT{envno}ZZ\n\n")
            elif m.group(3):
                out.append("\n\nZZENVEZZ\n\n")
            elif g.startswith("\\begin{tikzpicture}"):
                j = body.index("\\end{tikzpicture}", i) + len("\\end{tikzpicture}")
                out.append("\n\n" + self.put(self.tikz(body[m.start():j], preamble)) + "\n\n")
                i = j
            elif g.startswith("\\begin{figure}"):
                out.append("\n\nZZFIGBZZ\n\n")
            elif g == "\\end{figure}":
                out.append("\n\nZZFIGEZZ\n\n")
            elif g == "\\caption{":
                cap, i = braced(body, m.end() - 1)
                fign = [n for p, lv, n in self.secs if lv == "env" and p < m.start()][-1]
                out.append(f"\n\nZZCAPBZZ 図 {fign}：{cap} ZZCAPEZZ\n\n")
            elif g == "\\begin{equation}":
                pending_eq = nums[m.start()][1]
                out.append(g + f"\\tag{{{pending_eq}}}")
            elif m.group(4) is not None:
                out.append(self.put(f'<span class="anchor" id="{html.escape(m.group(4))}"></span>'))
            elif m.group(6) is not None:
                lab = m.group(6)
                num = self.labels.get(lab, ("??", ""))[0] or "ここ"
                txt = f"({num})" if m.group(5) else num
                out.append(self.put(f'<a class="ref" data-ref="{html.escape(lab)}">{txt}</a>'))
            elif g == "\\leanhead{":
                a1, j = braced(body, m.end() - 1)
                a2, i = braced(body, j)
                a1 = re.sub(r"\\lean\{([^}]*)\}", lambda x: self.put(self.lean_link(x.group(1))), a1)
                locs = "、".join(self.put(self.src_link(x)) for x in re.split(r"、", a2) if x.strip())
                out.append("\n\nZZLHBZZ Lean の宣言：" + a1 + (" ZZBRZZ Lean の場所：" + locs if locs else "") + " ZZLHEZZ\n\n")
            elif m.group(7):
                out.append(self.put(self.lean_link(m.group(8)) if m.group(7) in ("lean", "leanh") else self.src_link(m.group(8))))
            elif g == "\\leanat{":
                a1, i = braced(body, m.end() - 1)
                out.append("\n\nZZLHBZZ Lean の場所：" + self.put(self.src_link(a1)) + " ZZLHEZZ\n\n")
            elif m.group(9) is not None:
                o = m.group(9)
                style = ("roman" if "\\roman" in o else "alph" if "\\alph" in o else "arabic" if "\\arabic" in o else "")
                paren = "paren" if re.search(r"label=\(", o) else ""
                out.append(f"\n\nZZOL{style}{paren}ZZ\n\n\\begin{{enumerate}}")
            elif m.group(10):
                out.append(f"\\begin{{{m.group(10)}}}")
            else:
                pass  # \appendix、\renewcommand{\thesection} は捨てる
        return "".join(out)

    # ---- 後処理
    def post(self, h):
        h = re.sub(r"<p>ZZOL(\w*?)ZZ</p>\s*<ol[^>]*>", lambda m: f'<ol class="ol-{m.group(1) or "plain"}">', h)
        # 段落の途中（証明の見出しのすぐ後など）で始まる番号付きの箇条書き
        h = re.sub(r"\s*ZZOL(\w*?)ZZ</p>\s*<ol[^>]*>", lambda m: f'</p>\n<ol class="ol-{m.group(1) or "plain"}">', h)
        def envb(m):
            e, num, title = m.group(2), m.group(3), m.group(4).strip()
            name = THM[e] + (" " + num if num else "")
            return (f'<div class="env {KIND_CLASS[e]}" data-num="{num}"><p class="env-head"><span class="env-name">{name}</span>'
                    + (f'<span class="env-title">（{title}）</span>' if title else "") + "</p>")
        h = re.sub(r"<p>ZZENVB(\d+)ZZ ([\w*]+) ZZNUM([\w.]*)ZZ (.*?)ZZENVT\1ZZ</p>", envb, h, flags=re.S)
        h = h.replace("<p>ZZENVEZZ</p>", "</div>")
        h = re.sub(r"<p>ZZLHBZZ (.*?) ZZLHEZZ</p>", lambda m: '<p class="leanhead">' + m.group(1).replace(" ZZBRZZ ", "<br>") + "</p>", h, flags=re.S)
        h = h.replace("ZZBRZZ", "<br>")
        h = h.replace("<p>ZZFIGBZZ</p>", '<div class="figure-block">').replace("<p>ZZFIGEZZ</p>", "</div>")
        h = re.sub(r"<p>ZZCAPBZZ (.*?) ZZCAPEZZ</p>", r'<p class="caption">\1</p>', h, flags=re.S)
        for _ in range(3):
            h = re.sub(r"ZZTOK\d+ZZ", lambda m: self.tok[m.group(0)], h)
        # 数式の中のラベル（目印の span）は、数式の前に出す。\notag は消す（番号は付けないので）
        def mathfix(m):
            body = m.group(2)
            anchors = re.findall(r'<span class="anchor" id="[^"]*"></span>', body)
            body = re.sub(r'<span class="anchor" id="[^"]*"></span>', "", body)
            body = re.sub(r"\\(notag|nonumber)\b", "", body)
            body = re.sub(r'<a [^>]*>(.*?)</a>', r"\1", body, flags=re.S)  # 数式の中のリンクは、文字だけにする
            return "".join(anchors) + m.group(1) + body + m.group(3)
        h = re.sub(r'(<span class="math display">\\\[)(.*?)(\\\]</span>)', mathfix, h, flags=re.S)
        # 環境の最初のラベルを、環境の id にする
        h = re.sub(r'(<div class="env [^>]*?)(>.*?)<span class="anchor" id="([^"]*)"></span>',
                   lambda m: (m.group(1) + f' id="{m.group(3)}"' + m.group(2)) if "</div>" not in m.group(2) else m.group(0), h, flags=re.S)
        return h


CSS = """
:root{--bg:#fdfdfb;--fg:#1c1c1c;--mut:#666;--line:#ddd;--thm:#1f5fa8;--def:#2a7a3b;--ex:#8a6d1a;--link:#0b57a4;--code:#f2f1ec;--side:#f6f5f0}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#16171a;--fg:#e6e6e3;--mut:#9a9a96;--line:#333;--thm:#7fb2ee;--def:#7fcf8f;--ex:#d8bb6a;--link:#8ab4f8;--code:#22242a;--side:#1c1e22}}
:root[data-theme="dark"]{--bg:#16171a;--fg:#e6e6e3;--mut:#9a9a96;--line:#333;--thm:#7fb2ee;--def:#7fcf8f;--ex:#d8bb6a;--link:#8ab4f8;--code:#22242a;--side:#1c1e22}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font-family:"Hiragino Mincho ProN","Yu Mincho","Noto Serif JP",serif;line-height:1.85;font-size:17px}
a{color:var(--link);text-decoration:none}a:hover{text-decoration:underline}
.wrap{display:flex;max-width:1180px;margin:0 auto}
nav.side{width:290px;flex:none;padding:18px 14px;background:var(--side);border-right:1px solid var(--line);font-family:"Hiragino Sans","Yu Gothic","Noto Sans JP",sans-serif;font-size:13.5px;line-height:1.55;position:sticky;top:0;height:100vh;overflow:auto}
nav.side .home{display:block;color:var(--mut);font-size:12.5px;margin-bottom:8px}
nav.side .doc{font-weight:700;font-size:15px;margin-bottom:10px;display:block;color:var(--fg)}
nav.side ol{list-style:none;margin:0;padding:0}nav.side li{margin:3px 0}
nav.side ol ol{margin:2px 0 6px 12px;padding-left:8px;border-left:1px solid var(--line)}
nav.side a{color:var(--fg)}nav.side a.cur{color:var(--link);font-weight:700}
nav.side .no{color:var(--mut);margin-right:5px}
main{flex:1;min-width:0;padding:22px 34px 60px}
.crumb,.pager{font-family:"Hiragino Sans","Yu Gothic","Noto Sans JP",sans-serif;font-size:13.5px;color:var(--mut)}
.pager{display:flex;justify-content:space-between;gap:16px;margin:26px 0 0;padding-top:14px;border-top:1px solid var(--line)}
h1,h2,h3{font-family:"Hiragino Sans","Yu Gothic","Noto Sans JP",sans-serif;line-height:1.4}
h1{font-size:25px;margin:10px 0 18px}h2{font-size:21px;margin:8px 0 16px}h3{font-size:17.5px;margin:30px 0 10px}
.secno{color:var(--mut);margin-right:.5em;font-weight:400}
.env{margin:20px 0;padding:6px 16px 8px;border-left:3px solid var(--thm);background:color-mix(in srgb,var(--thm) 5%,transparent)}
.env.def{border-color:var(--def);background:color-mix(in srgb,var(--def) 5%,transparent)}
.env.ex{border-color:var(--ex);background:color-mix(in srgb,var(--ex) 5%,transparent)}
.env-head{margin:6px 0 2px;font-family:"Hiragino Sans","Yu Gothic","Noto Sans JP",sans-serif}
.env-name{font-weight:700;color:var(--thm)}.env.def .env-name{color:var(--def)}.env.ex .env-name{color:var(--ex)}
.env-title{margin-left:.3em}
.leanhead{font-size:13.5px;color:var(--mut);margin:0 0 8px;line-height:1.6;font-family:"Hiragino Sans","Yu Gothic",sans-serif;overflow-wrap:anywhere}
code,.src{font-family:"DejaVu Sans Mono",Menlo,Consolas,monospace;font-size:.86em}
code{background:var(--code);padding:1px 4px;border-radius:3px;overflow-wrap:anywhere}
.src{font-family:"Hiragino Sans",sans-serif;font-size:.88em;overflow-wrap:anywhere}
pre{background:var(--code);padding:10px 12px;overflow:auto;border-left:2px solid var(--line);font-size:14px;line-height:1.5}pre code{background:none;padding:0}
table{border-collapse:collapse;margin:14px auto;font-size:15px;width:auto!important;max-width:100%}
th,td{padding:5px 10px;vertical-align:top;border-bottom:1px solid var(--line)}thead th{border-bottom:2px solid var(--fg);border-top:2px solid var(--fg)}
tbody tr:last-child td{border-bottom:2px solid var(--fg)}
.tablewrap{overflow-x:auto}
.center{text-align:center}.center p{text-align:left}
.figure,.figure-block{text-align:center;margin:18px 0}.figure img{max-width:100%}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]) .figure img{filter:invert(.9) hue-rotate(180deg)}}
.caption{font-size:14.5px;color:var(--mut)}
ol.ol-romanparen,ol.ol-alphparen,ol.ol-arabicparen{list-style:none;counter-reset:i;padding-left:2.6em}
ol.ol-romanparen>li,ol.ol-alphparen>li,ol.ol-arabicparen>li{counter-increment:i;position:relative}
ol.ol-romanparen>li::before{content:"(" counter(i,lower-roman) ")";position:absolute;left:-2.6em;width:2.2em;text-align:right}
ol.ol-alphparen>li::before{content:"(" counter(i,lower-alpha) ")";position:absolute;left:-2.6em;width:2.2em;text-align:right}
ol.ol-arabicparen>li::before{content:"(" counter(i) ")";position:absolute;left:-2.6em;width:2.2em;text-align:right}
.note{border:1px solid var(--line);padding:8px 14px;font-size:14.5px;margin:14px 0}
.toc ol{list-style:none;padding-left:0}.toc ol ol{padding-left:1.6em;margin-bottom:8px}.toc>ol>li{margin:6px 0;font-weight:700}.toc ol ol li{font-weight:400}
mjx-container{overflow-x:auto;overflow-y:hidden;max-width:100%}
@media (max-width:860px){.wrap{display:block}nav.side{position:static;width:auto;height:auto;border-right:0;border-bottom:1px solid var(--line)}main{padding:16px}body{font-size:16px}}
"""

PAGE = """<!doctype html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><link rel="stylesheet" href="style.css">
<script>window.MathJax={{tex:{{inlineMath:[['\\\\(','\\\\)']],displayMath:[['\\\\[','\\\\]']],tags:'none',macros:{macros}}},options:{{skipHtmlTags:['script','noscript','style','textarea','pre','code']}}}};</script>
<script defer src="https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/tex-chtml.js"></script>
</head><body><div class="wrap"><nav class="side">{home}<a class="doc" href="index.html">{doc}</a>{side}</nav>
<main><div class="crumb">{crumb}</div>
{body}
<div class="pager"><span>{prev}</span><span>{next}</span></div></main></div></body></html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tex")
    ap.add_argument("out")
    ap.add_argument("--edition")
    ap.add_argument("--source-url")
    ap.add_argument("--pdf")
    ap.add_argument("--home", help="サイトの入口のページへの相対パス（目次の上にリンクを出す）")
    ap.add_argument("--thm-level", type=int, default=0,
                    help="定理の番号を付ける階層。0：\\section ごと（既定）。1：\\subsection ごと（部・章・節の三階層の文書）。"
                         "前文に \\counterwithout{definition}{section} が在れば、これを無視して文書全体の通し")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    src = open(a.tex, encoding="utf-8").read()
    src = src.replace("\\qedhere", "")  # 証明の終わりの印の位置の指定。HTML では要らない（数式の中に残ると、そのまま表示される）
    preamble, body = src.split("\\begin{document}", 1)
    body = body.split("\\end{document}")[0]
    # 付録の節の題が「付録 A：…」で始まる時（節に番号を付けない文書の書き方）、頭の「付録 A：」は落とす（番号 A を、こちらで付けるので）
    if "\\appendix" in body:
        head, tail = body.split("\\appendix", 1)
        tail = re.sub(r"(\\section\*?\{)付録\s*(?:[A-Z]|\\theapp)\s*[：:]\s*", r"\1", tail)
        body = head + "\\appendix" + tail
    tm = re.search(r"\\title\{", preamble)
    title = re.sub(r"\\\\(\[[^\]]*\])?|\\large|\\Large", " ", braced(preamble, tm.end() - 1)[0]).strip() if tm else os.path.basename(a.tex)
    title = re.sub(r"\s+", " ", title)
    author = re.search(r"\\author\{([^}]*)\}", preamble)
    author = author.group(1).replace("\\and", "、") if author else ""
    date = re.search(r"\\date\{([^}]*)\}", preamble)
    date = date.group(1) if date else ""
    c = Conv(a)
    # 前文に \counterwithout{definition}{section} が在れば、定理の番号は文書全体の通し（節の番号を付けず、節で 1 に戻さない）
    if re.search(r"^\\counterwithout\{definition\}\{section\}", preamble, re.M):
        c.thm_level = -1
    # \bref{ID}：ブロックの id で引く参照（block_tags.py brefs と同じ表）。同じ文書の中は \ref の形に直して、下の仕組みに任せる。
    # 別の文書は、そのブロックの在るページへのリンク（行き先は、その文書の出力のフォルダの anchors.tsv。無ければ目次へ）
    if "\\bref{" in body or "\\brefs{" in body:
        import block_tags
        nd = os.path.dirname(os.path.abspath(a.tex))
        docs = sorted(os.path.join(nd, f) for f in os.listdir(nd) if f.endswith(".tex") and not f.endswith(".brefs.tex")
                      and "\n%% BLOCK " in open(os.path.join(nd, f), encoding="utf-8").read())
        tab = block_tags.bref_table(docs)
        me = os.path.basename(a.tex)
        anchors, noanchor = {}, set()

        def bref(m):
            if m.group(2) not in tab:
                return "[??" + m.group(2) + "]"
            b, doc, dtitle = tab[m.group(2)]
            txt = block_tags.bref_text(b, doc == me, dtitle, short=bool(m.group(1)) and doc != me)
            if doc == me:
                return txt
            stem = os.path.splitext(doc)[0]
            if stem not in anchors:
                f = os.path.join(os.path.dirname(os.path.abspath(a.out)), stem, "anchors.tsv")
                anchors[stem] = dict(ln.rstrip("\n").split("\t") for ln in open(f, encoding="utf-8")) if os.path.exists(f) else {}
            page = anchors[stem].get(b["anchor"])
            if not page:
                noanchor.add(m.group(2))
            href = f"../{stem}/{page}#{b['anchor']}" if page else f"../{stem}/index.html"
            return c.put(f'<a class="ref" href="{html.escape(href)}">') + txt + c.put("</a>")
        body = re.sub(r"\\bref(s?)\{([^}]*)\}", bref, body)
        if noanchor:
            print(f"別の文書への参照で、行き先のページが分からないもの {len(noanchor)}（相手の文書を先に作ってから、もう一度回す）：{sorted(noanchor)[:8]}")
    pre = c.pre(body, preamble)
    # pandoc に渡す：本文で使う簡単なマクロだけ前に置く（\interp、論文の場所の \paperref、文献の \litref）
    # 数式のマクロ：引数の無い \newcommand で、中身が \math…・\operatorname で始まるものと、\DeclareMathOperator。
    # 文書ごとに違うので、前文から拾う（以前は Cp と cO だけを決め打ちにしていて、ほかは HTML で生のまま出ていた）
    mathmac = {m.group(1): m.group(2) for m in
               re.finditer(r"^\\newcommand\{\\([A-Za-z]+)\}\{(\\(?:math[a-z]+|operatorname)\{[^{}]*\}(?:_[A-Za-z0-9])?)\}\s*$", preamble, re.M)}
    mathmac.update({m.group(1): r"\operatorname{" + m.group(2) + "}" for m in
                    re.finditer(r"^\\DeclareMathOperator\*?\{\\([A-Za-z]+)\}\{([^{}]*)\}", preamble, re.M)})
    macros = "\n".join([m.group(0) for m in re.finditer(r"^\\newcommand\{\\(interp|paperref|litref)\}.*$", preamble, re.M)]
                       + [r"\newcommand{\%s}{%s}" % kv for kv in mathmac.items()])
    def box(t):   # \fbox{\parbox{幅}{中身}} を、枠つきの段落にする
        t = t.replace(r"\mbox{}\par\noindent\fbox", r"\noindent\fbox")   # 見出しの行を詰まらせないための空の箱（PDF 用）
        while True:
            m = re.search(r"\\fbox\{\\parbox\{[^}]*\}\{", t)
            if not m:
                return t
            inner, j = braced(t, m.end() - 1)
            inner = re.sub(r"^\s*\\small\s*(\\raggedright\s*)?", "", inner)
            t = t[:m.start()] + "\n\nZZNOTEBZZ " + inner + " ZZNOTEEZZ\n\n" + t[j + 1:]
    r = subprocess.run(["pandoc", "-f", "latex", "-t", "html5", "--mathjax", "--wrap=none"],
                       input=macros + "\n\n" + box(pre), capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr)
    h = c.post(r.stdout)
    h = re.sub(r"<table", '<div class="tablewrap"><table', h).replace("</table>", "</table></div>")
    h = re.sub(r"<p>\s*</p>", "", h)
    h = re.sub(r"<p>ZZNOTEBZZ ((?:(?!</p>).)*?) ZZNOTEEZZ</p>", r'<p class="note">\1</p>', h, flags=re.S)
    # 箱の中に箇条書きなどが在って、段落が分かれた場合：箱の全体を div で包む
    h = h.replace("<p>ZZNOTEBZZ ", '<div class="note"><p>').replace(" ZZNOTEEZZ</p>", "</p></div>")
    h = h.replace("<p>ZZNOTEEZZ</p>", "</div>").replace("ZZNOTEEZZ", "</div>").replace("ZZNOTEBZZ ", '<div class="note">')

    # ---- 見出しで分ける
    parts = re.split(r"(?=<h[12][ >])", h)
    pages = []   # dict(file, lv, num, title, html, chap)
    front = parts[0]
    chap = None
    for p in parts[1:]:
        m = re.match(r'<h([12])[^>]*>(.*?)</h\1>', p, re.S)
        lv, head = int(m.group(1)), m.group(2)
        nm = re.search(r'<span class="secno"[^>]*>([^<]*)</span>', head)
        num = nm.group(1) if nm else ""
        text = re.sub(r"<span class=\"secno\".*?</span>", "", head).strip()
        # ファイルの名前：見出しにラベルがあれば、ラベルから（番号が変わっても URL が変わらないように）。無ければ番号から
        lab = re.match(r'\s*(?:<p>)?\s*<span class="anchor" id="([^"]*)">', p[m.end():])
        slug = re.sub(r"[^A-Za-z0-9]+", "-", lab.group(1)).strip("-") if lab else ("s-" + num.replace(".", "-") if num else "")
        p = re.sub(r'^<h([12])[^>]*>', lambda x: f'<h{x.group(1)} id="{lab.group(1) if lab else slug}">', p, count=1)
        if lab:
            p = p.replace(lab.group(0), lab.group(0).replace(f'<span class="anchor" id="{lab.group(1)}">', '<span class="anchor">'), 1)
        if lv == 1:
            if not num and not pages:   # 最初の章より前の \section*：前付けとして index に入れる
                front += re.sub(r"^<h1", "<h2", p.replace("</h1>", "</h2>", 1))
                chap = None
                continue
            if not num:        # 章の間に在る \section*（部の前置きなど）：番号の無い、一つのページにする
                slug = slug or f"unnumbered-{len(pages)}"
            chap = dict(file=slug + ".html", lv=1, num=num, title=text, html=p, subs=[])
            pages.append(chap)
        elif chap is None:
            front += p
        else:
            pg = dict(file=slug + ".html", lv=2, num=num, title=text, html=p, chap=chap)
            chap["subs"].append(pg)
            pages.append(pg)
    idx = dict(file="index.html", lv=0, num="", title=title, html=front)
    allp = [idx] + pages
    names = [p["file"] for p in allp]
    assert len(set(names)) == len(names), "ページの名前が重なっている：" + str([n for n in names if names.count(n) > 1][:5])
    for f in os.listdir(a.out):          # 前に作ったページを消す（名前が変わったページが残らないように）
        if f.endswith(".html"):
            os.remove(os.path.join(a.out, f))
    where = {}
    for pg in allp:
        for i in re.findall(r'\bid="([^"]+)"', pg["html"]):
            where.setdefault(i, pg["file"])
    # 見出しのラベル（見出しの直後のアンカー）は、ページの先頭を指す

    def fix_refs(t, me):
        def f(m):
            lab = m.group(1)
            if lab not in where:
                return f'<span class="ref">{m.group(2)}</span>'
            return f'<a class="ref" href="{"" if where[lab] == me else where[lab]}#{lab}">{m.group(2)}</a>'
        return re.sub(r'<a class="ref" data-ref="([^"]*)">(.*?)</a>', f, t)

    mj = "{" + ",".join("%s:'%s'" % (k, v.replace("\\", "\\\\\\\\")) for k, v in mathmac.items()) + "}"
    plain = lambda t: re.sub(r"<[^>]+>", "", t)  # noqa: E731

    def side(me):
        s = "<ol>"
        for ch in [p for p in pages if p["lv"] == 1]:
            openc = me is ch or me.get("chap") is ch
            s += f'<li><a href="{ch["file"]}" class="{"cur" if me is ch else ""}"><span class="no">{ch["num"]}</span>{ch["title"]}</a>'
            if openc and ch["subs"]:
                s += "<ol>" + "".join(f'<li><a href="{x["file"]}" class="{"cur" if me is x else ""}"><span class="no">{x["num"]}</span>{x["title"]}</a></li>'
                                      for x in ch["subs"]) + "</ol>"
            s += "</li>"
        return s + "</ol>"

    for k, pg in enumerate(allp):
        body_h = pg["html"]
        if pg["lv"] == 0:
            toc = '<div class="toc"><h3>目次</h3><ol>' + "".join(
                f'<li><a href="{ch["file"]}">{ch["num"]}　{ch["title"]}</a><ol>' +
                "".join(f'<li><a href="{x["file"]}">{x["num"]}　{x["title"]}</a></li>' for x in ch["subs"]) + "</ol></li>"
                for ch in pages if ch["lv"] == 1) + "</ol></div>"
            meta = f'<p class="crumb">{html.escape(author)}　{html.escape(date)}' + (f'　<a href="{a.pdf}">PDF 版</a>' if a.pdf else "") + "</p>"
            body_h = f"<h1>{html.escape(title)}</h1>{meta}" + body_h + toc
        elif pg["lv"] == 1 and pg["subs"]:
            body_h += '<div class="toc"><h3>この章のセクション</h3><ol>' + "".join(
                f'<li><a href="{x["file"]}">{x["num"]}　{x["title"]}</a></li>' for x in pg["subs"]) + "</ol></div>"
        if pg["lv"] == 2:      # ページの見出しは h2 のまま、小節は h3
            pass
        crumb = '<a href="index.html">目次</a>' + (f' › <a href="{pg["chap"]["file"]}">{pg["chap"]["num"]} {plain(pg["chap"]["title"])}</a>' if pg.get("chap") else "")
        prv = allp[k - 1] if k else None
        nxt = allp[k + 1] if k + 1 < len(allp) else None
        lnk = lambda x, arrow_l, arrow_r: f'<a href="{x["file"]}">{arrow_l}{x["num"]} {plain(x["title"])}{arrow_r}</a>' if x else ""  # noqa: E731
        t = f'{pg["num"]} {plain(pg["title"])} — {title}' if pg["lv"] else title
        home = f'<a class="home" href="{a.home}">← 入口のページ</a>' if a.home else ""
        out = PAGE.format(title=html.escape(t), macros=mj, doc=html.escape(title), side=side(pg), crumb=crumb, home=home,
                          body=fix_refs(body_h, pg["file"]), prev=lnk(prv, "← ", ""), next=lnk(nxt, "", " →"))
        open(os.path.join(a.out, pg["file"]), "w", encoding="utf-8").write(out)
    open(os.path.join(a.out, "style.css"), "w", encoding="utf-8").write(CSS)
    # ラベル → ページ（別の文書から、\bref で引く時の行き先）
    open(os.path.join(a.out, "anchors.tsv"), "w", encoding="utf-8").write("".join(f"{k}\t{v}\n" for k, v in sorted(where.items())))
    left = sum(len(re.findall(r"ZZ[A-Z]+\w*ZZ", open(os.path.join(a.out, p["file"]), encoding="utf-8").read())) for p in allp)
    missing = sorted({m for p in allp for m in re.findall(r'<a class="ref" data-ref="([^"]*)"', p["html"]) if m not in where})
    print(f"ページ {len(allp)}（章 {sum(1 for p in pages if p['lv'] == 1)}、セクション {sum(1 for p in pages if p['lv'] == 2)}）、図 {len(set(c.figs))}、"
          f"ラベル {len(c.labels)}、残った目印 {left}、行き先の無い参照 {len(missing)} {missing[:8]}")


if __name__ == "__main__":
    main()
