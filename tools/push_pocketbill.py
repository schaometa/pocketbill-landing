#!/usr/bin/env python3
"""Push PocketBill landing-page files to GitHub via Contents API (api.github.com).

Compares local D:/pocketbill/pocketbill-landing against branch main,
then PUTs create/update and DELETEs removed files. Skips tools/ (dev-only).
Token comes from Git Credential Manager (schaometa).
"""
import base64
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

LOCAL = Path(r"D:/pocketbill/pocketbill-landing")
REPO = "schaometa/pocketbill-landing"
BRANCH = "main"
SKIP_DIRS = {".git"}
# 本地构建产物（pocketbill_automation.deploy 在推送前重新生成）：pre-pull 回拉时绝不能被
# 远端旧版本覆盖，否则推送阶段会因内容相同而漏推，表现为「新文章页上线、卡片却没更新」。
KEEP_LOCAL = {"blog.html", "sitemap.xml", "blog/posts/*.html"}


def get_token():
    """取 GitHub token。优先用 PATH 上的 git（不依赖 PortableGit 版本号），
    失败再回退到扫描 git-credential-manager.exe（PortableGit 升级后版本号会变）。"""
    inp = "protocol=https\nhost=github.com\n\n"

    def parse(out):
        for line in out.splitlines():
            if line.startswith("password="):
                return line.split("=", 1)[1]
        return None

    # 1) PATH 上的 git credential fill（版本无关）
    try:
        r = subprocess.run(["git", "credential", "fill"], input=inp,
                           capture_output=True, text=True, timeout=60)
        if r.returncode == 0:
            tok = parse(r.stdout)
            if tok:
                return tok
    except (OSError, subprocess.SubprocessError):
        pass

    # 2) 回退：glob 找任意版本的 git-credential-manager.exe
    import glob
    pats = [
        r"C:/Users/dong/.workbuddy/binaries/PortableGit/versions/*/mingw64/bin/git-credential-manager.exe",
        r"C:/Program Files/Git/mingw64/bin/git-credential-manager.exe",
    ]
    for pat in pats:
        for exe in sorted(glob.glob(pat), reverse=True):
            try:
                out = subprocess.run([exe, "get"], input=inp,
                                     capture_output=True, text=True,
                                     check=True, timeout=60).stdout
            except (OSError, subprocess.SubprocessError):
                continue
            tok = parse(out)
            if tok:
                return tok
    raise SystemExit("no token from git credential helper")


TOKEN = get_token()
API = "https://api.github.com"


def api(method, path, payload=None, raw=False):
    url = f"{API}{path}"
    marker = "\n@@STATUS@@"
    cmd = ["curl", "-sS", "-X", method, url,
           "-H", f"Authorization: Bearer {TOKEN}",
           "-H", "Accept: application/vnd.github+json",
           "-w", f"{marker}%{{http_code}}"]
    tmp = None
    if payload is not None:
        tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".json",
                                          delete=False, encoding="utf-8")
        json.dump(payload, tmp)
        tmp.close()
        cmd += ["-H", "Content-Type: application/json", "--data-binary", f"@{tmp.name}"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True)
    finally:
        if tmp is not None:
            os.unlink(tmp.name)
    body, sep, status = proc.stdout.rpartition(marker)
    if not sep:
        return proc.returncode, proc.stderr[:300]
    status = int(status.strip())
    if raw:
        return status, body.encode("utf-8")
    try:
        return status, (json.loads(body) if body.strip() else None)
    except json.JSONDecodeError:
        return status, body


def remote_tree():
    st, ref = api("GET", f"/repos/{REPO}/git/ref/heads/{BRANCH}")
    if st != 200:
        print("FAIL get ref:", ref)
        sys.exit(1)
    head_sha = ref["object"]["sha"]
    st, tree = api("GET", f"/repos/{REPO}/git/trees/{head_sha}?recursive=1")
    if st != 200:
        print("FAIL get tree:", tree)
        sys.exit(1)
    files = {}
    for item in tree["tree"]:
        if item["type"] == "blob":
            files[item["path"]] = item["sha"]
    return head_sha, files


def local_files():
    out = {}
    for p in LOCAL.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(LOCAL).as_posix()
        parts = rel.split("/")
        if parts[0] in SKIP_DIRS:
            continue
        out[rel] = p
    return out


def main():
    # 回拉远端变更（等效 git pull）：远端有本地没有的救回、内容不同的以远端覆盖本地，
    # 避免"网页端/其他机器改过仓库 → 本地不知道 → 推送时误删误覆盖"。
    # 注意：回拉的 skip 集合额外排除 tools/ ——本脚本自身由开发流程维护，
    # 且运行中被自身覆盖会造成自毁式更新；推送比对(SKIP_DIRS)仍只排除 .git。
    try:
        sys.path.insert(0, r"D:/littlestory/blog-automation")
        from remote_sync import sync_remote_to_local
        s = sync_remote_to_local(REPO, BRANCH, LOCAL,
                                 skip_dirs=SKIP_DIRS | {"tools"},
                                 keep_local=KEEP_LOCAL)
        print(f"[pre-pull] restored={len(s['restored'])} overwritten={len(s['overwritten'])} "
              f"kept_local={len(s.get('kept_local', []))} same={s['same']}")
        if s["restored"] or s["overwritten"]:
            print(f"[pre-pull]   restored: {s['restored']}")
            print(f"[pre-pull]   overwritten: {s['overwritten']}")
    except Exception as e:
        print(f"[pre-pull] WARN 回拉失败，继续按本地推送: {e}")

    head, remote = remote_tree()
    loc = local_files()
    print(f"remote files: {len(remote)}, local files: {len(loc)}, head={head[:10]}")

    def blob_sha(data: bytes) -> str:
        import hashlib
        h = hashlib.sha1()
        h.update(f"blob {len(data)}\0".encode() + data)
        return h.hexdigest()

    to_push, to_delete, unchanged = [], [], 0
    for rel, p in loc.items():
        data = p.read_bytes()
        sha = blob_sha(data)
        if rel in remote and remote[rel] == sha:
            unchanged += 1
        else:
            to_push.append((rel, data))
    for rel in remote:
        if rel not in loc:
            to_delete.append(rel)

    print(f"unchanged: {unchanged}, to_push: {len(to_push)}, to_delete: {len(to_delete)}")
    for r in to_push:
        print("  PUSH", r[0])
    for r in to_delete:
        print("  DEL ", r)

    if not to_push and not to_delete:
        print("NOTHING TO DO")
        return

    for rel, data in to_push:
        content = base64.b64encode(data).decode()
        payload = {"message": f"deploy: update {rel}", "content": content, "branch": BRANCH}
        if rel in remote:
            st, cur = api("GET", f"/repos/{REPO}/contents/{rel}?ref={BRANCH}")
            if st == 200:
                payload["sha"] = cur["sha"]
        st, resp = api("PUT", f"/repos/{REPO}/contents/{rel}", payload)
        print(f"  PUT {rel}: {st}")
        if st not in (200, 201):
            print("   ", resp)

    for rel in to_delete:
        st, cur = api("GET", f"/repos/{REPO}/contents/{rel}?ref={BRANCH}")
        if st != 200:
            print(f"  DEL skip {rel}: {st}")
            continue
        payload = {"message": f"deploy: remove {rel}", "sha": cur["sha"], "branch": BRANCH}
        st, resp = api("DELETE", f"/repos/{REPO}/contents/{rel}", payload)
        print(f"  DEL {rel}: {st}")
        if st != 200:
            print("   ", resp)

    print("DONE")


if __name__ == "__main__":
    main()
