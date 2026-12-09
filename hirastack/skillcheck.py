"""Static checks for a repository's skills and their behavioral eval cases.

A clean result means each skill is well formed and has eval cases that `claude plugin eval`
can load. It does not mean a skill behaves well; only running those cases shows that.
"""

import json
from pathlib import Path
import re
import shutil
import subprocess
from urllib.parse import unquote

NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
CASE_NAME = re.compile(r"[a-z][a-z0-9-]*\Z")
# Names `claude plugin eval` keeps for itself or reads as non-strings.
RESERVED_CASES = {"results", "mocks", "node_modules", "files", "true", "false", "null"}
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")

# Schema of a case.yaml as `claude plugin eval` (Claude Code 2.1.337) loads it. Its loader is strict.
CASE_KEYS = {"schema_version", "name", "description", "tags", "plugins", "context", "execution", "runs", "graders", "expected_outcome"}
CONTEXT_KEYS = {"scaffold_script", "history_file", "add_dirs"}
EXECUTION_KEYS = {"prompt", "max_turns", "timeout_seconds", "model", "allowed_tools", "disallowed_tools", "artifact_publish", "growthbook_overrides", "append_system_prompt", "env"}
GRADER_KEYS = {
    "regex": ({"pattern"}, {"target", "flags", "match"}),
    "tool_order": ({"before", "after"}, set()),
    "tool_used": ({"tool"}, {"input_match", "min", "max"}),
    "file_exists": ({"path"}, {"exists"}),
    "llm": ({"criteria"}, {"focus"}),
    "baseline": ({"baseline_file", "criteria"}, set()),
}
FOCUS = {"trace", "last_message", "files", "mock_calls"}


class Unsupported(ValueError):
    pass


class Unread(str):
    """A YAML value outside the subset this check reads (flow or block collections, anchors, tags)."""


def scalar(text):
    text = text.strip()
    quoted = re.fullmatch(r"""("(?:[^"\\]|\\.)*"|'(?:[^']|'')*')(?:\s+#.*)?""", text)
    if quoted:
        value = quoted.group(1)
        return json.loads(value) if value[0] == '"' else value[1:-1].replace("''", "'")
    if text[:1] in {'"', "'"}:
        raise ValueError(f"unclosed quoted value: {text[:20]}")
    text = re.sub(r"\s+#.*\Z", "", text)
    if text.lower() in {"true", "false"}:
        return text.lower() == "true"
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    if text[:1] in {"[", "{", "&", "*", "!"}:
        return Unread(text)
    return text


def simple_yaml(text):
    """Read the YAML that skills use: `key: value`, one level of two-space nesting, `|` and `>` blocks.

    Values outside that subset come back as Unread, so a check fails only on keys it reads.
    """
    data, section, block = {}, None, None
    for number, line in enumerate(text.splitlines(), 1):
        indent = len(line) - len(line.lstrip(" "))
        if block is not None:
            target, key, style, level, parts = block
            if not line.strip() or indent > level:
                parts.append(line.strip())
                continue
            target[key] = (" " if style == ">" else "\n").join(parts).strip()
            block = None
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if indent > 2 or line.lstrip().startswith("- "):
            if indent == 0 or (indent == 2 and section is None):
                raise Unsupported(f"line {number}: unsupported YAML")
            continue  # inside a collection this check does not read
        key, colon, value = line.strip().partition(":")
        if not colon or (indent == 2 and section is None):
            raise Unsupported(f"line {number}: unsupported YAML; keep to `key: value` with one level of nesting")
        target = data if indent == 0 else section
        if indent == 0:
            section = None
        value = value.strip()
        if re.fullmatch(r"[|>][+-]?", value):
            block = (target, key, value[0], indent, [])
        elif value:
            target[key] = scalar(value)
        elif indent == 0:
            section = data[key] = {}
        else:
            target[key] = Unread("")
    if block is not None:
        target, key, style, _, parts = block
        target[key] = (" " if style == ">" else "\n").join(parts).strip()
    return data


def frontmatter(text):
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not match:
        raise Unsupported("missing `---` frontmatter")
    return simple_yaml(match.group(1))


def broken_links(path, root):
    found, fence = [], None
    for line in path.read_text().splitlines():
        marker = re.match(r"\s*(```|~~~)", line)
        if marker:
            fence = None if fence == marker.group(1) else fence or marker.group(1)
            continue
        if fence:
            continue
        for target in LINK.findall(re.sub(r"`[^`]*`", "", line)):
            target = unquote(target.strip("<>").split("#", 1)[0])
            if not target or re.match(r"[a-z][a-z0-9+.-]*:", target, re.I):
                continue
            resolved = (root / target.lstrip("/") if target.startswith("/") else path.parent / target).resolve()
            if not resolved.is_relative_to(root) or not resolved.exists():
                found.append(target)
    return found


