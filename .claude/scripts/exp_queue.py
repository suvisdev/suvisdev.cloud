"""실험 큐 — 측정·학습·임베딩 같은 긴 작업을 예약해 두고 자원이 비는 대로 이어서 돌린다(2026-12-09).

작업마다 쓰는 자원을 적는다(`--res ollama-cpu,gpu`). 자원이 겹치지 않는 작업은 같이 돌고, 겹치면 예약 순서대로
하나씩 돈다. 앞 작업이 기다리는 자원은 뒤 작업도 새치기하지 않는다(순서 보장). `all`은 다른 모든 작업과 겹친다.
자원 이름과 쓰는 법은 `.claude/rules/experiment-queue.md`.

  python3 .claude/scripts/exp_queue.py add --res ollama-cpu --name "A판 평가" -- uv run ... python scripts/x.py
  python3 .claude/scripts/exp_queue.py status
  tail -f ~/.cache/exp-queue/events.log      # 시작·끝 한 줄씩(모니터에 걸기 좋다)

`add`가 실행기가 없으면 띄운다. 실행기는 할 일이 없으면 스스로 끝난다. 큐 폴더는 `EXP_QUEUE_DIR`로 바꿀 수 있다.
"""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import shlex
import signal
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

from mem_guard import reserved_mb  # 같은 폴더 — 상한 스코프·컨테이너 예약 몫 계산을 관문과 같이 쓴다

DIR = Path(os.environ.get("EXP_QUEUE_DIR", Path.home() / ".cache" / "exp-queue"))
JOBS = DIR / "jobs.jsonl"
EVENTS = DIR / "events.log"
TICK = float(os.environ.get("EXP_QUEUE_TICK", "2"))
# 작업은 메모리 상한 안에서 돈다 — 넘으면 그 작업만 죽고 노트북(운영 서버)은 산다(ADR-0045). 빈 값이면 상한 없음
MEMORY_MAX = os.environ.get("EXP_QUEUE_MEMORY_MAX", "4G")
# 새 작업은 남은 메모리가 (작업 상한 + 이 여유) 이상일 때만 시작한다 — 상한까지 써도 운영 서비스 몫이 남게
MIN_AVAIL_MB = int(os.environ.get("EXP_QUEUE_MIN_AVAIL_MB", "2048"))


def _cap_mb(job: dict) -> int:
    """작업 상한 MB(예약할 때의 `EXP_QUEUE_MEMORY_MAX`, 지난 예약은 실행기 기본값). 상한 없음이면 0."""
    value = job.get("memory_max", MEMORY_MAX)
    if not value:
        return 0
    num, unit = value[:-1], value[-1].upper()
    scale = {"K": 1 / 1024, "M": 1, "G": 1024, "T": 1024 * 1024}
    return int(float(num) * scale[unit]) if unit in scale else int(value) // (1024 * 1024)


def _capped(job: dict, argv: list[str]) -> list[str]:
    value = job.get("memory_max", MEMORY_MAX)
    if not value:
        return argv
    # --scope 는 같은 pid 로 실행한다(추적이 그대로). --expand-environment=no: 인자의 `$`를 systemd 가 바꾸지 않게
    return ["systemd-run", "--user", "--scope", "-q", "--expand-environment=no", "-p", f"MemoryMax={value}",
            "-p", "MemorySwapMax=0", "--", *argv]


def _avail_mb() -> int:
    for line in Path(os.environ.get("EXP_QUEUE_MEMINFO", "/proc/meminfo")).read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) // 1024
    return MIN_AVAIL_MB


def _ensure_dir() -> None:
    # 명령·환경에 키가 섞일 수 있다 — 큐 폴더는 본인만 읽는다
    DIR.mkdir(parents=True, exist_ok=True)
    DIR.chmod(0o700)


