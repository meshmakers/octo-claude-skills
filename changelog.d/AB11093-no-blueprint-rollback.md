### Fixed

- **`octo`, `octo-agent`, `octo-mcp`** — no skill promises a blueprint rollback or an automatic backup any more (AB#11093,
  Feature AB#11092): the commands and the `-nb` flag it named do not exist in `octo-cli`. The skills now say that a blueprint
  update cannot be undone, that the way back is a `Dump` before the update and a `Restore`, and that everything written after
  the dump is lost. The history modes match the code (`Initial`, `Update`, `Migration`, `ReApply`).
