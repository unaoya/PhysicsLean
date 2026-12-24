"""手元の作業表。原稿・既読・確認結果に書き込まない。"""
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock
from pathlib import Path
import argparse
import fcntl
import json
import re
import secrets
import sys
import subprocess
import webbrowser

sys.path.insert(0, str(Path(__file__).resolve().parent))
import relay
import bilingual

WORK = relay.BOARD.parent
OUT = WORK / "ダッシュボード.html"
VIEW = Path(__file__).with_name("dashboard.html")
NAMES = {"chat":"Claude Desktop", "claude-code":"Claude Code", "codex":"Codex",
         "user":"利用者", "all":"全員", "-":"—"}
STATES = ("依頼中", "作業中", "確認待ち", "報告あり", "照合結果あり", "要修正", "保留", "確認済み", "完了")
TASK = re.compile(r'(?<![A-Za-z0-9])W\d{3,}(?!\d)')
DONE = {"完了", "確認済み"}


def read(path):
    if path.is_symlink():
        raise ValueError(f"リンクは読み込めません。{path.name}")
    return path.read_text(encoding="utf-8-sig") if path.exists() else ""


def owner(name):
    name = name.split("→")[-1].strip()
    return {"Claude デスクトップ":"chat", **{v:k for k,v in NAMES.items()}}.get(name, "-")


def rows(name):
    for line in read(WORK / name).splitlines():
        if name=="依頼.md" and line.strip()=="---":
            break
        if line.startswith("|") and not line.startswith(("|---", "| 担当", "| ID")):
            yield [x.strip().replace(r"\|","|") for x in re.split(r'(?<!\\)\|', line.strip("|"))]


def parse_step(line, tasks):
    parts=[s.strip() for s in line.split("|",4)]
    if (len(parts)<4 or parts[0] not in tasks or parts[1] not in STATES
            or parts[2] not in NAMES or not parts[3] or "\n" in line):
        raise ValueError("進捗の指定を確認してください　"+line)
    return parts


def validate_steps(steps):
    tasks={r[0] for r in rows("依頼.md") if len(r)==6 and TASK.fullmatch(r[0])}
    for line in steps:
        parts=parse_step(line,tasks)
        if parts[1]=="報告あり" and parts[2]=="-":
            raise ValueError("報告ありには次の担当を指定してください")


def read_issues(tasks, problems):
    issues = {}
    for task in tasks.values():
        task["issues"] = []
    for row in rows("課題.md"):
        key = row[0]
        if (len(row) != 8 or not re.fullmatch(r"I[0-9]{3,}", key)
                or key in issues or not row[3] or row[4] not in ("未整理", "検討中", "保留", "解決")):
            problems.append("課題一覧の番号・列・状態を確認してください　" + key)
            continue
        _, date, category, title, state, goal, refs, note = row
        ids = list(dict.fromkeys(refs.split()))
        for tid in ids:
            if tid in tasks:
                tasks[tid]["issues"].append(key)
            else:
                problems.append(f"{key} の関連依頼が見つかりません　{tid}")
        count = sum(tasks[k]["done"] for k in ids if k in tasks)
        issues[key] = dict(id=key,date=date,category=category,title=title,state=state,
                           goal=goal,note=note,ids=ids,count=count,
                           check=bool(ids) and count==len(ids) and state!="解決")
    return list(issues.values())


