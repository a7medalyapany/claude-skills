#!/usr/bin/env python3
"""Validate marketplace.json, plugin.json, and SKILL.md files in this repo.

No dependencies beyond the standard library, so it runs anywhere (CI, a local
pre-commit hook, or by hand) with no setup.

Checks:
  - .claude-plugin/marketplace.json exists, is kebab-case, has name/owner/plugins
  - Each plugin entry has a matching plugins/<name>/.claude-plugin/plugin.json
    with name (matching), description, semver version, and author.name
  - Each SKILL.md has frontmatter whose keys are all recognised. The Agent
    Skills spec allows name/description/license/compatibility/metadata/
    allowed-tools; Claude Code adds more (paths, when_to_use, ...). Set
    ALLOW_CLAUDE_CODE_EXTENSIONS below to False to enforce spec-only
    frontmatter, which is what claude.ai upload and Skills API packaging
    require -- they hard-error on anything else.
  - SKILL.md frontmatter name matches its directory name
  - description (+ when_to_use) fits the 1536-char skill-listing cap
  - Every relative markdown link resolves: the target file exists, and the
    #anchor matches a real heading (GitHub's slug algorithm, duplicates
    included)
  - Every reference/*.md is linked from SKILL.md -- an unlinked reference file
    is one Claude will never open
  - SKILL.md length is flagged (warning) past the ~500-line budget

Run: python scripts/validate.py
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ALLOW_CLAUDE_CODE_EXTENSIONS = True

SPEC_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
CLAUDE_CODE_KEYS = {
    "when_to_use", "argument-hint", "arguments", "disable-model-invocation",
    "user-invocable", "disallowed-tools", "model", "effort", "context", "agent",
    "background", "hooks", "paths", "shell",
}
DESCRIPTION_CAP = 1536
LINE_BUDGET = 500

ROOT = Path(__file__).resolve().parent.parent
errors: list[str] = []
warnings: list[str] = []


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


def load_json(path: Path):
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        errors.append(f"{rel(path)}: file not found")
    except json.JSONDecodeError as e:
        errors.append(f"{rel(path)}: invalid JSON - {e}")
    return None


def slug(heading: str) -> str:
    """GitHub's heading-slug algorithm: lowercase, strip punctuation except
    hyphens and underscores, spaces to hyphens."""
    s = heading.strip().lower()
    s = re.sub(r"[^\w\s-]", "", s)
    return re.sub(r"\s+", "-", s)


def headings(path: Path) -> set[str]:
    """Anchors a markdown file exposes, including GitHub's -1/-2 suffixes for
    duplicate headings."""
    found: set[str] = set()
    seen: Counter = Counter()
    in_fence = False
    for line in path.read_text().splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = re.match(r"^(#{1,6})\s+(.*\S)\s*$", line)
        if not m:
            continue
        base = slug(m.group(2))
        found.add(base if seen[base] == 0 else f"{base}-{seen[base]}")
        seen[base] += 1
    return found


# ------------------------------------------------------------------ marketplace

def check_marketplace() -> list[dict]:
    mp_path = ROOT / ".claude-plugin" / "marketplace.json"
    mp = load_json(mp_path)
    if mp is None:
        return []
    for field in ("name", "owner", "plugins"):
        if field not in mp:
            errors.append(f"{rel(mp_path)}: missing required field '{field}'")
    name = mp.get("name", "")
    if name and not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
        errors.append(f"{rel(mp_path)}: name '{name}' is not kebab-case")
    owner = mp.get("owner")
    if isinstance(owner, dict) and not owner.get("name"):
        errors.append(f"{rel(mp_path)}: owner.name is required")
    return mp.get("plugins", [])


# ---------------------------------------------------------------------- plugin

def check_plugin(entry: dict) -> None:
    name = entry.get("name", "<unnamed>")
    source = entry.get("source")
    if not isinstance(source, str) or not source.startswith("./"):
        warnings.append(f"plugin '{name}': source is not a local './' path - skipping local checks")
        return

    plugin_dir = (ROOT / source[2:]).resolve()
    if ROOT not in plugin_dir.parents and plugin_dir != ROOT:
        errors.append(f"plugin '{name}': source escapes the repo root")
        return
    if not plugin_dir.is_dir():
        errors.append(f"plugin '{name}': source path '{source}' does not exist")
        return

    manifest_path = plugin_dir / ".claude-plugin" / "plugin.json"
    manifest = load_json(manifest_path)
    if manifest is not None:
        if manifest.get("name") != name:
            errors.append(
                f"plugin '{name}': plugin.json declares name '{manifest.get('name')}', "
                f"which doesn't match the marketplace entry"
            )
        if not manifest.get("description"):
            errors.append(f"{rel(manifest_path)}: missing 'description'")
        version = manifest.get("version", "")
        if not re.fullmatch(r"\d+\.\d+\.\d+(?:[-+].+)?", str(version)):
            errors.append(f"{rel(manifest_path)}: version '{version}' is not semver")
        author = manifest.get("author")
        if not (isinstance(author, dict) and author.get("name")):
            warnings.append(f"{rel(manifest_path)}: no author.name")

    skills_dir = plugin_dir / "skills"
    if not skills_dir.is_dir():
        warnings.append(f"plugin '{name}': no skills/ directory found")
        return
    for skill_md in sorted(skills_dir.glob("*/SKILL.md")):
        check_skill(skill_md)


# ----------------------------------------------------------------------- skill

def parse_frontmatter(text: str, path: Path):
    """Return (keys, values) for top-level frontmatter keys. Deliberately
    simple: top-level keys are unindented, so indented continuation lines of a
    folded scalar can't be mistaken for keys."""
    if not text.startswith("---\n"):
        errors.append(f"{rel(path)}: missing YAML frontmatter")
        return None, None
    end = text.find("\n---", 4)
    if end == -1:
        errors.append(f"{rel(path)}: unterminated frontmatter block")
        return None, None

    keys: list[str] = []
    values: dict[str, str] = {}
    current = None
    for line in text[4:end].splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m and not line.startswith((" ", "\t")):
            current = m.group(1)
            keys.append(current)
            values[current] = m.group(2).lstrip(">|-").strip()
        elif current:
            values[current] += " " + line.strip()
    return keys, values