def check_skill(directory, root):
    findings = []
    skill = directory / "SKILL.md"
    if not skill.is_file():
        return ["missing SKILL.md"]
    try:
        meta = frontmatter(skill.read_text())
    except (Unsupported, ValueError) as error:
        return [f"SKILL.md frontmatter: {error}"]
    name, description = meta.get("name"), meta.get("description")
    if name != directory.name:
        findings.append(f"name {name!r} must equal the folder name")
    if not isinstance(name, str) or not NAME.fullmatch(name) or len(name) > 64:
        findings.append("name must be kebab-case, at most 64 characters")
    if not isinstance(description, str) or isinstance(description, Unread) or not description.strip():
        findings.append("description is required")
    elif len(description) > 1024 or re.search(r"[<>]", description):
        findings.append("description must be at most 1024 characters with no angle brackets")
    for document in sorted(directory.rglob("*.md")):
        for target in broken_links(document, root):
            findings.append(f"{document.relative_to(directory)} links to missing {target}")
    openai = directory / "agents" / "openai.yaml"
    if openai.is_file():
        try:
            agent = simple_yaml(openai.read_text())
        except (Unsupported, ValueError) as error:
            findings.append(f"agents/openai.yaml: {error}")
        else:
            interface, policy = agent.get("interface", {}), agent.get("policy", {})
            if not isinstance(interface, dict) or not isinstance(policy, dict):
                findings.append("agents/openai.yaml: interface and policy must be mappings")
                interface, policy = {}, {}
            for key in ("display_name", "short_description"):
                if not isinstance(interface.get(key), str) or isinstance(interface[key], Unread) or not interface[key].strip():
                    findings.append(f"agents/openai.yaml: interface.{key} is required")
            implicit = policy.get("allow_implicit_invocation", True)
            user_only = meta.get("disable-model-invocation", False)
            if not isinstance(implicit, bool) or not isinstance(user_only, bool):
                findings.append("disable-model-invocation and allow_implicit_invocation must be true or false")
            elif implicit is user_only:
                findings.append("agents/openai.yaml policy.allow_implicit_invocation must be false exactly when SKILL.md sets disable-model-invocation: true")
    return findings


def check_manifest(root, skills_dir, names):
    manifest = root / ".claude-plugin" / "plugin.json"
    if not manifest.is_file():
        return []
    try:
        listed = json.loads(manifest.read_text()).get("skills")
    except (ValueError, AttributeError) as error:
        return [f"plugin.json is not a JSON object: {error}"]
    if listed is None:
        return []  # the agent loads every skill in skills/
    if isinstance(listed, str):
        folder = (root / listed).resolve()
        return [] if folder == skills_dir.resolve() else [f"plugin.json skills folder {listed} is not {skills_dir.relative_to(root)}/, which holds the skills"]
    if not isinstance(listed, list) or not all(isinstance(entry, str) for entry in listed):
        return ["plugin.json skills must be a folder path or a list of paths"]
    findings = []
    paths = set()
    for entry in listed:
        path = (root / entry).resolve()
        paths.add(path)
        if not path.is_relative_to(root) or not (path / "SKILL.md").is_file():
            findings.append(f"plugin.json lists {entry}, which is not a skill folder in this repository")
    for name in names:
        if (skills_dir / name).resolve() not in paths:
            findings.append(f"plugin.json does not list skills/{name}")
    return findings


def grader_findings(grader):
    kind = grader.get("type")
    if kind not in GRADER_KEYS:
        return [f"grader {grader.get('name')!r}: unknown type {kind!r}"]
    required, optional = GRADER_KEYS[kind]
    label = f"grader {grader.get('name')!r}"
    findings = [f"{label}: {key} is required" for key in sorted(required) if grader.get(key) in (None, "", [])]
    findings += [f"{label}: unknown key {key}" for key in sorted(set(grader) - required - optional - {"type", "name", "weight", "arm"})]
    if grader.get("arm") not in {None, "with-only", "both"}:
        findings.append(f"{label}: arm must be with-only or both")
    focus = grader.get("focus", grader.get("target"))
    if focus is not None and not (isinstance(focus, str) and focus in FOCUS) and not (isinstance(focus, dict) and focus.get("source") == "file" and isinstance(focus.get("path"), str)):
        findings.append(f"{label}: focus/target must be one of {sorted(FOCUS)} or {{source: file, path}}")
    bounds = [grader.get(key) for key in ("min", "max") if key in grader]
    if not all(type(value) is int and value >= 0 for value in bounds):
        findings.append(f"{label}: min and max must be whole numbers")
    elif kind == "tool_used" and "max" in grader and grader.get("min", 1) > grader["max"]:
        findings.append(f"{label}: min defaults to 1, so max {grader['max']} needs an explicit min of at most {grader['max']}")
    match = grader.get("match")
    if match is not None and match not in {"contains", "not_contains"} and not re.fullmatch(r"count:\d+", str(match)):
        findings.append(f"{label}: match must be contains, not_contains or count:N")
    for key in ("pattern", "input_match"):
        error = regex_error(str(grader.get(key) or ""), str(grader.get("flags") or "") if key == "pattern" else "")
        if error:
            findings.append(f"{label}: {key} does not compile: {error}")
    return findings


