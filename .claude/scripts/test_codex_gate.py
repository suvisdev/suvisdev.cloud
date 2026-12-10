"""실행: python3 -m unittest discover -s .claude/scripts -p 'test_codex_gate.py'
진짜 git 저장소에 진짜 git 훅과 가짜 codex·gh를 붙여 관문 동작을 본다."""
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
GATE = SCRIPTS / "codex_gate.py"
GITHOOKS = SCRIPTS.parent / "githooks"

FAKE_CODEX = """#!/bin/sh
[ -n "$FAKE_CODEX_FAIL" ] && exit 3
for last; do :; done
[ -n "$FAKE_DIFF_LOG" ] && cat "$(echo "$last" | grep -o '/[^ ]*change.diff')" >> "$FAKE_DIFF_LOG"
while [ $# -gt 0 ]; do [ "$1" = -o ] && out=$2; shift; done
printf '{"verdict":"%s","findings":%s}' "${FAKE_VERDICT:-OK}" "${FAKE_FINDINGS:-[]}" > "$out"
"""
FAKE_GH = """#!/bin/sh
case "$2" in
  view)
    echo "$3" >> "$FAKE_GH_LOG"
    printf '{"number":7,"headRefOid":"%s"}' "$(git rev-parse HEAD)" ;;
  checks)
    if [ -n "$FAKE_NO_CHECKS" ]; then echo 'no checks reported' >&2; exit 1; fi
    if [ -n "$FAKE_CHECKS_DOWN" ]; then echo 'network down' >&2; exit 1; fi
    printf '[{"name":"backend","workflow":"%s","bucket":"%s"}]' "${FAKE_WORKFLOW:-backend-ci}" "${FAKE_BUCKET:-pass}" ;;
esac
"""


class GateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.repo = self.root / "repo"
        self.bin = self.root / "bin"
        self.bin.mkdir()
        for name, body in (("codex", FAKE_CODEX), ("gh", FAKE_GH)):
            path = self.bin / name
            path.write_text(body)
            path.chmod(path.stat().st_mode | stat.S_IEXEC)
        self.env = {**os.environ, "PATH": f"{self.bin}:{os.environ['PATH']}", "TMPDIR": str(self.root),
                    "FAKE_GH_LOG": str(self.root / "gh.log"), "CLAUDECODE": "1"}
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", self.root / "origin.git"], check=True)
        subprocess.run(["git", "clone", "-q", self.root / "origin.git", self.repo], check=True, capture_output=True)
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "t")
        self.git("checkout", "-q", "-b", "main")
        self.write("payment/a.py", "1\n")
        self.git("add", ".")
        self.git("commit", "-qm", "init")
        self.git("push", "-q", "origin", "main")
        self.git("checkout", "-q", "-b", "feat")
        scripts = self.repo / ".claude/scripts"
        scripts.mkdir(parents=True)
        shutil.copy(GATE, scripts)
        shutil.copytree(GITHOOKS, self.repo / ".claude/githooks")
        (self.repo / ".git/info/exclude").write_text(".claude/\n")
        self.git("config", "core.hooksPath", ".claude/githooks")

    def git(self, *args, env=None):
        return subprocess.run(["git", *args], cwd=self.repo, check=True, text=True, capture_output=True,
                              env={**self.env, **(env or {})}).stdout

    def try_git(self, *args, **env):
        return subprocess.run(["git", *args], cwd=self.repo, text=True, capture_output=True,
                              env={**self.env, **env})

    def write(self, name, text):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def review(self, **env):
        return subprocess.run([sys.executable, str(GATE), "review"], cwd=self.repo, text=True, capture_output=True,
                              env={**self.env, **env}).returncode

    def hook(self, env=None, **event):
        event = {"session_id": "s", "cwd": str(self.repo), **event}
        result = subprocess.run([sys.executable, str(GATE)], input=json.dumps(event), text=True, capture_output=True,
                                env={**self.env, **(env or {})}, check=True)
        return json.loads(result.stdout) if result.stdout else None

    def bash(self, command, **env):
        output = self.hook(env, hook_event_name="PreToolUse", tool_name="Bash", tool_input={"command": command})
        return output["hookSpecificOutput"]["permissionDecisionReason"] if output else None

    def stage_change(self, text="2\n", name="payment/a.py"):
        self.write(name, text)
        self.git("add", ".")

    def test_commit_blocked_until_codex_ok(self):
        self.stage_change()
        self.assertEqual(self.try_git("commit", "-qm", "x").returncode, 1)
        self.assertEqual(self.review(), 0)
        self.assertEqual(self.try_git("commit", "-qm", "x").returncode, 0)

    def test_code_changed_after_approval_needs_new_review(self):
        self.stage_change()
        self.review()
        self.stage_change("3\n")
        self.assertEqual(self.try_git("commit", "-qm", "x").returncode, 1)

    def test_every_commit_form_checks_what_is_really_committed(self):
        self.stage_change()
        self.review()
        self.write("payment/a.py", "unreviewed\n")
        for args in (["commit", "-qam", "x"], ["commit", "-q", "payment/a.py", "-m", "x"], ["commit", "-q", "--only", "payment/a.py", "-m", "x"]):
            self.assertEqual(self.try_git(*args).returncode, 1, args)

    def test_codex_issues_or_failure_do_not_approve(self):
        self.stage_change()
        self.assertEqual(self.review(FAKE_VERDICT="ISSUES"), 1)
        self.assertEqual(self.review(FAKE_CODEX_FAIL="1"), 2)
        self.assertEqual(self.try_git("commit", "-qm", "x").returncode, 1)

    def test_from_round_ten_only_security_and_bug_block(self):
        def finding(kind):
            return json.dumps([{"file": "payment/a.py", "line": 1, "summary": "x", "kind": kind}])
        self.stage_change()
        for _ in range(9):  # 1~9회차는 rare도 막는다
            self.assertEqual(self.review(FAKE_VERDICT="ISSUES", FAKE_FINDINGS=finding("rare")), 1)
        for kind in ("security", "bug"):  # 10회차 이후에도 보안·버그는 막는다
            self.assertEqual(self.review(FAKE_VERDICT="ISSUES", FAKE_FINDINGS=finding(kind)), 1)
        self.assertEqual(self.review(FAKE_VERDICT="ISSUES", FAKE_FINDINGS="[]"), 1)  # 지적 없는 ISSUES도 막는다
        self.assertEqual(self.try_git("commit", "-qm", "x").returncode, 1)
        self.assertEqual(self.review(FAKE_VERDICT="ISSUES", FAKE_FINDINGS=finding("rare")), 0)
        self.assertEqual(self.try_git("commit", "-qm", "x").returncode, 0)
        self.stage_change("3\n")  # 승인되면 회차를 처음부터 다시 센다
        self.assertEqual(self.review(FAKE_VERDICT="ISSUES", FAKE_FINDINGS=finding("rare")), 1)

    def test_only_risky_paths_need_review(self):
        # 일반 코드·문서·CLAUDE.md·SPEC 은 승인 없이 커밋된다(ADR-0046)
        for name in ("app/x.py", "CLAUDE.md", "_docs/SPEC.md", "suvisdev/apps/mova/domain/y.py", "x/_docs/data.sql"):
            self.write(name, "1\n")
            self.git("add", ".")
            self.assertEqual(self.try_git("commit", "-qm", name).returncode, 0, name)
        # 위험 경로는 승인이 필요하다 — 그 안의 .md 는 빼고
        for name in ("k8s/deploy.sh", "suvisdev/alembic/versions/1.py", "suvisdev/shared/security/t.py",
                     "suvisdev/apps/mova/adapter/inbound/api/r.py", ".github/workflows/ci.yml", "suvisdev/Dockerfile",
                     "suvisdev/apps/mova/adapter/outbound/pg/movie_orm.py", "suvis/proxy.ts", "suvisdev/main.py",
                     "suvis/lib/auth-bff.ts", "suvisdev/apps/mova/dependencies/require_auth.py", "suvis/next.config.mjs"):
            self.write(name, "1\n")
            self.git("add", ".")
            self.assertEqual(self.try_git("commit", "-qm", name).returncode, 1, name)
            self.git("reset", "-q", "HEAD", "--", name)
            (self.repo / name).unlink()
        self.write("k8s/README.md", "문서\n")
        self.git("add", ".")
        self.assertEqual(self.try_git("commit", "-qm", "doc").returncode, 0)

    def test_review_sees_only_risky_diff(self):
        log = self.root / "diff.log"
        self.write("app/x.py", "일반\n")
        self.stage_change("2\n")
        self.review(FAKE_DIFF_LOG=str(log))
        self.assertIn("payment/a.py", log.read_text())
        self.assertNotIn("app/x.py", log.read_text())

    def fallback(self):
        return subprocess.run([sys.executable, str(GATE), "approve-fallback"], cwd=self.repo, text=True,
                              capture_output=True, env=self.env).returncode

    def test_fallback_approves_only_the_change_codex_did_not_answer(self):
        self.stage_change()
        self.assertEqual(self.fallback(), 1)  # Codex 를 먼저 불러 봐야 한다
        self.assertEqual(self.review(FAKE_CODEX_FAIL="1"), 2)
        self.stage_change("3\n")  # 고치면 그 변경은 Codex 에 다시
        self.assertEqual(self.fallback(), 1)
        self.assertEqual(self.review(FAKE_CODEX_FAIL="1"), 2)
        self.assertEqual(self.fallback(), 0)
        self.assertEqual(self.try_git("commit", "-qm", "x").returncode, 0)

    def test_codex_issues_are_not_fallback_material(self):
        self.stage_change()
        self.assertEqual(self.review(FAKE_VERDICT="ISSUES"), 1)
        self.assertEqual(self.fallback(), 1)
        self.assertEqual(self.review(FAKE_CODEX_FAIL="1"), 2)  # 지적을 받은 뒤 한도에 걸려도
        self.assertEqual(self.fallback(), 1)
        self.stage_change("3\n")  # 실패가 먼저고 한도가 풀려 지적을 받아도
        self.assertEqual(self.review(FAKE_CODEX_FAIL="1"), 2)
        self.assertEqual(self.review(FAKE_VERDICT="ISSUES"), 1)
        self.assertEqual(self.fallback(), 1)

    def test_docs_only_change_is_exempt_and_keeps_approval(self):
        self.stage_change("문서\n", "_docs/log.md")
        self.assertEqual(self.try_git("commit", "-qm", "docs").returncode, 0)
        self.stage_change("2\n")
        self.review()
        self.stage_change("문서 추가\n", "suvisdev/_docs/log.md")
        self.assertEqual(self.try_git("commit", "-qm", "x").returncode, 0)

    def test_user_commit_and_push_are_not_gated(self):
        self.stage_change()
        env = {**self.env}
        del env["CLAUDECODE"]
        for args in (["commit", "-qm", "x"], ["push", "-q", "origin", "HEAD:main"]):
            result = subprocess.run(["git", *args], cwd=self.repo, text=True, capture_output=True, env=env)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_legacy_pre_commit_hook_still_runs(self):
        legacy = self.repo / ".git/hooks/pre-commit"
        legacy.write_text('#!/bin/sh\necho ran > "$FAKE_GH_LOG.legacy"\n')
        legacy.chmod(0o755)
        self.stage_change("문서\n", "_docs/log.md")
        self.assertEqual(self.try_git("commit", "-qm", "x").returncode, 0)
        self.assertTrue((self.root / "gh.log.legacy").exists())

    def test_push_to_main_is_blocked_in_every_form(self):
        self.write("b.md", "x\n")
        self.git("add", ".")
        self.git("commit", "-qm", "b", "--no-verify")
        self.assertEqual(self.try_git("push", "origin", "feat:main").returncode, 1)
        self.assertEqual(self.try_git("push", "origin", "HEAD:refs/heads/main").returncode, 1)
        self.git("update-ref", "refs/heads/main", "HEAD")
        self.assertEqual(self.try_git("push", "--all", "origin").returncode, 1)
        self.assertEqual(self.try_git("push", "-q", "origin", "feat").returncode, 0)

    def test_commands_that_disable_git_hooks_are_denied(self):
        for command in ["git commit --no-verify -m x", "git commit -nm x", "git -c core.hooksPath=/dev/null commit -m x",
                        "git config core.hooksPath x", "git push --no-verify origin feat", " git commit -n -m x",
                        'bash -c "git commit --no-verify -m x"']:
            self.assertIn("훅", self.bash(command), command)

    def test_reading_hook_settings_is_allowed(self):
        for command in ["git config --get core.hooksPath", "rg hooksPath .claude", "git log --grep hooksPath",
                        'git commit -m "core.hooksPath 설정 추가"', "grep -- --no-verify README.md"]:
            self.assertIsNone(self.bash(command), command)

    def test_message_text_is_not_read_as_a_command(self):
        for command in ['git commit -m "fix --no-verify note; gh pr merge 7"', "echo 'gh pr merge 7'", "git status",
                        "python3 - <<'EOF'\ngh pr merge 7\ngit commit --no-verify\nEOF\necho done",
                        """python3 -c "print('it's')" """]:
            self.assertIsNone(self.bash(command), command)

    def committed_pr(self, name="payment/a.py", state=True):
        if state:
            self.write("_docs/STATE.md", "지금 상태\n")
        self.stage_change("2\n", name)
        self.review()
        self.git("commit", "-qm", "x")
        self.git("push", "-q", "origin", "HEAD:refs/pull/7/head")

    def pinned_merge(self, command, **env):
        head = self.git("rev-parse", "HEAD").strip()
        return self.bash(f"{command} --match-head-commit {head}", **env)

    def test_merge_must_be_pinned_to_the_checked_commit(self):
        self.committed_pr()
        self.assertIn("고정", self.bash("gh pr merge 7 --merge"))
        self.assertIn("고정", self.bash("gh pr merge 7 --merge --match-head-commit deadbeef"))
        head = self.git("rev-parse", "HEAD").strip()
        self.assertIsNone(self.bash(f"gh pr merge 7 --merge --match-head-commit={head}"))

    def test_review_records_the_snapshot_it_reviewed(self):
        self.stage_change()
        self.assertEqual(self.review(), 0)
        self.assertEqual(self.try_git("commit", "-qm", "x").returncode, 0)

    def test_merge_requires_approved_head(self):
        self.committed_pr()
        self.assertIsNone(self.pinned_merge("gh pr merge 7 --merge"))
        self.stage_change("unreviewed\n")
        self.git("commit", "-qm", "y", "--no-verify")
        self.git("push", "-q", "origin", "HEAD:refs/pull/7/head")
        self.assertIn("승인", self.bash("gh pr merge 7 --merge"))

    def test_conflict_merge_reviews_only_the_branch_change(self):
        self.committed_pr()
        user = {"CLAUDECODE": ""}
        self.git("checkout", "-q", "main", env=user)
        self.write("payment/a.py", "main\n")
        self.write("main_only.py", "x\n")
        self.git("add", ".")
        self.git("commit", "-qm", "main", env=user)
        self.git("push", "-q", "origin", "main", env=user)
        self.git("checkout", "-q", "feat")
        self.git("fetch", "-q", "origin")
        self.assertNotEqual(self.try_git("merge", "-q", "origin/main").returncode, 0)
        self.stage_change("both\n")
        self.assertEqual(self.try_git("commit", "-qm", "merge").returncode, 1)
        log = self.root / "diff.log"
        self.assertEqual(self.review(FAKE_DIFF_LOG=str(log)), 0)
        self.assertIn("payment/a.py", log.read_text())
        self.assertNotIn("main_only.py", log.read_text())
        self.assertEqual(self.try_git("commit", "-qm", "merge").returncode, 0)
        self.git("push", "-q", "origin", "HEAD:refs/pull/7/head")
        self.assertIsNone(self.pinned_merge("gh pr merge 7 --merge"))

    def test_merge_is_found_however_it_is_written(self):
        self.stage_change()
        self.git("commit", "-qm", "unreviewed", "--no-verify")
        self.git("push", "-q", "origin", "HEAD:refs/pull/7/head")
        for command in ["gh pr merge 7", "  gh pr merge 7", "A=1 gh pr merge 7", "env A=1 gh pr merge 7", 'bash -c "gh pr merge 7"',
                        f"cd {self.repo} && gh pr merge 7"]:
            self.assertIsNotNone(self.bash(command), command)

    def test_merge_option_with_quoted_operator_works(self):
        self.committed_pr()
        self.assertIsNone(self.pinned_merge('gh pr merge 7 --merge --body "검증 완료; 배포 가능 | 끝"'))

    def test_chained_merge_is_denied(self):
        self.committed_pr()
        self.assertIn("단독", self.bash("git push origin feat && gh pr merge 7"))
        self.assertIn("단독", self.bash("echo a; gh pr merge 7 && gh pr merge 8"))
        self.assertIn("단독", self.bash("gh pr merge 7 --merge && gh pr merge 8 --merge"))
        self.assertIn("단독", self.bash("gh pr merge 7 --merge; echo done"))

    def test_merge_checks_the_pr_the_command_names(self):
        self.committed_pr()
        for selector in ["https://github.com/o/r/pull/9", "other-branch"]:
            self.bash(f"gh pr merge {selector} --merge")
            self.assertEqual((self.root / "gh.log").read_text().splitlines()[-1], selector)
        self.bash('gh pr merge --subject "12 fixes" --merge')
        self.assertEqual((self.root / "gh.log").read_text().splitlines()[-1], "--json")
        self.assertIn("저장소", self.bash("gh pr merge 7 -R other/repo"))

    def test_merge_blocked_on_failed_or_pending_ci(self):
        self.committed_pr()
        self.assertIn("backend", self.bash("gh pr merge 7", FAKE_BUCKET="fail"))
        self.assertIn("backend", self.bash("gh pr merge 7", FAKE_BUCKET="pending"))

    def test_merge_allowed_when_no_checks_but_blocked_when_ci_unknown(self):
        self.committed_pr()
        self.assertIsNone(self.pinned_merge("gh pr merge 7", FAKE_NO_CHECKS="1"))
        self.assertIn("CI 상태", self.bash("gh pr merge 7", FAKE_CHECKS_DOWN="1"))

    def test_merge_blocked_when_ci_target_has_no_checks_yet(self):
        self.committed_pr("suvisdev/apps/x.py")
        self.assertIn("검사가 아직 없다", self.bash("gh pr merge 7", FAKE_NO_CHECKS="1"))

    def test_merge_waits_for_every_expected_workflow(self):
        self.write("suvis/app/x.tsx", "1\n")
        self.committed_pr("suvisdev/apps/x.py")
        self.assertIn("frontend-ci", self.bash("gh pr merge 7"))

    def test_merge_passes_when_expected_workflow_finished(self):
        self.committed_pr("suvisdev/apps/x.py")
        self.assertIsNone(self.pinned_merge("gh pr merge 7"))

    def test_markdown_under_frontend_still_expects_its_workflow(self):
        self.committed_pr("suvis/README.md")
        self.assertIn("frontend-ci", self.bash("gh pr merge 7"))

    def test_paths_outside_ci_filter_need_no_checks(self):
        self.committed_pr("suvisdev/README.md")
        self.assertIsNone(self.pinned_merge("gh pr merge 7", FAKE_NO_CHECKS="1"))

    def test_workflow_outside_ci_filter_needs_no_checks(self):
        self.committed_pr(".github/workflows/gildle-data-sync.yml")
        self.assertIsNone(self.pinned_merge("gh pr merge 7", FAKE_NO_CHECKS="1"))

    def test_workflow_inside_ci_filter_needs_checks(self):
        self.committed_pr(".github/workflows/backend-ci.yml")
        self.assertIn("검사가 아직 없다", self.bash("gh pr merge 7", FAKE_NO_CHECKS="1"))

    def test_merge_held_for_migration_until_user_confirms(self):
        self.committed_pr("suvisdev/alembic/versions/001_x.py")
        self.assertIn("선행 작업", self.bash("gh pr merge 7"))
        subprocess.run([sys.executable, str(GATE), "confirm-prereq", "7"], cwd=self.repo, env=self.env, check=True)
        self.assertIsNone(self.pinned_merge("gh pr merge 7"))

    def test_code_pr_must_update_state_file(self):
        self.committed_pr(state=False)
        self.assertIn("STATE.md", self.pinned_merge("gh pr merge 7"))
        self.write("_docs/STATE.md", "지금 상태\n")
        self.git("add", ".")
        self.git("add", "-A")
        self.review()
        self.git("commit", "-qm", "state")
        self.git("push", "-q", "origin", "HEAD:refs/pull/7/head")
        self.assertIsNone(self.pinned_merge("gh pr merge 7"))

    def test_docs_only_pr_needs_no_state_update(self):
        self.write("_docs/note.md", "x\n")
        self.git("add", ".")
        self.git("commit", "-qm", "docs")
        self.git("push", "-q", "origin", "HEAD:refs/pull/7/head")
        self.assertIsNone(self.pinned_merge("gh pr merge 7"))

    def test_kumoniji_only_accepts_deletion(self):
        # 비공개 저장소로 옮긴 뒤(ADR-0030) 이 저장소 kumoniji/는 지우기만 받는다
        self.write(".github/workflows/kumoniji-ci.yml", "on: push\n")
        self.committed_pr("kumoniji/server/x.py")
        self.assertIn("suvisdev/kumoniji", self.pinned_merge("gh pr merge 7"))
        self.git("push", "-q", "--no-verify", "origin", "HEAD:main")
        self.git("fetch", "-q", "origin")
        self.git("rm", "-q", "kumoniji/server/x.py")
        self.stage_change("3\n")
        self.write("_docs/STATE.md", "지운 뒤 상태\n")
        self.git("add", ".")
        self.review()
        self.git("commit", "-qm", "rm kumoniji")
        self.git("push", "-q", "-f", "origin", "HEAD:refs/pull/7/head")
        # 워크플로가 남아 있으면 지우는 PR도 kumoniji-ci를 기다린다
        self.assertIn("kumoniji-ci", self.pinned_merge("gh pr merge 7"))

    def test_deleting_a_workflow_does_not_wait_for_it(self):
        self.committed_pr(".github/workflows/kumoniji-ci.yml")
        self.git("push", "-q", "--no-verify", "origin", "HEAD:main")
        self.git("fetch", "-q", "origin")
        self.git("rm", "-q", ".github/workflows/kumoniji-ci.yml")
        self.stage_change("3\n")
        self.write("_docs/STATE.md", "지운 뒤 상태\n")
        self.git("add", ".")
        self.review()
        self.git("commit", "-qm", "rm workflow")
        self.git("push", "-q", "-f", "origin", "HEAD:refs/pull/7/head")
        self.assertIsNone(self.pinned_merge("gh pr merge 7"))

    def test_kumoniji_workflow_cannot_come_back(self):
        self.committed_pr(".github/workflows/kumoniji-deploy.yml")
        self.assertIn("suvisdev/kumoniji", self.pinned_merge("gh pr merge 7"))

    def test_kumoniji_name_replaced_by_file_is_blocked(self):
        self.committed_pr("kumoniji/server/x.py")
        self.git("push", "-q", "--no-verify", "origin", "HEAD:main")
        self.git("fetch", "-q", "origin")
        self.git("rm", "-rq", "kumoniji")
        self.write("kumoniji", "x\n")
        self.write("_docs/STATE.md", "바꾼 상태\n")
        self.git("add", ".")
        self.review()
        self.git("commit", "-qm", "replace dir")
        self.git("push", "-q", "-f", "origin", "HEAD:refs/pull/7/head")
        self.assertIn("suvisdev/kumoniji", self.pinned_merge("gh pr merge 7"))

    def test_deleting_only_kumoniji_workflow_still_waits(self):
        # 코드가 남아 있는데 워크플로만 지우면 면제하지 않는다(ADR-0030은 둘을 함께 지운다)
        self.write("kumoniji/server/x.py", "1\n")
        self.committed_pr(".github/workflows/kumoniji-ci.yml")
        self.git("push", "-q", "--no-verify", "origin", "HEAD:main")
        self.git("fetch", "-q", "origin")
        self.git("rm", "-q", ".github/workflows/kumoniji-ci.yml")
        self.write("_docs/STATE.md", "지운 뒤 상태\n")
        self.git("add", ".")
        self.review()
        self.git("commit", "-qm", "rm workflow only")
        self.git("push", "-q", "-f", "origin", "HEAD:refs/pull/7/head")
        self.assertIn("kumoniji-ci", self.pinned_merge("gh pr merge 7"))

    def _gildle_on_main(self):
        # 길들(ADR-0031): 앱 폴더와 gildle-ci 워크플로가 main에 있는 상태
        self.write("gildle/lib/main.dart", "1\n")
        self.committed_pr(".github/workflows/gildle-ci.yml")
        self.git("push", "-q", "--no-verify", "origin", "HEAD:main")
        self.git("fetch", "-q", "origin")

    def _push_gildle_removal(self, *paths):
        self.git("rm", "-rq", *paths)
        self.stage_change("3\n")
        self.write("_docs/STATE.md", "지운 뒤 상태\n")
        self.git("add", ".")
        self.review()
        self.git("commit", "-qm", "rm gildle")
        self.git("push", "-q", "-f", "origin", "HEAD:refs/pull/7/head")

    def test_gildle_edit_still_waits_for_gildle_ci(self):
        self._gildle_on_main()
        self.write("gildle/lib/main.dart", "2\n")
        self.write("_docs/STATE.md", "고친 상태\n")
        self.git("add", ".")
        self.review()
        self.git("commit", "-qm", "edit gildle")
        self.git("push", "-q", "-f", "origin", "HEAD:refs/pull/7/head")
        self.assertIn("gildle-ci", self.pinned_merge("gh pr merge 7"))

    def test_deleting_gildle_with_its_workflow_does_not_wait(self):
        self._gildle_on_main()
        self._push_gildle_removal("gildle", ".github/workflows/gildle-ci.yml")
        self.assertIsNone(self.pinned_merge("gh pr merge 7"))

    def test_deleting_gildle_code_but_keeping_workflow_waits(self):
        self._gildle_on_main()
        self._push_gildle_removal("gildle")
        self.assertIn("gildle-ci", self.pinned_merge("gh pr merge 7"))

    def test_deleting_other_workflow_still_waits_for_it(self):
        self.committed_pr(".github/workflows/backend-ci.yml")
        self.git("push", "-q", "--no-verify", "origin", "HEAD:main")
        self.git("fetch", "-q", "origin")
        self.git("rm", "-q", ".github/workflows/backend-ci.yml")
        self.stage_change("3\n", "suvisdev/apps/x.py")
        self.write("_docs/STATE.md", "지운 뒤 상태\n")
        self.git("add", ".")
        self.review()
        self.git("commit", "-qm", "rm backend workflow")
        self.git("push", "-q", "-f", "origin", "HEAD:refs/pull/7/head")
        self.assertIn("검사가 아직 없다", self.pinned_merge("gh pr merge 7", FAKE_NO_CHECKS="1"))

    def test_deleting_kumoniji_env_example_needs_no_prereq(self):
        self.committed_pr("kumoniji/.env.example")
        self.git("push", "-q", "--no-verify", "origin", "HEAD:main")
        self.git("fetch", "-q", "origin")
        self.git("rm", "-q", "kumoniji/.env.example")
        self.stage_change("3\n")
        self.write("_docs/STATE.md", "지운 뒤 상태\n")
        self.git("add", ".")
        self.review()
        self.git("commit", "-qm", "rm kumoniji env")
        self.git("push", "-q", "-f", "origin", "HEAD:refs/pull/7/head")
        self.assertIsNone(self.pinned_merge("gh pr merge 7", FAKE_WORKFLOW="kumoniji-ci"))

    def test_deleting_state_file_does_not_count_as_update(self):
        self.committed_pr()
        self.git("push", "-q", "--no-verify", "origin", "HEAD:main")  # STATE.md가 이미 main에 있는 상태
        self.git("fetch", "-q", "origin")
        self.git("rm", "-q", "_docs/STATE.md")
        self.stage_change("3\n")
        self.review()
        self.git("commit", "-qm", "rm state")
        self.git("push", "-q", "-f", "origin", "HEAD:refs/pull/7/head")
        self.assertIn("STATE.md", self.pinned_merge("gh pr merge 7"))

    def test_markdown_outside_docs_needs_no_state_update(self):
        self.committed_pr("k8s/README.md", state=False)
        self.assertIsNone(self.pinned_merge("gh pr merge 7"))

    def test_renaming_code_to_markdown_is_not_docs_only(self):
        self.git("mv", "payment/a.py", "a.md")
        self.review()
        self.git("commit", "-qm", "mv")
        self.git("push", "-q", "origin", "HEAD:refs/pull/7/head")
        self.assertIn("STATE.md", self.pinned_merge("gh pr merge 7"))

    def test_korean_markdown_path_counts_as_docs(self):
        self.committed_pr("_docs/decisions/0001-한글.md", state=False)
        self.write("k8s/README.md", "x\n")
        self.git("add", ".")
        self.review()
        self.git("commit", "-qm", "docs")
        self.git("push", "-q", "origin", "HEAD:refs/pull/7/head")
        self.assertIsNone(self.pinned_merge("gh pr merge 7"))

    def test_state_mode_change_is_not_an_update(self):
        self.committed_pr()
        self.git("push", "-q", "--no-verify", "origin", "HEAD:main")
        self.git("fetch", "-q", "origin")
        (self.repo / "_docs/STATE.md").chmod(0o755)
        self.stage_change("3\n")
        self.review()
        self.git("commit", "-qm", "chmod")
        self.git("push", "-q", "-f", "origin", "HEAD:refs/pull/7/head")
        self.assertIn("STATE.md", self.pinned_merge("gh pr merge 7"))

    def test_non_markdown_under_docs_needs_state_update(self):
        self.committed_pr("x/_docs/data.sql", state=False)
        self.assertIn("STATE.md", self.pinned_merge("gh pr merge 7"))

    def test_docs_only_pr_cannot_delete_state_file(self):
        self.committed_pr()
        self.git("push", "-q", "--no-verify", "origin", "HEAD:main")
        self.git("fetch", "-q", "origin")
        self.git("mv", "_docs/STATE.md", "_docs/OLD_STATE.md")
        self.git("add", "-A")
        self.review()
        self.git("commit", "-qm", "move state")
        self.git("push", "-q", "-f", "origin", "HEAD:refs/pull/7/head")
        self.assertIn("STATE.md", self.pinned_merge("gh pr merge 7"))

    def test_state_path_turned_into_directory_is_rejected(self):
        self.committed_pr()
        self.git("push", "-q", "--no-verify", "origin", "HEAD:main")
        self.git("fetch", "-q", "origin")
        self.git("rm", "-q", "_docs/STATE.md")
        self.write("_docs/STATE.md/README.md", "x\n")
        self.git("add", ".")
        self.git("add", "-A")
        self.review()
        self.git("commit", "-qm", "dir")
        self.git("push", "-q", "-f", "origin", "HEAD:refs/pull/7/head")
        self.assertIn("STATE.md", self.pinned_merge("gh pr merge 7"))

    def test_state_symlink_and_spec_deletion_are_rejected(self):
        self.write("_docs/SPEC.md", "목표\n")
        self.committed_pr()
        self.git("push", "-q", "--no-verify", "origin", "HEAD:main")
        self.git("fetch", "-q", "origin")
        self.git("rm", "-q", "_docs/SPEC.md")
        self.git("add", "-A")
        self.review()
        self.git("commit", "-qm", "rm spec")
        self.git("push", "-q", "-f", "origin", "HEAD:refs/pull/7/head")
        self.assertIn("SPEC.md", self.pinned_merge("gh pr merge 7"))
        self.git("reset", "-q", "--hard", "origin/main")
        self.git("rm", "-q", "_docs/STATE.md")
        os.symlink("nowhere", self.repo / "_docs/STATE.md")
        self.stage_change("3\n")
        self.review()
        self.git("add", "-A")
        self.review()
        self.git("commit", "-qm", "link")
        self.git("push", "-q", "-f", "origin", "HEAD:refs/pull/7/head")
        self.assertIn("STATE.md", self.pinned_merge("gh pr merge 7"))

    def test_emptied_state_file_is_not_an_update(self):
        self.committed_pr()
        self.git("push", "-q", "--no-verify", "origin", "HEAD:main")
        self.git("fetch", "-q", "origin")
        self.write("_docs/STATE.md", " \u3000\n\x00\n")
        self.stage_change("3\n")
        self.review()
        self.git("commit", "-qm", "empty")
        self.git("push", "-q", "-f", "origin", "HEAD:refs/pull/7/head")
        self.assertIn("STATE.md", self.pinned_merge("gh pr merge 7"))

    def test_non_utf8_file_name_does_not_break_the_gate(self):
        self.write("_docs/STATE.md", "지금 상태\n")
        (self.repo / os.fsdecode(b"x\xff.py")).write_text("1\n")
        self.git("add", ".")
        self.review()
        self.git("commit", "-qm", "odd name")
        self.git("push", "-q", "origin", "HEAD:refs/pull/7/head")
        self.assertIsNone(self.pinned_merge("gh pr merge 7"))

    def test_copying_main_state_is_not_an_update(self):
        self.committed_pr()
        self.git("push", "-q", "--no-verify", "origin", "HEAD:main")
        self.write("_docs/STATE.md", "main에서 새로 쓴 상태\n")
        self.git("add", "-A")
        self.review()
        self.git("commit", "-qam", "main state")
        self.git("push", "-q", "--no-verify", "origin", "HEAD:main")
        self.git("reset", "-q", "--hard", "HEAD~1")
        self.write("_docs/STATE.md", "main에서 새로 쓴 상태\n")
        self.stage_change("3\n")
        self.review()
        self.git("commit", "-qm", "copy")
        self.git("push", "-q", "-f", "origin", "HEAD:refs/pull/7/head")
        self.assertIn("STATE.md", self.pinned_merge("gh pr merge 7"))

    def test_non_utf8_state_file_is_rejected_without_crashing(self):
        (self.repo / "_docs").mkdir(exist_ok=True)
        (self.repo / "_docs/STATE.md").write_bytes(" \n".encode("utf-16"))
        self.stage_change("2\n")
        self.review()
        self.git("commit", "-qm", "utf16")
        self.git("push", "-q", "origin", "HEAD:refs/pull/7/head")
        self.assertIn("STATE.md", self.pinned_merge("gh pr merge 7"))

    def test_whitespace_only_state_edit_is_not_an_update(self):
        self.committed_pr()
        self.git("push", "-q", "--no-verify", "origin", "HEAD:main")
        self.git("fetch", "-q", "origin")
        self.write("_docs/STATE.md", "지금 상태 \r\n\n")
        self.stage_change("3\n")
        self.review()
        self.git("commit", "-qm", "ws")
        self.git("push", "-q", "-f", "origin", "HEAD:refs/pull/7/head")
        self.assertIn("STATE.md", self.pinned_merge("gh pr merge 7"))

    def test_state_edit_after_review_keeps_approval(self):
        self.stage_change("2\n")
        self.review()
        self.write("_docs/STATE.md", "리뷰 뒤 고친 상태\n")
        self.git("add", ".")
        self.assertEqual(self.try_git("commit", "-qm", "x").returncode, 0)

    def test_review_input_is_a_valid_patch(self):
        log = self.root / "diff.log"
        self.write("payment/b.py", "1\n\n2\n")
        self.git("add", ".")
        self.git("commit", "-qm", "b", env={"CLAUDECODE": ""})
        self.git("push", "-q", "--no-verify", "origin", "HEAD:main")
        self.write("payment/b.py", "0\n1\n\n2\n")
        self.write("k8s/c.yaml", "a: 1\n")
        self.git("add", ".")
        self.review(FAKE_DIFF_LOG=str(log))
        check = subprocess.run(["git", "apply", "--stat", str(log)], cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(check.returncode, 0, check.stderr)

    def test_invalid_utf8_in_reviewed_file_does_not_crash(self):
        (self.repo / "_docs").mkdir(exist_ok=True)
        (self.repo / "_docs/STATE.md").write_bytes(b"state \xff\n")
        self.git("add", ".")
        self.assertEqual(self.review(), 0)

    def test_merge_refused_when_running_gate_is_older_than_main(self):
        self.committed_pr()
        self.git("push", "-q", "--no-verify", "origin", "HEAD:main")
        newer = self.root / "newer"
        subprocess.run(["git", "clone", "-q", self.root / "origin.git", newer], check=True, capture_output=True)
        (newer / ".claude/scripts").mkdir(parents=True)
        (newer / ".claude/scripts/codex_gate.py").write_text(GATE.read_text() + "# newer\n")
        subprocess.run(["git", "-C", newer, "add", "-f", "."], check=True)
        subprocess.run(["git", "-C", newer, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "gate"], check=True)
        subprocess.run(["git", "-C", newer, "push", "-q", "origin", "HEAD:main"], check=True, capture_output=True)
        self.assertIn("관문 스크립트", self.pinned_merge("gh pr merge 7"))

    def test_pr_that_changes_the_gate_can_merge_with_its_own_gate(self):
        self.committed_pr()
        self.git("push", "-q", "--no-verify", "origin", "HEAD:main")
        self.git("add", "-f", ".claude/scripts/codex_gate.py")
        self.git("commit", "-qm", "gate", env={"CLAUDECODE": ""})
        self.git("push", "-q", "--no-verify", "origin", "HEAD:main")
        gate = self.repo / ".claude/scripts/codex_gate.py"
        gate.write_text(gate.read_text() + "# 이 PR이 고친 관문\n")
        self.write("_docs/STATE.md", "관문 수정 중\n")
        self.git("add", "-f", ".")
        self.review()
        self.git("commit", "-qm", "change gate")
        self.git("push", "-q", "-f", "origin", "HEAD:refs/pull/7/head")
        head = self.git("rev-parse", "HEAD").strip()
        event = {"session_id": "s", "cwd": str(self.repo), "hook_event_name": "PreToolUse", "tool_name": "Bash",
                 "tool_input": {"command": f"gh pr merge 7 --match-head-commit {head}"}}
        out = subprocess.run([sys.executable, str(gate)], input=json.dumps(event), text=True, capture_output=True,
                             env=self.env, check=True).stdout  # 이 PR이 고친 관문(작업 트리 사본)으로 판정
        self.assertEqual(out, "")

    def test_merge_held_for_new_env_key(self):
        self.committed_pr("suvisdev/.env.example")
        self.assertIn("선행 작업", self.bash("gh pr merge 7"))

    def test_merge_fails_closed_outside_repo(self):
        output = self.hook(None, cwd=str(self.root), hook_event_name="PreToolUse", tool_name="Bash",
                           tool_input={"command": "gh pr merge 7"})
        self.assertIn("판정 실패", output["hookSpecificOutput"]["permissionDecisionReason"])

    def edit(self, name="payment/a.py"):
        self.hook(hook_event_name="PreToolUse", tool_name="Edit", tool_input={"file_path": str(self.repo / name)})

    def stop(self, active=False):
        return self.hook(hook_event_name="Stop", stop_hook_active=active)

    def test_stop_sends_session_edits_back_to_finish(self):
        self.edit()
        self.write("payment/a.py", "2\n")
        output = self.stop()
        self.assertEqual(output["decision"], "block")
        self.assertIn("payment/a.py", output["reason"])

    def test_stop_does_not_loop(self):
        self.edit()
        self.write("payment/a.py", "2\n")
        self.assertIsNone(self.stop(active=True))

    def test_stop_ignores_sessions_without_edits_and_other_dirty_files(self):
        self.write("unrelated.yaml", "x\n")
        self.assertIsNone(self.stop())

    def test_stop_blocks_committed_but_unmerged_then_passes_after_merge(self):
        self.edit()
        self.stage_change()
        self.review()
        self.git("commit", "-qm", "x")
        self.assertEqual(self.stop()["decision"], "block")
        env = {**self.env}
        del env["CLAUDECODE"]
        subprocess.run(["git", "push", "-q", "origin", "HEAD:main"], cwd=self.repo, check=True, env=env)
        self.git("fetch", "-q", "origin")
        self.assertIsNone(self.stop())

    def test_stop_ignores_files_outside_git(self):
        outside = self.root / "scratch.py"
        outside.write_text("x")
        self.hook(hook_event_name="PreToolUse", tool_name="Write", tool_input={"file_path": str(outside)})
        self.assertIsNone(self.stop())


if __name__ == "__main__":
    unittest.main()
