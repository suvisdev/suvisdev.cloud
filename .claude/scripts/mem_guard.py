"""PreToolUse(Bash) 메모리 안전 관문 (2026-12-10, ADR-0045).

노트북이 곧 운영 서버라 Claude 가 띄운 명령이 메모리를 다 쓰면 사이트까지 멈춘다(12-10 `next build` 중 멈춤).
1. 기계가 이미 힘들면(남은 메모리 < 2GB 또는 메모리 압박 full avg10 > 10) 새 명령을 막는다 — 상태 확인·종료 명령만 통과.
2. 무거운 명령(빌드·테스트·임시 서버·크롬)은 메모리 상한 없이 시작하지 못한다 — 넘으면 그 명령만 죽게.
3. 이미지 빌드는 도커 데몬 안에서 돌아 상한이 닿지 않으니 남은 메모리가 넉넉할 때만 시작한다.

셸 입력을 `&&`·`;`·`|` 단위 명령으로 나눠 각 명령의 실행 파일만 본다 — 인자 속 글자(`git commit -m "next build"`)는 보지 않는다.
ponytail: heredoc 으로 셸에 넘기는 명령(`bash <<EOF`)은 보지 않는다 — 필요하면 그때 추가.
"""
import json
import os
import re
import shlex
import sys
from pathlib import Path

MIN_AVAIL_MB = int(os.getenv("MEM_GUARD_MIN_AVAIL_MB", "2048"))
MAX_FULL_AVG10 = float(os.getenv("MEM_GUARD_MAX_FULL_AVG10", "10"))
BUILD_MIN_AVAIL_MB = int(os.getenv("MEM_GUARD_BUILD_MIN_AVAIL_MB", "6144"))
MEMINFO = os.getenv("MEM_GUARD_MEMINFO", "/proc/meminfo")
PRESSURE = os.getenv("MEM_GUARD_PRESSURE", "/proc/pressure/memory")
# 상한을 건 작업이 생기는 cgroup: systemd-run --user --scope(이 관문 안내·실험 큐), docker run --memory 컨테이너
SCOPES = os.getenv("MEM_GUARD_SCOPES", f"/sys/fs/cgroup/user.slice/user-{os.getuid()}.slice/user@{os.getuid()}.service/app.slice")
CONTAINERS = os.getenv("MEM_GUARD_CONTAINERS", "/sys/fs/cgroup/system.slice")

OPERATORS = {"&&", "||", ";", "|", "&", ";;", "|&"}
WRAPPERS = {"sudo", "nohup", "env", "time", "nice", "exec", "corepack", "command", "stdbuf", "ionice",
            "if", "then", "else", "elif", "do", "while", "until", "!", "fi", "done"}  # 셸 제어어도 떼어 낸다
# 기계가 힘들 때도 통과시키는 명령: 상태를 보거나 무언가를 끄는 것뿐
RESCUE = {"free", "ps", "top", "uptime", "nvidia-smi", "kill", "pkill", "grep", "head", "tail", "sort", "wc", "awk"}
JS_TOOLS = {"pnpm", "npm", "yarn", "npx"}
JS_HEAVY = {"build", "dev", "start", "type-check", "lint", "tsc", "eslint", "next", "playwright", "puppeteer", "lighthouse"}
SERVERS = {"uvicorn", "google-chrome", "chromium", "chromium-browser", "chrome"}
PYTHONS = {"python", "python3"}
CAP_HINT = "systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 <명령>"


def _avail_mb() -> int:
    with open(MEMINFO) as f:
        for line in f:
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) // 1024
    raise ValueError("MemAvailable 없음")


def _full_avg10() -> float:
    with open(PRESSURE) as f:
        for line in f:
            if line.startswith("full"):
                return float(re.search(r"avg10=([\d.]+)", line).group(1))
    raise ValueError("full 줄 없음")


def _substitutions(script: str) -> list[str]:
    """작은따옴표 밖의 `$(…)`·백틱 안 명령 — 셸이 실제로 실행하는 것만."""
    found, i, quote = [], 0, None
    while i < len(script):
        ch = script[i]
        if quote == "'":
            quote = None if ch == "'" else quote
        elif ch == "\\":
            i += 1
        elif ch in "'\"" and quote is None:
            quote = ch
        elif ch == '"' and quote == '"':
            quote = None
        elif ch == "`":
            j = script.find("`", i + 1)
            found.append(script[i + 1:j if j > 0 else None])
            i = j if j > 0 else len(script)
        elif script.startswith("$(", i):
            depth, j = 1, i + 2
            while j < len(script) and depth:
                depth += {"(": 1, ")": -1}.get(script[j], 0)
                j += 1
            found.append(script[i + 2:j - 1])
            i = j - 1
        i += 1
    return found


