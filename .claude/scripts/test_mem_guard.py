"""실행: python3 -m unittest discover -s .claude/scripts -p 'test_mem_guard.py'"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "mem_guard.py"


class MemGuardTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def run_hook(self, command, avail_mb=8000, full10=0.0, tool="Bash"):
        (self.dir / "meminfo").write_text(f"MemTotal: 16000000 kB\nMemAvailable: {avail_mb * 1024} kB\n")
        (self.dir / "pressure").write_text(f"some avg10=0.00 avg60=0.00 avg300=0.00 total=1\n"
                                           f"full avg10={full10:.2f} avg60=0.00 avg300=0.00 total=1\n")
        env = {**os.environ, "MEM_GUARD_MEMINFO": str(self.dir / "meminfo"),
               "MEM_GUARD_PRESSURE": str(self.dir / "pressure"), "MEM_GUARD_SCOPES": str(self.dir / "scopes"),
               "MEM_GUARD_CONTAINERS": str(self.dir / "containers")}
        out = subprocess.run([sys.executable, SCRIPT], input=json.dumps({"tool_name": tool, "tool_input": {"command": command}}),
                             env=env, capture_output=True, text=True, check=True).stdout
        return json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"] if out.strip() else None

    def test_plain_command_passes(self):
        self.assertIsNone(self.run_hook("git status"))

    def test_low_memory_blocks_and_says_stop(self):
        reason = self.run_hook("git status", avail_mb=1500)
        self.assertIn("멈추세요", reason)

    def test_high_pressure_blocks(self):
        self.assertIsNotNone(self.run_hook("ls", full10=25.0))

    def test_rescue_commands_pass_when_memory_low(self):
        for cmd in ["free -h", "ps -eo pid,cmd", "kill 1234", "pkill -f next", "nvidia-smi",
                    "python3 .claude/scripts/exp_queue.py status",
                    "docker ps", "docker stop abc123"]:
            self.assertIsNone(self.run_hook(cmd, avail_mb=500), cmd)

    def test_heavy_without_cap_blocks(self):
        for cmd in ["cd suvis && pnpm build", "pnpm run build", "pnpm --dir suvis build", "pytest -m 'not gpu'",
                    "docker run --rm img pytest", "google-chrome --headless --screenshot", "uvicorn main:app"]:
            self.assertIsNotNone(self.run_hook(cmd), cmd)

    def test_heavy_with_cap_passes(self):
        for cmd in ["systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 pnpm build",
                    "docker run --rm --memory=3g --memory-swap=3g img pytest", "docker run --rm -m 3g --memory-swap 3g -e A=1 img pytest"]:
            self.assertIsNone(self.run_hook(cmd), cmd)

    def test_chained_heavy_command_not_rescued(self):
        self.assertIsNotNone(self.run_hook("free -h && pnpm build", avail_mb=500))
        self.assertIsNotNone(self.run_hook("ps aux; git status", avail_mb=500))
        self.assertIsNotNone(self.run_hook("kill $(pnpm build)", avail_mb=500))
        self.assertIsNone(self.run_hook("ps aux | grep next | head", avail_mb=500))

    def test_image_build_needs_plenty_of_memory(self):
        for cmd in ["./k8s/deploy.sh --external-db --build", "docker build -t x .",
                    "systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 docker build -t x ."]:
            self.assertIn("도커 데몬", self.run_hook(cmd, avail_mb=4000), cmd)
            self.assertIsNone(self.run_hook(cmd, avail_mb=8000), cmd)

    def test_cap_must_wrap_each_command(self):
        self.assertIsNotNone(self.run_hook("systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 pnpm type-check && pnpm build"))
        self.assertIsNotNone(self.run_hook("docker run --rm suvisdev-app:latest python -m pytest"))
        self.assertIsNotNone(self.run_hook("echo $(pnpm build)"))
        self.assertIsNotNone(self.run_hook("bash -c 'cd suvis && pnpm build'"))
        self.assertIsNotNone(self.run_hook("npx next build"))
        self.assertIsNotNone(self.run_hook("# 프론트 빌드\ncd suvis && pnpm build"))
        self.assertIsNotNone(self.run_hook("systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 docker run --rm img pytest"))
        self.assertIsNotNone(self.run_hook("docker run --rm img sh -c 'pytest -q'"))
        self.assertIsNotNone(self.run_hook("docker run --rm suvisdev-app:latest"))
        self.assertIsNotNone(self.run_hook("bash -lc 'cd suvis && pnpm build'"))
        self.assertIsNotNone(self.run_hook("systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 bash -c 'cd suvis && docker build .'",
                                           avail_mb=4000))
        self.assertIsNone(self.run_hook("systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 bash -c 'cd suvis && pnpm build'"))
        self.assertIsNotNone(self.run_hook("docker \\\n  build .", avail_mb=4000))
        self.assertIsNone(self.run_hook("docker run --rm \\\n  --memory=3g --memory-swap=3g img pytest"))
        self.assertIsNotNone(self.run_hook("FOO=1 bash -c 'pnpm build'"))
        self.assertIsNotNone(self.run_hook("env bash -lc 'cd suvis && pnpm build'"))
        self.assertIsNotNone(self.run_hook("docker run --rm --platform linux/amd64 img pytest"))
        self.assertIsNotNone(self.run_hook("if cd suvis; then pnpm build; fi"))
        self.assertIsNotNone(self.run_hook("cd suvis && pnpm exec tsc --noEmit"))
        self.assertIsNotNone(self.run_hook("bash k8s/deploy.sh --external-db --build", avail_mb=4000))
        self.assertIsNotNone(self.run_hook("docker run --rm --memory-swap=1g img ls"))
        self.assertIsNotNone(self.run_hook("docker run --rm img python app.py --memory=3g --memory-swap=3g"))
        self.assertIsNotNone(self.run_hook("systemd-run --user --scope pnpm build"))
        self.assertIsNotNone(self.run_hook("systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 pnpm build", avail_mb=2300))
        self.assertIsNotNone(self.run_hook("docker run --rm --memory=3g --memory-swap=3g img pytest", avail_mb=2300))
        self.assertIsNotNone(self.run_hook("uv run --project suvisdev pytest"))
        both = ("systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 pnpm build & "
                "systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 pytest & wait")
        self.assertIsNotNone(self.run_hook(both, avail_mb=5500))
        self.assertIsNone(self.run_hook(both, avail_mb=9000))
        self.assertIsNotNone(self.run_hook("docker image build -t x .", avail_mb=5500))
        self.assertIsNotNone(self.run_hook("(cd suvis && git status); pnpm build"))
        self.assertIsNotNone(self.run_hook("corepack pnpm dev"))
        self.assertIsNotNone(self.run_hook("sudo -n docker build .", avail_mb=4000))
        self.assertIsNotNone(self.run_hook("docker container run --rm img python -m pytest"))
        self.assertIsNotNone(self.run_hook("nice -n 10 pnpm build"))
        self.assertIsNotNone(self.run_hook("uvx pytest"))
        self.assertIsNotNone(self.run_hook("cd suvis && time -p pnpm build"))
        inner_bg = ("bash -c 'systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 pnpm dev & "
                    "systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 pytest; wait'")
        self.assertIsNotNone(self.run_hook(inner_bg, avail_mb=7500))
        seq = ("systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 pnpm lint && "
               "systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 pnpm type-check")
        self.assertIsNone(self.run_hook(seq, avail_mb=5500))
        self.assertIsNotNone(self.run_hook(seq.replace("&&", "&"), avail_mb=5500))
        self.assertIsNone(self.run_hook("systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 bash -c 'pnpm lint && pnpm type-check'",
                                        avail_mb=5500))
        self.assertIsNotNone(self.run_hook("git commit -m \"x <<EOF\"\npnpm build\nEOF"))
        self.assertIsNotNone(self.run_hook("cat <<EOF\n$(pnpm build)\nEOF"))

    def test_words_in_arguments_are_not_commands(self):
        for cmd in ['git log --oneline --grep=pytest', 'git commit -m "fix: next build"', "grep -rn pytest suvisdev",
                    'gh pr create --title "pnpm build 고침"', "git commit -m 'fix: `pnpm build` 메모리'",
                    "docker run --rm --memory=3g --memory-swap=3g img sh -c 'pytest -q'", "git status # 변경 확인; pnpm build",
                    "git commit -m '첫 줄\n# 둘째 줄 pnpm build'",
                    "git commit -F - <<'EOF'\nfix: $(pnpm build) 예시\n`pnpm build`\nEOF\ngit status"]:
            self.assertIsNone(self.run_hook(cmd), cmd)

    def test_running_capped_scopes_reserve_their_room(self):
        # 다른 호출에서 띄운 3GB 상한 작업(아직 0.5GB만 씀)이 있으면 그 나머지 2.5GB는 이미 예약된 것으로 본다
        scope = self.dir / "scopes" / "run-p1-i2.scope"
        scope.mkdir(parents=True)
        (scope / "memory.max").write_text(str(3 * 1024 ** 3))
        (scope / "memory.stat").write_text(f"anon {512 * 1024 ** 2}\nfile 0\n")
        test = "systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 pytest"
        self.assertIsNotNone(self.run_hook(test, avail_mb=5500))
        self.assertIsNone(self.run_hook(test, avail_mb=8000))
        self.assertIsNotNone(self.run_hook("docker build -t x .", avail_mb=6500))
        self.assertIsNone(self.run_hook("git status", avail_mb=4000))  # 예약 때문에 여유가 음수여도 가벼운 명령은 된다

    def test_running_container_reserves_its_room(self):
        box = self.dir / "containers" / "docker-abc.scope"
        box.mkdir(parents=True)
        (box / "memory.max").write_text(str(3 * 1024 ** 3))
        (box / "memory.stat").write_text("anon 0\n")
        self.assertIsNotNone(self.run_hook("systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 pytest", avail_mb=5500))

    def test_background_scope_and_detached_container_stay_running(self):
        bg = "systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 bash -c 'cd suvis && pnpm dev; echo stopped' & "
        self.assertIsNotNone(self.run_hook(bg + "systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 pytest", avail_mb=7500))
        detached = "docker run -d --memory=3g --memory-swap=3g img uvicorn app:app && docker run --rm --memory=3g --memory-swap=3g img pytest"
        self.assertIsNotNone(self.run_hook(detached, avail_mb=7500))
        self.assertIsNotNone(self.run_hook(detached.replace("-d ", "-dit "), avail_mb=7500))
        self.assertIsNotNone(self.run_hook(">build.log pnpm build"))
        self.assertIsNotNone(self.run_hook("2> err.log pnpm build"))
        self.assertIsNotNone(self.run_hook("npx playwright screenshot http://localhost:3000 a.png"))
        sub_bg = ("(cd suvis && systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 pnpm dev) & "
                  "systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 pytest")
        self.assertIsNotNone(self.run_hook(sub_bg, avail_mb=7500))
        self.assertIsNotNone(self.run_hook("docker run --rm --memory=3g img pytest"))  # 스왑을 안 막음
        self.assertIsNotNone(self.run_hook("systemd-run --user --scope -p MemoryMax=3G pytest"))  # 스왑을 안 막음
        self.assertIsNotNone(self.run_hook("systemd-run --user -p MemoryMax=3G -p MemorySwapMax=0 pytest"))  # 바로 반환
        self.assertIsNotNone(self.run_hook("python3 suvisdev/main.py"))
        self.assertIsNotNone(self.run_hook("/usr/bin/docker run --rm img python -m pytest"))
        self.assertIsNotNone(self.run_hook("python -u -m pytest"))
        q = "python3 .claude/scripts/exp_queue.py add --res cpu -- "
        self.assertIsNotNone(self.run_hook(q + "docker run --rm img python -m pytest"))
        self.assertIsNotNone(self.run_hook(q + "bash -c 'docker build .'"))
        self.assertIsNotNone(self.run_hook(q + "docker run --rm --memory=3g --memory-swap=3g img python -m pytest"))
        self.assertIsNotNone(self.run_hook("node ~/.cache/node/corepack/pnpm/9.0.0/bin/pnpm.cjs type-check"))
        self.assertIsNotNone(self.run_hook("node node_modules/.bin/next build"))
        self.assertIsNone(self.run_hook("node scripts/check.js"))
        self.assertIsNone(self.run_hook(q + "uv run python scripts/eval_movie_retrieval.py"))
        self.assertIsNotNone(self.run_hook("/usr/bin/docker build .", avail_mb=4000))
        detach_eq = ("docker run --detach=true --memory=3g --memory-swap=3g img uvicorn a:b && "
                     "docker run --rm --memory=3g --memory-swap=3g img pytest")
        self.assertIsNotNone(self.run_hook(detach_eq, avail_mb=6000))
        self.assertIsNotNone(self.run_hook("systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 python3 scripts/eval.py", avail_mb=7500))

    def test_other_tools_ignored(self):
        self.assertIsNone(self.run_hook("pnpm build", avail_mb=100, tool="Edit"))


if __name__ == "__main__":
    unittest.main()
