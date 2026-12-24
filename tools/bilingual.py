"""日英の対応を点検する。report は手元の閲覧用、serve は手元で下訳と照合を行う。"""
import argparse
from collections import Counter
from datetime import datetime
import difflib
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
from tempfile import NamedTemporaryFile
import webbrowser

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bilingual_sources import ROOT, BOOK, KEY, glossary, inventory, read, unique, validate

LOCAL = ROOT / "作業/日英"
DRAFT = LOCAL / "下訳"
PUBLIC = BOOK / "en"
REPORT = LOCAL / "index.html"
HTML = ROOT / "tools/bilingual.html"
# 数式、Lean 名、リンク先と参照の照合。自由記述の意味の一致は人が確認する。
PROTECTED = re.compile(
    r"\\(?:label|ref|brefs?|eqref|litref|lean|leanbr|leanh|url|href|begin|end)\{[^{}]*\}"
    r"|\\\[.*?\\\]|\\\(.*?\\\)|(?<!\\)\$\$.*?(?<!\\)\$\$"
    r"|\$\{[^{}]+\}|(?<!\\)\$(?!\{).*?(?<!\\)\$|\{\{[a-zA-Z0-9_.-]+\}\}", re.S)


def fixed(text):
    # 数式内の説明語は訳せるようにする。文字列内の \${...} と TeX の $...$ を区別。
    return Counter(re.sub(r"\\text\{[^{}]*\}", "TEXT", t) for t in PROTECTED.findall(text))