def _jobs() -> list[dict]:
    jobs = []
    text = JOBS.read_bytes().decode("utf-8", errors="replace") if JOBS.exists() else ""  # 끊긴 한글 바이트도 그 줄만 버린다
    # 끝 줄바꿈까지 써야 접수된 예약이다 — 줄바꿈 없는 꼬리는 add가 실패한 조각이라 읽지 않는다
    for line in text.split("\n")[:-1]:  # splitlines는 U+2028 같은 문자에서도 잘라 레코드를 깬다
        if not line:
            continue
        try:
            jobs.append(json.loads(line))
        except json.JSONDecodeError:  # 디스크가 차서 반쯤 쓴 줄 — 그 예약은 add가 실패로 끝났다
            continue
    return jobs


def _status(job_id: str) -> dict:
    path = DIR / f"{job_id}.status"
    return json.loads(path.read_text()) if path.exists() else {"state": "pending"}


def _set_status(job_id: str, **status: object) -> None:
    tmp = DIR / f"{job_id}.status.tmp"  # 쓰다 끊겨도 잘린 파일이 남지 않게 바꿔치기
    tmp.write_text(json.dumps(status, ensure_ascii=False))
    os.replace(tmp, DIR / f"{job_id}.status")


def _event(text: str) -> None:
    with EVENTS.open("a") as f:
        f.write(f"{time.strftime('%m-%d %H:%M:%S')} {text}\n")


# ollama-cpu 모델도 CPU 코어를 다 쓴다 — cpu 작업과 같이 돌면 둘 다 느려진다(12-09 실측)
IMPLIES = {"ollama-cpu": {"cpu"}}


def _res(job: dict) -> set[str]:
    return set(job["res"]).union(*(IMPLIES.get(r, set()) for r in job["res"]))


def _proc_start(pid: int) -> str | None:
    """프로세스 시작 시각(부팅 후 틱). 재부팅 뒤 같은 PID를 다른 프로세스가 받아도 구별된다."""
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19]
    except (OSError, IndexError):
        return None


def _alive(pid: int, start: str | None) -> bool:
    """작업 셸이나 그것이 남긴 자식(같은 프로세스 그룹, 셸보다 늦게 시작)이 하나라도 살아 있는가."""
    if start is None:
        return False
    if (now := _proc_start(pid)) is not None:  # 셸이 살아 있으면 시작 시각으로 같은 프로세스인지 본다(재부팅 뒤 PID 재사용)
        return now == start
    for stat in Path("/proc").glob("[0-9]*/stat"):
        try:
            fields = stat.read_text().rsplit(")", 1)[1].split()
        except (OSError, IndexError):
            continue
        if fields[2] == str(pid) and int(fields[19]) >= int(start):
            return True
    return False


def _group_done(proc: subprocess.Popen) -> object:
    """작업이 띄운 자식(양자화 도구 등)까지 모두 끝나야 자원을 돌려준다. 끝났으면 종료 코드, 아니면 None."""
    code = proc.poll()
    if code is None:
        return None
    try:
        os.killpg(proc.pid, 0)  # 같은 세션(start_new_session)으로 띄웠으니 그룹 번호 = pid
    except ProcessLookupError:
        return code
    except PermissionError:
        pass
    return None


def _clashes(a: set[str], b: set[str]) -> bool:
    return bool(a & b) or ("all" in a and bool(b)) or ("all" in b and bool(a))


