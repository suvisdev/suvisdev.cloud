#!/usr/bin/env python3
"""커밋·머지 관문과 자동 마무리 트리거. 절차는 루트 CLAUDE.md "자동 마무리".

훅(인자 없음): `gh pr merge`를 Codex 승인·STATE.md 갱신·CI·선행 작업으로 막고, git 훅을 끄는 명령을 막으며, 세션이 미완료 변경을 남기고 끝나면 마무리로 돌려보낸다.
pre-commit·pre-push: .claude/githooks가 부른다. git이 넘긴 실제 내용을 판정하므로 명령 문자열을 해석하지 않는다.
review: 스테이지된 변경을 Codex에 리뷰받아 OK면 승인을 기록한다. 종료 코드 0 OK, 1 지적, 2 실행 실패.
confirm-prereq <PR>: 사용자가 선행 작업 완료를 확인해 준 뒤에만 실행한다.

절차를 빠뜨리는 실수를 막는 장치이고 보안 경계가 아니다. 승인 파일을 직접 쓰는 등의 고의 우회는 막지 않는다.
자동 마무리 트리거는 Edit·Write로 고친 파일만 추적한다. Bash로만 고친 파일은 빠지지만 커밋·머지 관문은 그대로 적용된다.
"""
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

# Codex 승인이 필요한 위험 경로만(2026-12-10 사용자, ADR-0046): 보안·인증·결제, DB 마이그레이션·ORM, 배포·인프라, 훅·관문.
# 그 밖(일반 코드·문서·CLAUDE.md·규칙 문서)은 검증·CI만 보고 머지한다. 문서(.md)는 위험 경로 안이어도 뺀다.
RISKY_PATHS = [
    ":(glob)suvisdev/shared/security/**", ":(glob)suvisdev/apps/auth/**", ":(glob)suvisdev/auth_main.py",
    ":(glob)suvisdev/apps/**/adapter/inbound/api/**", ":(glob)suvis/app/api/**", ":(glob)suvis/lib/suvis-session.ts",
    ":(glob)suvis/proxy.ts", ":(glob)suvisdev/main.py", ":(glob)**/require_auth*.py", ":(glob)suvis/lib/auth-bff.ts",
    ":(glob)suvis/lib/oauth-api.ts", ":(glob)suvis/app/oauth/**", ":(glob)suvis/next.config.*", ":(glob)**/payment*/**", ":(glob)**/billing*/**", ":(glob)**/checkout*/**",
    ":(glob)suvisdev/alembic/**", ":(glob)suvisdev/apps/**/*_orm*.py",
    ":(glob)k8s/**", ":(glob).github/workflows/**", ":(glob)**/Dockerfile*", ":(glob)**/.env.example",
    ":(glob).claude/scripts/**", ":(glob).claude/githooks/**", ":(glob).claude/settings.json",
    ":(exclude,glob)**/*.md",
]
# 코드를 바꾼 PR은 지금 상태 파일도 함께 고친다(CLAUDE.md "상태 파일", ADR-0021). 둘 다 CLAUDE.md가 @로 불러온다.
STATE_FILE = "_docs/STATE.md"
LOADED_FILES = ["_docs/SPEC.md", STATE_FILE]  # 매 세션 불러오는 파일 — 지우기·비우기는 막는다
# 머지되면 바로 운영에 배포되므로 사용자 작업이 먼저 필요한 변경.
PREREQ = re.compile(r"(^|/)alembic/versions/|(^|/)\.env\.example$")
# .github/workflows 경로 필터와 맞춘다. 걸리는 변경이 있으면 그 워크플로가 등록되고 끝나야 한다.
CI_WORKFLOWS = {
    "backend-ci": re.compile(r"^(suvisdev|k8s)/(?!.*\.md$)|^\.github/workflows/backend-[^/]*\.yml$"),
    "frontend-ci": re.compile(r"^suvis/|^\.github/workflows/frontend-ci\.yml$"),
    "gildle-ci": re.compile(r"^gildle/|^\.github/workflows/gildle-ci\.yml$"),
    "kumoniji-ci": re.compile(r"^kumoniji/|^\.github/workflows/kumoniji-(ci|deploy)\.yml$"),
}
# 다른 저장소로 옮긴 앱: 그 폴더와 CI 워크플로를 전부 지우는 PR은 그 검사를 기다리지 않는다.
MOVED_APP_CI = {
    "kumoniji-ci": ("kumoniji", ".github/workflows/kumoniji-ci.yml"),
    "gildle-ci": ("gildle", ".github/workflows/gildle-ci.yml"),
}
# 커밋 메시지·스크립트 본문은 명령이 아니다.
HEREDOC = re.compile(r"""<<-?\s*['"]?(\w+)['"]?[^\n]*\n.*?\n\s*\1\b""", re.S)
OPERATORS = set(";&|()<>\n")
MERGE_VALUE_FLAGS = {"-t", "--subject", "-b", "--body", "-F", "--body-file", "-A", "--author-email", "--match-head-commit"}
SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["verdict", "findings"],
    "properties": {
        "verdict": {"type": "string", "enum": ["OK", "ISSUES"]},
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["file", "line", "summary", "kind"],
                "properties": {"file": {"type": "string"}, "line": {"type": "integer"}, "summary": {"type": "string"},
                               "kind": {"type": "string", "enum": ["security", "bug", "rare"]}},
            },
        },
    },
}
PROMPT = """저장소의 변경을 코드 리뷰한다. 대상 diff는 파일 {diff}에 있다. 필요하면 저장소 코드를 읽어 확인한다. 파일은 고치지 않는다.
실제 동작을 깨는 버그·보안 문제·회귀만 지적한다. 취향과 사소한 스타일은 지적하지 않는다.
운영 전제: 개인 노트북 한 대에서 백엔드 파드 하나·DB 하나로 돌고, 운영자는 개발자 한 명, 방문자는 적다.
이 전제에서 일어나지 않는 것(파드 여러 개, 악의적인 운영자·관리자 설정 실수, 인위적으로 맞춘 타이밍, 시계 되감기처럼
현실적인 계기가 없는 경우, 이미 막혀 있는 경로를 한 겹 더 막기)은 지적하지 않는다. 보안은 이 전제로 거르지 않는다 —
외부 사용자가 닿을 수 있는 인증·권한·비밀값·입력 검증 문제는 드물어 보여도 지적한다.
각 지적의 kind: security = 보안 문제, bug = 위 전제에서 평소 사용·운영 중 실제로 일어나는 오동작·데이터 손실·배포/CI 깨짐,
rare = 드물지만 현실적인 장애 대비(재시작·중간 종료·디스크 가득·타임아웃·실제 사용자가 만들 수 있는 동시 요청).
문제가 없으면 verdict를 OK, 있으면 ISSUES로 하고 findings에 적는다."""
# 같은 변경 줄기(작업 폴더)에서 이 회차부터는 security·bug만 막고 rare는 기록만 하고 통과시킨다(12-08 사용자, ADR-0040).
LENIENT_FROM_ROUND = 10


