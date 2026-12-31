import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import analyze


class CursorInvocationTests(unittest.TestCase):
    def test_cursor_uses_ask_mode_and_configured_model(self):
        model = analyze.ANALYSIS_CFG["cursor"]["model"]
        self.assertEqual(model, "claude-sonnet-5-5-medium")
        completed = subprocess.CompletedProcess(["agent"], 0, stdout="분석 결과", stderr="")
        with patch("analyze.subprocess.run", return_value=completed) as run:
            result = analyze.run_cursor("프롬프트", model)

        command = run.call_args.args[0]
        self.assertEqual(result, "분석 결과")
        self.assertIn("--mode", command)
        self.assertIn("ask", command)
        self.assertIn("--model", command)
        self.assertEqual(command[command.index("--model") + 1], model)
        self.assertIn("--trust", command)


class CodexInvocationTests(unittest.TestCase):
    def test_codex_is_the_provider_with_pinned_model_and_effort(self):
        self.assertEqual(analyze.ANALYSIS_CFG["provider"], "codex")
        model = analyze.ANALYSIS_CFG["codex"]["model"]
        self.assertEqual(model, "gpt-6.2-sol")

        def fake_run(cmd, **kwargs):
            Path(cmd[cmd.index("-o") + 1]).write_text("분석 결과")
            self.assertNotEqual(Path(kwargs["cwd"]), ROOT)
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

        with patch("analyze.subprocess.run", side_effect=fake_run) as run:
            result = analyze.run_codex("프롬프트", model)

        command = run.call_args.args[0]
        self.assertEqual(result, "분석 결과")
        self.assertEqual(run.call_args.kwargs["input"], "프롬프트")
        self.assertEqual(command[command.index("-m") + 1], model)
        self.assertEqual(command[command.index("--effort") + 1], "medium")
        self.assertEqual(command[command.index("-s") + 1], "read-only")

    def test_codex_failure_returns_none(self):
        failed = subprocess.CompletedProcess(["codex"], 1, stdout="", stderr="model not found")
        with patch("analyze.subprocess.run", return_value=failed):
            self.assertIsNone(analyze.run_codex("프롬프트", "gpt-6.2-sol"))


if __name__ == "__main__":
    unittest.main()
