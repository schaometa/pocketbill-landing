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


def get_token():
    inp = "protocol=https\nhost=github.com\n\n"
    out = subprocess.run(
        [r"C:/Users/dong/.workbuddy/binaries/PortableGit/versions/1.2.0/mingw64/bin/git-credential-manager.exe", "get"],
        input=inp, capture_output=True, text=True, check=True).stdout
    for line in out.splitlines():
        if line.startswith("password="):
            return line.split("=", 1)[1]
    raise SystemExit("no token from GCM")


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