def git(repo, *args) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], text=True, capture_output=True, check=True).stdout.strip()


def change_diff(repo, treeish: str, *heads: str) -> str:
    """대상의 위험 경로 변경(RISKY_PATHS). 비면 승인이 필요 없다. 내용이 같으면 main이 움직이거나 커밋을 나눠도 결과가 같다.
    heads가 여럿이면 그 머지 커밋을 기준으로 삼는다. 충돌을 푼 머지에서 main 변경이 섞이지 않는다."""
    base = git(repo, "merge-base", "origin/main", *heads)
    # 잘못된 UTF-8이 있어도 멈추지 않게 바이트로 받아 대체 문자로 푼다. 끝 줄바꿈을 지우지 않아야 이어 붙여도 올바른 패치다.
    return subprocess.run(["git", "-C", str(repo), "diff", "--binary", base, treeish, "--", *RISKY_PATHS],
                          capture_output=True, check=True).stdout.decode(errors="replace")


def names(repo, *args: str) -> list[str]:
    """바뀐 경로. -z라야 한글 경로가 따옴표·이스케이프 없이 나온다."""
    out = subprocess.run(["git", "-C", str(repo), "diff", "--name-only", "-z", *args], capture_output=True, check=True).stdout
    return [p for p in os.fsdecode(out).split("\0") if p]


