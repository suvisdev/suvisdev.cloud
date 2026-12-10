"""실행: python3 -m unittest discover -s .claude/scripts -p 'test_exp_queue.py'"""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "exp_queue.py"


def _start(pid):
    return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19]


class QueueTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        # 상한·여유는 작게 고정 — 노트북의 그때 남은 메모리에 따라 테스트가 멈추지 않게
        self.env = {**os.environ, "EXP_QUEUE_DIR": str(self.dir), "EXP_QUEUE_TICK": "0.1",
                    "EXP_QUEUE_MEMORY_MAX": "1G", "EXP_QUEUE_MIN_AVAIL_MB": "0",
                    "MEM_GUARD_SCOPES": str(self.dir / "scopes"), "MEM_GUARD_CONTAINERS": str(self.dir / "containers")}

    def add(self, res, name, seconds):
        # 시작·끝 시각을 파일에 남기는 작업
        cmd = f"date +%s.%N > {self.dir}/{name}.start; sleep {seconds}; date +%s.%N > {self.dir}/{name}.end"
        subprocess.run([sys.executable, SCRIPT, "add", "--res", res, "--name", name, "--", "bash", "-c", cmd],
                       env=self.env, check=True, capture_output=True)

    def wait_empty(self):
        for _ in range(200):
            events = self.dir / "events.log"
            if events.exists() and "큐 비었음" in events.read_text():
                return
            time.sleep(0.1)
        self.fail("큐가 끝나지 않았다")

    def span(self, name):
        return float((self.dir / f"{name}.start").read_text()), float((self.dir / f"{name}.end").read_text())

    def test_same_resource_runs_one_after_another(self):
        self.add("gpu", "a", 0.5)
        self.add("gpu", "b", 0.1)
        self.wait_empty()
        self.assertGreaterEqual(self.span("b")[0], self.span("a")[1])

    def test_different_resources_run_together(self):
        self.add("gpu", "a", 0.8)
        self.add("ollama-cpu", "b", 0.1)
        self.wait_empty()
        self.assertLess(self.span("b")[0], self.span("a")[1])

    def test_later_job_does_not_jump_a_waiting_one(self):
        # a(gpu) 실행 중, b(gpu+ollama)는 gpu를 기다림 → c(ollama)는 b보다 먼저 시작하지 않는다
        self.add("gpu", "a", 0.6)
        self.add("gpu,ollama-cpu", "b", 0.1)
        self.add("ollama-cpu", "c", 0.1)
        self.wait_empty()
        self.assertGreaterEqual(self.span("c")[0], self.span("b")[0])

    def test_all_is_exclusive_and_exit_code_is_kept(self):
        self.add("gpu", "a", 0.4)
        self.add("all", "b", 0.1)
        subprocess.run([sys.executable, SCRIPT, "add", "--res", "net", "--name", "fail", "--", "false"],
                       env=self.env, check=True, capture_output=True)
        self.wait_empty()
        self.assertGreaterEqual(self.span("b")[0], self.span("a")[1])
        out = subprocess.run([sys.executable, SCRIPT, "status"], env=self.env, text=True,
                             capture_output=True, check=True).stdout
        self.assertIn("코드 1", out)

    def test_ollama_cpu_and_cpu_do_not_overlap(self):
        self.add("ollama-cpu", "a", 0.5)
        self.add("cpu", "b", 0.1)
        self.wait_empty()
        self.assertGreaterEqual(self.span("b")[0], self.span("a")[1])

    def test_job_runs_with_environment_of_the_shell_that_queued_it(self):
        env = {**self.env, "QUEUE_TEST_MARK": "예약한 셸"}
        subprocess.run([sys.executable, SCRIPT, "add", "--res", "cpu", "--name", "env", "--", "bash", "-c",
                        f"echo $QUEUE_TEST_MARK > {self.dir}/env.out"], env=env, check=True, capture_output=True)
        self.wait_empty()
        self.assertEqual((self.dir / "env.out").read_text().strip(), "예약한 셸")

    def test_missing_work_dir_fails_only_that_job(self):
        gone = self.dir / "gone"
        gone.mkdir()
        subprocess.run([sys.executable, SCRIPT, "add", "--res", "gpu", "--name", "gone", "--", "true"],
                       env=self.env, cwd=gone, check=True, capture_output=True)
        gone.rmdir()  # 실행기가 집기 전에 폴더가 사라질 수도, 이미 끝났을 수도 있다 — 다음 작업이 돌기만 하면 된다
        self.add("gpu", "after", 0.1)
        self.wait_empty()
        self.assertTrue((self.dir / "after.end").exists())

    def test_job_left_by_dead_runner_still_holds_its_resource(self):
        # 죽은 실행기가 남긴 작업 — 이 테스트의 자식이면 끝나도 좀비로 남으니 손자로 띄운다
        pid = int(subprocess.run(["bash", "-c", f"(sleep 0.8; date +%s.%N > {self.dir}/orphan.end) >/dev/null 2>&1 & echo $!"],
                                 capture_output=True, text=True, check=True).stdout)
        (self.dir / "jobs.jsonl").write_text(json.dumps(
            {"id": "001", "name": "orphan", "res": ["gpu"], "cmd": "true", "cwd": str(self.dir)}) + "\n")
        (self.dir / "001.status").write_text(json.dumps({"state": "running", "pid": pid, "pid_start": _start(pid)}))
        self.add("gpu", "b", 0.1)
        self.wait_empty()
        self.assertGreaterEqual(self.span("b")[0], float((self.dir / "orphan.end").read_text()))

    def test_reused_pid_does_not_hold_the_resource(self):
        # 재부팅 뒤 같은 PID를 다른 프로세스가 받은 경우 — 시작 시각이 달라 잃은 작업으로 본다
        (self.dir / "jobs.jsonl").write_text(json.dumps(
            {"id": "001", "name": "old", "res": ["gpu"], "cmd": "true", "cwd": str(self.dir)}) + "\n")
        (self.dir / "001.status").write_text(json.dumps({"state": "running", "pid": os.getpid(), "pid_start": "0"}))
        self.add("gpu", "b", 0.1)
        self.wait_empty()
        self.assertTrue((self.dir / "b.end").exists())
        self.assertIn("lost", subprocess.run([sys.executable, SCRIPT, "status"], env=self.env, text=True,
                                             capture_output=True, check=True).stdout)

    def test_job_queued_after_a_torn_line_still_runs(self):
        self.dir.mkdir(exist_ok=True)
        # 디스크가 차서 한글 이름 바이트 중간에서 끊긴 예약
        (self.dir / "jobs.jsonl").write_bytes('{"id": "001", "name": "한'.encode()[:-1])
        self.add("gpu", "c", 0.5)  # 끊긴 조각 뒤에 접수된 예약(b를 넣을 때까지 돌게 길게)
        # 본문은 다 썼지만 끝 줄바꿈을 못 쓴 예약(add는 실패로 끝남) — 실행하면 안 된다
        with (self.dir / "jobs.jsonl").open("a") as f:
            f.write(json.dumps({"id": "009", "name": "x", "res": ["cpu"], "cmd": f"touch {self.dir}/never",
                                "cwd": str(self.dir)}))
        self.add("gpu", "b", 0.1)
        self.wait_empty()
        self.assertTrue((self.dir / "c.end").exists())
        self.assertTrue((self.dir / "b.end").exists())
        self.assertFalse((self.dir / "never").exists())

    def test_name_with_unicode_line_separator_still_runs(self):
        self.add("gpu", "a\u2028b", 0.1)
        self.wait_empty()
        self.assertTrue((self.dir / "a\u2028b.end").exists())

    def test_status_resumes_queue_left_by_a_stopped_runner(self):
        # 재부팅 뒤: 예약은 남았는데 실행기가 없다
        (self.dir / "jobs.jsonl").write_text(json.dumps(
            {"id": "001", "name": "left", "res": ["gpu"], "cwd": str(self.dir),
             "cmd": f"touch {self.dir}/left.done"}) + "\n")
        subprocess.run([sys.executable, SCRIPT, "status"], env=self.env, check=True, capture_output=True)
        self.wait_empty()
        self.assertTrue((self.dir / "left.done").exists())

    def test_resource_held_until_children_of_the_job_finish(self):
        # 작업 셸은 바로 끝나도 뒤에 남긴 자식이 돌면 자원은 아직 쓰는 중이다
        cmd = f"(sleep 0.6; date +%s.%N > {self.dir}/child.end) >/dev/null 2>&1 &"
        subprocess.run([sys.executable, SCRIPT, "add", "--res", "gpu", "--name", "parent", "--", "bash", "-c", cmd],
                       env=self.env, check=True, capture_output=True)
        self.add("gpu", "b", 0.1)
        self.wait_empty()
        self.assertGreaterEqual(self.span("b")[0], float((self.dir / "child.end").read_text()))

    def test_queue_dir_is_private(self):
        self.add("gpu", "a", 0.1)
        self.wait_empty()
        self.assertEqual(self.dir.stat().st_mode & 0o077, 0)

    def test_children_left_by_dead_runner_still_hold_the_resource(self):
        # 작업 셸은 끝났고 그 자식만 남은 채 실행기가 죽은 경우
        leader = subprocess.Popen(["bash", "-c", f"(sleep 0.8; date +%s.%N > {self.dir}/kid.end) >/dev/null 2>&1 &"],
                                  start_new_session=True)
        start = _start(leader.pid)
        leader.wait()
        (self.dir / "jobs.jsonl").write_text(json.dumps(
            {"id": "001", "name": "orphan", "res": ["gpu"], "cmd": "true", "cwd": str(self.dir)}) + "\n")
        (self.dir / "001.status").write_text(json.dumps({"state": "running", "pid": leader.pid, "pid_start": start}))
        self.add("gpu", "b", 0.1)
        self.wait_empty()
        self.assertGreaterEqual(self.span("b")[0], float((self.dir / "kid.end").read_text()))

    def test_arguments_run_as_given_without_shell_reinterpretation(self):
        # `time`은 셸 예약어이기도 하다 — 예약한 인자 그대로 실행 파일 time이 돌아야 한다
        subprocess.run([sys.executable, SCRIPT, "add", "--res", "cpu", "--name", "argv", "--",
                        "time", "-o", f"{self.dir}/time.out", "true"],
                       env=self.env, check=True, capture_output=True)
        self.wait_empty()
        self.assertIn("코드 0", subprocess.run([sys.executable, SCRIPT, "status"], env=self.env, text=True,
                                             capture_output=True, check=True).stdout)

    def test_job_runs_inside_memory_cap_with_dollar_kept(self):
        # 상한을 넘는 작업만 죽고, 인자의 `$`는 systemd 가 바꾸지 않는다
        env = {**self.env, "EXP_QUEUE_MEMORY_MAX": "300M"}
        probe = f"cat /sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)/memory.max > {self.dir}/max; echo '$HOME' > {self.dir}/arg"
        subprocess.run([sys.executable, SCRIPT, "add", "--res", "cpu", "--name", "cap", "--", "bash", "-c", probe],
                       env=env, check=True, capture_output=True)
        subprocess.run([sys.executable, SCRIPT, "add", "--res", "gpu", "--name", "big", "--",
                        sys.executable, "-c", "b = bytearray(600 * 1024 * 1024)"], env=env, check=True, capture_output=True)
        self.wait_empty()
        self.assertEqual((self.dir / "max").read_text().strip(), str(300 * 1024 * 1024))
        self.assertEqual((self.dir / "arg").read_text().strip(), "$HOME")
        out = subprocess.run([sys.executable, SCRIPT, "status"], env=self.env, text=True, capture_output=True, check=True).stdout
        self.assertRegex(out, r"big 코드 (-9|137)")

    def test_running_job_reserves_its_unused_cap(self):
        # 남은 1.5GB, 작업 상한 1GB — 자원이 달라도 첫 작업이 상한까지 쓸 몫을 남겨 두느라 둘째는 끝난 뒤에 시작
        (self.dir / "meminfo").write_text(f"MemAvailable: {1536 * 1024} kB\n")
        self.env["EXP_QUEUE_MEMINFO"] = str(self.dir / "meminfo")
        self.env.pop("MEM_GUARD_SCOPES")  # 실제 큐 작업의 systemd 스코프를 읽어야 한다
        self.add("gpu", "a", 0.6)
        self.add("ollama-cpu", "b", 0.1)
        self.wait_empty()
        self.assertGreaterEqual(self.span("b")[0], self.span("a")[1])

    def test_memory_cap_is_taken_from_the_reservation(self):
        # 실행기가 떠 있는 동안 다른 상한으로 예약해도 그 작업은 예약한 상한으로 돈다
        self.add("gpu", "a", 0.6)
        env = {**self.env, "EXP_QUEUE_MEMORY_MAX": "700M"}
        probe = f"cat /sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)/memory.max > {self.dir}/max"
        subprocess.run([sys.executable, SCRIPT, "add", "--res", "cpu", "--name", "own", "--", "bash", "-c", probe],
                       env=env, check=True, capture_output=True)
        self.wait_empty()
        self.assertEqual((self.dir / "max").read_text().strip(), str(700 * 1024 * 1024))

    def test_running_container_holds_queue_jobs(self):
        # 다른 곳에서 띄운 3GB 상한 컨테이너(아직 거의 안 씀) — 남은 3.5GB 중 그 몫을 빼면 1GB 작업도 못 띄운다
        box = self.dir / "containers" / "docker-abc.scope"
        box.mkdir(parents=True)
        (box / "memory.max").write_text(str(3 * 1024 ** 3))
        (box / "memory.stat").write_text("anon 0\n")
        (self.dir / "meminfo").write_text(f"MemAvailable: {3584 * 1024} kB\n")
        self.env["EXP_QUEUE_MEMINFO"] = str(self.dir / "meminfo")
        subprocess.run([sys.executable, SCRIPT, "add", "--res", "cpu", "--name", "held", "--", "touch", f"{self.dir}/ran"],
                       env=self.env, check=True, capture_output=True)
        for _ in range(50):
            if "메모리 부족" in ((self.dir / "events.log").read_text() if (self.dir / "events.log").exists() else ""):
                break
            time.sleep(0.1)
        self.assertFalse((self.dir / "ran").exists())
        box.joinpath("memory.max").write_text("max")  # 컨테이너가 끝남 → 이어서 돈다
        self.wait_empty()
        self.assertTrue((self.dir / "ran").exists())

    def test_job_waiting_for_memory_does_not_block_other_resources(self):
        # 남은 3GB: a(gpu) 실행 중, 4GB 상한 b(net)는 메모리를 기다리고, 그 뒤 200MB 상한 c(cpu)는 b를 기다리지 않고 돈다
        (self.dir / "meminfo").write_text(f"MemAvailable: {3072 * 1024} kB\n")
        self.env["EXP_QUEUE_MEMINFO"] = str(self.dir / "meminfo")
        self.add("gpu", "a", 0.8)
        env2 = {**self.env, "EXP_QUEUE_MEMORY_MAX": "4G"}
        cmd = f"date +%s.%N > {self.dir}/b.start; date +%s.%N > {self.dir}/b.end"
        subprocess.run([sys.executable, SCRIPT, "add", "--res", "net", "--name", "b", "--", "bash", "-c", cmd],
                       env=env2, check=True, capture_output=True)
        env3 = {**self.env, "EXP_QUEUE_MEMORY_MAX": "200M"}
        cmd = f"date +%s.%N > {self.dir}/c.start; date +%s.%N > {self.dir}/c.end"
        subprocess.run([sys.executable, SCRIPT, "add", "--res", "cpu", "--name", "c", "--", "bash", "-c", cmd],
                       env=env3, check=True, capture_output=True)
        for _ in range(50):
            if (self.dir / "c.end").exists():
                break
            time.sleep(0.1)
        self.assertTrue((self.dir / "c.end").exists())
        self.assertFalse((self.dir / "b.start").exists())
        (self.dir / "meminfo").write_text(f"MemAvailable: {8192 * 1024} kB\n")  # 메모리가 생기면 b도 돈다
        self.wait_empty()
        self.assertTrue((self.dir / "b.end").exists())

    def test_low_memory_holds_new_jobs(self):
        env = {**self.env, "EXP_QUEUE_MIN_AVAIL_MB": "99999999"}
        subprocess.run([sys.executable, SCRIPT, "add", "--res", "cpu", "--name", "held", "--", "touch", f"{self.dir}/ran"],
                       env=env, check=True, capture_output=True)
        for _ in range(50):
            if "메모리 부족" in ((self.dir / "events.log").read_text() if (self.dir / "events.log").exists() else ""):
                break
            time.sleep(0.1)
        time.sleep(0.5)
        self.assertFalse((self.dir / "ran").exists())
        self.assertIn("메모리 부족", (self.dir / "events.log").read_text())
        # 이 테스트 큐 폴더를 쓰는 실행기만 끈다(진짜 큐 실행기는 건드리지 않는다)
        for proc in Path("/proc").glob("[0-9]*"):
            try:
                if f"EXP_QUEUE_DIR={self.dir}".encode() in (proc / "environ").read_bytes().split(b"\0"):
                    os.kill(int(proc.name), 9)
            except OSError:
                pass


if __name__ == "__main__":
    unittest.main()
