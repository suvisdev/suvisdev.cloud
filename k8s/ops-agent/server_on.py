"""노트북 바탕화면 '서버 켜기'·'서버 끄기'(인자 off)가 부른다 — 끈 뒤에는 어드민을 쓸 수 없어 켜기는 여기로만 한다.

끄기는 게임·부팅 속도 때문에 평소엔 꺼 두고 쓸 때만 켜려고 붙였다(2026-12-15 사용자).
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request

URL = "http://127.0.0.1:8210"
ENV_FILE = os.path.expanduser("~/.config/ops-agent/env")


def read_token(env_text: str) -> str:
    for line in env_text.splitlines():
        key, _, value = line.partition("=")
        if key.strip() == "OPS_AGENT_TOKEN":
            return value.strip()
    return ""


def call(path: str, token: str, post: bool = False) -> dict:
    req = urllib.request.Request(
        URL + path,
        data=b"" if post else None,
        headers={"X-Ops-Token": token},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def main(off: bool = False) -> int:
    verb = "끄" if off else "켜"
    if (
        off
        and input(
            "사이트·DB·Arda·모델을 모두 끕니다. 재부팅해도 꺼져 있습니다. 끌까요? (y/N) "
        )
        .strip()
        .lower()
        != "y"
    ):
        print("취소했습니다.")
        return 1
    with open(ENV_FILE, encoding="utf-8") as f:
        token = read_token(f.read())
    try:
        print(f"{verb}는 중입니다. 몇 분 걸릴 수 있습니다.")
        call("/server/stop" if off else "/server/start", token, post=True)
        while True:
            time.sleep(5)
            job = call("/status", token)["job"]
            if job["state"] != "running":
                break
    except urllib.error.HTTPError as e:
        print("실패:", json.load(e).get("error", e.code))
        return 1
    except urllib.error.URLError as e:
        print(
            "제어 에이전트에 닿지 않습니다(systemctl --user status ops-agent):",
            e.reason,
        )
        return 1
    if job["state"] == "ok":
        print("꺼졌습니다." if off else "켜졌습니다.")
        return 0
    print("실패:", job["error"])
    return 1


if __name__ == "__main__":
    sys.exit(main(off=sys.argv[1:] == ["off"]))
