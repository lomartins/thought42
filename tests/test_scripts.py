"""Offline tests for citecheck.py, ledger.py and t42_classify.py (stdlib unittest)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "skills", "thought42", "scripts")
sys.path.insert(0, SCRIPTS)

import citecheck  # noqa: E402
import t42_classify  # noqa: E402


def run(script: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, os.path.join(SCRIPTS, script), *args],
        capture_output=True,
        text=True,
        check=False,
    )


class TmpDir(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, name: str, text: str) -> str:
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(textwrap.dedent(text))
        return path


GOOD = """\
**Answer:** Learn to work with data and to direct AI tools well, because demand for both grew in 2026.[1][2]

**Why**
1. Postings that ask for data skills rose sharply in the last two years.[1] (confidence: high)
2. Employers report a shortage of people who can check AI output.[2][3] (confidence: medium)
3. Some economists argue the effect is smaller than the headlines say.[3]

**How this was researched:** 4 sub-questions, 3 sources read, searched on 2026-12-02.

**Sources**
[1] Jobs report, Example Stats, https://stats.example.org/jobs (accessed 2026-12-02)
[2] Employer survey, Example Institute, https://www.example.com/survey (accessed 2026-12-02)
[3] A skeptical view, Example Review, https://review.example.net/essay (accessed 2026-12-02)
"""


class CitecheckTests(TmpDir):
    def test_good_answer_passes(self):
        res = run("citecheck.py", self.write("a.md", GOOD), "--min-sources", "3", "--min-domains", "3", "--strict")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("citecheck: OK", res.stdout)

    def test_uncited_claim_fails(self):
        text = GOOD.replace("headlines say.[3]", "headlines say.")
        res = run("citecheck.py", self.write("a.md", text))
        self.assertEqual(res.returncode, 1)
        self.assertIn("uncited claim", res.stdout)

    def test_undefined_id_fails(self):
        text = GOOD.replace("headlines say.[3]", "headlines say.[9]")
        res = run("citecheck.py", self.write("a.md", text))
        self.assertEqual(res.returncode, 1)
        self.assertIn("[9] has no entry", res.stdout)

    def test_unused_source_is_warning_then_error_with_strict(self):
        text = GOOD + "[4] Unused, X, https://x.example.org (accessed 2026-12-02)\n"
        path = self.write("a.md", text)
        self.assertEqual(run("citecheck.py", path).returncode, 0)
        res = run("citecheck.py", path, "--strict")
        self.assertEqual(res.returncode, 1)
        self.assertIn("never cited", res.stdout)

    def test_min_sources_and_domains(self):
        path = self.write("a.md", GOOD)
        self.assertEqual(run("citecheck.py", path, "--min-sources", "4").returncode, 1)
        self.assertEqual(run("citecheck.py", path, "--min-domains", "4").returncode, 1)

    def test_numbers_make_short_sentences_claims(self):
        text = "Intro line that is long enough to be a claim.[1]\n\nIt rose 40% in 2026.\n\nSources\n[1] A, https://a.org (accessed 2026-12-02)\n"
        res = run("citecheck.py", self.write("a.md", text))
        self.assertEqual(res.returncode, 1)
        self.assertIn("40%", res.stdout)

    def test_markers_cover_but_share_is_capped(self):
        text = (
            "This first point is backed by a real source.[1]\n\n"
            "This is my own reasoning about the trend. [inference]\n\n"
            "Sources\n[1] A, https://a.org (accessed 2026-12-02)\n"
        )
        path = self.write("a.md", text)
        self.assertEqual(run("citecheck.py", path, "--max-marker-share", "0.5").returncode, 0)
        self.assertEqual(run("citecheck.py", path, "--max-marker-share", "0.2").returncode, 1)

    def test_code_headings_leadins_and_method_section_ignored(self):
        text = """\
        # A heading that is long enough to count as a sentence

        Here is what the data shows across several sources:

        ```
        this code block has many words but is not a claim at all
        ```

        ## How this was researched
        Ran 12 searches over 3 days and read 40 pages in total.

        - A list item claim that is properly cited here.[1]

        ## Sources
        [1] A, https://a.org (accessed 2026-12-02)
        """
        res = run("citecheck.py", self.write("a.md", text))
        self.assertEqual(res.returncode, 0, res.stdout)

    def test_table_rows_need_citations_but_headers_do_not(self):
        text = """\
        | Skill to learn first | Why it matters most | Evidence of demand |
        |---|---|---|
        | Data analysis | Postings rose in the last two years | strong evidence [1] |
        | Prompting | It helps people get far better results | anecdotes only |

        Sources
        [1] A, https://a.org (accessed 2026-12-02)
        """
        res = run("citecheck.py", self.write("a.md", text))
        self.assertEqual(res.returncode, 1)
        self.assertIn("Prompting", res.stdout)
        self.assertNotIn("Skill to learn first", res.stdout)

    def test_paragraph_mode(self):
        text = "First sentence of the paragraph has no cite here. Second one carries the cite.[1]\n\nSources\n[1] A, https://a.org (accessed 2026-12-02)\n"
        path = self.write("a.md", text)
        self.assertEqual(run("citecheck.py", path).returncode, 1)
        self.assertEqual(run("citecheck.py", path, "--paragraph").returncode, 0)

    def test_portuguese_sources_heading_and_json(self):
        text = "A demanda por análise de dados cresceu muito em 2026 no país.[1]\n\n## Fontes\n[1] A, https://a.org (acessado 2026-12-02)\n"
        res = run("citecheck.py", self.write("a.md", text), "--json")
        self.assertEqual(res.returncode, 0, res.stdout)
        report = json.loads(res.stdout)
        self.assertEqual(report["sources_cited"], 1)
        self.assertTrue(report["ok"])

    def test_missing_sources_section(self):
        res = run("citecheck.py", self.write("a.md", "A long enough claim with a number 42 in it.[1]\n"))
        self.assertEqual(res.returncode, 1)

    def test_missing_file_is_usage_error(self):
        self.assertEqual(run("citecheck.py", os.path.join(self.dir, "nope.md")).returncode, 2)

    def test_abbreviations_do_not_split(self):
        self.assertEqual(len(citecheck.split_sentences("Tools e.g. editors are fine.[1] Next one.")), 2)

    def test_domain_of(self):
        self.assertEqual(citecheck.domain_of("https://www.bbc.co.uk/news"), "bbc.co.uk")
        self.assertEqual(citecheck.domain_of("https://data.gov.br/x"), "data.gov.br")
        self.assertEqual(citecheck.domain_of("https://docs.example.com/a"), "example.com")


class LedgerTests(TmpDir):
    def test_add_dedupe_render_stats(self):
        led = os.path.join(self.dir, "r", "sources.jsonl")
        a = run(
            "ledger.py",
            "add",
            led,
            "--url",
            "https://a.example.org/x/",
            "--title",
            "A",
            "--grade",
            "A",
            "--kind",
            "data",
        )
        b = run("ledger.py", "add", led, "--url", "https://b.example.com/y", "--title", "B", "--date", "2026-09")
        again = run("ledger.py", "add", led, "--url", "https://a.example.org/x", "--title", "dup")
        self.assertEqual((a.stdout.strip(), b.stdout.strip(), again.stdout.strip()), ("1", "2", "1"))
        rendered = run("ledger.py", "render", led).stdout.splitlines()
        self.assertEqual(len(rendered), 2)
        self.assertTrue(rendered[1].startswith("[2] B, 2026-09, https://b.example.com/y (accessed "))
        stats = json.loads(run("ledger.py", "stats", led, "--json").stdout)
        self.assertEqual(stats["sources"], 2)
        self.assertEqual(stats["domains"], 2)
        self.assertEqual(stats["by_grade"], {"A": 1, "B": 1})

    def test_render_cited_in_and_citecheck_roundtrip(self):
        led = os.path.join(self.dir, "sources.jsonl")
        for i in range(3):
            run(
                "ledger.py",
                "add",
                led,
                "--url",
                f"https://s{i}.example.org",
                "--title",
                f"S{i}",
                "--accessed",
                "2026-12-02",
            )
        answer = self.write("answer.md", "A claim long enough to need a citation here.[1][3]\n")
        block = run("ledger.py", "render", led, "--cited-in", answer).stdout
        self.assertNotIn("[2]", block)
        with open(answer, "a", encoding="utf-8") as fh:
            fh.write("\n## Sources\n" + block)
        self.assertEqual(run("citecheck.py", answer, "--strict", "--min-sources", "2").returncode, 0)

    def test_rejects_non_http(self):
        res = run("ledger.py", "add", os.path.join(self.dir, "s.jsonl"), "--url", "file:///etc/passwd", "--title", "x")
        self.assertEqual(res.returncode, 2)


class ClassifyTests(unittest.TestCase):
    def k(self, *lines):
        return t42_classify.classify(list(lines))

    def test_anthropic_rate_limit(self):
        line = '{"type":"error","error":{"type":"rate_limit_error","message":"Number of requests exceeded"}}'
        self.assertEqual(self.k(line), ("rate_limit", 0))

    def test_retry_after_is_used(self):
        line = '{"error": {"status": 429, "retry_after": 42}}'
        self.assertEqual(self.k(line), ("rate_limit", 42))

    def test_gemini_resource_exhausted(self):
        line = 'Error: {"error":{"code":429,"message":"quota","status":"RESOURCE_EXHAUSTED"}}'
        self.assertEqual(self.k(line)[0], "rate_limit")

    def test_overloaded_is_transient(self):
        self.assertEqual(self.k('{"type":"error","error":{"type":"overloaded_error"}}')[0], "transient")
        self.assertEqual(self.k("HTTP/1.1 503 Service Unavailable")[0], "transient")

    def test_auth_is_fatal(self):
        self.assertEqual(self.k('{"error":{"type":"authentication_error"}}')[0], "fatal")

    def test_plain_words_are_ignored(self):
        notes = [
            "- Finding: providers return a rate limit error when quota is exhausted.",
            "We hit rateLimits in the past; the 429 page explains it.",
            '{"note": "rate_limit_error is documented here", "status": 429}',
        ]
        self.assertEqual(self.k(*notes), ("unknown", 0))

    def test_cli_reads_tail_only(self):
        with tempfile.NamedTemporaryFile("w", suffix=".log", delete=False) as fh:
            fh.write('{"error":{"status":429}}\n' + "ok\n" * 100)
            path = fh.name
        try:
            out = run("t42_classify.py", path).stdout.strip()
            self.assertEqual(out, "unknown 0")
            out = run("t42_classify.py", path, "--tail", "200").stdout.strip()
            self.assertEqual(out, "rate_limit 0")
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
