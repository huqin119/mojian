# -*- coding: utf-8 -*-
"""把当前目录发布到 GitHub，并开启 GitHub Pages。

前置：python tools/gh_auth.py start / poll 已取得 token。
用法：python tools/gh_deploy.py --repo mojian
"""

import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMP = Path(os.environ.get("TEMP") or os.environ.get("TMP") or ".")
TOKEN_FILE = TEMP / "mojian_gh_token"
API = "https://api.github.com"
UA = "mojian-blog-deploy"

EXCLUDE_DIRS = {".git", "shots", "__pycache__", ".auth", "node_modules"}
EXCLUDE_FILES = {"deploy_result.json"}


def token():
    if not TOKEN_FILE.exists():
        raise SystemExit("没有找到授权 token，请先运行 python tools/gh_auth.py start 并 poll。")
    return TOKEN_FILE.read_text(encoding="utf-8").strip()


def api(method, path, data=None, ok=(200, 201, 204)):
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": "Bearer " + token(),
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": UA,
    }
    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(API + path, data=body, headers=headers, method=method)

    last_error = None
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read().decode("utf-8")
                payload = json.loads(raw) if raw else {}
                return payload
        except urllib.error.HTTPError as err:
            raw = err.read().decode("utf-8", "replace")
            if err.code in ok:
                try:
                    return json.loads(raw) if raw else {}
                except json.JSONDecodeError:
                    return {}
            if err.code in (500, 502, 503, 504) and attempt < 5:
                print(f"  retry {attempt + 1}/5 after HTTP {err.code}")
                time.sleep(2 + attempt * 2)
                continue
            raise RuntimeError(f"GitHub API {method} {path} -> {err.code}: {raw}") from err
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as err:
            last_error = err
            if attempt < 5:
                print(f"  retry {attempt + 1}/5 after network error: {err}")
                time.sleep(2 + attempt * 2)
                continue
            break

    raise RuntimeError(f"GitHub API {method} {path} failed after retries: {last_error}")


def collect_files():
    files = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if any(part in EXCLUDE_DIRS for part in rel.parts):
            continue
        if rel.name in EXCLUDE_FILES or rel.name.endswith(".pyc"):
            continue
        files.append((rel.as_posix(), path))
    return files


def ensure_repo(login, name):
    try:
        repo = api("GET", f"/repos/{login}/{name}")
        if repo.get("size", 0) > 0:
            raise SystemExit(f"仓库 {login}/{name} 已存在且有内容，为避免覆盖已停止。")
        return repo, False
    except RuntimeError as err:
        if "-> 404" not in str(err):
            raise
    data = {
        "name": name,
        "description": "墨间 · 在代码与文字之间 | 科技 / 古风 / 简约 三主题个人博客",
        "private": False,
        "has_issues": True,
        "has_wiki": False,
        "has_projects": False,
        "auto_init": False,
    }
    repo = api("POST", "/user/repos", data)
    print(f"CREATED_REPO={repo['full_name']}")
    return repo, True


def ensure_initial_commit(login, name):
    """空仓库无法直接创建 blob，先用 Contents API 写入一个初始 README。"""
    try:
        ref = api("GET", f"/repos/{login}/{name}/git/ref/heads/main")
        return ref["object"]["sha"]
    except RuntimeError as err:
        if "-> 404" not in str(err) and "-> 409" not in str(err):
            raise
    init_content = base64.b64encode(b"# init\n").decode("ascii")
    api(
        "PUT",
        f"/repos/{login}/{name}/contents/README.md",
        {
            "message": "chore: initialize repository",
            "content": init_content,
            "branch": "main",
        },
    )
    ref = api("GET", f"/repos/{login}/{name}/git/ref/heads/main")
    print("INITIALIZED_MAIN=" + ref["object"]["sha"])
    return ref["object"]["sha"]


def upload(login, name):
    parent = ensure_initial_commit(login, name)
    files = collect_files()
    print(f"UPLOAD_FILES={len(files)}")
    entries = []
    for rel, path in files:
        content = base64.b64encode(path.read_bytes()).decode("ascii")
        blob = api("POST", f"/repos/{login}/{name}/git/blobs", {"content": content, "encoding": "base64"})
        entries.append({"path": rel, "mode": "100644", "type": "blob", "sha": blob["sha"]})
        print(f"  blob {rel} ({path.stat().st_size} B)")

    tree = api("POST", f"/repos/{login}/{name}/git/trees", {"tree": entries})
    commit = api(
        "POST",
        f"/repos/{login}/{name}/git/commits",
        {
            "message": "feat: 墨间博客上线 · 科技 / 古风 / 简约三主题",
            "tree": tree["sha"],
            "parents": [parent],
        },
    )
    api(
        "PATCH",
        f"/repos/{login}/{name}/git/refs/heads/main",
        {"sha": commit["sha"], "force": True},
    )
    print("COMMIT=" + commit["sha"])
    return commit["sha"]


def ensure_pages(login, name):
    payload = {"source": {"branch": "main", "path": "/"}}
    try:
        pages = api("POST", f"/repos/{login}/{name}/pages", payload, ok=(201, 409, 422))
        if not pages:
            pages = api("GET", f"/repos/{login}/{name}/pages")
    except RuntimeError as err:
        print("PAGES_POST_WARN=" + str(err)[:300])
        pages = api("GET", f"/repos/{login}/{name}/pages")
    print("PAGES_STATUS=" + str(pages.get("status")))
    return pages


def wait_pages(login, name):
    last = {}
    for _ in range(48):
        try:
            last = api("GET", f"/repos/{login}/{name}/pages")
        except RuntimeError as err:
            print("PAGES_GET_WARN=" + str(err)[:200])
            time.sleep(5)
            continue
        status = last.get("status")
        print("PAGES_POLL=" + str(status))
        if status == "built":
            return last
        if status == "errored":
            raise SystemExit("GitHub Pages 构建失败：" + json.dumps(last, ensure_ascii=False))
        time.sleep(5)
    return last


def verify(url, attempts=30):
    for i in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = resp.read()
                if resp.status == 200 and "墨间".encode("utf-8") in body:
                    print(f"VERIFIED {url} (attempt {i + 1})")
                    return True
        except Exception as err:  # noqa: BLE001
            print(f"  waiting {i + 1}/{attempts}: {err}")
        time.sleep(5)
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default="mojian")
    parser.add_argument("--update", action="store_true", help="在已有仓库上追加一次提交")
    args = parser.parse_args()

    user = api("GET", "/user")
    login = user["login"]
    name = args.repo
    print(f"LOGIN={login}")
    print(f"REPO={name}")
    if args.update:
        repo = api("GET", f"/repos/{login}/{name}")
        created = False
    else:
        repo, created = ensure_repo(login, name)
    print("REPO_URL=" + repo["html_url"])

    commit = upload(login, name)
    if args.update:
        pages = api("GET", f"/repos/{login}/{name}/pages")
    else:
        pages = ensure_pages(login, name)
    pages = wait_pages(login, name)
    url = pages.get("html_url") or f"https://{login}.github.io/{name}/"
    if not url.endswith("/"):
        url += "/"
    print("PAGES_URL=" + url)

    ok = verify(url)
    result = {
        "login": login,
        "repo": f"{login}/{name}",
        "repo_url": repo["html_url"],
        "pages_url": url,
        "commit": commit,
        "pages_status": pages.get("status"),
        "verified": ok,
        "created": created,
    }
    (ROOT / "deploy_result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("RESULT=" + json.dumps(result, ensure_ascii=False))
    if not ok:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
