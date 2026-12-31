### Changed

- **`octo`, `octo-agent`** — blueprint snapshots: `PreviewBlueprintUpdate`, `UpdateBlueprint` and `InstallBlueprint` say
  whether the change can be undone, `ListBlueprintSnapshots` and `GetBlueprintSnapshot` show the overwritten values, and
  `--allow-without-snapshot` runs without saving them. The statements that nothing is ever saved are corrected.
