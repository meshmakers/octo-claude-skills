### Fixed

- **Name inventory refresh** — Sustain Feature of the quarter in force (AB#11371, Feature AB#5956):
  `scripts/refresh_name_inventory.py` reads octo-claude-pm's `teams.json` → `sustain.quarters` (one entry per quarter
  with its first day `from`) and files drift Bugs and failure comments under the Sustain Features of the entry in force
  on the run date (UTC), never under a quarter that has not started; the flat `sustain.features` of an older plugin is
  still read. Tests: `tests/test_refresh_name_inventory.py` (last day of a quarter, first day of the next, before the
  first quarter, the old shape).