def signature(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def snapshot(unit, en=None):
    return {k:unit[k] for k in ("ja", "terms", "context")} | {"en":en or {}}


def texts(obj):
    return {k:v for k,v in validate(obj).items() if v.strip()}


def issues(ja, en):
    errors = []
    for k, s in en.items():
        if k not in ja:
            errors.append(f"{k} は現在の原文にありません。")
        elif fixed(ja[k]) != fixed(s):
            errors.append(f"{k} の数式・参照・環境名・変数の対応を確認してください。")
    return errors


def differences(old, now):
    rows = []
    for lang in ("ja","en","terms","context"):
        a,b = old[lang],now[lang]
        for k in dict.fromkeys([*a,*b]):
            if a.get(k) == b.get(k):
                continue
            def lines(v):
                if v is None:
                    return []
                return (v if isinstance(v,str) else json.dumps(v,ensure_ascii=False,indent=2)).splitlines()
            delta = difflib.unified_diff(lines(a.get(k)),lines(b.get(k)),n=1,lineterm="")
            rows.append([lang,k,list(delta)[2:]])
    return rows


def load_pair(path):
    if not path.exists():
        return None
    obj = read(path)
    try:
        texts(obj["en"])
        for k in ("ja","en"):
            validate(obj["reviewed"][k])
        if any(not isinstance(obj["reviewed"][k],dict) for k in ("context","terms")):
            raise ValueError
    except (KeyError,ValueError,TypeError) as e:
        raise ValueError(f"{path.name} の en または reviewed の形式を確認してください。") from e
    return obj


def scan():
    items, warnings = inventory()
    terms = glossary()
    pattern = re.compile("|".join(map(re.escape,sorted(terms,key=len,reverse=True)))) if terms else None
    for folder in (DRAFT,PUBLIC):
        for path in sorted(folder.glob("*.json")):
            if path.stem not in items:
                warnings.append(f"対応する原文がありません　{path.relative_to(ROOT)}")
    for key,u in items.items():
        used = set(pattern.findall("\n".join(u["ja"].values()))) if pattern else set()
        u["terms"] = {s:t for s,t in terms.items() if s in used}
        released = load_pair(PUBLIC/(key+".json"))
        draft = load_pair(DRAFT/(key+".json"))
        conflict = bool(draft and draft.get("base") != signature(released))
        active = draft or released
        en = texts(active["en"]) if active else {}
        current = snapshot(u,en)
        changed = differences(active["reviewed"],current) if active else []
        errors = issues(u["ja"],en)
        if conflict:
            errors.append("下訳の開始後に共有版も変更されました。両方を照合し、下訳を別名で退避してから再開してください。")
        filled = len(set(en)&set(u["ja"]))
        if conflict or errors or (changed and (released or any(d[0]!="en" for d in changed))):
            state = "要再確認"
        elif released and not changed:
            state = "確認済み"
        elif not filled:
            state = "未訳"
        elif filled < len(u["ja"]):
            state = "翻訳中"
        else:
            state = "確認待ち"
        u.update(state=state,en=en,filled=filled,changes=changed,errors=errors,draft=bool(draft),
                 date=(released or {}).get("date",""),revision=signature([key,current,released,draft]))
    return {"items":items,"warnings":warnings,"terms":terms,"time":datetime.now().strftime("%Y-%m-%d %H:%M")}


def write(path, text):
    if path.is_symlink() or path.parent.resolve()!=path.parent:
        raise ValueError(f"リンク先には書き込めません。{path.name}")
    path.parent.mkdir(parents=True,exist_ok=True)
    with NamedTemporaryFile("w",dir=path.parent,encoding="utf-8",delete=False) as f:
        f.write(text)
    os.replace(f.name,path)


def save(obj):
    key = obj.get("id","")
    if not isinstance(key,str) or not KEY.fullmatch(key):
        raise ValueError("ID を確認してください。")
    u = scan()["items"].get(key)
    if not u or obj.get("revision") != u["revision"]:
        raise ValueError("原文・用語・訳文が変わりました。入力を控え、再読み込みして差分を確認してください。")
    en = texts(obj["en"])
    dpath = DRAFT / (key+".json")
    path = PUBLIC / (key+".json")
    old = load_pair(path)
    local = load_pair(dpath)
    if local and local.get("base") != signature(old):
        raise ValueError("下訳と共有版の変更が重なっています。上書きしません。")
    if en.keys()-u["ja"].keys():
        raise ValueError("原文にない欄があります。対応を確認してください。")
    def store(target,pair):
        write(target,json.dumps(pair,ensure_ascii=False,indent=2)+"\n")
    if obj.get("action")=="draft":
        if not en:
            raise ValueError("英訳を一つ以上入力してください。")
        origin = (local or old or {}).get("reviewed") or snapshot(u)
        store(dpath,{"en":en,"reviewed":origin,"base":signature(old)})
    elif obj.get("action")=="review" and obj.get("checked") is True:
        if set(en)!=set(u["ja"]):
            raise ValueError("未訳の欄が残っています。下訳として保存できます。")
        errors = issues(u["ja"],en)
        if errors:
            raise ValueError("\n".join(errors))
        if any(re.search("[ぁ-んァ-ヶ一-龠]",s) for s in en.values()):
            raise ValueError("英訳に日本語が残っています。下訳として保存できます。")
        if u["state"]=="確認済み" and en==u["en"]:
            raise ValueError("既に確認済みです。")
        store(path,{"en":en,"reviewed":snapshot(u,en),"date":datetime.now().astimezone().isoformat(timespec="seconds")})
        if local:
            dpath.unlink()
    else:
        raise ValueError("日英の照合が必要です。")


def render(data, token=""):
    payload = json.dumps(dict(data,token=token), ensure_ascii=False, separators=(",",":"))
    return HTML.read_text(encoding="utf-8").replace("/*DATA*/null",payload.replace("<","\\u003c"))


def report(data):
    write(REPORT,render(data))
    if (ROOT / "tools/dashboard.py").is_file():
        import dashboard
        dashboard.notify()


def summary(data):
    counts = Counter(u["state"] for u in data["items"].values())
    print("日英　全"+str(sum(counts.values()))+"件　"+"　".join(k+" "+str(counts[k]) for k in
          ("未訳","翻訳中","確認待ち","要再確認","確認済み")))
    for u in data["items"].values():
        if u["state"]=="要再確認":
            langs = set(d[0] for d in u["changes"])
            print("  "+u["id"]+"　"+u["title"]+"　"+"・".join(
                name for k,name in [("ja","日本語"),("en","英語"),("terms","用語"),("context","条件")] if k in langs))
        for msg in u["errors"]:
            print("  "+u["id"]+"　"+msg)
    for msg in data["warnings"]:
        print("  "+msg)


# 同じ Mac 専用。ファイル一覧や任意のパスを配信しない。
class Desk(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def reply(self,status,msg,mime="text/plain"):
        body = msg.encode()
        self.send_response(status)
        self.send_header("Content-Type",mime+"; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        return self.headers.get("Host")==self.server.host

    def do_GET(self):
        if self.path!="/" or not self.allowed():
            return self.reply(404,"")
        try:
            self.reply(200, render(scan(),self.server.token), "text/html")
        except (OSError, ValueError, subprocess.SubprocessError) as e:
            self.reply(400,str(e))

    def do_POST(self):
        if (not self.allowed() or self.path!="/save" or self.headers.get("Origin")!="http://"+self.server.host
                or self.headers.get("X-Desk")!=self.server.token or self.headers.get_content_type()!="application/json"):
            return self.reply(403,"この画面を開き直してください。")
        try:
            size = int(self.headers.get("Content-Length",0))
            if not 0<size<=2_000_000:
                raise ValueError("送信サイズを確認してください。")
            obj = json.loads(self.rfile.read(size),object_pairs_hook=unique)
            if not isinstance(obj,dict):
                raise ValueError("送信形式を確認してください。")
            save(obj)
            data = scan()
            report(data)
            self.reply(200,json.dumps(data,ensure_ascii=False),"application/json")
        except (OSError,ValueError,KeyError,subprocess.SubprocessError) as e:
            self.reply(409,str(e))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command",nargs="?",choices=["check","report","serve"],default="check")
    p.add_argument("--port",type=int,default=0)
    p.add_argument("--open",action="store_true")
    p.add_argument("--strict",action="store_true",help="全件確認済みのときだけ成功")
    args=p.parse_args()
    data=scan()
    summary(data)
    if args.command!="check":
        report(data)
        print(REPORT)
    if args.command=="serve":
        with HTTPServer(("127.0.0.1",args.port),Desk) as http:
            http.host = "127.0.0.1:"+str(http.server_port)
            http.token = secrets.token_urlsafe(32)
            url = "http://"+http.host+"/"
            print(url+"　終了は Ctrl+C",flush=True)
            if args.open:
                webbrowser.open(url)
            try:
                http.serve_forever()
            except KeyboardInterrupt:
                pass
    if args.command=="check":
        active = data["items"].values()
        if data["warnings"] or any(u["errors"] for u in active):
            return 1
        if args.strict and any(u["state"]!="確認済み" for u in active):
            return 1
    return 0


if __name__=="__main__":
    try:
        sys.exit(main())
    except (ValueError,OSError,subprocess.SubprocessError) as exc:
        sys.exit(f"日英の照合に失敗しました。{exc}")

