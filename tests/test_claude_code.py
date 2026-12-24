"""Claude Code setup review uses synthetic local Git projects only."""
import json
import posixpath
import re
import unittest

import rar
from rar_os.services import claude_code
from tests.test_performance import Fixture, cli, git

TEMPLATE = rar.TEMPLATE
SKILL = "---\nname: x\ndescription: Does things. Use when testing.\n---\nBody\n"
AGENT = "---\nname: x\ndescription: Use when testing.\ntools: Read, Grep\n---\nBody\n"
CLEAN = {
    "CLAUDE.md": "@AGENTS.md\n",
    "AGENTS.md": "Run `python -m unittest discover -s tests`.\n",
    ".claude/settings.json": json.dumps({"permissions": {"deny": ["Read(.env)"], "allow": ["Bash(npm run *)"]}}),
    ".claude/skills/x/SKILL.md": SKILL,
    ".claude/agents/x.md": AGENT,
    ".claude/rules/api.md": "---\npaths:\n  - \"src/**\"\n---\nRule\n",
    ".mcp.json": json.dumps({"mcpServers": {"docs": {"command": "npx", "args": ["-y", "@scope/docs@1.2.3"],
                                                         "env": {"API_TOKEN": "${DOCS_TOKEN}"}}}}),
}


class ClaudeCodeTests(unittest.TestCase):
    def review(self, files):
        app = Fixture({k: v for k, v in files.items() if v is not None})
        self.addCleanup(app.close)
        report = claude_code.inspect(app.root)
        self.assertEqual(git(app.root, "status", "--porcelain"), "")
        return report, {row["id"]: row for row in report["checks"]}

    def status(self, key, changes):
        return self.review({**CLEAN, **changes})[1][key]["status"]

    def test_clean_project_passes_every_applicable_check(self):
        report, rows = self.review(CLEAN)
        self.assertEqual(report["status"], "PASS", report)
        self.assertEqual({k for k, r in rows.items() if r["status"] != "PASS"}, {"CC-08"})
        self.assertFalse(report["writes"] or report["network"])

    def test_each_check_detects_its_defect(self):
        long = "line\n" * 201
        cases = [
            ("CC-01", "FAIL", {"CLAUDE.md": "Read `AGENTS.md` first.\n"}),
            ("CC-01", "FAIL", {"CLAUDE.md": "Example: `@AGENTS.md`\n```\n@AGENTS.md\n```\n"}),
            ("CC-01", "FAIL", {"CLAUDE.md": None, "AGENTS.md": None}),
            ("CC-01", "FAIL", {"app/CLAUDE.md": "x\n", "app/AGENTS.md": "y\n"}),
            ("CC-01", "PASS", {"CLAUDE.md": None}),
            ("CC-01", "PASS", {"CLAUDE.md": None, ".claude/CLAUDE.md": "@../AGENTS.md\n"}),
            ("CC-02", "REVIEW", {"AGENTS.md": long}),
            ("CC-03", "FAIL", {"AGENTS.md": "@docs/missing.md\n"}),
            ("CC-03", "FAIL", {"AGENTS.md": "@docs\\guide.md\n"}),
            ("CC-03", "REVIEW", {"AGENTS.md": "@~/.claude/mine.md\n"}),
            ("CC-03", "PASS", {"AGENTS.md": "Ask @someone or mail a@example.invalid\n"}),
            ("CC-03", "PASS", {"AGENTS.md": "@CLAUDE.md\n"}),
            ("CC-04", "REVIEW", {".claude/rules/api.md": "Always\n"}),
            ("CC-05", "REVIEW", {".claude/skills/x/SKILL.md": SKILL.replace(" Use when testing.", "")}),
            ("CC-05", "REVIEW", {".claude/skills/x/SKILL.md": "Body\n"}),
            ("CC-05", "PASS", {".claude/skills/x/SKILL.md": "---\ndisable-model-invocation: true\n---\nBody\n"}),
            ("CC-05", "REVIEW", {".claude/skills/x/SKILL.md": SKILL + "x\n" * 501}),
            ("CC-06", "FAIL", {".claude/skills/x/SKILL.md": SKILL.replace("name: x", "allowed-tools: Read, Bash")}),
            ("CC-06", "FAIL", {".claude/skills/x/SKILL.md": SKILL.replace("name: x", "allowed-tools:\n  - Bash(*)")}),
            ("CC-06", "PASS", {".claude/skills/x/SKILL.md": SKILL.replace("name: x", "allowed-tools: Bash(git status *)")}),
            ("CC-06", "FAIL", {".claude/agents/x.md": AGENT.replace("tools:", "permissionMode: bypassPermissions\ntools:")}),
            ("CC-06", "REVIEW", {".claude/agents/x.md": AGENT.replace("tools: Read, Grep\n", "")}),
            ("CC-07", "REVIEW", {".claude/settings.json": None}),
            ("CC-07", "FAIL", {".claude/settings.json": "{"}),
            ("CC-07", "FAIL", {".claude/settings.json": '{"permissions": {"allow": ["Bash(*)"]}}'}),
            ("CC-07", "FAIL", {".claude/settings.json": '{"permissions": {"defaultMode": "bypassPermissions"}}'}),
            ("CC-07", "REVIEW", {".claude/settings.json": '{"permissions": ["odd"]}'}),
            ("CC-08", "REVIEW", {".claude/settings.json": '{"hooks": {"Stop": [{"hooks": []}]}}'}),
            ("CC-09", "REVIEW", {".claude/settings.json": '{"enableAllProjectMcpServers": true}'}),
            ("CC-09", "REVIEW", {".mcp.json": '{"mcpServers": {"a": {"command": "npx", "args": ["-y", "@scope/pkg"]}}}'}),
            ("CC-10", "FAIL", {".claude/settings.local.json": "{}"}),
            ("CC-11", "REVIEW", {"AGENTS.md": "Be careful.\n"}),
        ]
        for key, expected, changes in cases:
            with self.subTest(key=key, changes=changes):
                self.assertEqual(self.status(key, changes), expected)

    def test_import_depth_limit(self):
        chain = {f"d{n}.md": f"@d{n + 1}.md\n" for n in range(1, 6)}
        chain["d6.md"] = "end\n"
        _, rows = self.review({**CLEAN, "CLAUDE.md": "@AGENTS.md\n@d1.md\n", **chain})
        self.assertEqual([x["path"] for x in rows["CC-03"]["findings"]], ["d4.md"])

    def test_credentials_are_flagged_and_never_printed(self):
        value = "synthetic-" + "value-123456"
        for server in ({"command": "x", "env": {"API_TOKEN": value}},
                       {"type": "http", "url": "https://example.invalid/mcp?token=" + value},
                       {"type": "http", "url": "https://example.invalid", "headers": {"Authorization": value}}):
            app = Fixture({**CLEAN, ".mcp.json": json.dumps({"mcpServers": {"a": server}}),
                           ".claude/settings.json": json.dumps({"hooks": {"Stop": value}, "env": {"X": value}})})
            self.addCleanup(app.close)
            for args in (("--format", "json", "claude-code"), ("claude-code", "--markdown"),
                         ("--format", "pretty", "claude-code")):
                code, out = cli("--root", str(app.root), *args)
                self.assertEqual(code, 1)
                self.assertIn("credential written in the file", out)
                self.assertNotIn(value, out)

    def test_template_setup_is_clean_and_managed(self):
        managed = dict(rar.managed_files())
        for name in ("CLAUDE.md", ".claude/agents/rar-reviewer.md", ".rar-ai/claude-settings.example.json"):
            self.assertIn(name, managed)
        # Reference only: adoption must not activate permissions, hooks or servers.
        for name in (".claude/settings.json", ".mcp.json"):
            self.assertFalse((TEMPLATE / name).exists())
        files = {name: data.decode("utf-8") for name, data in managed.items()}
        _, rows = self.review(files)
        for key in ("CC-01", "CC-02", "CC-03", "CC-05", "CC-06", "CC-10"):
            self.assertEqual(rows[key]["status"], "PASS", rows[key])
        example = files[".rar-ai/claude-settings.example.json"]
        self.assertEqual(self.status("CC-07", {".claude/settings.json": example}), "PASS")
        self.assertNotIn("allow", json.loads(example)["permissions"])
        reviewer, _ = claude_code.frontmatter(files[".claude/agents/rar-reviewer.md"])
        self.assertEqual(reviewer["tools"], "Read, Grep, Glob")

    def test_managed_relative_links_resolve_after_adoption(self):
        shipped = {p.relative_to(TEMPLATE).as_posix() for p in TEMPLATE.rglob("*") if p.is_file()}
        for name, data in rar.managed_files():
            if not name.endswith(".md"):
                continue
            for link in re.findall(r"\]\(([^)\s]+)\)", data.decode("utf-8")):
                target = link.split("#", 1)[0]
                if target and "://" not in target and not target.startswith("mailto:"):
                    with self.subTest(file=name, link=link):
                        resolved = posixpath.normpath(posixpath.join(posixpath.dirname(name), target))
                        self.assertIn(resolved, shipped)

    def test_framework_table_matches_checks(self):
        domain = rar.framework_index()[1][11]["body"]
        self.assertEqual(tuple(re.findall(r"^\| (CC-\d\d) \| (.+?) \|", domain, re.M)), claude_code.CHECKS)


if __name__ == "__main__":
    unittest.main()