def blob(repo, rev: str, path: str = STATE_FILE) -> str | None:
    """rev 시점 path의 본문 해시(공백·줄바꿈 정규화). 없거나, 일반 파일이 아니거나(디렉터리·링크), UTF-8 글자가 없으면 None."""
    entry = git(repo, "ls-tree", rev, "--", path).split()
    if entry[:2] not in (["100644", "blob"], ["100755", "blob"]):
        return None
    raw = subprocess.run(["git", "-C", str(repo), "cat-file", "blob", entry[2]], capture_output=True, check=True).stdout
    try:
        lines = [line.strip() for line in raw.decode("utf-8").replace("\0", "").splitlines() if line.strip()]
    except UnicodeDecodeError:
        return None
    return diff_key("\n".join(lines)) if lines else None  # 공백·줄바꿈만 바꾼 것은 같은 본문


def commit_parents(repo) -> list[str]:
    """곧 만들 커밋의 부모. 머지 중이면 MERGE_HEAD도 포함한다."""
    merging = Path(git(repo, "rev-parse", "--path-format=absolute", "--git-path", "MERGE_HEAD"))
    return ["HEAD", *(merging.read_text().split() if merging.exists() else [])]


def diff_key(diff: str) -> str:
    return hashlib.sha256(diff.encode()).hexdigest()


def change_key(repo, treeish: str, *heads: str) -> str | None:
    diff = change_diff(repo, treeish, *heads)
    return diff_key(diff) if diff else None


