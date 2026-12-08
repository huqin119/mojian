# -*- coding: utf-8 -*-
"""GitHub 网页设备授权（Device Flow）。

用法：
  python tools/gh_auth.py start   生成一次性代码，打开 GitHub 官方授权页
  python tools/gh_auth.py poll    等待你在网页上确认，成功后保存 token
  python tools/gh_auth.py whoami  查看登录账号并挑选可用的仓库名

Token 只保存在系统临时目录，不会写进仓库。
"""

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

# GitHub CLI 的公开 OAuth client id，用于设备授权（网页上会显示 GitHub CLI）
CLIENT_ID = "178c6fc778ccc68e1d6a"
SCOPES = "repo read:user"
API = "https://api.github.com"

TEMP = Path(os.environ.get("TEMP") or os.environ.get("TMP") or ".")
DEVICE_FILE = TEMP / "mojian_gh_device.json"
TOKEN_FILE = TEMP / "mojian_gh_token"
UA = "mojian-blog-deploy"


def post_form(url, data):
    body = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": UA,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def api(path, method="GET", data=None):
    token = TOKEN_FILE.read_text(encoding="utf-8").strip()
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": "Bearer " + token,
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": UA,
    }
    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(API + path, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}, dict(resp.headers)
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8", "replace")
        raise RuntimeError(f"GitHub API {method} {path} -> {err.code}: {raw}") from err


def cmd_start():
    res = post_form(
        "https://github.com/login/device/code",
        {"client_id": CLIENT_ID, "scope": SCOPES},
    )
    if "device_code" not in res:
        raise SystemExit("GitHub 没有返回设备码：" + json.dumps(res, ensure_ascii=False))
    DEVICE_FILE.write_text(json.dumps(res), encoding="utf-8")
    code = res["user_code"]
    verify = res.get("verification_uri", "https://github.com/login/device")
    print("USER_CODE=" + code)
    print("VERIFICATION_URI=" + verify)
    print("PREFILL_URL=" + verify + "?user_code=" + urllib.parse.quote(code))
    print("EXPIRES_IN=" + str(res.get("expires_in", 900)))
    print("INTERVAL=" + str(res.get("interval", 5)))


def cmd_poll(once=False):
    if not DEVICE_FILE.exists():
        raise SystemExit("请先运行 start 生成设备码。")
    device = json.loads(DEVICE_FILE.read_text(encoding="utf-8"))
    interval = int(device.get("interval", 5))
    deadline = time.time() + int(device.get("expires_in", 900))

    while time.time() < deadline:
        try:
            res = post_form(
                "https://github.com/login/oauth/access_token",
                {
                    "client_id": CLIENT_ID,
                    "device_code": device["device_code"],
                    "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                },
            )
        except urllib.error.HTTPError as err:
            print("POLL_HTTP_ERROR", err.code, err.read().decode("utf-8", "replace"))
            time.sleep(interval)
            continue

        token = res.get("access_token")
        if token:
            TOKEN_FILE.write_text(token, encoding="utf-8")
            try:
                user, _ = api("/user")
                print("AUTH_OK")
                print("LOGIN=" + user.get("login", ""))
                print("NAME=" + (user.get("name") or ""))
            except Exception as err:  # noqa: BLE001
                print("AUTH_OK")
                print("WARN=" + str(err))
            try:
                DEVICE_FILE.unlink()
            except OSError:
                pass
            return

        error = res.get("error", "")
        if error == "authorization_pending":
            print("PENDING")
            if once:
                return
            print("WAITING 等待网页确认…")
            time.sleep(interval)
        elif error == "slow_down":
            interval += 5
            print(f"WAITING 放慢轮询（{interval}s）…")
            time.sleep(interval)
        elif error == "expired_token":
            raise SystemExit("设备码已过期，请重新 start。")
        elif error == "access_denied":
            raise SystemExit("授权被拒绝。")
        else:
            raise SystemExit("授权失败：" + json.dumps(res, ensure_ascii=False))

    raise SystemExit("等待超时，请重新 start。")


def cmd_whoami():
    user, _ = api("/user")
    login = user["login"]
    candidates = ["mojian", "mojian-blog", "mojian-site"]
    chosen = None
    for name in candidates:
        try:
            repo, _ = api(f"/repos/{login}/{name}")
            if repo.get("size", 0) == 0:
                chosen = name
                break
            print(f"EXISTS_NONEMPTY={name}")
        except RuntimeError as err:
            if "-> 404" in str(err):
                chosen = name
                break
            raise
    if not chosen:
        chosen = f"mojian-{time.strftime('%m%d')}"
    print("LOGIN=" + login)
    print("NAME=" + (user.get("name") or ""))
    print("REPO=" + chosen)
    print("SITE_URL=https://%s.github.io/%s/" % (login, chosen))


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "start":
        cmd_start()
    elif command == "poll":
        cmd_poll(once="--once" in sys.argv)
    elif command == "whoami":
        cmd_whoami()
    else:
        raise SystemExit(__doc__)
