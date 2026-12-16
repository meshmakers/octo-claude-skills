### Changed

- **`octo-commit`** — CK model changelogs take fragments (AB#10896, Feature AB#10891): a branch that changes a CK model
  adds `changelog.d/AB<id>-<slug>.md` with a `target:` line naming the model's `CHANGELOG.md`;
  `octo-ckc ValidateVersion --changelog` writes the fragments into the section of the declared version and deletes them
  (new findings `OCTO-CK105`, `OCTO-CK106`, `OCTO-CK107`).