def record_file(repo, name: str) -> Path:
    return Path(git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir")) / name


def recorded(repo, name: str) -> set[str]:
    path = record_file(repo, name)
    return set(path.read_text().split()) if path.exists() else set()


def record(repo, name: str, key: str) -> None:
    with record_file(repo, name).open("a") as file:
        file.write(key + "\n")


def pre_commit() -> int:
    """git이 넘긴 인덱스가 곧 커밋될 내용이다(`-a`·파일 지정 커밋 포함)."""
    key = change_key(".", git(".", "write-tree"), *commit_parents("."))
    if key is None or key in recorded(".", "codex-approved"):
        return 0
    print("[Codex 관문] 승인이 없는 변경이다. 스테이지 후 `python3 .claude/scripts/codex_gate.py review`로 리뷰받는다.", file=sys.stderr)
    return 1


def pre_push() -> int:
    """git이 stdin으로 넘기는 실제 대상 ref를 본다."""
    for line in sys.stdin:
        parts = line.split()
        if len(parts) == 4 and parts[2] == "refs/heads/main":
            print("[Codex 관문] main에 직접 푸시하지 않는다. PR로 올린다.", file=sys.stderr)
            return 1
    return 0


def simple_commands(command: str) -> list[list[str]]:
    """따옴표를 지켜 토큰으로 나누고 셸 연산자에서 끊는다."""
    lexer = shlex.shlex(HEREDOC.sub("", command), posix=True, punctuation_chars=";&|()<>\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    commands: list[list[str]] = [[]]
    for token in lexer:
        if set(token) <= OPERATORS:
            commands.append([])
        else:
            commands[-1].append(token.lstrip("$(`"))
    return [words for words in commands if words]


def nested_commands(words: list[str]) -> list[list[str]]:
    """`sh -c "..."`의 안쪽 명령."""
    return [inner for i, word in enumerate(words[:-1])
            if word == "-c" and any(w.rsplit("/", 1)[-1] in ("sh", "bash") for w in words[:i])
            for inner in simple_commands(words[i + 1])]


def merge_block(repo: str, options: list[str]) -> str | None:
    if any(w in ("-R", "--repo") or w.startswith("--repo=") for w in options):
        return "다른 저장소 PR의 머지는 관문이 판정할 수 없다."
    selectors = [w for i, w in enumerate(options)
                 if not w.startswith("-") and (i == 0 or options[i - 1] not in MERGE_VALUE_FLAGS)]
    view = subprocess.run(["gh", "pr", "view", *selectors[:1], "--json", "number,headRefOid"],
                          cwd=repo, text=True, capture_output=True, check=True)
    pr = json.loads(view.stdout)
    head = pr["headRefOid"]
    git(repo, "fetch", "-q", "origin", "main", f"pull/{pr['number']}/head")
    # 훅은 세션을 연 폴더의 스크립트로 돈다. main보다 옛 판이면 새 규칙을 빠뜨리고 판정한다.
    # 관문을 고치는 PR은 그 PR의 판으로 판정해도 된다.
    known = [subprocess.run(["git", "-C", str(repo), "show", f"{rev}:.claude/scripts/codex_gate.py"], capture_output=True)
             for rev in ("origin/main", head)]
    if known[0].returncode == 0 and Path(__file__).read_bytes() not in [k.stdout for k in known if k.returncode == 0]:
        return (f"실행 중인 관문 스크립트({Path(__file__).resolve()})가 origin/main 판과 다르다. "
                "그 폴더를 `git pull --ff-only`로 갱신한 뒤 머지한다.")

    key = change_key(repo, head, head)
    if key is not None and key not in recorded(repo, "codex-approved"):
        return f"PR #{pr['number']}의 현재 코드는 Codex 승인을 받지 않았다. 그 코드를 리뷰받은 뒤 머지한다."

    base = git(repo, "merge-base", "origin/main", head)
    changed = names(repo, "--no-renames", base, head)
    # 쿠모니지는 비공개 저장소 suvisdev/kumoniji로 옮겼다(ADR-0030). 이 저장소의 kumoniji/와 kumoniji-* 워크플로는 지우기만 받는다.
    revived = [p for p in names(repo, "--no-renames", "--diff-filter=d", base, head) if p == "kumoniji" or p.startswith(("kumoniji/", ".github/workflows/kumoniji-"))]
    if revived:
        return f"쿠모니지는 비공개 저장소 suvisdev/kumoniji로 옮겼다(ADR-0030). 이 저장소 kumoniji/에 더하거나 고치지 않는다: {', '.join(revived[:3])}"
    # 본문이 바뀌어야 갱신이다(지우기·권한만 바꾸기·main 판 복사는 아님). 문서(.md)만 바뀐 PR은 상태가 그대로일 수 있어 묻지 않는다.
    state = [blob(repo, rev) for rev in (base, head, "origin/main")]
    gone = [p for p in LOADED_FILES if blob(repo, base, p) and not blob(repo, head, p)]
    if gone:
        return f"{', '.join(gone)}을 지우거나 비우거나 옮기는 PR이다. CLAUDE.md가 매 세션 불러오는 파일이라 남겨 둔다."
    if not all(p.endswith(".md") for p in changed) and state[1] in (None, state[0], state[2]):
        return f"코드를 바꾼 PR인데 {STATE_FILE}을 고치지 않았다. 지금 상태로 덮어써 같은 PR에 넣은 뒤 머지한다."
    checks = subprocess.run(["gh", "pr", "checks", str(pr["number"]), "--json", "name,bucket,workflow"],
                            cwd=repo, text=True, capture_output=True)
    if checks.returncode and not checks.stdout.strip() and "no checks reported" not in checks.stderr:
        return f"CI 상태를 확인하지 못했다: {checks.stderr.strip()}"
    results = json.loads(checks.stdout or "[]")
    # 푸시 직후에는 일부 워크플로가 아직 등록되지 않았을 수 있다.
    registered = {c["workflow"] for c in results}
    # 다른 저장소로 옮긴 앱의 마무리(쿠모니지 ADR-0030, 길들 ADR-0031): main에 있는 앱 폴더와 그 CI 워크플로를 이 PR이
    # 전부 지우고 헤드에도 없으면 그 검사는 돌 수 없다 — PR CI는 PR 쪽 워크플로로 돈다. 하나라도 머지 결과에 남으면 기다린다.
    # 다른 워크플로는 지워도 기다린다.
    removed = set(names(repo, "--no-renames", "--diff-filter=D", base, head))

    def gone(folder: str, workflow: str) -> bool:
        on_main = [p for p in git(repo, "ls-tree", "-rz", "--name-only", "origin/main", "--", folder, workflow).split("\0") if p]
        return not git(repo, "ls-tree", head, "--", workflow, folder) and all(p in removed for p in on_main)

    moved = {w for w, (folder, workflow) in MOVED_APP_CI.items() if gone(folder, workflow)}
    missing = [w for w, paths in CI_WORKFLOWS.items()
               if w not in registered and w not in moved and any(paths.search(p) for p in changed)]
    if missing:
        return f"CI 대상 변경인데 {', '.join(missing)} 검사가 아직 없다. 등록될 때까지 기다린 뒤 `gh pr checks --watch`로 확인한다."
    unfinished = [c["name"] for c in results if c["bucket"] not in ("pass", "skipping")]
    if unfinished:
        return f"CI가 끝나지 않았거나 실패했다: {', '.join(unfinished)}. `gh pr checks --watch`로 확인한다."

    # kumoniji/는 위에서 지우기만 받으니 그 안의 .env.example 등은 운영 선행 작업이 아니다(비공개 저장소가 따로 판정).
    needs = [path for path in changed if PREREQ.search(path) and not path.startswith("kumoniji/")]
    if needs and head not in recorded(repo, "prereq-confirmed"):
        return (f"사용자 선행 작업이 필요한 변경이다({', '.join(needs)}). 머지하지 말고 필요한 작업을 사용자에게 알린다. "
                f"사용자가 완료를 확인해 주면 `python3 .claude/scripts/codex_gate.py confirm-prereq {pr['number']}` 후 머지한다.")
    # 판정한 커밋에 머지를 고정한다. 그 사이 PR에 푸시되면 GitHub가 머지를 거부한다.
    pinned = [v for flag, v in zip(options, options[1:]) if flag == "--match-head-commit"]
    pinned += [w.split("=", 1)[1] for w in options if w.startswith("--match-head-commit=")]
    if pinned != [head]:
        return f"판정한 커밋에 고정해서 머지한다: `gh pr merge {pr['number']} --merge --admin --match-head-commit {head}`."
    return None


def disables_git_hooks(words: list[str]) -> bool:
    """git 호출 중 훅을 건너뛰거나 훅 경로를 바꾸는 형태만 고른다. 조회·검색은 해당하지 않는다."""
    if "git" not in words:
        return False
    args = words[words.index("git") + 1:]
    if any(word == "-c" and "hooksPath" in value for word, value in zip(args, args[1:])):
        return True
    if "config" in args and any("hooksPath" in w for w in args):
        return not any(w in ("--get", "--get-all", "--list", "-l", "get", "list") for w in args)
    if "commit" in args and any(re.fullmatch(r"-[a-zA-Z]*n[a-zA-Z]*", w) for w in args):
        return True
    return ("commit" in args or "push" in args) and "--no-verify" in args


def bash_block(command: str, cwd: str) -> str | None:
    commands = simple_commands(command)
    repo = cwd
    if commands and commands[0][0] == "cd" and len(commands[0]) == 2:
        repo = str(Path(cwd) / commands[0][1])
        commands = commands[1:]
    commands = [c for words in commands for c in (words, *nested_commands(words))]
    for words in commands:
        if disables_git_hooks(words):
            return "git 훅을 끄거나 바꾸는 명령은 쓰지 않는다."
        for i in range(len(words) - 2):
            if words[i].rsplit("/", 1)[-1] == "gh" and words[i + 1:i + 3] == ["pr", "merge"]:
                # 앞선 명령이 PR을 바꾸면 판정한 내용과 실제 머지 대상이 달라지고, 뒤의 머지는 판정을 건너뛴다.
                if len(commands) > 1:
                    return "머지는 다른 명령과 잇지 말고 단독으로 실행한다."
                return merge_block(repo, words[i + 3:])
    return None


def session_file(event: dict) -> Path:
    session = re.sub(r"[^\w-]", "_", str(event.get("session_id", "none")))
    return Path(tempfile.gettempdir()) / "claude-finish" / session


def unfinished_files(event: dict) -> list[str]:
    """이번 세션에 고친 파일 중 커밋이 안 됐거나 main에 아직 없는 것."""
    state = session_file(event)
    if not state.exists():
        return []
    result = []
    for name in sorted(set(state.read_text().splitlines())):
        path = Path(name)
        try:
            repo = git(path.parent, "rev-parse", "--show-toplevel")
            dirty = git(repo, "status", "--porcelain", "--", name)
            ahead = git(repo, "diff", "--name-only", "origin/main...HEAD", "--", name)
        except (subprocess.CalledProcessError, FileNotFoundError, NotADirectoryError):
            continue
        if dirty or ahead:
            result.append(name)
    return result


def handle_hook(event: dict) -> dict | None:
    name = event.get("hook_event_name")
    tool_input = event.get("tool_input") or {}
    if name == "Stop":
        if event.get("stop_hook_active"):
            return None
        files = unfinished_files(event)
        if not files:
            return None
        return {
            "decision": "block",
            "reason": "[자동 마무리] 미완료 변경: " + ", ".join(files) + ". 사용자에게 묻지 말고 CLAUDE.md '자동 마무리' "
                      "절차로 머지까지 끝낸다. 사용자가 커밋을 원하지 않았거나 이미 보류 사유(선행 작업, Codex 무응답)를 "
                      "보고했으면 그 사유만 보고하고 끝낸다.",
        }
    if event.get("tool_name") != "Bash":
        path = tool_input.get("file_path") or tool_input.get("notebook_path")
        if path:
            state = session_file(event)
            state.parent.mkdir(parents=True, exist_ok=True)
            with state.open("a") as file:
                file.write(path + "\n")
        return None
    command = tool_input.get("command", "")
    try:
        reason = bash_block(command, event.get("cwd", "."))
    except (subprocess.CalledProcessError, OSError) as error:
        reason = f"관문 판정 실패: {getattr(error, 'stderr', '') or error}"
    except ValueError as error:
        # 셸 문법으로 읽히지 않는 문자열. 머지가 들어 있을 때만 통과시키지 않는다.
        reason = f"관문 판정 실패: {error}" if "merge" in command else None
    if reason is None:
        return None
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": f"[Codex 관문] {reason}"}}


def review() -> int:
    repo = git(".", "rev-parse", "--show-toplevel")
    # 승인 키와 리뷰 대상을 같은 스냅샷에서 만든다.
    reviewed = change_diff(repo, git(repo, "write-tree"), *commit_parents(repo))
    if not reviewed:
        print("리뷰할 위험 경로 변경이 없다 — 승인 없이 커밋·머지한다(ADR-0046, 스테이지 확인).")
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        diff, schema, answer = Path(tmp, "change.diff"), Path(tmp, "schema.json"), Path(tmp, "answer.json")
        diff.write_text(reviewed)
        schema.write_text(json.dumps(SCHEMA))
        try:
            run = subprocess.run(
                ["codex", "exec", "-s", "read-only", "--ephemeral", "--output-schema", str(schema), "-o", str(answer),
                 PROMPT.format(diff=diff)],
                cwd=repo, stdin=subprocess.DEVNULL, text=True, capture_output=True, timeout=1200,
            )
            result = json.loads(answer.read_text())
        except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError) as error:
            return codex_unavailable(repo, reviewed, f"Codex 실행 실패: {error}")
    if run.returncode or result.get("verdict") not in ("OK", "ISSUES"):
        return codex_unavailable(repo, reviewed, f"Codex 실행 실패(종료 코드 {run.returncode}): {run.stderr[-500:]}")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    record(repo, "codex-judged", diff_key(reviewed))  # Codex가 판정한 변경은 대체 승인 대상이 아니다
    rounds = Path(git(repo, "rev-parse", "--path-format=absolute", "--git-dir"), "codex-rounds")  # 작업 폴더마다 따로
    this_round = (len(rounds.read_text().split()) if rounds.exists() else 0) + 1  # 회차마다 한 줄 덧붙여 센다
    if result["verdict"] != "OK":
        # kind가 빠지거나 지적 없이 ISSUES면 막는 쪽으로
        blocking = [f for f in result["findings"] if f.get("kind") != "rare"] or not result["findings"]
        if this_round < LENIENT_FROM_ROUND or blocking:
            try:
                with rounds.open("a") as file:  # 덮어쓰지 않아 쓰기가 실패해도 지난 회차가 남는다
                    file.write("x\n")
            except OSError as error:
                print(f"회차 기록 실패: {error}")
                return 2
            print(f"[{this_round}회차] " + (f"{LENIENT_FROM_ROUND}회차부터는 security·bug만 막는다."
                                           if this_round < LENIENT_FROM_ROUND else "security·bug 지적이 있어 막는다."))
            return 1
        print(f"[{this_round}회차] rare 지적만 남아 통과(기록만, 고치지 않아도 됨).")
    record(repo, "codex-approved", diff_key(reviewed))
    rounds.unlink(missing_ok=True)  # 승인 기록에 실패하면 회차를 남긴다
    return 0


def codex_unavailable(repo, reviewed: str, message: str) -> int:
    """Codex가 답하지 않은 변경을 적어 둔다 — 그 변경만 서브에이전트 리뷰 뒤 `approve-fallback`으로 승인할 수 있다."""
    record(repo, "codex-unavailable", diff_key(reviewed))
    print(f"{message}\n[대체 리뷰] Codex가 답하지 않는다. Claude 서브에이전트로 이 변경을 리뷰하고 지적을 고친 뒤 "
          "`python3 .claude/scripts/codex_gate.py approve-fallback`으로 승인한다(고치면 review부터 다시).")
    return 2


def approve_fallback() -> int:
    """Codex가 답하지 않았던 바로 그 변경일 때만 승인한다(ADR-0046)."""
    repo = git(".", "rev-parse", "--show-toplevel")
    key = change_key(repo, git(repo, "write-tree"), *commit_parents(repo))
    if key is None:
        print("승인할 위험 경로 변경이 없다.")
        return 0
    if key not in recorded(repo, "codex-unavailable") or key in recorded(repo, "codex-judged"):
        print("Codex가 답하지 않았던 변경이 아니다(판정을 받았으면 그 지적을 고친다). 먼저 `codex_gate.py review`를 실행한다.")
        return 1
    record(repo, "codex-approved", key)
    print("대체 리뷰로 승인했다. 워크로그에 대체 리뷰였음을 적는다.")
    return 0


def confirm_prereq(number: str) -> int:
    repo = git(".", "rev-parse", "--show-toplevel")
    view = subprocess.run(["gh", "pr", "view", number, "--json", "headRefOid"], cwd=repo, text=True,
                          capture_output=True, check=True)
    record(repo, "prereq-confirmed", json.loads(view.stdout)["headRefOid"])
    return 0


def main() -> int:
    if len(sys.argv) > 1:
        action = sys.argv[1]
        if action == "pre-commit":
            return pre_commit()
        if action == "pre-push":
            return pre_push()
        if action == "approve-fallback":
            return approve_fallback()
        return review() if action == "review" else confirm_prereq(sys.argv[2])
    output = handle_hook(json.load(sys.stdin))
    if output:
        print(json.dumps(output, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
