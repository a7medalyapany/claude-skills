# claude-skills

Personal library of portable [Claude Code](https://claude.com/claude-code) skills —
domain standards evergreen enough to hold across projects, so they're written
once here instead of copy-pasted into every `.claude/skills/` folder and drifting
out of sync.

This repo is a **Claude Code plugin marketplace**: a `.claude-plugin/marketplace.json`
catalog listing one plugin per skill.

| Plugin | Command | What it covers |
|---|---|---|
| **[`frontend`](plugins/frontend)** | `/frontend:standards` | Senior front-end standards across nine domains — CSS, TypeScript, design systems, forms, client-side security, state & async, accessibility (WCAG 2.2 AA), performance (Core Web Vitals), and testing. Framework-agnostic. |

---

## Install

**Recommended — via the plugin marketplace.** Run these two lines inside any
project in Claude Code:

```
/plugin marketplace add a7medalyapany/claude-skills
/plugin install frontend@claude-skills
```

The skill is available in that project immediately — no restart. `/plugin update`
pulls new versions later instead of you re-copying files by hand. If the install
summary says `Run /reload-plugins to activate`, run that.

Prefer the terminal? The same thing non-interactively:

```bash
claude plugin marketplace add a7medalyapany/claude-skills
claude plugin install frontend@claude-skills
```

**Without the plugin system.** For a tool that reads `SKILL.md` directly, or a
plain `.claude/skills/` folder, copy the skill folder — it's self-contained:

```bash
git clone https://github.com/a7medalyapany/claude-skills.git
cp -r claude-skills/plugins/frontend/skills/standards \
      /path/to/your-project/.claude/skills/frontend-standards
```

Put it in `~/.claude/skills/` instead to have it available in every project on
your machine. Outside the plugin system the *folder name* becomes the command,
so the copy above gives you `/frontend-standards` — name the destination folder
whatever you want to type.

**Uploading to claude.ai.** The skill's frontmatter deliberately uses only
[Agent Skills](https://agentskills.io) spec fields (`name`, `description`,
`license`, `metadata`), so the same folder uploads to claude.ai and packages via
the Skills API without modification.

### Check it worked

Ask Claude `what skills are available?` — the skill should be listed. Or invoke
it directly with `/frontend:standards`.

---

## Using it

The skill loads automatically when Claude is writing, reviewing, refactoring, or
debugging UI code — including symptom-shaped questions that never name a
framework ("why doesn't `z-index` work here", "this modal detaches when I
scroll"). You don't need to invoke it by hand.

`SKILL.md` is a router: a symptom → rule → link table, a nine-domain index, and
a two-part pre-merge checklist. The detail lives in `reference/*.md`, which
Claude opens only for the domain a task actually touches, so the standing token
cost stays small.

**One design note worth knowing.** The pre-merge checklist is split into checks
Claude can verify by reading code, and checks it *cannot* (keyboard pass, 200%
zoom, real contrast, screen reader, field data). The second list is explicitly
marked never-tick-these — Claude is told to report them as unverified and name
who has to check them. A checklist an agent can't complete is a checklist an
agent will complete falsely, which is worse than not having one.

---

## Repo structure

```
claude-skills/
├── .claude-plugin/
│   └── marketplace.json          # catalog — lists every plugin in this repo
├── plugins/
│   └── frontend/
│       ├── .claude-plugin/
│       │   └── plugin.json       # plugin manifest (name, version, author)
│       └── skills/
│           └── standards/
│               ├── SKILL.md      # entry point — router + checklist
│               ├── evals/
│               │   └── evals.json    # trigger + behaviour test cases
│               └── reference/    # one file per domain, loaded on demand
│                   ├── css.md
│                   ├── typescript.md
│                   ├── design-systems.md
│                   ├── forms.md
│                   ├── security.md
│                   ├── state-and-async.md
│                   ├── accessibility.md
│                   ├── performance.md
│                   └── testing.md
├── scripts/
│   └── validate.py               # stdlib only, no setup
└── .github/workflows/validate.yml
```

Adding a skill later means adding another `plugins/<name>/` directory and one
more entry in `marketplace.json` — nothing about an existing plugin changes.

---

## Add a new skill

1. `mkdir -p plugins/<name>/.claude-plugin plugins/<name>/skills/<name>`
2. Write `plugins/<name>/skills/<name>/SKILL.md`. Keep it under ~500 lines and
   split detail into `reference/*.md` once it wouldn't be.
3. Write `plugins/<name>/.claude-plugin/plugin.json` — copy
   `plugins/frontend/.claude-plugin/plugin.json` as a template. Plugin skills are
   namespaced `plugin:skill`, so pick the two names to read well together —
   `frontend` + `standards` gives `/frontend:standards`, not
   `/frontend-standards:frontend-standards`.
4. Add an entry to `.claude-plugin/marketplace.json`'s `plugins` array.
5. `python3 scripts/validate.py` — the same check CI runs.
6. `claude plugin validate .` before tagging a release. This is the only check
   that runs against the real loader rather than a model of it.

### Conventions

- **Frontmatter stays inside the Agent Skills spec** — `name`, `description`,
  `license`, `metadata`, `compatibility`, `allowed-tools`. Claude Code accepts
  more (`paths`, `when_to_use`, `context`, …), but anything outside the spec is
  a hard error on claude.ai upload and Skills API packaging, which costs
  portability for a marginal gain. `scripts/validate.py` warns when a skill
  crosses that line; flip `ALLOW_CLAUDE_CODE_EXTENSIONS = False` to make it an
  error.
- **A Quick Reference row has to earn its recurring cost.** `SKILL.md` stays in
  context for the whole session. If the rule is something the model already does
  reliably, its absence wouldn't change the output — so it belongs in
  `reference/`, not in the table. Coverage is not the goal; delta is.
- **The description is the entire triggering mechanism.** Nothing in the body
  helps if the skill never loads. Name every concern explicitly, say it isn't
  limited to one framework, and include the symptom phrasings a user would
  actually type. Budget: `description` + `when_to_use` is truncated at 1,536
  characters in the skill listing.
- **`SKILL.md` says *what*, `reference/*.md` says *why*.** `SKILL.md` stays in
  context for the whole session, so every line is a recurring cost; a reference
  file is read once, when relevant, and needs enough reasoning to survive a case
  that doesn't look like the example.
- **Never write a check the agent can't perform.** Anything needing a browser,
  a keyboard, or field data goes in an explicit hand-back list, not a checkbox.
- **Framework-specific detail is an example, labelled as one,** with a pointer
  to confirm the current idiom against official docs — never hardcoded as if
  it's the only correct syntax.
- **Split `reference/` by domain, not by framework.** Per-framework files go
  stale independently; that's the thing "evergreen" is trying to prevent.

### Evals

Skills are measured, not eyeballed — seeing one trigger tells you Claude found
it, not that it changed anything. Test cases live in
`plugins/<plugin>/skills/<skill>/evals/evals.json`, with both should-trigger and
should-**not**-trigger prompts. Run the comparison loop with:

```
/plugin marketplace add anthropics/claude-plugins-official
/plugin install skill-creator@claude-plugins-official
```

then ask Claude to evaluate the skill with skill-creator. It runs each prompt
with and without the skill in isolated sessions and reports the delta in pass
rate, tokens, and time.

---

## Reference

[Plugin marketplaces](https://code.claude.com/docs/en/plugin-marketplaces) ·
[SKILL.md format](https://code.claude.com/docs/en/skills) ·
[Agent Skills spec](https://agentskills.io)

MIT licensed. Issues and PRs welcome, though this is a personal library first —
if a standard here disagrees with your team's, fork it rather than filing a
taste dispute.