def add(res: list[str], name: str, cmd: list[str]) -> str:
    _ensure_dir()
    with (DIR / "jobs.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        job_id = f"{len(_jobs()) + 1:03d}"
        job = {"id": job_id, "name": name or cmd[0], "res": res, "cmd": shlex.join(cmd), "argv": cmd,
               "cwd": os.getcwd(), "memory_max": MEMORY_MAX}
        _cap_mb(job)  # 상한 값을 못 읽으면 예약 전에 실패시킨다
        # 예약한 셸의 환경(가상환경·PATH)으로 돌린다. 비밀값이 섞일 수 있어 본인만 읽게 쓴다.
        env_path = DIR / f"{job_id}.env.json"
        env_path.touch(mode=0o600)
        env_path.write_text(json.dumps(dict(os.environ)))
        # 지난 예약이 반쯤 쓰다 끊겼으면 줄을 바꿔 그 조각과 섞이지 않게 한다
        _event(f"예약 {job_id} {job['name']} [{','.join(res)}]")  # 기록이 실패하면 예약도 하지 않는다(재시도해도 두 번 돌지 않게)
        data = JOBS.read_bytes() if JOBS.exists() else b""
        if data and not data.endswith(b"\n"):  # 지난 예약이 끊긴 조각 — 이어 붙지 않게 잘라 낸다
            os.truncate(JOBS, data.rfind(b"\n") + 1)
        with JOBS.open("a") as f:
            f.write(json.dumps(job, ensure_ascii=False) + "\n")
    try:
        _spawn_runner()
    except OSError as e:  # 예약은 이미 접수됐다 — 번호를 돌려주고 다시 넣지 않게 알린다
        print(f"실행기를 띄우지 못했다({e}). 예약은 접수됐으니 다시 넣지 말고 `status`로 띄운다.", file=sys.stderr)
    return job_id


def _spawn_runner() -> None:
    """실행기를 띄운다(이미 돌면 새 것은 바로 끝난다). 실행기가 죽은 까닭은 runner.err에 남긴다."""
    with (DIR / "runner.err").open("a") as err:
        subprocess.Popen([sys.executable, __file__, "run"], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=err)


def run() -> None:
    _ensure_dir()
    lock = (DIR / "runner.lock").open("w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return  # 이미 도는 실행기가 받는다
    # 실행 중인 작업 → (끝났으면 종료 코드를 주는 함수, 시작 시각, 작업)
    procs: dict[str, tuple[Callable[[], object], float, dict]] = {}
    for job in _jobs():  # 지난 실행기가 죽었어도 작업은 따로 돌 수 있다 — 살아 있으면 끝날 때까지 자원을 잡아 둔다
        st = _status(job["id"])
        if st["state"] == "running" and _alive(st["pid"], st.get("pid_start")):
            pid, start = st["pid"], st.get("pid_start")
            procs[job["id"]] = (lambda pid=pid, start=start: None if _alive(pid, start) else "알 수 없음",
                                st.get("started", time.time()), job)
        elif st["state"] in ("running", "starting"):  # starting: 띄운 직후 상태를 못 쓰고 죽음 — 다시 돌리지 않는다
            _set_status(job["id"], state="lost")
            _event(f"잃음 {job['id']} {job['name']}")
    low_memory_noted = False
    while True:
        for job_id, (poll, started, job) in list(procs.items()):
            if (code := poll()) is not None:
                took = int(time.time() - started)
                # 알림을 먼저 남긴다 — 상태 저장이 실패해도 알림은 가고, 작업은 잃음으로 정리될 뿐 다시 돌지 않는다
                _event(f"끝 {job_id} {job['name']} 코드 {code} {took}초")
                _set_status(job_id, state="done", code=code, seconds=took)
                del procs[job_id]
        busy = set().union(*(_res(job) for _, _, job in procs.values()))
        waiting: set[str] = set()  # 앞에서 기다리는 작업의 자원 — 뒤 작업이 새치기하지 않게
        pending = [j for j in _jobs() if _status(j["id"])["state"] == "pending"]
        # 이번 차례에 새로 띄울 수 있는 상한 합 — 실행 중 작업이 상한까지 더 쓸 몫은 미리 뺀다
        budget = _avail_mb() - MIN_AVAIL_MB - reserved_mb() if pending else 0
        low_memory = bool(pending) and budget < _cap_mb(pending[0])
        if low_memory and not low_memory_noted:
            _event(f"메모리 부족(새로 쓸 수 있는 {budget}MB < 작업 상한 {_cap_mb(pending[0])}MB, 운영 몫 {MIN_AVAIL_MB}MB 제외)"
                   " — 새 작업 시작을 미룸")
        low_memory_noted = low_memory
        for job in pending:
            res = _res(job)
            # 메모리가 모자란 작업도 자원 대기처럼 그 자원만 잡아 둔다 — 자원이 안 겹치고 상한이 작은 뒤 작업은 돈다
            if _clashes(res, busy) or _clashes(res, waiting) or budget < _cap_mb(job):
                waiting |= res
                continue
            env_path = DIR / f"{job['id']}.env.json"
            env = json.loads(env_path.read_text()) if env_path.exists() else None
            _set_status(job["id"], state="starting")
            try:
                with (DIR / f"{job['id']}.log").open("w") as log:
                    # 받은 인자 그대로 실행한다(셸이 다시 해석하면 `time` 같은 낱말이 예약어로 바뀐다)
                    proc = subprocess.Popen(_capped(job, job.get("argv") or ["bash", "-c", job["cmd"]]), cwd=job["cwd"], env=env,
                                            stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            except OSError as e:  # 예약 뒤 작업 폴더(worktree)가 지워진 경우 — 이 작업만 실패로 넘긴다
                _set_status(job["id"], state="done", code=f"시작 실패: {e}", seconds=0)
                _event(f"끝 {job['id']} {job['name']} 코드 시작 실패 0초")
                continue
            started = time.time()
            procs[job["id"]] = (lambda proc=proc: _group_done(proc), started, job)
            try:
                _set_status(job["id"], state="running", pid=proc.pid, pid_start=_proc_start(proc.pid),
                            started=started)
            except OSError:  # 기록 못 한 작업은 추적할 수 없다 — 몰래 자원을 쓰지 않게 바로 죽이고(정리 시간 없음) 실행기도 멈춘다
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
                raise
            _event(f"시작 {job['id']} {job['name']} [{','.join(job['res'])}]")
            busy |= res
            budget -= _cap_mb(job)
        if not procs and not pending:
            # 예약 잠금을 쥔 채 다시 보고, 쥔 채로 실행기 잠금을 놓는다 — 그사이 들어온 예약은 놓치지 않고,
            # 그 뒤 예약은 add가 띄운 새 실행기가 받는다
            with (DIR / "jobs.lock").open("w") as jobs_lock:
                fcntl.flock(jobs_lock, fcntl.LOCK_EX)
                if not any(_status(j["id"])["state"] == "pending" for j in _jobs()):
                    _event("큐 비었음")
                    lock.close()
                    return
            continue
        time.sleep(TICK)


def status() -> None:
    jobs = _jobs()
    # 재부팅·디스크 부족으로 실행기가 멈췄으면 조회할 때 다시 띄운다 — 죽은 "실행 중"은 실행기가 잃음으로 정리한다
    if DIR.exists() and any(_status(j["id"])["state"] in ("pending", "running", "starting") for j in jobs):
        _spawn_runner()
        time.sleep(0.5)
    for job in jobs:
        st = _status(job["id"])
        extra = f" 코드 {st['code']} {st['seconds']}초" if st["state"] == "done" else ""
        print(f"{job['id']} {st['state']:8} [{','.join(job['res'])}] {job['name']}{extra}")
    print(f"로그: {DIR}/<번호>.log · 이벤트: {EVENTS}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("--res", required=True, help="쉼표로 구분한 자원 이름(규칙 문서 참고)")
    a.add_argument("--name", default="")
    a.add_argument("command", nargs=argparse.REMAINDER)
    sub.add_parser("run")
    sub.add_parser("status")
    args = ap.parse_args()
    if args.cmd == "add":
        cmd = args.command[1:] if args.command[:1] == ["--"] else args.command
        res = [r.strip() for r in args.res.split(",") if r.strip()]
        if not cmd or not res:
            ap.error("자원(--res)과 돌릴 명령(-- 뒤)이 필요하다")
        print(add(res, args.name, cmd))
    elif args.cmd == "run":
        run()
    else:
        status()


if __name__ == "__main__":
    main()