def _clean(script: str) -> str:
    """따옴표를 알고 셸처럼: 백슬래시 줄 연결은 잇고, 주석은 줄 끝까지 지우고, 따옴표 밖 줄바꿈은 `;`로.
    heredoc 본문은 명령이 아니다 — 따옴표 구분자면 버리고, 아니면 본문 속 명령 치환만 명령으로 남긴다."""
    out, i, quote, heredocs = [], 0, None, []
    while i < len(script):
        ch = script[i]
        heredoc = (re.match(r"<<(-?)[ \t]*(['\"]?)([A-Za-z_][\w.-]*)\2", script[i:])
                   if quote is None and script.startswith("<<", i) and not script.startswith("<<<", i) else None)
        if heredoc:
            heredocs.append((heredoc.group(3), bool(heredoc.group(2)), heredoc.group(1) == "-"))
            out.append(" ")
            i += heredoc.end()
            continue
        if ch == "\n" and quote is None and heredocs:
            out.append(" ; ")
            lines = script[i + 1:].split("\n")
            used = 0
            for delim, quoted, dash in heredocs:
                body = []
                while used < len(lines) and (lines[used].lstrip("\t") if dash else lines[used]) != delim:
                    body.append(lines[used])
                    used += 1
                used += 1  # 구분자 줄
                if not quoted:
                    out += [f" {sub} ; " for sub in _substitutions("\n".join(body))]
            heredocs = []
            consumed = sum(len(line) + 1 for line in lines[:used])
            i += 1 + consumed
            out.append(" ; ")
            continue
        if quote == "'":
            quote = None if ch == "'" else quote
        elif ch == "\\" and quote is None and script.startswith("\n", i + 1):
            i += 2
            continue
        elif ch == "\\":
            out.append(script[i:i + 2])
            i += 2
            continue
        elif ch in "'\"" and quote is None:
            quote = ch
        elif ch == '"' and quote == '"':
            quote = None
        elif ch == "#" and quote is None and (not out or out[-1][-1:].isspace() or out[-1][-1:] in ";&|("):
            j = script.find("\n", i)
            i = len(script) if j < 0 else j
            continue
        elif ch == "\n" and quote is None:
            ch = " ; "
        out.append(ch)
        i += 1
    return "".join(out)


def reserved_mb() -> int:
    """지금 도는 상한 스코프들이 상한까지 앞으로 더 쓸 수 있는 몫의 합 — 다른 호출·큐에서 띄운 작업까지.
    쓴 양은 anon(파일 캐시 제외)으로 센다 — 캐시는 MemAvailable 에도 잡혀 두 번 세면 여유를 부풀린다."""
    total = 0
    for scope in [*Path(SCOPES).glob("run-*.scope"), *Path(CONTAINERS).glob("docker-*.scope")]:
        try:
            limit = (scope / "memory.max").read_text().strip()
            if limit == "max":
                continue
            stat = (scope / "memory.stat").read_text().split()
            total += max(0, int(limit) - int(stat[stat.index("anon") + 1])) // (1024 * 1024)
        except (OSError, ValueError, IndexError):
            continue  # 그사이 끝난 스코프
    return total


def _commands(script: str) -> list[list[str]]:
    return [cmd for cmd, _ in _sequence(script)]


