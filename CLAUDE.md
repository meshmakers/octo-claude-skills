# CLAUDE.md — octo-claude-skills

## What This Is

A Claude Code plugin providing skills for working with the OctoMesh platform. Users invoke skills like `/octo <natural language>` and Claude translates intent into `octo-cli` commands, data model exploration queries, build/devops operations, pipeline YAML, or development guidance — with confirmation for mutating operations.

## Plugin Structure

```
.claude-plugin/plugin.json   — Plugin manifest (name, version, metadata; $schema-validated)
.claude-plugin/marketplace.json — Marketplace listing (kept in version sync with plugin.json)
hooks/hooks.json              — SessionStart hooks (venv pre-warm, pwsh probe)
scripts/                      — repo maintenance: validate_skill_frontmatter.py (release gate),
                                check_skill_drift.py, generate_name_inventory.py, refresh_name_inventory.py,
                                scan_inventory_secrets.py (drift check, see below), launchd/ (refresh job template)
inventory/                    — names.json (name inventory), allowlist.json (accepted mentions + baseline),
                                sources.json (which repositories feed the inventory)
OWNERS                        — owning PO agent of every skill
tests/                        — unit tests with fixture skills and fixture source trees (python3 -m unittest)
.github/workflows/            — skill-drift.yml: tests, inventory scan, drift check, frontmatter on every PR
skills/
  octo/                       — Hub skill: octo-cli NL interface, CK/RT exploration, routing to siblings
    SKILL.md                  — Skill definition (frontmatter + operational guide)
    references/               — command-reference.md (full flag detail), environments.md (URLs per env),
                                temp-tenants.md (non-interactive temp-tenant lifecycle via client credentials)
    scripts/                  — Python explorers (ck_explorer, rt_explorer, gql_introspect,
                                pipeline_validate) + run_python.sh venv wrapper + _octo_common.py
  octo-devtools/              — Build, services (incl. non-interactive), infra, git, kind/Kubernetes
  octo-agent/                 — Debugging/investigation: CK internals, MongoDB, build chain, rollback
  octo-commit/                — Commit/PR workflow with Azure DevOps work-item linking
  pipeline-expert/            — ETL pipeline YAML authoring, nodes, DataContext, validation
  octo-mcp/                   — Developing/extending the OctoMesh MCP server (octo-mcp-service)
  refinery-studio/            — Angular development on the Data Refinery Studio frontend
  octo-operator/              — Kubernetes Communication Operator + octo-helm-core charts
  octo-app-builder/           — End-to-end OctoMesh app building: CK model → catalog → blueprint →
                                HTTP-API pipelines → operator-deployed Application workload
  octo-deploy/                — Promotion local → test-2: shared-catalog publishing (octo-ckc/octo-bpm),
                                <registry> image push, test-2 context/tenant setup, kubectl-free verify
  octo-ck-miro/               — UML class diagrams of all Construction Kits on a Miro board, read from
                                a given git branch of octo-construction-kit via `git show` (non-destructive)
  octo-logs/                  — Reading/tracing deployed-cluster logs in Dash0 via the mcp__dash0__* tools
                                (filters, D0QL error rates, cross-deployment tracing). No scripts, no creds.
                                references/ = clusters.md (datasets, attributes) + d0ql-cheatsheet.md
  octo-logs-setup/            — Setup / health check of the Dash0 MCP connection (claude mcp add + /mcp
                                OAuth login). Loki/LOKI_* credentials are obsolete.
```

## Python Script Development

All scripts **must** be invoked through the venv wrapper — never use `python` or `python3` directly:

```bash
bash skills/octo/scripts/run_python.sh skills/octo/scripts/<script.py> [args...]
```

The wrapper (`run_python.sh`) automatically creates a virtual environment in `scripts/.venv/`, installs dependencies from `requirements.txt`, and tracks an md5 hash to reinstall only when deps change. Status messages go to stderr so they don't corrupt `--json` output.