def gather(data=None):
    problems, tasks, posts = [], {}, {}
    for row in rows("依頼.md"):
        if not TASK.fullmatch(row[0]):
            continue
        if len(row)!=6 or row[0] in tasks:
            problems.append(f"{row[0]} の重複または列数を確認してください")
            continue
        key,date,route,title,state,ref = row
        who = owner(route)
        if state in DONE:
            who = "-"
        elif state.startswith("報告あり"):
            who = "chat" if "確認待ち" in state or "照合待ち" in state else owner(route.split("→")[0].split("・")[-1])
        tasks[key] = dict(id=key, date=date, route=route, title=title, base=state, state=state,
                          who=who, action="", ref=ref, units=[], history=[], replies=[])
    # 返信先を辿る。件名中の番号は関連づけにのみ使い、本文の引用は解釈しない。
    for file in sorted(relay.POSTS.glob("*.md")):
        key=file.stem
        try:
            lines,parent=relay.load(key)
            sender,target=relay.parties(key)
        except (ValueError,OSError) as exc:
            problems.append(str(exc))
            continue
        stamp=key.split("_")[0]
        recipients=[u for u in relay.USERS if relay.addressed(key,u)]
        body=lines[2 if parent else 1:]
        meta=[]
        for line in body:
            if not line.strip():
                continue
            if not line.startswith(("進捗:", "進捗：")):
                break
            meta.append(line[3:].strip())
        posts[key]=dict(key=key,time=stamp.ljust(15,"0"),sender=sender,target=target,
            title=lines[0][2:],body="\n".join(body).strip(),parent=parent,meta=meta,
            read=[u for u in recipients if relay.has_read(key,u)],
            unread=[u for u in recipients if not relay.has_read(key,u)],answers=[],
            ids=TASK.findall(lines[0]+" "+" ".join(meta)))
    events=relay.BOARD/"進捗"
    if events.is_symlink():
        raise ValueError("進捗フォルダのリンクを確認してください")
    for f in events.glob("*.md"):
        if f.stem not in posts:
            problems.append(f"元の投稿が見つかりません　{f.name}")
            continue
        posts[f.stem]["meta"].extend(read(f).splitlines())
    for t in tasks.values():
        for key,p in posts.items():
            if key in t["ref"]:
                p["ids"].append(t["id"])
    timeline=sorted(posts.values(),key=lambda p:p["time"])
    for p in timeline:
        for line in p["meta"]:
            try:
                parts=parse_step(line,tasks)
            except ValueError:
                problems.append("進捗の指定を確認　"+p["key"]+"　"+line)
                continue
            key,state,who,action=parts[:4]
            p["ids"].append(key)
            t=tasks[key]
            event=dict(key=p["key"],state=state,who=who,action=action,
                       units=parts[4].split() if len(parts)==5 else t["units"])
            # 一斉返信を宛先ごとに保存しても、同時刻の同じ判定は一度だけ数える。
            if any(posts[h["key"]]["time"]==p["time"] and dict(h,key=p["key"])==event
                   for h in t["history"]):
                continue
            t["history"].append(event)
            if len(parts)==5:
                t["units"]=parts[4].split()
        if p["parent"] in posts:
            posts[p["parent"]]["answers"].append(p["key"])
        elif p["parent"]:
            problems.append("返信先がありません　"+p["key"])
    for p in timeline:
        seen=set()
        q=p
        while q:
            if q["key"] in seen:
                problems.append("返信先が循環しています　"+p["key"])
                break
            seen.add(q["key"])
            p["ids"]+= [i for i in q["ids"] if i not in p["ids"]]
            q=posts.get(q["parent"])
        p["ids"]=sorted(set(p["ids"]))
        for key in p["ids"]:
            if key in tasks:
                tasks[key]["replies"].append(p["key"])
    active=[]
    for row in rows("作業中.md"):
        if len(row)==4 and row[0]:
            active.append(row)
    if data is None:
        try:
            data=bilingual.scan()
        except (OSError,ValueError,KeyError,RuntimeError,subprocess.SubprocessError) as exc:
            data={"items":{}}
            problems.append("日英の照合を取得できません　"+str(exc))
    problems.extend(data.get("warnings",[]))
    units={k:dict(state=u["state"],title=u["title"],errors=u["errors"]) for k,u in data["items"].items()}
    for t in tasks.values():
        history=t["history"]
        if history:
            last=history[-1]
            t.update(state=last["state"],who=last["who"],action=last["action"])
            if len(history)>1 and posts[last["key"]]["time"]==posts[history[-2]["key"]]["time"] and last!=history[-2]:
                problems.append(t["id"]+" の同時報告を確認してください")
                t.update(state="要確認",who="-",action="同時報告の内容を照合")
        for row in active:
            if t["id"] in TASK.findall(row[1]) and t["state"] not in DONE|{"要確認"}:
                if t.get("reserved") and t["who"]!=owner(row[0]):
                    problems.append(t["id"]+" を複数の担当が予約しています")
                    t.update(state="要確認",who="-",action="作業範囲の重複を確認")
                else:
                    t.update(state="作業中",who=owner(row[0]),action=row[1],reserved=True)
        if t["replies"]:
            p=posts[t["replies"][-1]]
            # 返信を受けたら確認の手番。通常の返信を承認・完了と解釈しない。
            if p["parent"] and t["state"] not in DONE|{"作業中","要確認"} and (
                (history and posts[history[-1]["key"]]["time"]<p["time"]) or
                (not history and t["base"] in ("依頼中","確認待ち"))):
                t.update(state="返信あり",who=p["target"],action="返信内容を確認")
        if t["units"]:
            missing=[k for k in t["units"] if k not in units]
            if missing:
                problems.append(t["id"]+" の照合対象がありません　"+" ".join(missing))
            count=sum(units.get(k,{}).get("state")=="確認済み" for k in t["units"])
            if count==len(t["units"]) and t["state"] in ("確認待ち","照合結果あり"):
                t.update(state="照合登録済み",who="codex",action="反映範囲を確認")
            elif count<len(t["units"]) and t["state"] in DONE|{"照合登録済み"}:
                t.update(state="要再確認",who=owner(t["route"]),action="日英の版を再確認")
        if t["state"]=="報告あり" and t["who"]=="-":
            problems.append(t["id"]+" の報告に次の担当を指定してください")
            t.update(state="要確認", action="次の担当が未指定　"+(t["action"] or t["title"]))
        t["done"]=t["state"] in DONE
    return dict(names=NAMES, issues=read_issues(tasks, problems), tasks=list(tasks.values())[::-1], active=active,posts=timeline[::-1],
                units=units, problems=problems, time=datetime.now(relay.JST).strftime("%m/%d %H:%M:%S"))