def _sequence(script: str) -> list[tuple[list[str], str]]:
    """셸 입력 → (단순 명령, 뒤 구분자) 목록. 감싸개를 뗀 실제 실행 파일부터, 명령 치환·`bash -c` 안의 명령도 꺼낸다.
    구분자 `&`(뒤로 돌림)·`|`(파이프)는 다음 명령과 같이 돈다는 뜻이다."""
    lexer = shlex.shlex(_clean(script), posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = ""  # 주석은 _clean 이 지웠다
    try:
        tokens = list(lexer)
    except ValueError:  # 따옴표가 안 닫힘 — 공백으로만 나눈다
        tokens = script.split()
    seq, cur, groups, closed = [], [], [], None  # groups: 열린 `(`·`{` 묶음의 시작, closed: 방금 닫힌 묶음
    for tok in tokens + [";"]:
        if not (tok in ("{", "}") or set(tok) <= set("();&|")):
            cur.append(tok)
            closed = None
            continue
        for op in re.findall(r"&&|\|\||;;|\|&|[;&|(){}]", tok):  # `);`·`)&`·`&&(` 처럼 붙은 구분자도 하나씩
            if _strip(cur):
                seq.append((_strip(cur), ";"))
                closed = None
            cur = []
            if op in ("(", "{"):
                groups.append(len(seq))
            elif op in (")", "}"):
                closed = (groups.pop() if groups else 0, len(seq))
            elif op in ("&", "|", "|&"):
                sep = "&" if op == "&" else "|"
                start, end = closed if closed else (len(seq) - 1, len(seq))
                for k in range(max(start, 0), end):  # `( … ) &` 이면 묶음 전체가 같이 돈다
                    seq[k] = (seq[k][0], sep)
                closed = None
            else:
                closed = None
    out = []
    for cmd, sep in seq:
        out.append((cmd, sep))
        if os.path.basename(cmd[0]) in ("bash", "sh", "zsh"):  # -c·-lc·-xc 다음 인자가 실행할 스크립트
            flag = next((i for i, t in enumerate(cmd[1:], 1) if re.match(r"^-[a-z]*c[a-z]*$", t)), None)
            if flag is not None and flag + 1 < len(cmd):
                # 안의 순서·구분자를 그대로 — 셸을 통째로 뒤로 돌렸으면 안의 명령도 모두 같이 돈다
                out += [(c, "&" if sep == "&" else s) for c, s in _sequence(cmd[flag + 1])]
            elif start := next((i for i, t in enumerate(cmd[1:], 1) if not t.startswith("-")), None):
                out.append((cmd[start:], sep))  # `bash k8s/deploy.sh --build` → 스크립트 자체를 명령으로
    return out + [(c, ";") for sub in _substitutions(_clean(script)) for c in _commands(sub)]


REDIRECTS = {">", ">>", "<", ">&", "&>", "&>>", "<>", ">|", "<<<"}
WRAPPER_VALUE_OPTS = {  # 감싸개마다 값을 받는 옵션 — 나머지 옵션은 값 없이 하나만 건너뛴다
    "sudo": {"-u", "-g", "-C", "-D", "-h", "-p", "-r", "-t", "-U", "--user", "--group", "--chdir"},
    "nice": {"-n", "--adjustment"},
    "env": {"-u", "--unset", "-C", "--chdir", "-S", "--split-string"},
    "timeout": {"-s", "--signal", "-k", "--kill-after"},
    "ionice": {"-c", "-n", "-p", "--class", "--classdata"},
    "stdbuf": {"-i", "-o", "-e"},
    "time": {"-o", "-f", "--output", "--format"},
}


def _strip(cmd: list[str]) -> list[str]:
    """앞의 변수 대입·sudo·timeout 같은 감싸개(와 그 옵션)를 떼어 실제 실행 파일부터."""
    i = 0
    while i < len(cmd):
        word = cmd[i]
        if re.match(r"^[A-Za-z_]\w*=", word):
            i += 1
        elif word in REDIRECTS or re.match(r"^\d+$", word) and i + 1 < len(cmd) and cmd[i + 1] in REDIRECTS:
            i += 3 if word not in REDIRECTS else 2  # `>build.log pnpm build` — 앞 리다이렉션과 그 대상 파일
        elif word in WRAPPERS or word == "timeout":
            i += 1
            while i < len(cmd) and cmd[i].startswith("-"):
                # `sudo -n`·`time -p` 처럼 값 없는 옵션은 하나, `nice -n 10`·`sudo -u x` 처럼 값 있는 옵션은 둘
                takes_value = cmd[i] in WRAPPER_VALUE_OPTS.get(word, set())
                i += 2 if takes_value and "=" not in cmd[i] else 1
            if word == "timeout" and i < len(cmd):
                i += 1  # 시간 인자
        else:
            break
    rest = cmd[i:]
    if rest and os.path.basename(rest[0]) in ("docker", "systemd-run"):  # `/usr/bin/docker` 처럼 경로로 불러도 같다
        rest = [os.path.basename(rest[0]), *rest[1:]]
    if rest[:3] == ["docker", "container", "run"]:  # 같은 명령의 다른 이름
        rest = ["docker", "run", *rest[3:]]
    return rest


def _size_mb(value: str) -> int:
    """`3G`·`512M`·`3g` 같은 크기 → MB. 못 읽으면 아주 큰 값(=여유 부족으로 막힘)."""
    m = re.match(r"^(\d+(?:\.\d+)?)([KkMmGgTt]?)$", value)
    if not m:
        return 1 << 30
    return int(float(m.group(1)) * {"k": 1 / 1024, "m": 1, "g": 1024, "t": 1 << 20, "": 1 / (1 << 20)}[m.group(2).lower()])


def _queued(cmd: list[str]) -> list[str] | None:
    """`python3 .../exp_queue.py add ... -- <명령>` 이면 예약하는 명령, 아니면 None."""
    if (len(cmd) > 2 and os.path.basename(cmd[0]) in PYTHONS and cmd[1].endswith("exp_queue.py") and cmd[2] == "add"
            and "--" in cmd):
        return cmd[cmd.index("--") + 1:]
    return None


def _systemd_inner(cmd: list[str]) -> tuple[list[str], bool] | None:
    """`systemd-run ...` 이면 (감싼 명령, MemoryMax 상한 MB — 없으면 0), 아니면 None."""
    if not cmd or cmd[0] != "systemd-run":
        return None
    caps = [t.split("MemoryMax=", 1)[1] for t in cmd if "MemoryMax=" in t]
    # 상한으로 치려면 스왑도 막고(MemorySwapMax=0) 그 자리에서 끝날 때까지 돌아야(--scope) 한다 — 서비스 모드는 바로 반환한다
    no_swap = any(t.endswith("MemorySwapMax=0") for t in cmd)
    capped = _size_mb(caps[0]) if caps and no_swap and "--scope" in cmd else 0
    i = 1
    while i < len(cmd) and cmd[i].startswith("-") and cmd[i] != "--":
        i += 2 if cmd[i] in ("-p", "--property", "-u", "--unit", "-E", "--setenv", "--slice") else 1
    if i < len(cmd) and cmd[i] == "--":
        i += 1
    return cmd[i:], capped


UV_VALUE_OPTS = {"--project", "--directory", "--with", "--python", "-p", "--package", "--extra", "--group", "--env-file",
                 "--index", "--with-requirements"}
DOCKER_FLAGS = {"--rm", "-d", "--detach", "-dit", "-itd", "-di", "-id", "-dt", "-td", "-i", "--interactive", "-t", "--tty", "-it", "-ti", "--init", "--privileged",
                "--read-only", "-q", "--quiet"}  # 값을 받지 않는 옵션 — 나머지 `-x 값` 형태는 값을 하나 건너뛴다


def _docker_options(cmd: list[str]) -> list[str]:
    """`docker run` 의 이미지 이름 앞 옵션(값 포함) — 이미지 뒤 인자는 컨테이너 안 명령이다."""
    i = 2
    while i < len(cmd) and cmd[i].startswith("-"):
        i += 1 if "=" in cmd[i] or cmd[i] in DOCKER_FLAGS else 2
    return cmd[2:i]


def _docker_memory_mb(cmd: list[str]) -> int:
    """`docker run` 메모리 상한(-m·--memory) MB, 없으면 0. 스왑까지 막지 않았으면(--memory-swap 이 같은 값) 0 —
    도커는 --memory-swap 을 빼면 상한만큼 스왑을 더 쓴다(노트북 스왑 4GB, 스왑 과부하로 멈춘 적 있음)."""
    opts = _docker_options(cmd)
    swaps = [opts[k + 1] for k, o in enumerate(opts[:-1]) if o == "--memory-swap"]
    swaps += [o.split("=", 1)[1] for o in opts if o.startswith("--memory-swap=")]
    mem = _docker_memory_only(opts)
    return mem if swaps and _size_mb(swaps[0]) == mem else 0


def _docker_memory_only(opts: list[str]) -> int:
    for k, opt in enumerate(opts):
        if opt in ("-m", "--memory"):
            return _size_mb(opts[k + 1]) if k + 1 < len(opts) else 0
        if opt.startswith("--memory="):
            return _size_mb(opt.split("=", 1)[1])
        if re.match(r"^-m\d", opt):
            return _size_mb(opt[2:])
    return 0


def _heavy(cmd: list[str]) -> bool:
    if not cmd:
        return False
    exe = os.path.basename(cmd[0])
    if exe == "node" and len(cmd) > 1:  # `node …/pnpm.cjs type-check`·`node node_modules/.bin/next build`
        tool = os.path.splitext(os.path.basename(cmd[1]))[0]
        tool = {"npm-cli": "npm"}.get(tool, tool)
        return tool in JS_TOOLS | {"next", "tsc", "eslint", "playwright"} and _heavy([tool, *cmd[2:]])
    if exe in JS_TOOLS:
        return any(t in JS_HEAVY for t in cmd[1:] if not t.startswith("-"))
    if exe == "next":
        return any(t in ("build", "dev", "start") for t in cmd[1:])
    if exe in ("pytest", "tsc", "eslint", "playwright", "lighthouse") or exe in SERVERS:
        return True
    if exe in PYTHONS:
        i = 1
        while i < len(cmd) and cmd[i].startswith("-"):  # `python -u -m pytest` 처럼 앞 옵션을 건너뛴다
            if cmd[i] == "-m":
                return cmd[i + 1:i + 2] in (["pytest"], ["uvicorn"])
            if cmd[i] == "-c":
                return False
            i += 2 if cmd[i] in ("-X", "-W") else 1
        return i < len(cmd) and os.path.basename(cmd[i]) == "main.py"
    if exe == "uvx":
        cmd = ["uv", "run", *cmd[1:]]
        exe = "uv"
    if exe == "uv" and cmd[1:2] == ["run"]:
        i = 2
        while i < len(cmd) and cmd[i].startswith("-"):
            i += 2 if "=" not in cmd[i] and cmd[i] in UV_VALUE_OPTS else 1
        return _heavy(cmd[i:])
    return False


def _daemon_build(cmd: list[str]) -> bool:
    exe = os.path.basename(cmd[0]) if cmd else ""
    return (cmd[:2] == ["docker", "build"] or cmd[:2] == ["docker", "compose"] and ("build" in cmd or "--build" in cmd)
            or cmd[:3] in (["docker", "buildx", "build"], ["docker", "image", "build"], ["docker", "builder", "build"])
            or exe == "deploy.sh" and "--build" in cmd)


def _rescue(c: list[str]) -> bool:
    exe = os.path.basename(c[0])
    return (exe in RESCUE or c[:2] in (["ollama", "ps"], ["ollama", "stop"])
            or c[:3] in (["systemctl", "--user", "stop"], ["systemctl", "--user", "status"])
            or exe == "cat" and all(t.startswith("/proc/") for t in c[1:])
            or c[:2] in (["docker", "ps"], ["docker", "stop"], ["docker", "kill"], ["docker", "stats"])
            or exe in PYTHONS and len(c) == 3 and c[1].endswith("exp_queue.py") and c[2] == "status")


def check(command: str) -> str | None:
    """막을 이유를 돌려준다. 통과면 None."""
    seq = _sequence(command)
    cmds = [c for c, _ in seq]
    if all(_rescue(c) for c in cmds):
        return None
    avail, full = _avail_mb(), _full_avg10()
    if avail < MIN_AVAIL_MB or full > MAX_FULL_AVG10:
        return (f"노트북 메모리가 위험합니다(남은 메모리 {avail}MB, 압박 full avg10 {full}). 새 작업을 시작하지 말고 멈추세요. "
                "내가 띄운 무거운 작업이 있으면 끄고(kill·TaskStop), 상태를 사용자에게 보고한 뒤 지시를 기다리세요.")
    entries = []  # (실제 실행 명령, 상한 MB, 스코프 번호) — 상한 안의 셸이 묶은 명령까지 펼친다
    for n, (cmd, sep) in enumerate(seq):
        wrapped = _systemd_inner(cmd)
        queued = _queued(cmd)
        if queued is not None:
            # 큐 작업은 나중에 큐 상한 안에서 돈다 — 지금 여유는 따지지 않고, 상한이 닿지 않는 도커 일만 본다
            for c in _commands(shlex.join(queued)):
                if _daemon_build(c):
                    return "이미지 빌드는 도커 데몬 안에서 돌아 큐 상한이 닿지 않습니다. 큐에 넣지 말고 여유가 있을 때 직접 실행하세요."
                if c[:2] == ["docker", "run"]:
                    return ("큐 작업의 컨테이너는 도커 데몬 안에서 돌아 큐가 메모리를 셀 수 없습니다. 큐에 넣지 말고 "
                            "docker run --memory=3g --memory-swap=3g <이미지> ... 로 직접 실행하세요.")
        elif wrapped is None:
            entries.append((cmd, 0, None, sep))
        else:
            inner, capped = wrapped
            inner_cmds = _commands(shlex.join(inner))  # 한 스코프 = 상한 하나라 안의 구분자는 상관없다
            # 스코프 안 명령들은 상한 하나를 같이 쓴다(charged)
            entries += [(c, capped, n, sep) for c in inner_cmds]  # 스코프 전체가 바깥 구분자대로(뒤로 돌리면 통째로) 돈다
    reserved = reserved_mb()
    room = avail - MIN_AVAIL_MB - reserved  # 상한까지 써도 운영 서비스 몫(MIN_AVAIL_MB)이 남아야 한다
    charged = set()  # 상한을 이미 센 스코프 — 한 스코프 안 명령들은 상한 하나를 같이 쓴다
    background = pipeline = 0  # 지금 같이 도는 상한 합: `&`로 뒤로 돌린 것, 이어지는 파이프
    for run, cap_mb, scope, sep in entries:
        if _daemon_build(run) and avail - reserved - background - pipeline < BUILD_MIN_AVAIL_MB:
            return (f"이미지 빌드는 도커 데몬 안에서 돌아 메모리 상한을 걸 수 없습니다. 이미 도는 작업 몫을 빼고 {BUILD_MIN_AVAIL_MB}MB "
                    f"이상 남을 때만 시작합니다(남은 {avail}MB, 도는 작업 몫 {reserved + background + pipeline}MB). "
                    "배포 빌드는 CD 러너에 맡기거나, 다른 무거운 작업이 끝난 뒤 다시 시도하세요.")
        # 컨테이너는 도커 데몬 cgroup 에서 돌아 systemd-run 상한이 닿지 않고, 이미지 기본 명령이 무엇일지 모르니 상한을 늘 요구한다
        if run[:2] == ["docker", "run"]:
            cap_mb, heavy, scope = _docker_memory_mb(run), True, None
            if any(re.match(r"^--detach(=(true|1))?$", o) or re.match(r"^-[a-zA-Z]*d[a-zA-Z]*(=(true|1))?$", o)
                   for o in _docker_options(run)):
                sep = "&"  # 컨테이너는 계속 돈다
        else:
            heavy = _heavy(run)
        need = 0
        if heavy and not cap_mb:
            hint = "docker run --memory=3g --memory-swap=3g <이미지> ..." if run[:2] == ["docker", "run"] else CAP_HINT
            return f"무거운 명령은 메모리 상한을 걸고 실행합니다. 이렇게 다시 실행하세요: {hint}"
        if (heavy or scope is not None) and cap_mb and scope not in charged:  # 상한을 건 스코프는 안이 무엇이든 그 상한을 쓴다
            need = cap_mb
            if scope is not None:
                charged.add(scope)
        if need and background + pipeline + need > room:
            return (f"메모리 상한(같이 도는 것 합산) {background + pipeline + need}MB 가 지금 여유보다 큽니다(남은 {avail}MB에서 "
                    f"운영 몫 {MIN_AVAIL_MB}MB·이미 도는 작업 몫 {reserved}MB를 빼면 {room}MB). 상한을 줄이거나 하나씩, "
                    "다른 작업이 끝난 뒤 실행하세요.")
        if run[:1] == ["wait"]:
            background = 0
        if sep == "&":
            background, pipeline = background + pipeline + need, 0
        elif sep == "|":
            pipeline += need
        else:  # `;`·`&&`·`||` — 앞 명령이 끝난 뒤 다음이 돈다
            pipeline = 0
    return None


def main() -> None:
    event = json.load(sys.stdin)
    if event.get("tool_name") != "Bash":
        return
    try:
        reason = check(event.get("tool_input", {}).get("command", ""))
    except (OSError, ValueError):
        return  # /proc 를 못 읽는 환경이면 막지 않는다
    if reason:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                 "permissionDecisionReason": f"[메모리 관문] {reason}"}},
                         ensure_ascii=False))


if __name__ == "__main__":
    main()