def check_skill(path: Path) -> None:
    text = path.read_text()
    skill_dir = path.parent
    keys, values = parse_frontmatter(text, path)
    if keys is None:
        return

    allowed = SPEC_KEYS | (CLAUDE_CODE_KEYS if ALLOW_CLAUDE_CODE_EXTENSIONS else set())
    unknown = sorted(set(keys) - allowed)
    if unknown:
        errors.append(f"{rel(path)}: unrecognised frontmatter key(s) {unknown}")
    non_spec = sorted(set(keys) - SPEC_KEYS)
    if non_spec and ALLOW_CLAUDE_CODE_EXTENSIONS:
        warnings.append(
            f"{rel(path)}: uses Claude Code extension(s) {non_spec} - this skill "
            f"can no longer be uploaded to claude.ai or packaged via the Skills API"
        )
    for required in ("name", "description"):
        if required not in keys:
            errors.append(f"{rel(path)}: frontmatter missing '{required}'")

    name = values.get("name", "")
    if name and name != skill_dir.name:
        errors.append(f"{rel(path)}: frontmatter name '{name}' doesn't match its directory '{skill_dir.name}'")
    if name and not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
        errors.append(f"{rel(path)}: name '{name}' is not kebab-case")

    listing = len(values.get("description", "")) + len(values.get("when_to_use", ""))
    if listing > DESCRIPTION_CAP:
        errors.append(f"{rel(path)}: description+when_to_use is {listing} chars, over the {DESCRIPTION_CAP} listing cap (it will be truncated)")
    elif listing > DESCRIPTION_CAP * 0.8:
        warnings.append(f"{rel(path)}: description+when_to_use is {listing} chars, near the {DESCRIPTION_CAP} cap")

    lines = len(text.splitlines())
    if lines > LINE_BUDGET:
        warnings.append(f"{rel(path)}: {lines} lines, over the ~{LINE_BUDGET}-line SKILL.md budget - consider splitting into reference/")

    check_links(skill_dir)


# ----------------------------------------------------------------------- links

LINK_RE = re.compile(r"\[[^\]]*\]\((?!https?:|mailto:|#)([^)\s]+)\)")


def check_links(skill_dir: Path) -> None:
    """Every relative link in the skill resolves - file exists and #anchor is a
    real heading. Plus: no reference/ file is orphaned from SKILL.md."""
    anchors: dict[Path, set[str]] = {}
    linked_from_skill: set[Path] = set()

    for md in sorted(skill_dir.rglob("*.md")):
        for target in LINK_RE.findall(md.read_text()):
            file_part, _, anchor = target.partition("#")
            dest = (md.parent / file_part).resolve() if file_part else md
            if not dest.is_file():
                errors.append(f"{rel(md)}: link to '{target}' - file does not exist")
                continue
            if md.name == "SKILL.md":
                linked_from_skill.add(dest)
            if anchor:
                if dest not in anchors:
                    anchors[dest] = headings(dest)
                if anchor not in anchors[dest]:
                    errors.append(f"{rel(md)}: link to '{target}' - no heading with that anchor in {dest.name}")

    for ref in sorted((skill_dir / "reference").glob("*.md")) if (skill_dir / "reference").is_dir() else []:
        if ref.resolve() not in linked_from_skill:
            warnings.append(f"{rel(ref)}: not linked from SKILL.md - Claude will never be told to open it")


def main() -> None:
    plugins = check_marketplace()
    for entry in plugins:
        check_plugin(entry)

    for w in warnings:
        print(f"WARNING: {w}")
    for e in errors:
        print(f"ERROR: {e}")

    if errors:
        print(f"\n{len(errors)} error(s), {len(warnings)} warning(s).")
        sys.exit(1)

    print(f"OK - {len(plugins)} plugin(s) validated, {len(warnings)} warning(s).")


if __name__ == "__main__":
    main()
