### Changed

- **`octo-commit`, `CLAUDE.md`** — changelog fragments instead of `## [Unreleased]` lines (AB#10897, Feature AB#10891):
  story branches in `octo-claude-skills` and branches in `octo-claude-pm` add ONE file `changelog.d/AB<id>-<slug>.md`
  (first line the section, then the entry) and never edit `CHANGELOG.md` or the version; the docs batch writes the
  fragments into its version section and deletes them, so two story branches of one batch no longer conflict in
  `CHANGELOG.md`. `octo-commit` names the fragment way for both repositories and says that `octo-claude-biz` keeps its
  per-PR version bumps.