All scripts share `_octo_common.py` which provides:
- Reading the effective context from `~/.octo-cli/contexts.json` for endpoint URLs, tenant ID, and auth token — honoring `OCTO_CLI_CONTEXT` (same variable octo-cli's `--context` resolves to), falling back to the persisted active context. Export `OCTO_CLI_CONTEXT=<name>` to point both octo-cli and the scripts at one context without mutating global state (parallel-session safe).
- Building HTTP headers with Bearer token
- GraphQL query execution helpers

## Adding New Scripts

1. Import shared utilities from `_octo_common.py` (context, auth, GraphQL helpers)
2. Add any new dependencies to `scripts/requirements.txt`
3. Always invoke via `bash scripts/run_python.sh <your_script.py>`
4. Use `--json` flag convention for machine-readable output and `--first N` for pagination

## Verification / Testing

Verification scripts validate each layer of functionality:

```bash
bash skills/octo/scripts/run_python.sh skills/octo/scripts/_verify_step1.py   # Context + auth
bash skills/octo/scripts/run_python.sh skills/octo/scripts/_verify_step2.py   # CK explorer basics
bash skills/octo/scripts/run_python.sh skills/octo/scripts/_verify_step3.py   # CK explorer detail
bash skills/octo/scripts/run_python.sh skills/octo/scripts/_verify_step4.py   # GraphQL introspection
bash skills/octo/scripts/run_python.sh skills/octo/scripts/_verify_step5_e2e.py  # End-to-end
bash skills/octo/scripts/run_python.sh skills/octo/scripts/_verify_rt_explorer.py  # RT explorer
bash skills/octo/scripts/run_python.sh skills/octo/scripts/_verify_data_layer.py  # Data layer integration
bash skills/octo/scripts/run_python.sh skills/octo/scripts/_verify_e2e_real.py    # Real e2e with pipeline execution
```

These require a running OctoMesh environment and valid authentication.

Validate the plugin manifests **and** the skill frontmatter after any manifest or skill change:

```bash
claude plugin validate .                                                      # manifests only
bash skills/octo/scripts/run_python.sh scripts/validate_skill_frontmatter.py  # every SKILL.md
```

`claude plugin validate` does **not** parse skill frontmatter — it passes even when a `SKILL.md` has unparseable YAML. `validate_skill_frontmatter.py` is the check that catches it, plus the description/body budgets below.

## Skill Authoring

- **SKILL.md frontmatter description**: prose-first — one or two sentences stating what the skill does and the key use case FIRST, then a `Trigger on:` tail with the most important keywords. Keep the whole description **under 1200 characters** (Claude Code truncates the combined listing entry at 1536 chars; leave headroom). Highest-value triggers go earliest.
- **Always quote the description** (`description: "…"`). An unquoted YAML plain scalar ends at the first `": "`, so a `Trigger on: ` tail breaks the whole frontmatter; Claude Code then loads the skill with no description, which removes it from the model's skill listing — it stays reachable only via an explicit `/<name>`, and auto-routing from `/octo` silently stops working. Escape any inner `"` as `\"`.
- **SKILL.md body**: keep **under 500 lines** — the body is loaded into context every turn, so every line is recurring token cost. State what to do, don't narrate why.
- **Reference docs** in `references/`: detailed content that SKILL.md points to for drill-down (command flags, node properties, URL mappings). Keep SKILL.md as the operational overview; put exhaustive details in references — Claude loads them on demand.
- **Progressive drill-down**: exploration workflows go broad-to-narrow: models → types in model → type detail → instances → instance detail.
- **Accuracy**: every command, flag, parameter, node property, port, and version documented in a skill must be verified against the OctoMesh source repos or read-only `octo-cli <Command> --help` output before writing. Never document from memory.

## Owners, same-change rule and drift check (AB#6366, AB#9741)

- **Owners:** `OWNERS` maps every skill to its owning PO agent. A new skill gets an owner line in the same change; the drift check fails for a skill without one.
- **Same-change rule:** whoever changes behaviour a skill describes (cmdlet, octo-cli command or argument, pipeline node, documentation path, workflow) updates the skill in the same change.
- **Drift check:** run it before you push a skill change; CI (`.github/workflows/skill-drift.yml`) runs the same on every PR and push to `main`:

  ```bash
  python3 scripts/check_skill_drift.py --summary    # exit 1 on a name the inventory does not list
  python3 -m unittest discover -s tests -v          # fixture tests of the check and the generator
  ```

  The drift scripts use the standard library only and run with plain `python3`, not the venv wrapper.
- **A finding** means the skill names a cmdlet, parameter, command, argument, node or docs path that does not exist on the private repositories' `main` (or a `C:\dev` path, or a `<repo>/CLAUDE.md` pointer where the repository has AGENTS.md). Fix the skill. A deliberate mention (a removed name in a "replaces the removed …" note) goes into `inventory/allowlist.json` with a reason and the work item that decided it.
- **The inventory** (`inventory/names.json`) is generated, never edited by hand: `scripts/generate_name_inventory.py --monorepo <checkouts>`; the weekly `scripts/refresh_name_inventory.py` refreshes it. Schema, baseline and refresh details: README, section *Drift check*.

## Skills shipped as knowledge pages (AB#8490)

`octo-app-builder` and `pipeline-expert` (SKILL.md and `references/`) are also shipped to tenants as knowledge pages of the opt-in OctoMesh blueprint **System.Ai.Builder**. A generator in the OctoMesh AI services repository (`octo-ai-services`, `tools/SkillPages`, docs `docs/skill-pages.md`) cuts them at level-2 headings (large sections at level-3 headings) into at most 25 pages of at most 12,000 characters each, following a curated page plan. This repository stays the source; the pages are never edited by hand.

What this means when you change these two skills:

- **Headings are page boundaries.** A new or renamed `##` heading (or `###` heading inside a section the plan splits) makes the generator fail until the page plan places or excludes it. Prefer editing inside existing sections; when you restructure, say so in the PR so the page plan is updated in the same sync.
- **Size.** A section that grows past one page (12,000 characters with title and summary) cannot be placed; give long node descriptions `###`/`####` subheadings. `AnthropicAiQuery@1` (about 13,000 characters, no subheadings) is excluded for that reason today.
- **Links.** Link reference files relatively (`[text](references/x.md)` or `` `references/x.md` ``); the generator turns such links into page links. Absolute paths and machine-local paths (`/Users/<name>/...`) do not belong in a skill; home paths are replaced, internal host names and credential-like text make the generator refuse the page.
- **Sync.** After the skill PR is merged, run the generator in `octo-ai-services` against `origin/main` of this repository and open a PR there (procedure in its `docs/skill-pages.md`). Unchanged pages stay byte-identical, changed pages get a new version that cites this repository's file and commit.

## Hooks

`hooks/hooks.json` defines `SessionStart` hooks that pre-create the Python venv (so the first real script invocation is fast) and probe the PowerShell version. Hooks are silent on failure (`|| true`).

## Versioning

The `version` field in `.claude-plugin/plugin.json` is the release gate: users on a pinned version only receive updates when the version increases.

**Changes reach `main` through the daily docs batch** (octo-claude-pm `agent-operating-rules` §2.1, AB#9020):

- **Story branches do not bump the version and never edit `CHANGELOG.md`.** Leave `version` in `plugin.json`, `marketplace.json` and `.codex-plugin/plugin.json` as it is on `main`, and add your entry as ONE new changelog fragment `changelog.d/AB<id>-<slug>.md` (`<id>` the work item, `<slug>` lower-case letters, digits and single hyphens; a regular file directly in `changelog.d/`). Its first line is the section, exactly one of `### Added`, `### Changed`, `### Deprecated`, `### Removed`, `### Fixed`, `### Security`; then the entry text as before (a bullet with a bold skill name or title and the reason). No heading, heading underline, code fence or HTML comment in the entry, also not after list or blockquote markers; no carriage return or other control character; blank lines are space and tab only. Never edit, delete or rename a fragment that is already on `main` (add a new one). The format is the one of octo-claude-pm (`agent-operating-rules`, `references/docs-batch-and-plugin-release.md`, AB#10897). Push the story branch `<user>/AB#<id>_<desc>` **without opening a pull request**, and name repository and branch in a comment on the story.
- **The batch sets the version.** The docs batch (`/docs-batch` in octo-claude-pm) merges the pushed story branches into `docs/batch-<date>`, sets the version once (the next patch after `main`) in all three manifests (`.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.codex-plugin/plugin.json`), writes every fragment of the batch into that version's section of `CHANGELOG.md` (grouped by section, then work item id and file name) and deletes the fragments, so two story branches of one batch never meet in `CHANGELOG.md`. A branch with a broken fragment is left out of the batch (named with the reason). A bump on a story branch is dropped by the batch. Lines an older branch wrote under `## [Unreleased]` are still taken along; new branches write fragments. A minor or major release is set in the batch PR by hand.
- **The batch PR is the one pull request per day.** A single PR outside the batch needs the developer's go (octo-claude-pm verify gate, `override-docs-batch`).

Keep `marketplace.json`'s plugin entry version in sync for clarity — but note that when both files declare a version, **`plugin.json` wins** per the Claude Code plugin spec.

Run both `claude plugin validate .` and `scripts/validate_skill_frontmatter.py` before pushing a story branch; the batch runs the same two checks again on the merged result.

## Naming Conventions

| Pattern | Meaning |
|---------|---------|
| `_*.py` | Internal/verification scripts (not direct user entry points) |
| `*.py` (no prefix) | Public scripts invoked by the skill (ck_explorer, rt_explorer, gql_introspect, pipeline_validate) |
| `_octo_common.py` | Shared library module imported by all scripts |