def encode(data):
    return json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")


def refresh(data=None):
    relay.prepare()
    # 同時に投稿された場合も、先に集計した古い版で上書きしない。
    with open(relay.BOARD/".dashboard.lock","a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        state=gather(data)
        lines=["# 依頼の現在地", "", "自動集計　"+state["time"]+"（日本時間）　[ダッシュボード](ダッシュボード.html) ・ [課題](課題.md) ・ [依頼の原票](依頼.md)", "",
               "| ID | 状態 | 次の担当 | 次の内容 | 未読のある連絡 |",
               "|---|---|---|---|---|"]
        by_key={p["key"]:p for p in state["posts"]}
        for t in state["tasks"]:
            unread=sum(bool(by_key[k]["unread"]) for k in t["replies"])
            cells=[t["id"],t["state"],NAMES.get(t["who"],t["who"]),t["action"] or t["title"],str(unread)]
            lines.append("| "+" | ".join(c.replace("|","｜") for c in cells)+" |")
        lines.extend([""]+state["problems"])
        bilingual.write(WORK/"現在地.md","\n".join(lines)+"\n")
        bilingual.write(OUT, read(VIEW).replace("/*STATE*/null",encode(state)))
    return state


def summary(state):
    for t in state["tasks"]:
        print(t["id"],t["state"],"→",NAMES.get(t["who"],t["who"]),t["action"] or t["title"][:36])
    for msg in state["problems"]:
        print("要確認",msg)
    print(OUT)


def notify():
    # 補助画面の失敗で投稿や既読が失敗したように見せない。
    try:
        return refresh()
    except Exception as exc:
        print("作業一覧を再集計してください。",exc,file=sys.stderr)


def signature():
    paths=[WORK/"課題.md",WORK/"依頼.md",WORK/"作業中.md",VIEW,relay.ROOT/"animations/tensor-to-hodge/index.html"]
    for d,pattern in [(relay.POSTS,"*.md"),(relay.SEEN,"*.md"),(relay.BOARD/"進捗","*.md"),
                      (bilingual.DRAFT,"*.json"),(bilingual.PUBLIC,"*.json"),(bilingual.BOOK/"ja","*.json"),
                      (bilingual.BOOK,"*.tsv"),(relay.ROOT/"docs","*.tex")]:
        paths.extend(d.glob(pattern))
    result=[]
    for p in paths:
        try:
            info=p.stat()
        except FileNotFoundError:
            continue
        result.append((str(p),info.st_mtime_ns,info.st_size,info.st_ino))
    return sorted(result)


def serve(open_browser, *, port=0, token=None):
    token=token or "/"+secrets.token_urlsafe(24)+"/"
    # ブラウザの先行接続は並行して待ち、集計結果の更新だけを直列化する。
    cache_lock=Lock()
    class Handler(BaseHTTPRequestHandler):
        timeout=8
        def log_message(self,*args):
            pass
        def do_GET(self):
            if self.headers.get("Host")!=addr or self.path not in (token,token+"state"):
                self.send_error(404)
                return
            try:
                is_json=self.path.endswith("state")
                with cache_lock:
                    change=signature()
                    if change!=self.server.last:
                        self.server.data=refresh()
                        self.server.last=change
                    state=self.server.data
                text=encode(state) if is_json else read(VIEW).replace("/*STATE*/null",encode(state))
            except Exception:
                self.send_error(503)
                return
            body=text.encode()
            self.send_response(200)
            self.send_header("Content-Type",("application/json" if is_json else "text/html")+"; charset=utf-8")
            self.send_header("Cache-Control","no-store")
            self.send_header("Referrer-Policy","no-referrer")
            self.send_header("X-Frame-Options","DENY")
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            try:
                self.wfile.write(body)
            except (ConnectionError, TimeoutError):
                pass
    with ThreadingHTTPServer(("127.0.0.1",port),Handler) as server:
        server.last=None
        addr="127.0.0.1:"+str(server.server_port)
        url="http://"+addr+token
        print(url,flush=True)
        if open_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live",action="store_true")
    parser.add_argument("--open",action="store_true")
    args=parser.parse_args()
    if args.live:
        relay.prepare()
        serve(args.open)
    else:
        summary(refresh())
