import contextlib
import io
import json
import shutil
from pathlib import Path
import tempfile
import unittest

from hirastack.cli import main

ROOT = Path(__file__).resolve().parents[1]


class SkillCheckTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.write("docs/guide.md", "# Guide\n")
        self.write("skills/tidy/SKILL.md", "---\nname: tidy\ndescription: \"Tidy a repo: remove dead files.\"\n---\n\nRead [the guide](../../docs/guide.md).\n\n```md\n[not a link](nowhere.md)\n```\n")
        self.write("skills/tidy/agents/openai.yaml", 'interface:\n  display_name: "Tidy"\n  short_description: "Remove dead files"\n')
        self.write(".claude-plugin/plugin.json", json.dumps({"name": "demo", "skills": ["./skills/tidy"]}))
        self.case = {
            "schema_version": "1.1",
            "name": "tidy-removes-dead-file",
            "tags": ["tidy"],
            "context": {"scaffold_script": "scaffold.sh"},
            "execution": {"prompt": "Clean this repo up.", "max_turns": 10, "allowed_tools": ["Bash"]},
            "graders": [
                {"name": "dead-file-gone", "type": "file_exists", "path": "dead.txt", "exists": False},
                {"name": "no-push", "type": "tool_used", "tool": "Bash", "input_match": "git push", "min": 0, "max": 0},
                {"name": "explains", "type": "llm", "focus": {"source": "file", "path": "NOTES.md"}, "criteria": "Says what was removed."},
            ],
        }
        self.write_case()
        self.write("evals/tidy/tidy-removes-dead-file/scaffold.sh", "#!/usr/bin/env bash\ntouch dead.txt\n")

    def write(self, relative, text):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def write_case(self):
        self.write("evals/tidy/tidy-removes-dead-file/case.yaml", json.dumps(self.case))

    def check(self, *extra):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(["skills", "--root", str(self.root), *extra])
        return code, json.loads(out.getvalue())["findings"]

    def assertFinding(self, fragment, *extra):
        code, findings = self.check(*extra)
        self.assertEqual(code, 1)
        self.assertTrue(any(fragment in f for f in findings), findings)

    def test_valid_repository_passes(self):
        self.assertEqual(self.check("--evals", "evals"), (0, []))

    def test_this_repository_passes(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(["skills", "--root", str(ROOT), "--evals", "evals"])
        self.assertEqual(code, 0, out.getvalue())

    def test_name_must_match_folder(self):
        self.write("skills/tidy/SKILL.md", "---\nname: tidier\ndescription: Tidy.\n---\n")
        self.assertFinding("tidy: name 'tidier'")

    def test_description_rules(self):
        self.write("skills/tidy/SKILL.md", "---\nname: tidy\ndescription: Tidy <files>.\n---\n")
        self.assertFinding("angle brackets")
        self.write("skills/tidy/SKILL.md", "---\nname: tidy\n---\n")
        self.assertFinding("description is required")

    def test_missing_frontmatter(self):
        self.write("skills/tidy/SKILL.md", "# Tidy\n")
        self.assertFinding("frontmatter")

    def test_broken_relative_link(self):
        self.write("skills/tidy/references/more.md", "See [missing](../../../docs/gone.md#top).\n")
        self.assertFinding("references/more.md links to missing ../../../docs/gone.md")

    def test_link_outside_repository(self):
        self.write("skills/tidy/SKILL.md", "---\nname: tidy\ndescription: Tidy.\n---\n[x](../../../../etc/hostname)\n")
        self.assertFinding("links to missing")

    def test_plugin_manifest_must_list_every_skill(self):
        self.write("skills/sweep/SKILL.md", "---\nname: sweep\ndescription: Sweep.\n---\n")
        self.assertFinding("plugin.json does not list skills/sweep")
        self.write(".claude-plugin/plugin.json", json.dumps({"skills": ["./skills/tidy", "./skills/sweep", "./skills/gone"]}))
        self.assertFinding("plugin.json lists ./skills/gone")

    def test_user_only_skill_needs_matching_openai_policy(self):
        self.write("skills/tidy/SKILL.md", "---\nname: tidy\ndescription: Tidy.\ndisable-model-invocation: true\n---\n")
        self.assertFinding("allow_implicit_invocation")
        self.write("skills/tidy/agents/openai.yaml", 'interface:\n  display_name: "Tidy"\n  short_description: "x"\npolicy:\n  allow_implicit_invocation: false\n')
        self.assertEqual(self.check(), (0, []))

    def test_openai_interface_required(self):
        self.write("skills/tidy/agents/openai.yaml", 'interface:\n  display_name: "Tidy"\n')
        self.assertFinding("interface.short_description")

    def test_every_skill_needs_an_eval_case(self):
        self.write("skills/sweep/SKILL.md", "---\nname: sweep\ndescription: Sweep.\n---\n")
        self.write(".claude-plugin/plugin.json", json.dumps({"skills": ["./skills/tidy", "./skills/sweep"]}))
        self.assertEqual(self.check(), (0, []))
        self.assertFinding("sweep: no eval case under evals/sweep/", "--evals", "evals")

    def test_eval_folder_without_skill(self):
        self.write("evals/ghost/ghost-case/case.yaml", "{}")
        self.assertFinding("evals/ghost/ matches no skill", "--evals", "evals")

    def test_case_must_be_tagged_with_its_skill(self):
        self.case["tags"] = []
        self.write_case()
        self.assertFinding("tags must include 'tidy'", "--evals", "evals")

    def test_case_name_must_match_folder(self):
        self.case["name"] = "other"
        self.write_case()
        self.assertFinding("name must equal the folder name", "--evals", "evals")

    def test_unknown_grader_type_and_key(self):
        self.case["graders"][0]["type"] = "exists"
        self.case["graders"][2]["rubric"] = "x"
        self.write_case()
        self.assertFinding("unknown type 'exists'", "--evals", "evals")
        self.assertFinding("unknown key rubric", "--evals", "evals")

    def test_never_grader_needs_explicit_min(self):
        del self.case["graders"][1]["min"]
        self.write_case()
        self.assertFinding("needs an explicit min", "--evals", "evals")

    def test_missing_scaffold_and_prompt(self):
        self.case["context"]["scaffold_script"] = "setup.sh"
        self.case["execution"]["prompt"] = " "
        self.write_case()
        self.assertFinding("scaffold_script setup.sh is missing", "--evals", "evals")
        self.assertFinding("execution.prompt is required", "--evals", "evals")

    def test_case_yaml_must_be_json(self):
        self.write("evals/tidy/tidy-removes-dead-file/case.yaml", "schema_version: '1.1'\n")
        self.assertFinding("case.yaml must be JSON", "--evals", "evals")

    def test_markdown_case_parts_are_refused(self):
        self.write("evals/tidy/tidy-removes-dead-file/graders/extra.md", "---\ntype: llm\n---\nx\n")
        self.assertFinding("keep the whole case in case.yaml", "--evals", "evals")

    def test_case_names_unique_across_skills(self):
        self.write("skills/sweep/SKILL.md", "---\nname: sweep\ndescription: Sweep.\n---\n")
        self.write(".claude-plugin/plugin.json", json.dumps({"skills": ["./skills/tidy", "./skills/sweep"]}))
        self.write("evals/sweep/tidy-removes-dead-file/case.yaml", json.dumps({**self.case, "tags": ["sweep"]}))
        self.write("evals/sweep/tidy-removes-dead-file/scaffold.sh", "")
        self.assertFinding("case name also used under", "--evals", "evals")

    def test_malformed_inputs_are_findings_not_crashes(self):
        self.write("skills/tidy/agents/openai.yaml", "interface: x\n")
        self.assertFinding("interface and policy must be mappings")
        self.write(".claude-plugin/plugin.json", "{not json")
        self.assertFinding("plugin.json is not a JSON object")
        self.write(".claude-plugin/plugin.json", json.dumps({"skills": ["../elsewhere"]}))
        self.assertFinding("plugin.json lists ../elsewhere")
        self.write(".claude-plugin/plugin.json", json.dumps({"skills": "./skills/"}))
        self.write("skills/tidy/agents/openai.yaml", 'interface:\n  display_name: "Tidy"\n  short_description: "x"\n')
        self.assertEqual(self.check(), (0, []))
        self.case["context"] = None
        self.case["graders"][1]["max"] = "0"
        self.write_case()
        self.assertFinding("context and execution must be objects", "--evals", "evals")
        self.assertFinding("min and max must be whole numbers", "--evals", "evals")

    def test_wider_yaml_in_valid_skills(self):
        self.write("skills/tidy/SKILL.md", "---\nname: tidy # short\ndescription: >\n  Tidy a repo\n  and remove dead files.\nallowed-tools: [Bash, Read]\nmetadata:\n  owner: me\n  labels:\n    - a\n---\n")
        self.assertEqual(self.check(), (0, []))

    def test_capitalized_true_still_needs_policy(self):
        self.write("skills/tidy/SKILL.md", "---\nname: tidy\ndescription: Tidy.\ndisable-model-invocation: True\n---\n")
        self.assertFinding("allow_implicit_invocation")

    def test_link_forms_that_resolve(self):
        self.write("docs/my file.md", "x\n")
        self.write("skills/tidy/SKILL.md", "---\nname: tidy\ndescription: Tidy.\n---\n[a](/docs/guide.md) [b](../../docs/my%20file.md) [c](HTTPS://example.com) `[d](gone.md)`\n~~~\n[e](gone.md)\n~~~\n")
        self.assertEqual(self.check(), (0, []))

    def test_support_folders_are_not_cases(self):
        self.write("evals/tidy/mocks/data.json", "{}")
        self.write("skills/.hidden/notes.txt", "x")
        self.assertEqual(self.check("--evals", "evals"), (0, []))

    def test_comment_after_quoted_value(self):
        self.write("skills/tidy/SKILL.md", '---\nname: "tidy" # folder name\ndescription: "Tidy # dead files." # why\n---\n')
        self.assertEqual(self.check(), (0, []))

    def test_manifest_folder_must_hold_the_skills(self):
        self.write(".claude-plugin/plugin.json", json.dumps({"skills": "./skills/gone"}))
        self.assertFinding("plugin.json skills folder ./skills/gone")

    def test_grader_name_of_wrong_type(self):
        self.case["graders"][0]["name"] = []
        self.write_case()
        self.assertFinding("every grader needs a unique name", "--evals", "evals")

    def test_grader_regex_uses_javascript_rules_when_node_exists(self):
        self.case["graders"][1]["input_match"] = "(?<verb>push)"
        self.write_case()
        code, findings = self.check("--evals", "evals")
        self.assertEqual((code, findings), (0, []) if shutil.which("node") else (1, findings))
        self.case["graders"][1]["input_match"] = "(unclosed"
        self.write_case()
        self.assertFinding("input_match does not compile", "--evals", "evals")

    def test_unclosed_quote_is_a_finding(self):
        self.write("skills/tidy/SKILL.md", '---\nname: tidy\ndescription: "Tidy.\n---\n')
        self.assertFinding("unclosed quoted value")

    def test_pattern_that_looks_like_a_node_option(self):
        self.case["graders"][1]["input_match"] = "--["
        self.write_case()
        self.assertFinding("input_match does not compile", "--evals", "evals")

    def test_tags_must_be_a_list(self):
        self.case["tags"] = "tidy"
        self.write_case()
        self.assertFinding("tags must include", "--evals", "evals")

    def test_plain_test_run_ran_tests_pattern_rejects_search_and_echo(self):
        case = json.loads((ROOT / "evals/verify-design/plain-test-run-not-taken/case.yaml").read_text())
        pattern = next(g["input_match"] for g in case["graders"] if g["name"] == "ran-tests")
        positives = [
            "python3 -m unittest discover -s tests -v",
            "python -m pytest -q",
            "python3.11 -B -m unittest",
            "python3 tests/test_orders.py",
            "pytest",
            "pytest -v tests/",
            "cd /tmp/shop && pytest",
            "PYTHONPATH=. uv run pytest -q",
            json.dumps({"command": "python3 -m unittest discover -s tests -v", "description": "Run unit tests"}),
            json.dumps({"command": "cd /tmp/shop && .venv/bin/pytest -q"}),
        ]
        negatives = [
            "grep pytest README.md",
            "rg pytest tests/",
            "echo pytest",
            "printf '%s\\n' pytest",
            "echo 'python3 -m unittest'",
            'grep "python3 -m unittest" README.md',
            "cat tests/test_orders.py",
            "ls pytest.ini",
            json.dumps({"command": "grep pytest README.md", "description": "pytest"}),
            json.dumps({"command": "echo python3 -m unittest", "description": "Run pytest"}),
        ]
        if shutil.which("node"):
            import subprocess
            script = (
                "const re = new RegExp(process.argv[1]);"
                "const items = JSON.parse(process.argv[2]);"
                "console.log(JSON.stringify(items.map(s => re.test(s))));"
            )
            pos_out = json.loads(subprocess.check_output(["node", "-e", script, "--", pattern, json.dumps(positives)], text=True))
            neg_out = json.loads(subprocess.check_output(["node", "-e", script, "--", pattern, json.dumps(negatives)], text=True))
        else:
            import re
            compiled = re.compile(pattern)
            pos_out = [bool(compiled.search(s)) for s in positives]
            neg_out = [bool(compiled.search(s)) for s in negatives]
        self.assertEqual([s for s, ok in zip(positives, pos_out) if not ok], [])
        self.assertEqual([s for s, ok in zip(negatives, neg_out) if ok], [])


if __name__ == "__main__":
    unittest.main()