def regex_error(pattern, flags=""):
    """The runner compiles patterns as JavaScript. Use Node when it is on PATH, else approximate with Python."""
    if shutil.which("node"):
        result = subprocess.run(["node", "-e", "try { new RegExp(process.argv[1], process.argv[2]) } catch (e) { console.log(e.message) }", "--", pattern, flags], capture_output=True, text=True, timeout=10)
        return result.stdout.strip()
    try:
        re.compile(pattern)
    except re.error as error:
        return str(error)
    return ""


def check_case(directory, skill):
    findings = []
    if (directory / "prompt.md").exists() or (directory / "graders").exists():
        findings.append("keep the whole case in case.yaml; prompt.md and graders/ merge in at run time and escape this check")
    path = directory / "case.yaml"
    if not path.is_file():
        return findings + ["missing case.yaml"]
    try:
        case = json.loads(path.read_text())
    except ValueError as error:
        return findings + [f"case.yaml must be JSON (valid YAML that this check can read): {error}"]
    if not isinstance(case, dict):
        return findings + ["case.yaml must be an object"]
    findings += [f"unknown key {key}" for key in sorted(set(case) - CASE_KEYS)]
    if not isinstance(case.get("schema_version"), str):
        findings.append('schema_version must be a string such as "1.1"')
    if case.get("name") != directory.name or not CASE_NAME.fullmatch(directory.name) or directory.name in RESERVED_CASES:
        findings.append("name must equal the folder name: lowercase letters, digits and hyphens, starting with a letter, not a reserved name")
    if not isinstance(case.get("tags"), list) or skill not in case["tags"]:
        findings.append(f"tags must include {skill!r} so `--tag {skill}` runs this skill's cases")
    if type(case.get("runs", 3)) is not int or not 1 <= case.get("runs", 3) <= 50:
        findings.append("runs must be 1..50")
    context, execution = case.get("context", {}), case.get("execution", {})
    if not isinstance(context, dict) or not isinstance(execution, dict):
        findings.append("context and execution must be objects")
        context, execution = {}, {}
    findings += [f"unknown context key {key}" for key in sorted(set(context) - CONTEXT_KEYS)]
    script = context.get("scaffold_script")
    if script is not None:
        resolved = (directory / script).resolve()
        if not resolved.is_relative_to(directory.resolve()) or not resolved.is_file():
            findings.append(f"scaffold_script {script} is missing from the case folder")
    findings += [f"unknown execution key {key}" for key in sorted(set(execution) - EXECUTION_KEYS)]
    if not isinstance(execution.get("prompt"), str) or not execution["prompt"].strip():
        findings.append("execution.prompt is required")
    for key, limit in (("max_turns", 200), ("timeout_seconds", 3600)):
        value = execution.get(key, 1)
        if type(value) is not int or not 1 <= value <= limit:
            findings.append(f"execution.{key} must be 1..{limit}")
    graders = case.get("graders")
    if not isinstance(graders, list) or not graders:
        return findings + ["graders must be a nonempty list"]
    names = [g.get("name") for g in graders if isinstance(g, dict)]
    if len(names) != len(graders) or not all(isinstance(n, str) and n for n in names) or len(set(names)) != len(names):
        findings.append("every grader needs a unique name")
    for grader in graders:
        if isinstance(grader, dict):
            findings += grader_findings(grader)
    return findings


def check(root, skills="skills", evals=None):
    """Return {skill: [finding, ...]} plus repository-level findings under the key ""."""
    root = root.resolve()
    skills_dir = root / skills
    if not skills_dir.is_dir():
        return {"": [f"{skills} is not a directory"]}
    names = sorted(p.name for p in skills_dir.iterdir() if p.is_dir() and not p.name.startswith("."))
    results = {name: check_skill(skills_dir / name, root) for name in names}
    results[""] = check_manifest(root, skills_dir, names)
    if evals is None:
        return results
    evals_dir = root / evals
    seen = {}
    for name in names:
        folder = evals_dir / name
        cases = sorted(p for p in folder.iterdir() if p.is_dir() and not p.name.startswith(".") and p.name not in RESERVED_CASES) if folder.is_dir() else []
        if not cases:
            results[name].append(f"no eval case under {evals}/{name}/")
        for case in cases:
            results[name] += [f"{evals}/{name}/{case.name}: {finding}" for finding in check_case(case, name)]
            if case.name in seen:
                results[name].append(f"{evals}/{name}/{case.name}: case name also used under {evals}/{seen[case.name]}/")
            seen.setdefault(case.name, name)
    if evals_dir.is_dir():
        for extra in sorted(p.name for p in evals_dir.iterdir() if p.is_dir() and p.name not in names and p.name not in RESERVED_CASES and not p.name.startswith(".")):
            results[""].append(f"{evals}/{extra}/ matches no skill")
    return results
