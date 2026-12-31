# Changelog

All notable changes to the octo-claude-skills plugin. Format loosely follows [Keep a Changelog](https://keepachangelog.com/).

## [0.28.35] — 2026-12-31

### Added

- `octo`: the command `GetIndexStates` (failed, missing and unknown indexes of the CK models of a tenant, exit codes, repair with a new model version) and the column INDEXES of `LibraryStatus`.

- **`octo`** — command reference for `GetIndexUpgradeState` and `StartIndexUpgrade` (AB#9301): options, target tenant,
  `-all`, JSON fields, exit codes and who may start while the build window is closed. It also says when a manual start on
  a shared cluster is not allowed yet, and that a refused start does not mention a job that already runs.

## [0.28.34] — 2026-12-21

### Added

- **`octo-deploy`** — pointer to `octo-ckc -c Unpublish` (AB#5433): a premature CK model publish can be withdrawn (dry run by default, dependents block it, the version number is burned, `-f` applies, the public catalog also needs a reason `-rs`).

### Security

- **`pipeline-expert`** — MCP server allow-list of the mesh adapter (AB#11165): `references/node-reference-mesh.md` says that `McpToolCall@1`, `LlmQuery@1` and `AnthropicAiQuery@1` send a service-account or delegated token only to an MCP server on the adapter's allow-list `OCTO_ADAPTER__MCPSERVERALLOWLIST` (chart value `mcpServerAllowList`, set only by the cluster value `operator.mcpServerAllowList` of the communication operator), which is empty by default. `McpToolCall@1` now requires `aiConfigurationName`, refuses a node `mcpServerUrl` and runs only as a service account the pipeline links with `Uses`; until a cluster lists its MCP service it fails closed (the shipped System.Ai.Knowledge pipelines included), and the LLM nodes run without MCP tools.

## [0.28.33] — 2026-12-18

### Changed

- **`octo-commit`** — CK model changelogs take fragments (AB#10896, Feature AB#10891): a branch that changes a CK model
  adds `changelog.d/AB<id>-<slug>.md` with a `target:` line naming the model's `CHANGELOG.md`;
  `octo-ckc ValidateVersion --changelog` writes the fragments into the section of the declared version and deletes them
  (new findings `OCTO-CK105`, `OCTO-CK106`, `OCTO-CK107`).

- **`octo-commit`, `CLAUDE.md`** — changelog fragments instead of `## [Unreleased]` lines (AB#10897, Feature AB#10891):
  story branches in `octo-claude-skills` and branches in `octo-claude-pm` add ONE file `changelog.d/AB<id>-<slug>.md`
  (first line the section, then the entry) and never edit `CHANGELOG.md` or the version; the docs batch writes the
  fragments into its version section and deletes them, so two story branches of one batch no longer conflict in
  `CHANGELOG.md`. `octo-commit` names the fragment way for both repositories and says that `octo-claude-biz` keeps its
  per-PR version bumps.

- **`octo-mcp`** — the aggregation tools of the MCP server are bounded by the engine's `RuntimeAggregationBound`
  (AB#11256) instead of a count query of their own: new settings `DynamicTools:AggregationBound:MaxEntities` and
  `DynamicTools:AggregationBound:MaxGroups`, error `ASSET1009`; `DynamicTools:MaxAggregationEntityCount` is a
  deprecated alias.

### Fixed

- **`octo`, `octo-agent`, `octo-mcp`** — no skill promises a blueprint rollback or an automatic backup any more (AB#11093,
  Feature AB#11092): the commands and the `-nb` flag it named do not exist in `octo-cli`. The skills now say that a blueprint
  update cannot be undone, that the way back is a `Dump` before the update and a `Restore`, and that everything written after
  the dump is lost. The history modes match the code (`Initial`, `Update`, `Migration`, `ReApply`).

- **Name inventory refresh** — Sustain Feature of the quarter in force (AB#11371, Feature AB#5956):
  `scripts/refresh_name_inventory.py` reads octo-claude-pm's `teams.json` → `sustain.quarters` (one entry per quarter
  with its first day `from`) and files drift Bugs and failure comments under the Sustain Features of the entry in force
  on the run date (UTC), never under a quarter that has not started; the flat `sustain.features` of an older plugin is
  still read. Tests: `tests/test_refresh_name_inventory.py` (last day of a quarter, first day of the next, before the
  first quarter, the old shape).

## [0.28.32] — 2026-12-16

### Added

- **`octo`** — mirror roles and the narrow CD role (AB#10048, Feature AB#5701): `references/command-reference.md` documents `GetClientMirrorRoles` / `SetClientMirrorRoles` (flags `-id`, `-r`, `-clear`, `-apply`, `-j`; dry run by default; caller rule, deny-list, managed vs hand-set vs declined roles) and that CD deploy clients need only `WorkloadDeployment` (System.Identity.Bootstrap 1.14.0, System.Communication 4.26.0); `SKILL.md` lists both commands in the identity table.
- **`pipeline-expert`** — `schemaEnforcement` of `AnthropicAiQuery@1` and `LlmQuery@1` (AB#10917): rows in both parameter tables of `references/node-reference-mesh.md` and a paragraph after *Guaranteed JSON*: `provider` (default, unchanged) or `validateOnly` (no schema sent in the first and repair calls; local repair, validation and repair calls unchanged), when to use it, and the automatic validate-only of the Anthropic Messages API for a schema with more than 24 optional or 16 union-typed properties (one Info line; at 24/16 unchanged; OpenAI-compatible endpoints keep their schema).
### Changed

- **`octo`** — bot job API (AB#10948, Feature AB#5706): `references/command-reference.md` says which commands run through
  the asynchronous `System.Bot/TenantRepository` methods (`Dump`, `ExportArchiveData`, `ImportArchiveData` in the tenant of
  the context), that downloads use `<tenant>/v1/jobs/download`, that `Restore` and the job types without an operation handle
  stay on the deprecated job API, and that such a command logs one deprecation warning per endpoint.
### Changed

- **`octo-mcp`** — tool names and agent tool lists (AB#11110): step 9 of the tool checklist (unique, `^[a-zA-Z0-9_-]+$`, at most 37 characters; the exception list `KnownOverLongNames` in `ToolNameRulesTests.cs`, today only `add_active_directory_identity_provider`, not renamed) and a section *Server Name and Agent Tool Lists*: `octo-claude-pm` ships no OctoMesh server; each developer registers the user-scope server `octomesh-knowledge` (`claude mcp add --transport http -s user`, then `/mcp` login), agents list `knowledge_search` and `knowledge_get` by name with no wildcard, agent-named tools keep to 39 characters under the 25-character prefix `mcp__octomesh-knowledge__`, and the server instructions' fallback when the tools cannot be called.
### Fixed

- **`octo`** — the explorer scripts send bounded queries (AB#11137, Feature AB#8793): every connection of every GraphQL query in `skills/octo/scripts/` carries `first` (at most 1000), nested connections included - the outbound association records of `rt_explorer.py get` (paged with `after`, so all of them are read), entity attributes, the rows (paged) and cells of `rt_explorer.py query`, the CK models, types and enums of `ck_explorer.py` (paged; `type`/`preflight` now find a type beyond the first 200 and load its detail by `ckId`) and the queries of `_verify_data_layer.py`. A shared pager `fetch_pages` in `_octo_common.py` reads more than 1000 items page by page; `--first` accepts only whole numbers of at least 1 and a value above 1000 is read in pages; a cut-off of a nested connection is printed as a warning. Under the asset repository's query guard in mode `Enforce` the scripts are no longer refused with `ASSET1007`. New test `tests/test_octo_script_queries.py` fails on any connection in a script query without `first` (or with a literal outside 1..1000) and tests the pager. The `octo` `SKILL.md` sentence on `first` now describes all connection levels.

### Changed

- **`octo`, `pipeline-expert`** — bounded queries (AB#10747, Feature AB#8793): `octo` `SKILL.md` says every runtime query sets `first` (or selects only `totalCount`), also for `aggregation`/`fieldAggregations` of an entity connection, and points to the public *Query Limits* page instead of copying limits. `pipeline-expert` `SKILL.md` asks for `take` and `skip` on `GetRtEntitiesByType@1`/`GetQueryById@1` and points to the same page; the examples in `references/node-reference-mesh.md` (cross-tenant reads) and `references/pipeline-examples.md` (`GetQueryById@1`, `GetRtEntitiesByType@1` with `IN` filters) set `take`, as do the pipeline examples in `octo` `references/command-reference.md` (ImportRt) and `octo-app-builder` `references/http-api-pipelines.md` (lookup by `RtId`).

## [0.28.31] — 2026-12-11

### Added

- **`pipeline-expert`** — `Sort@1` and `Take@1` (AB#9942, AB#9943, Feature AB#5953): new `### Sort@1` and `### Take@1` sections in `references/node-reference-sdk.md` (after `GroupBy@1`: keys and directions, stability, type order, null/missing last, count/skip bounds, `countPath`/`skipPath` rule, missing or non-array input, deploy-time rejection when the controller's `EnablePipelineSchemaValidation` is on, a Sort@1 + Take@1 "top N" example) and both nodes in the Transform list of `SKILL.md`. The two new `###` headings are page boundaries of the System.Ai.Builder page plan.
- **`octo-devtools`** — integration tests in WSL (AB#10442): new paragraph in `SKILL.md` on `lane_test`/`base_test` running the container-based test projects (engine-mongodb, asset-repo) inside a WSL 2 distro when the daemon enables `tests.wsl`: one-time setup listed by `setup_check`, committed `HEAD` only, failure cases, the host per project in `job_status`, and `testHost: "windows"` as a per-run fallback.
- **`pipeline-expert`** — `Fail@1` in the Control Flow tables of `SKILL.md` and `references/node-reference-sdk.md`:
  ends the whole run as failed on purpose with `message` or `messagePath`, optional `code` (fixed format
  `<code>: <message>`) and `conditionPath` (fails only on boolean `true`); ends the run also inside `ForEach@1` with
  `continueOnError: true`, keeps OutputData set before (also on a leased run), masks secrets, strict schema, one warning line (AB#9941).

### Changed

- **`octo-commit`** and the README no longer mention CodeRabbit (AB#10732, decided by Reimar Klammer 2026-12-09): the review app of octo-claude-pm (`meshmakers-review[bot]`) is the only automated review; with `octo-claude-pm` installed its `agent-operating-rules` §2.3 decide the review rounds (the app approves a head only after the recorded local review). The title format rule stays; without the plugin the skill waits for the repository's automated review, if any.
- **`pipeline-expert`** — `LlmQuery@1` `keySource: Central` (AB#10733): `references/node-reference-mesh.md` gets the `keySource` row, a section *Central key* (the AI service's LLM gateway, the pipeline service account token, the fail-closed rules: Anthropic only, no `apiKey`/`baseUrl`/`providerEndpoint` on the AiConfiguration, a valid gateway URL; gateway refusals; `continueOnError` honoured), the temperature range 0.0-2.0 and two migration bullets (`keySource: Central` stays, temperature range).
### Added

- **`pipeline-expert`** — `Gzip@1` and `Gunzip@1` (Feature AB#9505): new `### Gzip@1 / Gunzip@1` section in `references/node-reference-sdk.md` (before `ConvertDataType@1`: properties and defaults, base64 byte representation, strict encodings, `maxOutputBytes`, error codes, strict schema, a verify-before-store example with `If@1` and `Fail@1`) and both nodes in the Transform list of `SKILL.md`. The new `###` heading is a page boundary of the System.Ai.Builder page plan.

## [0.28.30] — 2026-12-09

### Changed

- **`octo-mcp`** — section "Entity Query Paging" (AB#9101, AB#10356, Feature AB#8793): the children per node of `get_association_tree` are paged (`childTake`, default 100, maximum 1000; `childPaging` per target type; continuation with `navigate_associations`; `maxDepth` at most 5, configurable); the aggregation tools count the matching entities first and refuse above `DynamicTools:MaxAggregationEntityCount` (default 1000); the groups of `query_entities_grouping` and of a persisted grouping query are paged with `take`/`skip`.
- **`octo`** — octo-cli output is masked by default (AB#6695, Feature AB#5953): the Secrets Rule in `SKILL.md` says that `AuthStatus` masks the access token, its signature and the refresh token and `GetAdapter` masks the credentials of the adapter and pipeline configurations, that the opt-in flags `--show-token` (`-st`) and `--show-secrets` (`-ss`) are never used in an agent session, that plain `AuthStatus` renews an expired token without printing it when there is a refresh token (a client_credentials context runs `LogInClientCredentials` again), and points to octo-claude-pm's `agent-operating-rules` when that plugin is installed. `references/command-reference.md` lists both flags in the `AuthStatus` and `GetAdapter` sections and notes that `-ss` of `GetAdapter` is not `--secret-stdin`.
- **`pipeline-expert`** — read cap of runtime reads (AB#8911, Feature AB#8793): new paragraph at the top of "Extract Nodes" in `references/node-reference-mesh.md` on the mesh adapter's `RuntimeReadGuard` options `DefaultTake`, `MaxResultTake` and mode `Enforce` for `GetRtEntitiesByType@1` and `GetQueryById@1` (`GetRtEntitiesByWellKnownName@1` is never capped), the error code `RUNTIME_READ_UNBOUNDED`, the validation warning `RUNTIME_READ_WITHOUT_TAKE` and the recommended page size (`take` of at most 1000, or at most `MaxResultTake` when the operator set a lower one, with `skip` advanced by the entities returned). No new `###` heading.
- **`pipeline-expert`** — `Math@1` `roundingMode` (AB#10644): the `Math@1` table in `references/node-reference-sdk.md` documents `roundingMode` for `Round`: `ToEven` (default, banker's rounding on double) or `HalfUp` (commercial, on decimal, away from zero; exact up to 15 significant digits; NaN, Infinity or \|x\| > 7.9e28 skipped with a warning; `decimalPlaces` outside 0..28 fails the node).
### Added

- **`pipeline-expert`** — `Count@1` (AB#9944, Feature AB#5953): new `### Count@1` section in `references/node-reference-sdk.md` (after `Take@1`: integer result, empty/missing/null give 0, non-array input fails naming the node path, missing or empty `targetPath` and unknown properties rejected at deploy when `EnablePipelineSchemaValidation` is on, a Sort@1 + Take@1 + Count@1 "top N with count" example). The new `###` heading is a page boundary of the System.Ai.Builder page plan.

## [0.28.29] — 2026-12-04

## [0.28.28] — 2026-12-02

### Fixed

- Move the Codex manifest to `.codex-plugin/plugin.json`, where codex-cli reads it (a root `plugin.json` is not read),
  at the version of `.claude-plugin/plugin.json`, with an empty `.codex-plugin/hooks.json` so Codex does not run the
  Claude session-start hooks (AB#10298).

## [0.28.27] — 2026-12-02

### Added

- **`pipeline-expert`** — `GenerateAndStoreReport@1` in `references/node-reference-mesh.md`: new property `outputFormat` (`Pdf`, `PdfA`, `Xlsx`, `Docx`) with the confirmation and failure behaviour per format and an example with `GetFileSystemContent@1`; `reportDefinitionUri` and `reportFileNamePrefix` are required (the node fails without them), `relatedRtId` and `relatedCkTypeIdPath` are listed, and the response shape is named (AB#8682).
- **`octo-app-builder`** — `references/ck-model-syntax.md` gains the section "Record owners: one owner or an owner list" (AB#9436): `ownerAttributePath` on a `String` or, new, a `StringArray` attribute (several owners per record, engine 3.5.90 or later), where owned-only policies apply, the owner-scoped caller cannot change owners (message 10106), the CK method keeps the list current, the owner attribute cannot be `Hidden`/`MethodOnly` (message 105), and the move from one String owner to a list.

### Changed

- **`octo-devtools`** — new section "Agent instruction files (AGENTS.md)": questions about agent instructions, `AGENTS.md` and `Test-OctoAgentDocs` go to the octo-tools readme, section "Agent instruction files"; the skill lists only the cmdlet names and copies no rule list. "Not covered here" points to octo-tools `AGENTS.md` instead of its `CLAUDE.md`, which is a shim now.

## [0.28.26] — 2026-12-02

### Added

- Add a portable Codex package and route the OctoMesh workflows through installed sibling skills and the configured client connectors (AB#10298).

## [0.28.25] — 2026-11-30

### Fixed

- **`pipeline-expert`** — the Dash0 example query of `Logger@1` in `references/node-reference-sdk.md` reads the tenant from `log_attributes['TenantId']`; `attributes[...]` is no column of the Dash0 `logs` table and the query failed (AB#9336).
- **`octo-operator`** — the skill named the operator's `CLAUDE.md` as the source of its agent docs; that file is now a shim, so `SKILL.md` and `references/operator-internals.md` name `AGENTS.md` + `docs/` (AB#9741).

### Added

- **Name inventory** — `inventory/names.json` refreshed with `scripts/refresh_name_inventory.py`: it now lists `PostgreSqlWrite@1` and the nodes, cmdlets and octo-cli commands merged since 2026-11-27 (AB#9741).

- **`pipeline-expert`** — `PostgreSqlWrite@1` (AB#10173, Feature AB#8674): new `### PostgreSqlWrite@1` section in `references/node-reference-mesh.md` (after `SftpUpload@1`) and a Load table row in `SKILL.md` (in the `SftpUpload@1` row), checked against `Sdk.PostgreSqlNodes`. The new `###` heading under "Load Nodes" is a page boundary of the System.Ai.Builder page plan.
- **Drift check** — `scripts/check_skill_drift.py` no longer reports PowerShell script file names as unknown cmdlets: a `Verb-Noun` after a path separator (`/`, `\`) or directly before `.ps1`/`.psm1`/`.psd1` is a file name (AB#9919). New fixture test: `src/scripts/Install-Foo.ps1` and `.\Remove-Bar.ps1` give no finding, a bare unknown `Remove-Bar` still does.
- **`octo-operator`** — names the kind test-cluster scripts again (`src/scripts/Create-KindTestCluster.ps1`, `src/scripts/Remove-KindTestCluster.ps1`); the AB#9798 paraphrase existed only for the false finding (AB#9919).

## [0.28.24] — 2026-11-27

### Fixed

- **`octo-app-builder`, `pipeline-expert`** — builder page findings of the guided test-2 session (AB#8493): the draft loop checks with `get_adapters` that the target adapter is deployed and `Online` before `validate_pipeline_definition` and otherwise asks the developer (the builder never changes adapters); a new tenant needs its deployment site deployed (`DeployDeploymentSite`) before its adapter (`DeployWorkload`), named as a developer action in the loop, the prerequisite checks and the deployment workflow; `import_runtime_model` takes only an uploaded file (`prepare_file_upload` plus an HTTP `PUT`), so a builder without an HTTP client hands the runtime model to the developer for `octo-cli -c ImportRt -f <file> -w`; every type attribute is required unless marked `isOptional: true`, and no validation tool reports a required attribute a pipeline leaves out; `attributeName` in entity updates is the camelCase name `get_type_schema` lists (`name: DueDate` → `dueDate`) — HTTP API patterns 1 and 3, the blueprint type example, the `CreateUpdateInfo@1` reference, the DataContext guide, the pipeline examples and the method-handler example now use it consistently; the HTTP route dry run carries a known-limitation line (AB#10015).

### Changed

- **`octo-agent`** — new sections in `references/ck-model-internals.md` (AB#6357): "CK Language 2 and range retention" (`ckLanguage: 2`, range retention as compiler default with `OCTO-CK300`, `minEngineVersion` and message 126, catalog roots `ck-models/v2`/`v3`, version-less `RtCkId` and analyzer OM1005, the shared-environment gate; each row points to its octo-construction-kit-engine `docs/` file, no version numbers copied) and "Import guard and re-validation" (embedded-import guard decisions, missing-dependency retry, `ResolveFailed` re-validation and explicit `ImportCk` downgrade with their INFO/WARN/DEBUG lines, checked against the octo-construction-kit-engine-mongodb source; pointer to its `docs/ck-model-import.md`). Example versions are marked as examples and the skill names where the current ones are read. `references/build-system.md` no longer copies the build order (it missed `octo-communication-sdk` and `octo-plug-dilos`): it points to `OctoBuildOrder.psm1` with `Get-OctoBuildOrder`/`Get-OctoPinnedBuildOrder` and keeps only the reasons for the two slots that matter in diagnosis.
- **`octo-devtools`** — `references/workflows.md` sections 2a (inner loop) and 12 (release preparation) name the lane the same way on every step (`-branch branches/main`), with a note for a profile loaded inside the main checkout (AB#6353). `references/command-reference.md` documents the `Start-Octo` parameters `-httpActivatorWorkloadAddressTemplate` and `-TenantDatabasePrefix` (AB#6353). New: the read-only build doctor `Test-OctoBuildChain` (command reference, and the NU1101/NU1102 mapping in `SKILL.md` runs it before a full `Invoke-BuildAll`) (AB#6353).
- **`octo-operator`** — `references/operator-internals.md` points to `AGENTS.md` of `octo-communication-controller-services` (its `CLAUDE.md` is now a shim) (AB#6353).
- **Name inventory** — `inventory/names.json` refreshed against the private repositories (2026-11-27, AB#6353).
- **`octo-devtools`, `octo-mcp`, `refinery-studio`** — no machine-local `C:\dev\...` paths any more: the kind runbooks are named as `kubernetes/README.md` and `kubernetes/QUICKSTART.md` in the `octo-tools` repository, the other paths relative to their repository (AB#9800); the path-conversion comment in `octo-devtools/scripts/run_pwsh.sh` uses placeholders (AB#6353). The six drift-baseline entries of AB#9800 are removed from `inventory/allowlist.json`.

## [0.28.23] — 2026-11-27

### Changed

- **`octo-devtools`** — refreshed against octo-tools `main` (AB#6353): the removed per-environment login helpers, the admin-panel debug-client cmdlet and the frontend build cmdlet are gone; `Register-OctoCliContext` is the login (installations from `installations.json`, multi-tenant `-TenantId`, context `<installation>[_<suffix>]_<tenant>`). New build strategy: `Invoke-BuildRange` is the inner loop (`-WhatIf`, `-verifyTests`, `-include`/`-exclude`, `-stopServices`/`-ignoreRunningServices`, `-purgeStaleCache`, `-Json`), `Invoke-BuildAll` the full reset (NU1101/NU1102 on `999.0.0`, pull, branch switch), `Invoke-Build` one repo; the build order points to `OctoBuildOrder.psm1` only; tests through `Invoke-OctoTestRun`. New sections "When the octo-devstack MCP server is available" (cmdlet → `lane_*`/`stack_*`/`service_*` tools, shared-stack lease) and "Not covered here"; newly documented `Request-BreakGlassKubeConfig`, `Get-RancherKubeConfig`, `Test-OctoEncryption`, `Invoke-IdentityOverlay`, `Get-OctoToolsConfig`, `Sync-Submodule`, `Invoke-OctoTenantSweep`, `Get-CiWasteReport`. docker-compose infrastructure marked deprecated (kind is the supported local infrastructure); "publish my work" no longer maps to `Push-AllGitRepos`. Stale octo-devstack tool names (`env_create`, `build_start`, `env_remove`) replaced.
- **`octo-agent`** — the build guidance uses `Invoke-BuildRange` (no more "only `Invoke-BuildAll` propagates packages"), the build order points to `OctoBuildOrder.psm1`, the default `Start-Octo` service list matches `Start-Octo.psm1` (platform services instead of the retired admin panel; port table adds platform services), CS8032/CS8785 with `dotnet build-server shutdown`, and an optional octo-devstack diagnosis route (AB#6357, partial).
- **`octo-operator`** — the kind test-cluster scripts of the operator repository are named as scripts in `src/scripts/`, not as cmdlets (AB#9798).
- **`octo-deploy`** — `references/test-2-environment.md` no longer names the removed test-2 login helper (AB#9799).
- **Drift baseline** — the 22 allow-list entries of AB#6353, AB#9798 and AB#9799 are removed; the four skills pass the drift check without them.

## [0.28.22] — 2026-11-26

### Added

- **`octo-app-builder`** — new reference `references/ck-model-syntax.md` (AB#9366): CK model source syntax for enums (`enums:`, `key`/`name` rules, `valueType: Enum` + `valueCkEnumId`), association roles (`associationRoles:` with the five required keys, used from a type's `associations:` with `targetCkTypeId`; origin = the declaring type gets `outboundName`/`outboundMultiplicity`, the target `inboundName`/`inboundMultiplicity`) and multiplicities `ZeroOrOne`/`One`/`N` with their runtime checks and messages (mandatory outbound `One` on create, at most one, no removal of a mandatory one, declared types only), the compile errors `validate_ck_model` reports, a complete model (enum, mandatory 1:N, optional self-association) and the public JSON schemas as the reference for all other keys. Checked against the CK compiler and runtime engine; every example passes `validate_ck_model`. Linked from `SKILL.md` and `blueprint-authoring.md`; a new file for the System.Ai.Builder page plan (page `app-ck-model-syntax`).
- **`octo-app-builder`** — new reference `references/custom-frontend.md` (AB#9369): an own Angular app from `meshmakers/template-repo` — when to use it instead of the operator-deployed Application workload (and that the builder's no-code mandate concerns tenant drafts, not the developer's repository), the steps with the MCP tool of each (`knowledge_search`, `search_types`/`get_type_schema`/`query_entities`, `add_authorization_code_client` + `add_scope_to_client`, `get_custom_app_template_manifest`/`plan_custom_app_scaffold`/`apply_custom_app_scaffold`/`list_kendo_components`, `export_runtime_graphql_sdl` with the `X-Transfer-Id`/`X-Transfer-Key` download) and the steps that stay local with the reason (`git clone`, `./init.sh`, certificate, Telerik licence, `npm`), and four current tool gaps with their workaround: scaffold paths under `src/custom-app/` after `init.sh` (AB#9355), the ignored `--schema` hint of the schema export (AB#9356), the scaffolded service importing `Get<Page>GQL`/`Get<Page>Query` while codegen generates the `Dto` names (AB#9789), no MCP tool for the service URLs of a hosted installation (AB#9406). Checked against template-repo `bf5b3bb` and octo-mcp-service `18846b6`. Linked from `SKILL.md`; a new file for the System.Ai.Builder page plan (page `app-custom-frontend`).

### Changed

- **`octo-deploy`** — the CK v2 shared-environment gate (`SKILL.md` step 1 and pitfall 9, `references/publishing.md`) names "a shared environment" instead of the test cluster: the rule holds for every shared environment, and the System.Ai.Builder knowledge pages refuse internal cluster names (AB#8777).
- **`pipeline-expert`, `octo-app-builder`** — one `generateRtId` rule, checked against `CreateUpdateInfo@1` and `CreateAssociationUpdate@1` of the Mesh Adapter (AB#9367): `generateRtId: true` creates an id only when `rtIdPath` is set and empty, puts it into the update item and never into `rtIdPath`. Fine for a new entity whose id a later node reads from its update item (the HTTP API create pattern, now with a one-line reason); never point an association at the `rtIdPath` of such a node; parent/child, associations and upserts resolve ids with `GetOrCreateRtEntitiesByType@1`. The unscoped "never `generateRtId`" sentences are scoped; the billing example gets the `rtIdPath` its association needs, the slot-booking example drops the flag (without `rtIdPath` it did nothing).
- **`octo-app-builder`, `pipeline-expert`** — the reference sections point to the knowledge pages a tenant gets with the opt-in blueprint `System.Ai.Builder` (start pages `app-index` and `pipeline-index`, `knowledge_search` / `knowledge_get`, cited as `[slug]`) for an MCP client without the skill files (AB#8779).
- **`pipeline-expert`** — `references/node-reference-mesh.md`, `LlmQuery@1`: the Ollama endpoint example names `https://<ollama-host>:11434/v1` (the host as the adapter reaches it; plain `http` works for loopback only) instead of a loopback address; the knowledge-page content guard refuses loopback addresses, and on a tenant the adapter is not the developer machine (AB#8779).
- **`pipeline-expert`** — `SumAggregation@1`: `filterPath` and `comparisonValue` are required keys of every aggregation item (`required` members of `SumAggregationItem`; `null` means no filter), so `validate_pipeline_definition` refused the billing example (section 5 of `references/pipeline-examples.md`) with "Required properties [filterPath, comparisonValue] are not present". The example and the node reference now set both to `null`; the billing example validates against the Mesh Adapter schema (AB#9367).

## [0.28.21] — 2026-11-26

### Fixed

- **Drift check and weekly refresh** (AB#9840) — a cmdlet renamed away from a verb outside the approved list (e.g. the last `Clone-*` cmdlet) no longer lets a stale mention pass: `OCTO_TOOLS_VERBS` keeps those verbs, and a unit test fails when the inventory brings a new one. The refresh finds the open Bug of a skill by its exact title key, so `octo` never updates the Bug of `octo-agent` (tested against a stubbed Azure CLI). The workflow runs the inventory scan, unit tests, drift check and frontmatter steps even when an earlier one failed, and the unit tests no longer check the committed skills (the drift check step does); the README says how a refresh batch with findings is merged. An allow-list entry whose name contains any glob character needs `files`. A continued refresh branch that differs from `main` outside `inventory/names.json` fails the run instead of being pushed (an allow-list entry on it would come back after its owner removed it); baseline entries go on a story branch of the Bug, and a skill whose findings are only baselined keeps its Bug open without a "verify and close" comment. README: a squash- or rebase-batched refresh branch is continued until the batch deletes it.

## [0.28.20] — 2026-11-25

### Added

- **`pipeline-expert`** — documents the cross-tenant node settings of Feature AB#8673 (AB#9772): new section *Cross-tenant settings* in `references/node-reference-mesh.md` with `targetTenant` (`relation` `Parent` | `Sibling` | `Child`, `tenantId`, `tenantIdPath`) on `GetRtEntitiesByType@1`, `GetRtEntitiesById@1`, `GetRtEntitiesByWellKnownName@1` and `ApplyChanges@2`; `targetTenants` (`relation: Child`, optional `tenantIds`) for the consolidated read (`onRefused: Fail | Report`, multi-tenant result with `SourceTenantId`, `Tenants`, `RefusedTenants`) and for the one-way master-data sync of `ApplyChanges@2` (owner marker `RtSyncOrigin`, idempotency key source tenant + source RtId, `SYNC_OWNED_ENTITY`, `CROSS_TENANT_WRITE_FAILED` after all targets); the always-refused tenants, the identity rules (`Caller` or `ServiceAccount` with rights provisioned in the target, shadow client `xt_{sourceTenant}_{clientId}`, `System` always refused), the deploy gate and examples. `FromWatchRtEntity@1` gains `includeDeletes` and `$.DocumentRtId`. `SKILL.md` adds a *Crossing tenants* row to the Load table, the settings in the Extract and Load tables and the triggers `targetTenant` and `cross-tenant`.  Needs a Mesh Adapter with Feature AB#8673.

### Changed

- **README** — new section *Updates* (AB#6367, Feature AB#6352): the update commands (`/plugin marketplace update octo-claude-skills`, `/plugin update octo-claude-skills@octo-claude-skills`, `/reload-plugins`, and the `claude plugin` shell form) and what the version notice at session start means that `octo-claude-pm` shows when this plugin is behind its released version.

## [0.28.19] — 2026-11-25

### Changed

- **`octo-devtools`** - removed the "Not released yet" notes from `SKILL.md`, `references/workflows.md` section 5 and `references/command-reference.md`: octo-tools PR #61 (AB#9259) is merged (4f7582e3), so the 0.x line directory behaviour described there is the current one.

### Added

- **Drift check** (AB#6366, Feature AB#6352) — `scripts/check_skill_drift.py` (standard library only) checks every skill (`skills/**/*.md`, `skills/*/evals/*.json`) against the committed name inventory `inventory/names.json`: octo-tools cmdlets and parameters, octo-cli commands and arguments, pipeline nodes with version, `<repo>/AGENTS.md|CLAUDE.md|docs/…` paths, `C:\dev` paths and `<repo>/CLAUDE.md` pointers for repositories with AGENTS.md. It reports file, line, kind, name and owner, groups findings by owner and exits 1; it warns when the inventory is older than 14 days. `OWNERS` lists the owning PO agent of all 13 skills; a skill without owner fails the check. `inventory/allowlist.json` holds deliberate mentions and the baseline of the 41 findings of the first run, each with its tracking work item (AB#6353, AB#9797, AB#9798, AB#9799, AB#9800); an entry without a work item is refused. The first GitHub Actions workflow `.github/workflows/skill-drift.yml` runs the unit tests, the inventory scan, the drift check and the frontmatter validation on every PR and push to `main`. README and CLAUDE.md state the same-change rule and how to run the check.
- **Name inventory and weekly refresh** (AB#9741, Feature AB#6352) — `scripts/generate_name_inventory.py` generates the inventory from local checkouts (deterministic; names only, paths below `docs/` as truncated SHA-256 hashes so internal document names stay private); `scripts/scan_inventory_secrets.py` fails on anything that is not a name; `scripts/refresh_name_inventory.py` regenerates it weekly from fresh clones, pushes it on a branch for the docs batch, runs the check and files new findings as one Bug per skill under the owner's Sustain Feature (an open Bug is updated, not duplicated; a failed run is a comment on the Platform Ops Sustain Feature). The refresh is a dry run unless `--apply`; it continues a waiting refresh branch with today's `main` merged in, fails instead of dropping names when a `requiredRepos` repository is missing, and reports every failure by step or exception type only (no URLs). Run mode: launchd job on a developer Mac (`--update-self`), template in `scripts/launchd/`. Seed inventory generated 2026-11-25: 528 cmdlets, 218 octo-cli commands, 197 nodes, 43 repositories.

### Changed

- **`octo-commit`** — Step 5 no longer leaves unpushed commits of the starting branch out of the PR (AB#6360): it lists `origin/main..HEAD`, branches from `HEAD` and runs `git rebase --autostash origin/main` for commits that belong to the work, cherry-picks with a named stash otherwise, aborts and asks on a conflict, and says that resetting the starting branch needs the user's go.
- **`octo-deploy`** — step 1 states the CK v2 environment check before the publish commands, and names the shared catalog and the environment owner (AB#6362).

## [0.28.18] — 2026-11-24

### Changed

- **`octo-commit`** — no longer contradicts octo-claude-pm `agent-operating-rules` (AB#6360, Feature AB#6352): a new section *With octo-claude-pm installed* points to §2.1 (branch, Feature slice, docs batch, plugin version under `## [Unreleased]`), §2.2 (recorded verification and local review), §2.3 (PR, review rounds, merge) and §2.5/§2.5a (the only pushes to `main`) instead of copying them. "Direct to main" is no longer offered (Step 5 always branches from a freshly fetched `origin/main`). Step 4: with octo-claude-pm an agent asks the PO agent of the software part for a User Story and creates only Bugs and Tasks itself; the `az boards … --type "User Story"` example is replaced by a Bug example. Step 6 verifies with the repository's own build, test and lint (AGENTS.md / CLAUDE.md), recorded with octo-claude-pm; plain `dotnet build` stays only as fallback. `git pull --rebase` is replaced by `git rebase origin/main` with `--force-with-lease` on the own branch only (§2.9). In `octo-documentation` and `octo-claude-skills` the story branch is pushed without a PR; the daily docs batch opens it. The review checkpoint stays, except for the own branch push the rules allow.
- **`octo-deploy`** — matches today's octo-cli and the CK v2 catalog layout (AB#6362, Feature AB#6352): `references/publishing.md` explains the two catalog roots `ck-models/v2/` and `ck-models/v3/` (`ckLanguage: 2`, range-retaining and `minEngineVersion` models go to v3) and the shared-environment gate (no v3 model published to a catalog test-2 reads or imported on a test-2 tenant before every service there runs an engine at or above its `minEngineVersion`), pointing to the engine's `docs/ck-publishing.md` instead of copying versions. `SKILL.md` adds the gate to the publish step and the ImportCk shortcut, a pitfall for message 126 (`CkModelRequiresNewerEngine`), a routing row and a triage pointer to `/octo-logs` for server-side errors, and the note that `FromHttpRequest@2` routes need a bearer token of the tenant unless `allowAnonymous: true` is set (pointer to octo-app-builder `references/http-api-pipelines.md`). `references/test-2-environment.md` names the operator's `DeploymentSite` resource instead of the old `CommunicationPool` CR and spells `LogIn` as the command class does. `evals/evals.json`: eval 0 expects `DeployDeploymentSite` before the Mesh Adapter's `DeployWorkload` (it forbade that `DeployWorkload` before, contrary to the skill); new eval 2 covers the v3 root, the gate, the token and `/octo-logs`.
- **`octo-operator`** — matches today's operator code (AB#6364, Feature AB#6352): the custom resource is `DeploymentSite` (`deploymentsites.octo-mesh.meshmakers.io`, version `v1`, entity `V1DeploymentSiteEntity`), `CommunicationPool` stays only as a trigger word and in the history note. Options, services and seams use the current names (`AutoManageDeploymentSites`, `DeploymentSiteNamespace`, `DeploymentSiteRegistrationRetrySeconds`, `DeploymentSiteService`, `DeploymentSiteManager`, `IDeploymentSiteKubernetesGateway` with its eleven methods); the machine-local repo paths are gone. Helm 4: the real install uses `--rollback-on-failure`, not `--atomic`. The secret tiers name all three gates (unconditional `rabbitmq`/`rootCa`, per-chart IronOCR licence and browser telemetry token, opt-in data-store secrets and SECRET key ring; never for adapter pools). New section *Deploy Recovery and Runtime Behaviour* with one short map per behaviour, each pointing to the operator's agent docs: installed chart version kept on reconciliation, hand-patched workload (field-ownership conflict, `Helm.ForceConflicts`), replica pin after a scale, idempotent dispatch, stale Helm-lock recovery, registration retry loop with back-off, scale verb, adapter pools (platform namespace, owner references, secret tier), watch fallback to classic list+watch, the HTTP surface without authentication, operator hub authentication. Troubleshooting gains the matching symptoms. `references/operator-internals.md`: full option table from `OperatorOptions` (env names as the operator chart renders them), Helm layer stack with the `DeployCoreAsync` order, CI from the root `azure-pipelines.yml`, test map from today's test tree.
- **`octo-logs`** — `mcp__dash0__runTask` and `mcp__dash0__waitForTask` are in `allowed-tools` now, so the recommendation for open questions is callable (AB#6364); the table says that Agent0 only reads and diagnoses over MCP and that its answer is checked with the other tools.
- **`octo`** — new read-only octo-cli command `GetClientRoles -id <clientId>` (AB#9699): lists the roles assigned directly to a client in the context's tenant as JSON (`Id`, `Name`; no group-inherited roles), so a grant such as `CommunicationManagement` can be checked before and after a change. `SKILL.md` (command table) and `references/command-reference.md` describe it; the note on reading client roles names it next to the MCP tool `get_client_roles`. Needs an octo-cli with AB#9699 (octo-cli PR #98).

## [0.28.17] — 2026-11-24

### Added

- **`pipeline-expert`** — `references/node-reference-mesh.md` documents the node `LlmQuery@1` (AB#9308): one LLM query node for `provider: Anthropic` (default; Anthropic direct or Claude on Microsoft Foundry) and `provider: OpenAiCompatible` (OpenAI, Azure OpenAI v1, Ollama and other `/chat/completions` endpoints); property table with defaults; the sealed `providerEndpoint` of the AiConfiguration (System.Communication 4.20.0, JSON `{"baseUrl","apiKey"}`, keyless allowed, set either `ApiKey` or `ProviderEndpoint`, the `apiKey` never sent to its URL, required for `OpenAiCompatible`, `baseUrl` rules, fails before any request whatever `continueOnError` says); endpoint examples; precedence template → AiConfiguration → node including the CK defaults `MaxTokens` 4000 / `Temperature` 0.1 that win over the node values; the one retry without a refused temperature; limits (Ollama ignores the token limit, cost estimate only for Anthropic models); migration from `AnthropicAiQuery@1`, which is deprecated for new pipelines — keeps running unchanged, use `LlmQuery@1` for new pipelines; no removal date (also marked in its own section and in `SKILL.md`). `apiKeyConfigurationName` is marked required in practice, with the error per provider when it is missing (`OpenAiCompatible`: "needs the providerEndpoint", always; `Anthropic`: "API key is required", only logged with `continueOnError: true`). The `McpToolCall@1` recipe uses `LlmQuery@1` for the AI step. `SKILL.md` lists the node and adds the trigger `LlmQuery`. New `###` heading `Transform Nodes > LlmQuery@1` (with `####` subheadings, about 9,700 characters): the System.Ai.Builder page plan must place it in the next sync.
- **`pipeline-expert`** — `DetectStreamDataGaps@1` (Mesh Adapter, AB#9590, Feature AB#9586) in the Extract table of `SKILL.md` and as a short section in `references/node-reference-mesh.md`: missing ranges and slot counts per series of one windowed archive over `[from, to)`, no row limit, the offset of `from`/`to` as day boundary, optional validity periods. The section points to the documentation page `DetectStreamDataGaps@1` for the full contract instead of copying it.

### Changed

- **`octo-commit`** — the pointer to `octo-claude-pm` `agent-operating-rules` §2.3 no longer names a CoreDev review for larger changes: there is no human code review, agents never add human reviewers and name a larger change in the merge request and the test request instead (AB#9691, Gerald 2026-11-23).

## [0.28.16] — 2026-11-23

### Changed

- **`octo-app-builder`** — `references/draft-and-validate.md` step 7.3: `dry_run_pipeline` returns the execution id and the honoured load nodes; the builder reads what the pipeline would have written with `get_pipeline_debug_points` once the execution has finished. The page names the honoured load nodes of an app (`ApplyChanges@1`/`@2`, `SaveStreamDataInArchive@1`, `SaveTimeRangeStreamDataInArchive@1`, `SendEMail@1`, `SftpUpload@1`, `ToDiscord@1`, `DeployPipeline@1`) and says that every other node acts for real (e.g. `GenerateAndStoreReport@1`, `MakeHttpRequest@1`): such nodes are named in the proposal and dry-run only with the developer's confirmation. The mandate lists the dry run with its debug points among the tools after the confirmation (AB#8493).
- **`octo-app-builder`** — `references/draft-and-validate.md` step 7: `import_ck_model` takes the draft inline like `validate_ck_model` (the same `files` that passed the validation; AB#9643, Feature AB#8451), the default for agents without an HTTP client; a compile error returns `CK_MODEL_COMPILE_FAILED` with the findings in `errors` and goes back to the fix step; the zip upload (`prepare_file_upload`, HTTP `PUT`, `transferId`) stays the path for drafts over the inline limit (1 MiB, 2000 files, `InlineDraftTooLarge` / 9005). Needs octo-mcp-service with the inline import.
- **`octo`** — `Create` gains `--blueprint` (`-b`, AB#9577, Feature AB#6633): a catalog blueprint (`<Name>-<version>`) applied while the tenant is created, in one transaction; an unknown or failing blueprint ends the command with exit `-3` and the service's message and leaves no tenant behind. `SKILL.md` (command table) and `references/command-reference.md` describe it; the reference also marks `-db` as optional (the service derives the name since AB#8797).
- **`octo`** — `SKILL.md` (AI Services) and `references/command-reference.md` say when `EnableCommunication` / `EnableAi` are still needed (AB#9578, Feature AB#6633): a blueprint whose `ckModelDependencies` list `System.Communication` (Communication) or `System.Ai` (AI and Communication) gets them enabled by the platform on `Create --blueprint` (API `blueprintId`), `InstallBlueprint`, force re-apply and `UpdateBlueprint`, on installations whose services carry AB#9578; after the operation wait a few minutes (AI waits up to about 4 minutes for Communication and stays off with a warning otherwise), confirm with `GetTenantFeatures` and enable by hand what is still off; by hand also for tenants without such a blueprint or after a manual `Disable*`; CK-to-CK dependencies are not followed. `octo-app-builder` step 6 names the nodes that act for real in a dry run in the proposal.

## [0.28.15] — 2026-11-22

### Changed

- **`octo-devtools`** — pre-release 0.x lines follow the octo-tools rule of AB#9259: without `-branch`, `New-TestBranch`, `Sync-TestBranch` and `Remove-TestBranch` use the directory `<parent of rootPath>/0.<n>-<description>` (e.g. `meshmakers/0.3-demo`, created with `Invoke-CloneMainRepos -branch ../0.3-demo`); an explicit `-branch` still names the folder (existing lines such as `dev`, `demo`). `New-TestBranch` fetches and branches explicitly from `origin/main`, lists a repository with uncommitted changes with its reason instead of branching it and exits non-zero. All three cover the repositories of `Invoke-CloneMainRepos` (`mm-common` included). `SKILL.md`, `references/workflows.md` section 5 and `references/command-reference.md` describe this behaviour. Until octo-tools PR #61 is merged, the three pages carry a "Not released yet" note with the current behaviour (no fetch, branch from the checked-out state, `octo-*` only, `$rootPath` without `-branch`); a follow-up removes it.
- **`pipeline-expert`** — `references/node-reference-sdk.md` describes the extended `Logger@1` (AB#9336, Feature AB#9249; SDK change AB#9335): `messagePath`, `level`, `attributes` (`name` + `value`/`valuePath`, max 20), `missingValue`, the context attributes `NodePath`/`TenantId`/`PipelineRtId`, reserved names, limits, secret masking and validation, plus the `FormatString@1` -> `Logger@1` pattern with a Dash0 query counting lines per tenant. `FormatString@1` points to it.
- **`octo-mcp`** — section *File-Transfer Architecture* describes the hardened channel of octo-mcp-service (AB#9374, Bug AB#6988): routes `/file-transfer/upload` and `/file-transfer/download` with the id in the `X-Transfer-Id` header (old routes with the id in the path answer 404), the one-time transfer key of the tool result (`transferKey`, `transferKeyHeader` `X-Transfer-Key`, `transferKeyExpiresAtUtc`; `Mcp:FileTransferKeyLifetime` 5 min default, at most 10; once; bound to creator, tenant, transfer and direction) or the creator's bearer token, 401 with one identical body for every key failure, a new tool call after a failed transfer, `FileTransferHandout` as the only way to hand out a transfer, and a curl example with placeholders. The pointer moved from `CLAUDE.md` to `docs/file-transfer.md`. `references/architecture.md` names the new routes.
- **`pipeline-expert`** — § *Pipeline Validation*: `dry_run_pipeline` runs only a deployed pipeline (with a sample input); fix a draft from the error text (node path and message); drafting a whole app from a brief follows the app builder's draft loop (AB#8493).

### Added

- **`octo-mcp`** — new section on the generic CK method tool `invoke_ck_method` (AB#9467, Feature AB#9435): one GraphQL method mutation with the caller's own token, so the asset repository's method gateway decides as for a GraphQL caller; refusals return `methodError` with the same `code`/`parameters`/`details` as `extensions` plus `declared`; System model methods, knowledge page types and methods with sensitive results or parameters are refused before any call; risk Medium; no MCP tool reads asynchronous operation results yet. `CONCURRENT_CHANGE` is documented as the recommended declared code for a lost conditional write (not a platform constant).
- **`pipeline-expert`** — `references/method-handler-pipelines.md` gains the section "Booking a slot without double booking" (AB#9468, Feature AB#9435): slot key with a `UniqueNotDeleted` index declared from the type's first version, booking as insert and move as update of the key, `ApplyChanges@2` with `onDuplicateKey: Report` (flag table incl. the WriteConflict retry of AB#9466 and the validation case that writes no flag), two `If@1` branches and `SetPipelineExecutionResult@1` returning the declared `CONCURRENT_CHANGE`, how a caller handles it over GraphQL and over the MCP tool `invoke_ck_method` (AB#9467), and the limits (cancel must delete = archive, capacity above 1 or variable durations need one claim entity per slot unit in the same batch, a unique index added to a type with data is a Major change, AB#5347). The example is the one octo-mesh-adapter's `SlotBookingConflictTests` runs (`docs/examples/slot-booking-method.yaml`). New `##` heading: the System.Ai.Builder page plan must place it in the next sync.
- **`octo-app-builder`** — new `references/draft-and-validate.md` (AB#8493, AB#8494, Feature AB#8451): the builder's mandate (only CK models, pipelines and blueprints; never scripts, shell commands or programs, never tools outside that work; a request for code gets a refusal, the reason "model over code" and a model-based alternative such as a CSV import or clean-up pipeline) and the generate-and-validate loop: plan, draft, validate in the order `validate_ck_model` → `validate_pipeline_definition` → `dry_run_pipeline`, fix from the error text with at most 3 iterations, report a draft that still fails (artefact, tool, errors, never imported), propose only green drafts and write nothing before the developer confirms; after the confirmation upload the zipped source `ConstructionKit/` folder (`prepare_file_upload`, HTTP `PUT` with the `X-Transfer-Id` and `X-Transfer-Key` headers) and import it with `import_ck_model`, deploy, then dry-run the deployed pipeline, all with the developer's own rights. `SKILL.md` points to it from the build sequence and the references. The file becomes a knowledge page of System.Ai.Builder (octo-ai-services page plan).

## [0.28.14] — 2026-11-17

### Changed

- **`octo-deploy`, `octo`** — the blueprint catalog refresh names its MCP tool `refresh_blueprint_catalogs` (AB#9182, Feature AB#8777): `octo-deploy` step 4 and pitfall row 1, the `octo` quick lookup and the command reference entry of `RefreshBlueprintCatalogs`. `octo-deploy` step 4 also says that a refresh reaches only one asset-repository replica on multi-replica installations (bug AB#9169), so refresh again when the version is still missing.
- **`octo-devtools`** — pre-release 0.x lines documented once (AB#9258): branch `test/0.<n>-<word>` (e.g. `test/0.2-dev`, `test/0.3-demo`), one checkout directory per line next to the main checkout (e.g. `../dev`, `../demo`; the cmdlets take it as `-branch`, they do not derive it from the branch name), branched from the main repositories. `references/workflows.md` section 5 gives the procedure with `Invoke-CloneMainRepos`, `New-TestBranch`, `Sync-TestBranch`, `Compare-BranchStatus` and `Remove-TestBranch`, and names two limits of the cmdlets: `New-TestBranch` branches from whatever each repository has checked out without fetching, and the three test-branch cmdlets touch only `octo-*` folders (pitfall: put every repository on a fresh `main` before `New-TestBranch`). The rule decided by Gerald for octo-tools is marked as planned (AB#9259): directory `0.<n>-<description>` by default, `New-TestBranch` branches from `origin/main`, the cmdlets cover all repositories of `Invoke-CloneMainRepos`. How to check whether a line is active: `git ls-remote --heads origin test/0.<n>-<word>` (`Get-BranchAvailability` reads possibly stale remote-tracking refs of `$rootPath` only). Concrete `-branch` example (`-branch ../dev` from the main checkout's profile); the fresh-main step names `Invoke-SwitchAllBranches -Name main` and `Sync-AllGitRepos` with `-branch <line dir>`; `Invoke-SwitchAllBranches -Push` is listed as remote-mutating.

### Fixed

- **`octo`** — the scratch-tenant lifecycle polls `GetTenantLifecycle` with the agent's own system-tenant context (`--context <octosystem-ctx>` in `SKILL.md`, `--context $AGENT_CTX` in `references/temp-tenants.md`), like the `Create` before it; without it the poll used the persisted active context, which may address another installation (CodeRabbit on octo-ai-services#58, AB#9174).
- **`octo-devtools`** — `references/command-reference.md` described `-branch` of `New-TestBranch`/`Sync-TestBranch` as the base branch and `-branch` of `Invoke-SwitchAllBranches` as the expected current branch; it is the lane folder relative to `$rootPath` in all of them. `-MinorVersion` is an integer 2-999 and `-Description` allows no hyphen (the old workflow example `-Description "my-feature"` was rejected by the cmdlet). `Remove-TestBranch` gained `-branch` and `-LocalOnly`, every cmdlet `-Json`, `Compare-BranchStatus` its parameters. `New-TestBranch` and `Sync-TestBranch` push by default and are now listed as remote-mutating unless `-NoPush`.

## [0.28.13] — 2026-11-17

### Fixed

- **`octo-deploy`, `octo-app-builder`, `pipeline-expert`** — example fixes from the CodeRabbit review of octo-ai-services#55 (AB#9174, Feature AB#8777): `test-2-environment.md` § *Creating a tenant* steps 4 and 5 run `GetDeploymentSites`, `DeployWorkload` and `GetAdapters` with `--context <tenant-context>`; the minimal CK model in `blueprint-authoring.md` declares the attribute `TicketName` its `Ticket` type references (the example now compiles with `octo-ckc Compile`, before it failed with "CkAttributeId … TicketName-1 does not exist"); the SAP order pipeline in `pipeline-examples.md` keeps `Operation.SequenceNumber` in its `Project@1`, which the receiving pipeline needs for the `orderItemId` key and `ItemNumber`.
- **`octo-app-builder`** — rule 1 and pitfall row 4 of `SKILL.md` now match `http-api-pipelines.md`: the HTTP response is the final DataContext minus the request envelope (the adapter removes the eleven reserved request keys, now listed in rule 1 and in `http-api-pipelines.md`, even when a pipeline wrote them, plus whole copies of `headers`/`principal`), so what leaks without a final `Project@1 clear: true` is lookup results and intermediate values, not the raw request body; eval 1 of `evals/evals.json` is reworded to match (AB#9174).
- **`octo-deploy`** — published blueprint versions are immutable: `SKILL.md` and `references/publishing.md` no longer publish with `octo-bpm … -f` or re-publish changed content under the same version; every content change gets a new blueprint version (`validateVersion` reports `OCTO-BP100` otherwise), rolled out with `RefreshBlueprintCatalogs` + `UpdateBlueprint`. `-f` is named only for a local developer catalog. Pitfall row 8 (new image tag) and the new-image step of `octo-app-builder` `app-workload.md` follow the same path; `octo-app-builder` (install block, pitfall row 7, `blueprint-authoring.md`) describes `InstallBlueprint -f` like the command reference: it re-applies the installed version's seed from any catalog (recovery), and edited seed reaches it only from a local catalog. The CI-lane summary in `publishing.md` always refreshes and rolls out with `UpdateBlueprint`. `publishing.md` names the limit of `validateVersion` (a locally deleted file is not detected, so removing a file needs the bump by discipline), and both files (and pitfall row 1 of `octo-app-builder`, which also names the local-catalog path without Pages) say to refresh a shared catalog only after the GitHub Pages deployment of the publish has finished, refreshing again when `ListBlueprints` lacks the version (AB#9174).

## [0.28.12] — 2026-11-16

### Changed

- **`octo-app-builder`, `pipeline-expert`, `octo`** — app HTTP APIs are authenticated by default (AB#9128, Feature AB#8777; decided by Gerald 2026-11-16). The build sequence, `references/http-api-pipelines.md` and the blueprint seed example use `FromHttpRequest@2` instead of the deprecated, always public `FromHttpRequest@1`; new sections "Route security" (token of the tenant's identity service → `401`, token of another tenant → `403`, `requiredRoles` → `403`; the `Authorization` header never reaches the DataContext) and "Public routes (only on purpose)" with the warning (callable by anyone with the URL, no identity, tenant or role check; only for webhooks, public forms and one-time links; `allowAnonymous: true` explicit with a comment; minimal response; verify in the pipeline; never `@1`). Pattern 3 (one-time link) is the public example, noting that an rtId is not a secret. The response semantics now name the envelope the adapter strips (AB#5674) and that only the route authorization answers `401`/`403`; the `ServiceTokenEnforcement=Warn` relaxation is named; one eval assertion checks `@2` and an explicit public route. `references/app-workload.md`: the proxy passes the caller's `Authorization` header through, the SPA signs the user in with an OIDC client of the tenant (authorization code with PKCE) and sends the access token; never a fixed proxy token for every caller. The recipe no longer turns off TLS verification for https upstreams: verification stays on (cluster CA via `NODE_EXTRA_CA_CERTS`), because the proxy now forwards tokens. Troubleshooting row for `401`/`403`; the design constraint "no auth on adapter HTTP routes" is replaced. `node-reference-mesh.md` `FromHttpRequest@2`: authorization steps and the warning that every `@1` route is public; the billing example uses `@2`.

- **`octo`, `octo-app-builder`, `octo-deploy`, `pipeline-expert`, `octo-agent`, `octo-devtools`** — M1 correction round for the Builder knowledge pages (AB#9163, Feature AB#8777):
  - client role assignment: `AddClientToRole` / `RemoveClientFromRole` / `UpdateClientRoles` / `AddClientToGroup` / `RemoveClientFromGroup` with their MCP tools (`add_client_to_role`, `get_client_roles`, `add_client_to_group`, …) in the command reference (Roles and Clients) and the octo quick lookup;
  - `GetPools` → `GetDeploymentSites`, and the REST-only pool deploy with a hand-made bearer token → `DeployDeploymentSite` / `UndeployDeploymentSite` (octo-cli AB#4924);
  - blueprint catalogs refresh with `octo-cli -c RefreshBlueprintCatalogs [-cn <catalog>]` (role `DataModelManagement`, no restart) instead of `kubectl rollout restart` of the asset repository; the app-workload iteration no longer restarts deployments with kubectl on shared clusters, verification uses octo-cli signals;
  - the `one-time-ticket/` workspace references are gone (the `Demo.Tickets` example in the references is self-contained); shell examples in octo-app-builder and octo-deploy are bash with `/` paths;
  - customer and internal cluster names in tenant-facing content replaced with placeholders (`<CustomerModel>`, `<context>`, `<cluster-domain>`, anonymized pipeline example origins);
  - System.Communication dependency ranges in examples follow the current major (`[4.0,5.0)`);
  - `http-api-pipelines.md`: how to validate required body fields with `If@1` (null/empty checks, guarded write), where a route is reachable (in-cluster service address; from outside only with the opt-in adapter ingress `IngressEnabled` + `DeployWorkload`, AB#9166), token passed as a header on stdin; `blueprint-authoring.md`: seeding a `System.Identity/Role` (and group) for `requiredRoles`, granting it after the install;
  - GitHub tokens of `octo-ckc`/`octo-bpm` go into their settings files instead of `-gt` on the command line; octo-deploy eval expects `RefreshBlueprintCatalogs`.
  - context-name and tenant examples are neutral (`local_mytenant`, `staging_…`, `production_…`, `<root-context>`, `tenant-a,tenant-b,tenant-c`); the environment detection table names `staging`/`production` and keeps the Meshmakers installations in a developer-machine note; octo-deploy no longer names the internal catalog repositories or CI templates in tenant-facing sections, and `test-2-environment.md` § *Creating a tenant on test-2* is renamed *Creating a tenant* (page-plan key).
  - batch review: the `octo` command reference and quick lookup have a `RefreshBlueprintCatalogs` entry and say that `RefreshCatalogs` covers CK model catalogs only; octo-deploy eval 0 expects both refreshes, and the octo-app-builder eval accepts `GetPipelineExecutions` / debug points for the route check and names the stripped request envelope.
  - CodeRabbit round 1: testing a route pipeline without an ingress needs `FromExecutePipelineCommand@1` beside `FromHttpRequest@2` (and tests the logic, not the route authorization); octo-deploy polls `GetDeploymentSites` until Deployed, marks `Register-OctoCliContext` as PowerShell; the temp-tenant teardown keeps the contexts when `Delete` fails and removes the agent context in a separate step; the octo routing row for octo-deploy names test-2 again (its workflow targets test-2 only).

## [0.28.11] — 2026-11-16

### Changed

- **`pipeline-expert`, `octo-app-builder`, `octo-operator`** — secret defaults of an Application (AB#7252, Feature AB#7219; System.Communication 4.15.0, value Hidden since 4.16.0; controller AB#7244/AB#7245, mesh adapter AB#7246/AB#7251). `pipeline-expert`: `VerifyCaptcha@1` in `node-reference-mesh.md` (settings, output `{ valid, source, reason }`, tenant secret else the default, an override encrypted with an unknown key id falls back to the default, any other undecryptable override does not; two entities with the same well-known name are refused and count as not set; check `valid` before `reason`) and `RevealSecret@1` with why it refuses `System.Communication/SecretDefault` (platform-only: no tenant identity may obtain it); `GetPipelineConfigByCkTypeId@1` refuses the type; `MakeHttpRequest@1` is not for CAPTCHA checks; one line each in the `SKILL.md` node tables. `octo-app-builder`: `references/app-workload.md` §Secrets — secret-flagged `ValueOverride` only for secrets the pod needs, `SecretDefaults` for secrets only platform nodes need; the seed declares no `SecretDefaults` entry (an entry without a value makes the deploy refuse the Application; the secret seed lint refuses values, placeholders and `${...}` variables, and blueprints have no install-time parameters); the operator adds key and value after the install (Studio *Further attributes*, GraphQL with the secret as a variable, or a CD from Vault as EC on test-2) and deploys, re-apply keeps the entry; `AllowedTenantIds` absent or empty = own tenant and whole subtree, a non-empty list only narrows it (a later tenant must be added to it); projection on deploy, on tenant load and on `POST {tenant}/v1/secretDefaults/reconcile`, Pending and Deployed Applications are sources, undeploy withdraws, a refused redeploy (state Error) keeps the defaults already projected, removing the entry or narrowing `AllowedTenantIds` revokes at the next projection, not while the Application is in Error (controller PR #100), and an invalid entry keeps the default already projected in every tenant all entries of its key allow; best effort per tenant with events linked to the Application (read them; the controller's per-deploy summary is logged only when a count is not 0 and does not count a tenant whose secret defaults could not be read (it keeps the withdrawn default until its next reconcile), so before revoking an old secret query the projected `SecretDefault` in every served tenant); the projected entity is the "set" signal because the value is Hidden; keys are one namespace per target tenant, so overlapping Applications need distinct keys; pointer in `SKILL.md`. `octo-operator`: secret defaults are not a Helm tier — they never reach the operator, a values file or the release Secret. Worked sample: `octo-communication-controller-services/samples/Blueprints/SecretDefaultDemo/` (controller PR #96).
- **`octo`, `octo-deploy`** — `LogInClientCredentials` runs in a context of the agent's own (`agent_<lane>_octosystem`), never in a human's context such as `local_octosystem` (octo-cli AB#9063): the old temp-tenant workflow logged the client into `local_octosystem` and replaced the human's interactive login, and context names match case-insensitively. `temp-tenants.md` (workflow step 1, teardown, new pitfall), `command-reference.md` (`--replace-login` / `-rl` and the refusal), `test-2-environment.md`.
- **`octo`** — `temp-tenants.md`: `TenantOwners` carries every built-in platform role **including** `SecretManagement` (identity AB#8161), so a `--scratch` creator client holds it in its scratch tenant and can create clients with a secret there; the earlier "except `SecretManagement`" was wrong (AB#9065).
- **`octo-mcp`** — new section "Entity Query Paging" (AB#8904, octo-mcp-service): `query_entities`, `query_entities_simple`, `navigate_associations`, `get_association_tree` (roots) and `execute_runtime_query` (`RtSimpleRtQuery`) page with a default of 100 and refuse a page size above the maximum of 1000 (never capped; an installation may configure both lower); the paging arguments per tool, the `Paging` result block, the config rule (`MaxQueryResultLimit` can be lowered, not raised) and how a new entity-returning tool uses `QueryPaging`. One new "Things NOT to Do" line.
- **`octo`, `octo-app-builder`, `pipeline-expert`** — passages that only apply on a developer machine (local stack ports, kind domains, developer-shell helpers `Register-OctoCliContext` / `Invoke-OctoTenantSweep`, build-output paths) are wrapped in `<!-- developer-machine -->` ... `<!-- /developer-machine -->`, and the `octo-cli` context examples use `https://<service-host>/` placeholders instead of `localhost` ports. Claude Code reads the skills unchanged; the System.Ai.Builder knowledge pages (octo-ai-services `tools/SkillPages`) leave the marked passages out. `pipeline-expert` "Pipeline Validation" now names the tenant path first (`validate_pipeline_definition`, `dry_run_pipeline`, `GetPipelineSchema`) and keeps the build-time schema table for developer machines. `octo-ckc`/`octo-bpm` are described as the CLIs of `octo-construction-kit-engine`, the `bin/DebugL` path only in marked passages (AB#9083).
- **`octo-deploy`, `octo-agent`** — developer-machine passages (kind domain, `Register-OctoCliContext`, `Invoke-OctoTenantSweep`, `bin/DebugL` paths of `octo-ckc`/`octo-bpm`) are marked the same way, so the "Deploy and promote" and "Diagnose and fix" knowledge pages keep only what a tenant can do (AB#9084).
- **`octo`, `octo-app-builder`, `pipeline-expert`, `octo-deploy`** — the Python explorer scripts (`ck_explorer.py`, `rt_explorer.py`, `gql_introspect.py`, `pipeline_validate.py`) and Tailscale are developer-machine passages too: each mention now names the tenant path first (MCP `get_type_schema` / `search_types` / `validate_pipeline_definition`, Studio, GraphQL) and keeps the script in a marked passage. Registry probes use `curl -sI` with the registry CA trusted (no `-k`); the CSV upload example reads the Authorization header from stdin. ImportRt references link `references/command-reference.md#models` (AB#9083, CodeRabbit on octo-ai-services#50).
- **`pipeline-expert`** — new worked example "CSV Import with Upsert per Natural Key" (`references/pipeline-examples.md`, section 7): `FromHttpRequest@2` upload, `ImportFromCsv@1`, natural key per meter and month with `Concat@1`, `GetRtEntitiesByWellKnownName@1` lookup with insert generation, `CreateUpdateInfo@1` in `ForEach@1`, one `ApplyChanges@2`, shaped response; checked against the Mesh Adapter pipeline schema. `node-reference-mesh.md` documents `FromHttpRequest@2` (security properties, response envelope) and marks `@1` deprecated, and marks the three target paths of `GetRtEntitiesByWellKnownName@1` as required — the two schema errors of builder brief b5 (AB#9085).

## [0.28.10] — 2026-11-16

### Changed

- **CLAUDE.md** — Versioning: story branches no longer bump the version; they add CHANGELOG lines under `## [Unreleased]` and are pushed without a pull request. The daily docs batch of octo-claude-pm sets the version once (next patch after `main`) and turns Unreleased into that version's header (AB#9020).

## [0.28.9] — 2026-11-15

### Changed

- **`octo-devtools`** — Feature environments in both workspace layouts (octo-tools AB#9007): `New-OctoEnvironment` detects the base lane (`$env:OCTO_ENVIRONMENT_BASE`, `branches/main`, or `$rootPath` itself in the flat layout, manifest `base: "."`) and takes `-base`; without `-repos` it creates an empty environment, so a hand-made environment is adopted with `Add-OctoEnvironmentRepo -path <worktree> -inPlace`. `SKILL.md`, `references/command-reference.md`, `references/workflows.md`.

## [0.28.8] — 2026-11-15

### Fixed

- **`octo`** — the SKILL.md body has headroom under the release gate again (499 → 477 lines, limit 500, target ≤ 480; AB#8991). The `gql_introspect.py` and `pipeline_validate.py` reference, the `::` association meta columns and the stream-data / blueprint CK types moved verbatim into the new `references/data-model-scripts.md`; the body keeps a short summary of each with a pointer. The duplicated ImportRt ID-format list now points to `references/command-reference.md` (ImportRt), which already holds the full rules. Description, triggers and the routing table are unchanged.

## [0.28.7] — 2026-11-15

### Changed

- **`octo`** — `SKILL.md` (Secrets Rule) and `references/command-reference.md` name `-p`/`--password` as deprecated with the removal date to be announced (AB#9010, AB#8861). No example in the skills passes a password as an argument; check: `git grep -nE 'octo-cli.*-c +(ResetPassword|CreateUser|Setup)( |$).*( -p( |$)|--password( |=|$))' -- skills` finds nothing.
- **`octo`** — `SKILL.md` body back under the 500-line budget (504 → 499 lines, `validate_skill_frontmatter.py` failed on `main`): the `pipeline_validate.py` usage is written more compactly, no content removed.

## [0.28.6] — 2026-11-15

### Changed

- **`pipeline-expert`** — `ExecuteCSharp@1` documents the new argument fields `optional` and `defaultValue` (AB#9006, octo-communication-sdk): an optional argument whose `valuePath` is missing is silent, `defaultValue` replaces null for a missing or null path and must be convertible to `dataType`, and a missing path of a non-optional argument is reported once per pipeline execution with a record count instead of one warning per record. Table, example and behaviour in `references/node-reference-sdk.md`, one line in `SKILL.md`.

## [0.28.5] — 2026-11-15

### Changed

- **`octo-commit`** — Step 9 points to the `octo-claude-pm` verify gate (0.46.0, AB#8988, AB#8989, AB#8990): what it refuses, the order local review → fix commit → `verify_record.py run` and `review` on that commit, and where the rules are (`agent-operating-rules` §2.1–§2.3). The rules themselves are not restated.

## [0.28.4] — 2026-11-13

### Changed

- **`octo`** — `references/command-reference.md`: `CreateUser` and `ResetPassword` run the CK methods `System.Identity/User.CreateUser-1` / `User.ResetPassword-1` (AB#8418, octo-cli): needed identity versions (3.5.57 / 3.5.52 with `Methods:Identity:EnablePasswordMethods`), no REST fallback, server-side refusals as `CODE: message`. The password examples already use `--password-stdin` only.

## [0.28.3] — 2026-11-11

### Added

- **`CLAUDE.md`** — section "Skills shipped as knowledge pages" (AB#8490): `octo-app-builder` and `pipeline-expert` are cut into knowledge pages of the opt-in blueprint System.Ai.Builder by the generator `tools/SkillPages` of octo-ai-services. Documents what that means for skill authors (headings are page boundaries, a section must fit one page of 12,000 characters, relative links become page links, no machine-local paths or internal host names) and the sync procedure after a skill change. No skill content changed.

## [0.28.2] — 2026-11-11

### Changed

- **`pipeline-expert`** — `McpToolCall@1` documents the new optional `executionIdArgument` (AB#8703, octo-mesh-adapter): it writes the id of the current pipeline execution into the named tool argument (e.g. `runRef` of `knowledge_upsert_page`), replacing a value from `argumentsPath`; in a pipeline started by `ToPipelineDataEvent@1` it is the called pipeline's id. Table, example and behaviour in `references/node-reference-mesh.md`, one line in `SKILL.md`.

## [0.28.1] — 2026-11-11

### Fixed

- **`octo-commit`** — no longer merges a PR (AB#8768). The CodeRabbit loop of Step 9 (agent merge with `gh pr merge --squash`, one push per finding, inline comments only, re-review with `@coderabbitai resolve`) is replaced by a pointer: with `octo-claude-pm` installed its `agent-operating-rules` §2.3 decide the review rounds, the merge queue (`request_merge`) and the developer's test and merge. Without it a short fallback remains (title check, judge every finding, answer every thread, upstream PRs of a cross-repo change merged and their packages published first with the merge order reported, report ready only after the review of the head commit) that leaves the merge to the developer or a maintainer. Frontmatter description, Common Mistakes and the `README.md` skill table updated accordingly.

## [0.28.0] — 2026-11-10

### Added

- **`octo`** — operations of asynchronous CK methods (AB#8446, octo-cli + octo-sdk): new commands `GetOperation` (`-id`, `-w`, `-j`) and `ListOperations` (`-m`, `-s`, `-since`, `-a`, `-sk`, `-t`, `-j`) in `SKILL.md` and `references/command-reference.md`. `Dump` now documents `-iad`, the method path for the context's tenant (operation id, progress, `retryAfterSeconds`), the fallback to the job API and the failure codes.

## [0.27.2] — 2026-11-10

### Changed

- **`pipeline-expert`** — `node-reference-mesh.md`: `AnthropicAiQuery@1` authenticates MCP with the token of exactly the configured `mcpServiceAccountConfigName`; a configured account that yields no token now means one warning, no MCP call and a query without tools (before: MCP calls sent unauthenticated). The caveat about a shared service-account token is removed — fixed in octo-mesh-adapter (AB#8699).

## [0.27.1] — 2026-11-09

### Changed

- **`pipeline-expert`** — `node-reference-mesh.md`: `AnthropicAiQuery@1` states that MCP needs an identity — an MCP URL (node or inherited from the AiConfiguration) is used only with `mcpServiceAccountConfigName` or `mcpDelegateToCaller` / `identity: Caller`; otherwise the node skips MCP with one warning naming the node and the missing setting and runs without tools. Adds the missing `mcpServiceAccountConfigName` and `mcpDelegateToCaller` rows to the property table and an example; `SKILL.md` node list notes the rule (AB#8685, octo-mesh-adapter).

## [0.27.0] — 2026-11-09

### Added

- **`pipeline-expert`** — `node-reference-mesh.md`: new node `McpToolCall@1` (deterministic call of an allowlisted MCP tool as a `ServiceAccountConfiguration`, allowlist checked before any network call, fail-closed identity, MCP error code and message in the pipeline error, result into the data context) and, on `AnthropicAiQuery@1`, `usageOutputPath` (input/output/cache-read/cache-creation tokens and a cost estimate, summed over all successfully answered calls; not written when no call succeeded) and `cacheSource` (prompt-cache breakpoint on the source block, with the byte-identity caveat for `dataPaths`). `SKILL.md` node list updated (AB#8658, octo-mesh-adapter).

## [0.26.2] — 2026-11-09

### Changed

- **`octo`** — `temp-tenants.md` notes that a `--scratch` creator client can no longer grant itself an app role a blueprint seeds later (identity AB#8569, `403 self-grant`); a user administrator or another client must grant it. `TenantOwners` is described as every built-in platform role except `SecretManagement`, not "all roles" (AB#8583).

## [0.26.1] — 2026-11-09

### Changed

- **`pipeline-expert`** — `node-reference-mesh.md`: `AnthropicAiQuery@1` documents guaranteed JSON (`jsonSchema`, `maxJsonRepairAttempts`: constrained decoding, local validation, at most two context-free repair calls, failure names the JSONPath) and prompt by name (`promptTemplateName`: `AiPromptTemplate` with `PromptPurpose: KnowledgeGeneration` via the pipeline's `Uses` hand-over, inline `question`/`systemPrompt` override, model settings template → AiConfiguration → node, redeploy after a prompt change) (AB#8498, octo-mesh-adapter). Fixed stale facts in the same section: `question` is no longer always required, and there is no default model (the table named a retired model id).

## [0.25.3] — 2026-11-08

### Changed

- **`octo-deploy`** — `test-2-environment.md` documents the per-workstation agent client on test-2 (AB#8475): `claude-agent-<user>-<workstation>` in `octosystem`, client_credentials only, role `TenantManagement` only, `-apic` without mirroring into existing child tenants, secret file created before the client, verification with `AuthStatus`. Replaces the note that the `claude-agent` client on test-2 was unverified.
- **`octo`** — `temp-tenants.md` points shared environments to the per-workstation client and notes that a client created with an unknown secret must be recreated.

## [0.25.2] — 2026-11-08

### Changed

- **`octo`** — changing the data model needs the tenant role `DataModelManagement` (AB#8529, asset repository from r3.5.67): `ImportCk`, `ImportFromCatalog`, `FixAll`, `RefreshCatalogs`, `RefreshBlueprintCatalogs` and the blueprint install/update/uninstall commands answer `403` with code `DataModelManagementRequired` without it. SKILL.md and `command-reference.md` no longer say the scope `octo_api.data_model_management` is enough.

## [0.25.1] — 2026-11-05

### Changed

- **`octo`** — `temp-tenants.md` no longer says `LogInClientCredentials` reads the secret from `-s` (AB#8303, follow-up of AB#8142): the secret comes from `--secret-stdin`, `OCTO_CLI_CLIENT_SECRET` or the hidden prompt, and `-s` is named only as deprecated (shell history, process list). No other client-secret example with `-s` was left in the skills. The `-s` of `UpdateApiSecret*`/`DeleteApiSecret*` stays: it takes the stored secret hash, not a secret. The other `-p`/`-s` hits are a port, a server name and a path.

## [0.25.0] — 2026-11-05

### Changed

- **`octo`, `octo-deploy`** — secrets never on the command line (AB#8142, follows octo-cli AB#8044). `command-reference.md`, `temp-tenants.md`, `SKILL.md` and the test-2 authentication note use the prompt, `--password-stdin` / `--secret-stdin` / `--client-secret-stdin` and the `OCTO_CLI_*` environment variables instead of `-p`, `-s` and `-cs` (deprecated in octo-cli) for `ResetPassword`, `Setup`, `CreateUser`, `AddClientCredentialsClient`, `AddDeviceCodeClient`, `AddOAuthIdentityProvider`, `AddAzureEntryIdIdentityProvider`, `UpdateIdentityProvider` and `LogInClientCredentials`. New short "Secrets Rule" section in `octo/SKILL.md`: never put secrets in arguments, never echo them. `temp-tenants.md` reads the client secret with `read -r` instead of command substitution (no value in `set -x` traces); the command reference names the two commands without a prompt (`CreateUser`, `UpdateIdentityProvider`).

## [0.24.0] — 2026-11-05

### Changed

- **`octo-commit`** — CodeRabbit review and merge (AB#8295): every CodeRabbit finding is checked for validity against the code and the work item instead of being applied blindly; every thread is answered (`Fixed in <commit>` or `Declined: <reason>`), then `@coderabbitai resolve`; the PR is merged after CodeRabbit's approval (`reviewDecision` `APPROVED`), green checks and `mergeStateStatus` `CLEAN` — never `--admin` or `--auto`, never another person's PR; larger changes or doubt get a CoreDev review instead. Three new rows in *Common Mistakes*, `gh pr checks` added to the allowed tools, description and README row updated. With `octo-claude-pm` 0.32.0 its merge guard checks the conditions on GitHub.

## [0.23.0] — 2026-11-04

### Changed

- **`octo-commit`** — commit and PR title convention of the org (AB#8271, Wiki "Development Guidelines for meshmaker Teams", CodeRabbit title check in `meshmakers/coderabbit`): `AB#<id> <Type>: <description>` with `<Type>` one of `Fix`, `New`, `Chore`, `Refactor`, `Test`, `Docs` (before: `New`/`Fix` only), a table which type fits which change, and a new last part of step 9: see the PR through the CodeRabbit review — read the pre-merge checks in CodeRabbit's PR comment (a failed title check leaves the `CodeRabbit` status green), fix the title with `gh pr edit`, answer every finding. `gh pr view` and `gh pr edit` added to the allowed tools. README row updated.
- **`octo`, `octo-mcp`** — local-day bins (AB#7362, Feature AB#7357; engine AB#7360, GraphQL AB#7361): the `octo` skill names the downsampling arguments `timeZone`, `binInterval`/`binIntervalDays` and `binOrigin`, the day-rollup fields `referenceTimeZone` + `dayStartOffsetMs` and the gas-day example (`Europe/Vienna`, `06:00`, 1 day; 23/24/25-hour days, empty day Count 0). `octo-mcp`: how `query_stream_data_downsampling` validates and passes the new parameters, the day-start fields of `get_rollup_query_metadata`, and (AB#5346) the removed `{Function}({path})` fallback, lower-case built-in keys and the stream-data `count` path rule. Needs the octo-mcp-service PRs of AB#5346 and AB#7362. The `octo` command reference documents the `timeZone=` / `dayStart=` fields of `ListRollupsForArchive` (octo-cli and octo-sdk PRs of AB#7362).
- **`octo`, `octo-app-builder`** — blanked-attribute reasons of `PreviewBlueprintUpdate` / `UpdateBlueprint` (AB#8263, octo-construction-kit-engine): `SeedEmpty` only for an empty seed value; a non-empty JSON seed that empties one field is the new reason `SeedEmptiesJsonField` with the field path in the incoming summary (`string (184 chars), empties $.valueAttribute`). The command reference has the reason table, the `-cb`/`--confirm-blanking` and `-ab`/`--allow-blanking` flags of `UpdateBlueprint` and how to force the seed value after an adoption install (`UpdateBlueprint -tv <same id> --confirm-blanking <rtId>:<attribute>`). Needs the asset-repository release that carries the engine change.
- **`octo`, `octo-app-builder`** — `PreviewBlueprintUpdate` for a blueprint that is not installed (AB#8256, octo-construction-kit-engine): diffs the seed against the tenant by rtId (adoption) with the normal output instead of a placeholder; `InstallBlueprint` applies exactly the listed adds and updates. Documented in the `octo` command reference and the blueprint lifecycle of `octo-app-builder`. Needs the asset-repository release that carries the engine change.
- **`octo`** — `Integral` from rollups (AB#7920, engine + engine-mongodb): the stream-data paragraph no longer says "raw archives only": a rollup that stores a `TimeWeightedAvg` of the column answers `Integral` from its stored integral (aligned windows equal the raw result, unaligned windows read every overlapping bucket in full, an `Avg`-only rollup refuses it naming the missing aggregation), downsampling only on such rollups. Needs the services release that carries the engine change.
- **`pipeline-expert`** — `ApplyDataPointMappings@1` emits one update per target entity (AB#7962, octo-mesh-adapter): mappings of one source value onto the same entity are merged into one `EntityUpdateInfo` with one `RtChangedDateTime` per invocation, so `SaveStreamDataInArchive@1` writes one row per entity and state change instead of one per mapping. Documented in `node-reference-mesh.md`. Needs the Mesh Adapter release of the bug.
- **`octo`, `octo-mcp`** — `Integral` aggregation (AB#7919, System 2.8.0 from AB#7918): the `octo` skill lists the stream-data aggregation functions with `Integral` (step integral over `[from, to)` in value unit x hours, LOCF, carry-in, rtIds summed, empty window = null, `from`/`to` required, raw archives only, sign split by computed column, never by field filter) and corrects the persisted query type ids (`System/SimpleSdQuery`, `AggregationSdQuery`, `GroupingAggregationSdQuery`, `DownsamplingSdQuery`). `octo-mcp`: `AggregationFunctionDto.integral`, where it is accepted, and the real engine result key `{column}_{token}` the stream-data tools read now (octo-mcp-service PR of AB#7919).
- **`pipeline-expert`** — attribute access in pipelines (AB#7768, octo-mesh-adapter): extract nodes (`GetRtEntitiesByType@1` incl. `ckInterfaceId`, `GetRtEntitiesById@1`, `GetRtEntitiesByWellKnownName@1`, `GetAssociationTargets@1`, `CheckDuplicate@1`, `BackfillFromRtEntity@1`, `FromWatchRtEntity@1`) emit entities without `Hidden` values; a filter, sort or query column on a `Hidden` path fails with `RT_ATTRIBUTE_HIDDEN`; load nodes refuse `Hidden` and `ReadOnly` always and `MethodOnly` outside the method-handler run of the entity's type (`RT_ATTRIBUTE_WRITE_RESTRICTED`, dry runs included, `Replace` that would clear such an attribute included). Documented in `references/method-handler-pipelines.md` and one sentence in `SKILL.md`. Needs the Mesh Adapter release of the story.
- **`pipeline-expert`** — `GetRtEntitiesByType@1` selects by CK interface (AB#6933, octo-mesh-adapter; engine method AB#7019): `ckInterfaceId` instead of `ckTypeId`, all implementing types in one global order, same result shape; `take` required, `skip + take` at most 1000, filters and sort orders only on interface members, no text search/aggregation/navigation; "filter instead of paging deep, index the sort field"; failures carry stable data (`NODE_CONFIGURATION_INVALID` reasons, `INTERFACE_QUERY` with message number 7019 and the engine's reason and parameters). Documented in `node-reference-mesh.md` and the `SKILL.md` node table. Needs the Mesh Adapter and engine releases of the two stories.
- **`octo`** — runbook "repair tenants after a System bump" (AB#7567, AB#7562) in `references/repair-after-system-bump.md`: after a release bumped `System` and exact-pinned catalog models went `ResolveFailed`, `FixAll -w -y` imports every range-retaining catalog successor (no `CheckUpgrade` + `ImportFromCatalog` per model); all tenants of an installation in one `Invoke-OctoTenantSweep`, with before/after `LibraryStatus`. Needs services and octo-cli 3.5.43 or newer.
- **`pipeline-expert`** — pipelines that insert entities of a type whose CK method replaces the generic create (AB#7464): `ApplyChanges@1/@2` and `ImportFromExcel@1` refuse every insert outside the method's own pipeline run, chained pipelines included, with `GENERIC_CREATE_REPLACED_BY_METHOD` (`GENERIC_CREATE_CHECK_UNAVAILABLE` when the CK cache cannot be loaded). Other write nodes are not covered by this check. The method-handler section moved into `references/method-handler-pipelines.md` (content unchanged) so the `SKILL.md` body fits the 500-line budget.
- **`pipeline-expert`** — `CreateUpdateInfo@1` `recordArrayItemUpdates` (AB#7442, octo-mesh-adapter; engine AB#7445): atomic update of single RecordArray records in one database statement without reading the entity (`attributeName`, `matchAttributeName` + `matchValue`/`matchValuePath`, `attributeUpdates`, optional `updatesPath`), documented in `node-reference-mesh.md` and the node overview. The read-modify-write of a RecordArray (`GetRtEntitiesByType@1` → `UpdateRecordArrayItem@1/@2` → whole array) is marked **unsafe under parallel executions** (measured: one of two parallel changes lost in every pair). Needs the engine and adapter releases of the two stories.
- **`pipeline-expert`** — new Mesh node `UpdateRecordArrayItem@2` (AB#7439, octo-mesh-adapter): updates several records of one RecordArray in one pass (`updatesPath`, `itemMatchValuePath`/`valuePath` relative to each change), documented in `node-reference-mesh.md` with the recipe "N updates of one entity in one batch" (`GroupBy@1` → `UpdateRecordArrayItem@2` → one `ApplyChanges@2`, why not one ApplyChanges per change) and the concurrency limit between executions.
- **`pipeline-expert`** — new SDK node `GroupBy@1` (AB#7438, octo-communication-sdk): groups the items of an array by a key (`keyPath`) into `[{ key, items }]`, first-occurrence order, one warning for skipped items; documented in `node-reference-sdk.md` and the transform overview, with the pointer from `Group@1` (editor container) to it.
- **`octo-operator`** — Helm values layering now includes the typed CPU/memory settings of a workload (AB#7428, octo-communication-controller-services): the controller projects `CpuRequest`/`CpuLimit`/`MemoryRequest`/`MemoryLimit` into `ValueOverride[]` unless `ValueOverride[]` or `ValuesYaml` already sets the path; precedence chart default < typed < `ValuesYaml` < `ValueOverride[]` < pool `replicaCount` pin; an overridden typed value is reported in `LastDeploymentWarning` and in the deploy response. The operator is unchanged.
- **`octo`** — `UpdateWorkloadResources` (AB#7429, octo-cli PR #55): shows, sets and clears the typed CPU/memory requests and limits of an adapter or application without deploying; `GetAdapter` shows them as `resources`. Documents the flags (a flag without a value clears), the local validation, the precedence (chart default < typed settings < explicit `valuesYaml`/`values[]`) and that adapter pools use `PoolMember*`. The MCP tools `update_workload_resources` / `get_workload_resources` are in octo-mcp-service PR #33.
- **`octo`** — `ImportFromCatalog -m A,B,C` imports a comma-separated list as one guarded set in dependency order, without `-f` (AB#7376, octo-cli): documents the joint upgrade of models that pin each other exactly (octo-mesh-energy group), the ready-to-run joint command a blocked single import prints, and that `FixAll` now tries blocked rows together (never forces).

## [0.22.0] — 2026-10-22

### Changed

- **`octo`, `octo-deploy`, `octo-agent`, `octo-mcp`** — scratch tenants for agents (AB#7192): `references/temp-tenants.md` now uses `Create --scratch` (the creating client-credentials client becomes administrator of the tenant it creates; refused for user tokens) and `Delete --disable-features -y` (switches off the enabled capabilities with the child token, then deletes; activated archives are reported, never deleted; child secret `OCTO_CLI_CHILD_CLIENT_SECRET`). The client needs `-apic` and the role `TenantManagement`. The line that tenant create/delete is authorized by scope only is gone (role-based). Updated the `octo` command reference and tool table, the test-2 tenant creation step, the database-operations example and the MCP development notes (`scratch`, `disableFeatures`, `enable_ai`/`disable_ai`, `AiClientContext`).
- **`octo`, `octo-deploy`, `octo-agent`** — per-tenant authentication and the multi-tenant helper (AB#6840, after AB#6836/AB#6839): a command addresses the tenant of its context and only carries a token issued for it; authority in a child tenant comes only from `ProvisionCurrentUser -ttid <child>` (per child tenant, new tenants included); denial = exit `-4` with a message naming tenant and cause. New `octo/references/tenant-tokens.md` (rules, denial causes, worked example with `Register-OctoCliContext -TenantId a,b,c` and `Invoke-OctoTenantSweep`), a decision-tree branch and a "Denied in a Child Tenant" entry for `octo-agent`, the provisioning step in `octo-deploy`. The skills no longer tell the agent to read `contexts.json` (context discovery uses `ListContexts -j`; `Read(contexts.json)` removed from the `octo` allowed tools); the remaining REST-only pool deploy and the GraphQL delete snippet state that the token must be issued for the target tenant. The Python explorers keep working for the context's own tenant. The octo-cli command `GraphQl` (AB#7027) is documented in the `octo` command reference (flags, exit codes) with a sweep example (`Invoke-OctoTenantSweep ... -IncludeOutput`); it replaces the curl stop-gap for deleting runtime entities; impersonation loops use `SwitchServiceAccountsToImpersonation`; pool deploy stays the documented REST-only gap.
- **`octo-mcp`** — file-transfer flow matches octo-mcp-service AB#6989 (PR #28): `store.GetUpload` now takes the caller label (`McpSessionContext.GetCallerLabel(server)`), so an upload is consumable only by the session that reserved it; downloads are single-use.
- **`pipeline-expert`, `octo`** — `DataMapping@1` maps whole arrays (AB#6589, octo-mesh-adapter): a `path` with a wildcard (`$.sd.Rows[*].Values[5]`), recursive descent or filter maps every addressed element in place, without `ForEach@1` or a script; `targetPath` is the same path or left out (anything else is a node error), `null` elements are skipped, unmapped elements stay, no match is a warning. Documented in `node-reference-mesh.md` (properties, behaviour table, example), the transform node overview and the `octo` schema-discovery section, with the measured speed (~1.3x `ForEach@1` on 123,000 rows, about a third less extra memory). Compatibility: a path without wildcard behaves exactly as before; the audit of the repositories, the local blueprint catalog and the local tenants found no deployed `DataMapping@1` with a multi-match path, so no existing pipeline changes behaviour.
- **`pipeline-expert`** — new node reference entry `DateTime@1` (AB#6854, octo-communication-sdk): all operations, the new `ConvertFromTimeZone` (local wall-clock time of an IANA zone → UTC; spring gap fails the node, autumn repeat resolves to the earlier instant) and `StartOfMonth` (keeps the source Kind), the Kind rules and a Vienna month-start example for `GetStreamData@1` bounds.
- **`pipeline-expert`** — new section "Pipeline as a CK method handler" (AB#6879): binding by `rtWellKnownName` = qualified method id, the input document (`$.parameters`, `$.target`, `$.method`), the `{"value": ...}` / `{"error": {...}}` output contract of `SetPipelineExecutionResult@1`, the error mapping, the refusal of methods with sensitive parameters and the consistency notes.
- **`pipeline-expert`** — new node reference entries `ConvertToCsv@1` (AB#6733, octo-mesh-adapter PR #74: array of records to a real CSV document with RFC 4180 quoting, per-column `dataType`/`format`/`decimals`/`factor`/`timeZone`/`culture`, optional BOM and base64 output with content length) and `RenderDelimitedText@1` (AB#4846, fixed layouts without quoting), plus the specialized-node overview in `SKILL.md` (AB#6799). Documents the `dataType`-not-`type` trap: `type` inside a pipeline definition is taken by the serializer and never reaches a column.

## [0.21.4] — 2026-10-11

### Changed

- **`octo-operator`** — idempotent dispatch after a controller restart (AB#6471, operator PR #32 `a0fff62`, controller docs PR #52 `e609f3e`): single-flight `DeployAsync` per release, `octo-deploy:<fingerprint>` stamp in the helm revision description, reconciliations that helm already satisfies skip helm and report success, user deploys never skip. Updated the reconciliation flow, the pre-flight/watcher/cancellation section, the reverse-sync note, the test seams and the unit/E2E coverage map (`DuplicateDispatchTests`, `ControllerRestartRedispatchKindE2ETests`); added a troubleshooting note (double helm revisions or `Error` after a controller restart = operator older than the fix).
- **`pipeline-expert`** — file nodes (AB#6177): `CreateFileSystemUpdate@1`, `CreateZipArchive@1` (persist mode), `GetFileSystemContent@1` and `ToDiscord@1` attachments use `System.Files/FileSystemItem` / `System.Files/FolderRoot`, with `System.Reporting` as transition fallback on tenants that are not migrated yet; pipeline configuration (`rootFolderWellKnownName`) is unchanged. Added reference entries for `GetFileSystemContent@1` and the `CreateZipArchive@1` persist mode.

## [0.21.3] — 2026-10-11

### Changed

- **Environment URLs are placeholders** (AB#6475). `octo`, `octo-deploy`, `octo-devtools` and `octo-app-builder` (skills, references, evals, README, CLAUDE.md) no longer contain internal hostnames: the shared environments appear as `<test-2-domain>`, `<staging-domain>`, `<prod-1-domain>`, `<prod-2-domain>`, `<legacy-domain>`, the image registry as `<registry>` and the Rancher UI as `<rancher-url>`; hosting-provider remarks are gone. Each affected file points to the internal reference of the private `octo-claude-pm` plugin (`agent-operating-rules/references/environments.md`) when it is installed. Public schema URLs (`schemas.meshmakers.cloud`) are unchanged. No behaviour change.

## [0.21.2] — 2026-10-11

### Changed

- **`octo-logs`, `octo-logs-setup`** — made generic (AB#6472). The public plugin no longer names the organization's Dash0 datasets, MCP endpoint, cluster hosting providers, retention window, infrastructure repository paths or example tenant/app service names. The skills describe "logs, traces and metrics via the Dash0 MCP server" and point to the internal reference of the private `octo-claude-pm` plugin (`agent-operating-rules/references/dash0.md`) when it is installed. `/octo-logs-setup` takes the MCP endpoint as a placeholder (`<mcp-endpoint>`); the dataset comes from `listDatasets`. Behaviour of the tools, filters and D0QL recipes is unchanged.

## [0.21.1] — 2026-10-09

### Changed

- **`octo-commit`** — product theme teams work without sprints: new work items stay on the project root iteration `OctoMesh`; iterations only for customer-project, sales and bizops teams. `AI Platform Team` added to the theme teams.

## [0.21.0] — 2026-10-08

### Changed

- **`octo-logs`** — rebuilt on **Dash0** (AB#6116). Loki + Promtail no longer run on any cluster and were removed from the IaC, so the skill now reads logs through the read-only Dash0 MCP tools (`getLogRecords`, `sql`, `getFullLogRecord`, `getAttributeValues`, `getLogCorrelations`, `getSpans`/`getTraceDetails`) against the datasets `test-2`, `staging-1`, `prod-1`, `prod-2`. Filters on `k8s.namespace.name` / `k8s.container.name` / `k8s.pod.name` / `service.name` / `otel.log.severity.range` / `otel.log.body`; D0QL recipes (verified against test-2) in `references/d0ql-cheatsheet.md`, including a LogQL → Dash0 translation table. Skill name unchanged.
- **`octo-logs-setup`** — now sets up / checks the Dash0 MCP connection (`claude mcp add` + `/mcp` OAuth login + `listDatasets`). The Loki credential flow (`LOKI_USERNAME` / `LOKI_PASSWORD` in the private profile) is retired; the skill explains how to remove the obsolete variables. Skill name unchanged.

### Removed

- `octo-logs/scripts/run_logcli.sh`, `octo-logs/scripts/_logcli.ps1`, `octo-logs/references/logql-cheatsheet.md`, `octo-logs-setup/scripts/setup_loki_creds.sh` — `logcli` and the monitoring-Grafana Loki datasource no longer exist.

## [0.20.5] — 2026-10-08

### Changed

- **`octo-commit`** — follows the new Azure DevOps backlog hierarchy Epic → Feature → User Story / Bug → Task (effective 2026-10-09). New work items are created as **User Story** (with mandatory acceptance criteria), Bug or Task — never as the legacy **Issue** type — and User Stories / Bugs are linked to a parent **Feature** (`az boards work-item relation add --relation-type parent`); maintenance work goes to the team's `Sustain Q<n>/<year> – <Team>` Feature. Commits reference requirement-level items, not Epics or Features. Bug descriptions go into `Microsoft.VSTS.TCM.ReproSteps`. Team list extended with the theme teams `Core Platform Team`, `Studio UX Team`, `Platform Ops Team`, `Apps Team`.

## [0.20.4] — 2026-09-10

### Fixed

- **All 13 `SKILL.md` files** — the `description` frontmatter is now a quoted YAML scalar. Six skills (`octo`, `octo-agent`, `octo-logs`, `octo-logs-setup`, `octo-mcp`, `pipeline-expert`) had an unquoted plain scalar containing `Trigger on: ` (and, for `octo-logs`, `(test-2/staging-1/prod-1/prod-2): `). In YAML a plain scalar ends at a `": "`, so the frontmatter failed to parse with `ScannerError: mapping values are not allowed here`. Claude Code then registered those skills by directory name with **no description**, which drops them from the model's skill listing — they were reachable only by typing `/<name>` explicitly, and auto-routing from `/octo` to its siblings was broken. Reported against 0.20.3 on Claude Code 2.1.267.

### Added

- **`scripts/validate_skill_frontmatter.py`** — parses every skill's frontmatter and checks name/description presence, the 1200-char description budget and the 500-line body budget. `claude plugin validate . --strict` passes on broken frontmatter, so this check is what actually guards the regression. Run it before every release:

  ```bash
  bash skills/octo/scripts/run_python.sh scripts/validate_skill_frontmatter.py
  ```

## [0.20.3] — 2026-09-08

### Fixed

- **`octo/scripts/rt_explorer.py`** — `query` ignored `--first` and fetched every row of the transient query (the limit was applied to the query-result items, not to the `rows` connection). `--first` now bounds the rows, so `query` on a large type no longer dumps tens of thousands of rows.

## [0.20.0] — 2026-08-06

### TL;DR

octo-cli now supports **`--context <name>`**, a per-invocation context selector that runs a single command against a named context **without changing the active context** (resolution order `--context` > env var `OCTO_CLI_CONTEXT` > persisted active context; token is read from — and, for logins, written back to — the selected context, and saves merge per-context). This makes **parallel Claude sessions safe**: previously `UseContext` mutated the one global active context in `~/.octo-cli/contexts.json`, so a second session (or a `_train`/CI job) silently flipped the context — including onto prod. All octo skills now document `--context`/`OCTO_CLI_CONTEXT` as the default for agent, scripted, or parallel use and demote `UseContext` to "human setting a persistent default". Verified against the local octo-cli build (`Runner.cs`/`ContextSelection.cs`/`IContextManager.SaveEffectiveContext`).

### Changed

- **`octo` SKILL.md** — new **Targeting a context** paragraph under Invocation Syntax (full `--context` semantics, precedence, parallel-safety, `OCTO_CLI_CONTEXT` session pin, full-term-only matching); Context Discovery notes the effective-vs-active distinction; Command Reference `UseContext` row demoted; **Environment Switching** and **Temporary Tenants** rewritten to authenticate/work via `--context` instead of `UseContext` round-trips.
- **`octo/references/command-reference.md`** — added a `--context` global-flag note atop Context Management; `AddContext` and `UseContext` sections updated (create ≠ activate; `UseContext` mutates global state, prefer `--context`).
- **`octo/references/environments.md`** — all four "Switch to <env>" blocks and the "work against a previously authenticated context" block now use `LogIn -i --context <ctx>` / `AuthStatus --context <ctx>`; `UseContext` only for a persistent default.
- **`octo/references/temp-tenants.md`** — the full non-interactive lifecycle (one-time client setup, create → mirror-login → work → teardown) now runs entirely via `--context`, never touching the active context; pitfalls updated (per-context tokens, explorer scripts follow `OCTO_CLI_CONTEXT`).
- **`octo/scripts/_octo_common.py`** — `load_context()` now honors `OCTO_CLI_CONTEXT` (falls back to `ActiveContext`), so the Python explorers and octo-cli resolve the same context without mutating global state; error hints no longer prescribe `UseContext`. `_verify_data_layer.py` leftover-context warning updated.
- **`octo-deploy`** SKILL.md + `references/test-2-environment.md` — test-2 targeting via `--context test-2_<tenantId>` (create tenant / `EnableCommunication` / `AuthStatus`) instead of relying on the switched active context.
- **`octo-devtools`** `references/workflows.md` + `references/command-reference.md` — note that the `Invoke-OctoCliLogin*` / `Register-OctoCliContext` cmdlets still `UseContext`; recommend `-NoSwitch` + `--context`/`OCTO_CLI_CONTEXT` for parallel-safe agent use.
- **`CLAUDE.md`** — `_octo_common.py` description updated to reflect `OCTO_CLI_CONTEXT` resolution.

## [0.19.2] — 2026-07-08

### Changed

- `octo-commit` SKILL.md: default branch pattern is now **`feat/<username>/<short_meaningful_description>`** (e.g. `feat/reimar/implement-skill`). Every OctoMesh repo's CI triggers on `dev/*` (most also `test/*`) and `main` — `feat/*` matches no trigger, so pushes build nothing and CI runs only when a PR is opened. The long-running `dev/AB#<wi-id>_...` pattern (build on every push) remains the explicit opt-in alternative; the previous default `<username>/AB#<wi-id>_...` row is replaced by `feat/`. Work-item-resolution hint, `checkout -b` example, and review-checkpoint summary updated accordingly.
- `octo` SKILL.md: routing row for octo-commit now references `feat/` feature branches (was `dev/`).

## [0.19.1] — 2026-06-28

### Changed

- `octo-commit` SKILL.md: aligned the **Branch Naming** convention with the [meshmaker Development Guidelines](https://dev.azure.com/meshmakers/OctoMesh/_wiki/wikis/OctoMesh.wiki/141/Development-Guidelines-for-meshmaker-Teams). Default is now the user-specific pattern `<username>/AB#<wi-id>_<short_meaningful_description>` (no build on push, only on PR); the long-running feature pattern `dev/AB#<wi-id>_<short_meaningful_description>` (build on every push) is documented as the explicit alternative. Replaces the previous `dev/<username>/<feature-name>` scheme across the branch table, work-item resolution hint, `checkout -b` example, and review-checkpoint summary.

## [0.19.0] — 2026-06-22

### TL;DR

Two new skills for **deployed-cluster log access** via Loki + `logcli`: **`octo-logs`** (query and trace logs) and **`octo-logs-setup`** (safe one-time credential setup). The query skill never handles credentials — it loads the octo-tools PowerShell profile, which dot-sources the private profile that holds `LOKI_USERNAME`/`LOKI_PASSWORD`, then resolves the cluster's Loki datasource-proxy URL and runs `logcli`. Verified end-to-end against the live `test-2` cluster (label list, error queries, an `instant-query` error breakdown, and a real cross-deployment `ObjectDisposedException` trace).

### Added

**New skill `octo-logs`** (SKILL.md + 2 references + 2 scripts)
- `scripts/run_logcli.sh` (bash) — finds the monorepo root, preflights `pwsh`/`logcli`, then hands off to `_logcli.ps1` via `pwsh -File` so the LogQL query (braces/pipes/quotes) survives without re-parsing.
- `scripts/_logcli.ps1` — dot-sources the octo-tools profile (suppressing its chatter), maps cluster → `monitoring.*` base URL, reads `LOKI_USERNAME`/`LOKI_PASSWORD` (with per-cluster `LOKI_*_<CLUSTER>` override + generic fallback), **discovers the Loki datasource UID at runtime** via `GET /api/datasources` (no hard-coded UID), sets `LOKI_ADDR` to the Grafana datasource-proxy path, and runs `logcli`.
- `references/clusters.md` — the two-Grafana warning (`monitoring.*` has Loki, `grafana.*` doesn't), cluster→URL table, why logcli must target the datasource-proxy path (the wiki's `LOKI_ADDR=monitoring.<domain>` returns Grafana HTML), `mesh-admin` login source (Keeper/Vault), ~7-day retention + ~30-day query-span limit, and the corrected `brew install logcli` formula (not `grafana/tap/logcli`).
- `references/logql-cheatsheet.md` — label model (`level`/`source` only on parsed `octo` app logs; non-octo namespaces need inline filters), service/level/body-search recipes, `instant-query` rate/count forms, and the **cross-deployment tracing** pattern (drop `pod`, keep `container`, group by `pod` = by ReplicaSet rollout; prefer `|=` over `source=`).

**New skill `octo-logs-setup`** (SKILL.md + 1 script)
- `scripts/setup_loki_creds.sh` — `status` (reports private-profile path/perms and which `LOKI_*` variable **names** exist, never values) and `write` (reads the password from **STDIN only**, never a CLI arg; idempotently writes `LOKI_USERNAME`/`LOKI_PASSWORD` — or per-cluster `-c <cluster>` variants — into the private profile with perms forced to 600; PowerShell single-quote escaping verified against `pwsh`).
- SKILL.md encodes the safety contract: secret sourced from Keeper/Vault and piped straight in (Vault-pipe for the assistant, or user-pasted via the `!` session prefix); the assistant must never embed the password in a command or print it.

**Routing/docs** — `octo` hub routing rows for both skills (distinct from `octo-agent`'s local-dev debugging), README + CLAUDE.md entries.

## [0.18.1] — 2026-06-18

### Changed

- `octo-ck-miro` SKILL.md: bumped the Miro 403 cool-off from ~20 s to **~45–60 s** based on empirical observation during the v0.18.0 live test (12-CK board creation). 20 s was too short and triggered repeat 403s on the next call; ~60 s recovered cleanly. Both the workflow Step 4 note and the Common Pitfalls entry updated.

## [0.18.0] — 2026-06-17

### TL;DR

One new skill: **`octo-ck-miro`** — visualizes all Construction Kits in `octo-construction-kit` as detailed UML class diagrams on a Miro board (types with attributes/datatypes, records, enums, inheritance, associations with multiplicity, cross-CK references). Picks a git branch (default `main`) and reads YAMLs non-destructively via `git show`; targets a new Miro board or an existing one by URL.

### Added

**New skill `octo-ck-miro`** (SKILL.md + `scripts/ck_to_miro.py` + `run_python.sh` wrapper + `requirements.txt`)
- Parser reads every CK under `src/ConstructionKits/<dir>/ConstructionKit/` from a given git branch via `git ls-tree` + `git show` — never checks out, never touches the working tree.
- Handles both YAML schema variants: standard (top-level `types:/records:/enums:/attributes:/associationRoles:` arrays, `${CkName}/Element` refs) AND compact (filename-as-id, `derivedFrom: CK/Name`, `attributeName`, enum `value`) used by `Octo.Energy.Demo`.
- Emits Miro UML class DSL per CK: types blue, records green, enums yellow, external CK refs gray. Inheritance via `<|--`, associations with resolved multiplicity (`N`→`*`, `One`→`1`, `ZeroOrOne`→`0..1`, etc.). Attribute datatypes resolved through the attribute registry, including `«Record»` and `<Enum>` references with cross-CK qualification (e.g. `Basic.Address`).
- Single-column layout (x=0, y step 3500) — avoids Miro auto-layout overlap that hits multi-column grids when wider CKs (Basic auto-arranges to ~8500 px) collide with neighbors.
- Generates two top-of-board doc cards: legend (color/notation key) and dependency tree (sourced from `ckModel.yaml` `dependencies`) + content stats table.
- `--ck <name>` flag for single-CK mode.
- Operational notes in SKILL.md: sequential diagram calls (Miro 403s on bursts; ~20 s cool-off on failure), no in-place update on existing boards (no MCP delete for diagrams — "update existing" means add alongside), board URL input format validation.

### Changed

- README: switched "Ten skills" → "Eleven skills"; added `/octo-ck-miro` row with one-line summary.
- CLAUDE.md plugin-structure block: added `octo-ck-miro/` entry.
- `plugin.json` + `marketplace.json`: bumped to `0.18.0`, description extended with "Construction Kit UML visualization on Miro boards", added `miro` and `uml` keywords.

## [0.17.0] — 2026-06-10

### TL;DR

One new skill: **`octo-deploy`** — guides the promotion of an OctoMesh-powered app (built with `octo-app-builder`) from local dev to the shared **test-2** environment. Staging and production are deliberately out of scope for now. Research-verified against octo-tools cmdlet sources, the engine's catalog implementations, the `blueprint-libraries-build` commit history, live registry probes, and the test-2 cluster values in `meshmakers_staging`.

### Added

**New skill `octo-deploy`** (SKILL.md + 2 references)
- The promotion model: what must move (CK model → shared catalog or direct ImportCk, blueprint → `meshmakers/blueprint-libraries-build` via `octo-bpm`, image → `docker.mm.cloud`) vs. what is environment-portable by design (`${octo.tenantId}`, `{{domain.default}}`, the `670…001/002/003` seed associations, ChartName/ChartVersion, pipeline YAML, operator-injected registry prefix).
- Two lanes: the CI lane (Azure DevOps pipeline publishing on `main`, worked example `one-time-ticket/devops-build/azure-pipelines.yml` with the seed-tag guard) and the manual lane with verified `octo-ckc -c Publish -c PrivateGitHubCatalog` / `octo-bpm -c publish -c PrivateGitHubBlueprintCatalog` commands incl. one-time token config.
- `references/test-2-environment.md` — service URL table, `Register-OctoCliContext -Installation test-2` (incl. the `test-2_…` vs legacy `test2_…` context-name divergence), headless auth, tenant creation (`-np` for machine tokens), the `octo.environment` gate ambiguity (helm default says `dev`, blueprint comments say `test` — unresolved at runtime; mandate `[dev, test]` + the `WasSkipped` probe), Tailscale requirement for `docker.mm.cloud` off-site.
- `references/publishing.md` — catalog mechanics (what Publish writes where, per-file Octokit commits, three-level catalog.json indexes), the source-verified `ckModelDependencies` short-circuit that makes direct `ImportCk` a valid catalog-free path for CK models (but not blueprints), server-side `RefreshCatalogs` (the local cache-file-delete trick explicitly does NOT apply to test-2), image-tag rules (static tags for app workloads; same-tag re-push doesn't restart pods).
- kubectl-free verification story for test-2: `GetAdapters`/`GetDataFlowStatus`/`GetWorkloadsByChart` plus the workload entities' `deploymentState`/`statusMessage`/`lastDeploymentError` attributes as the `kubectl describe` substitute.
- Routing rows in the `octo` hub and `octo-app-builder`, README + CLAUDE.md entries.

### Changed — live-validated against a real first-time deployment (one-time-ticket → `tickets` tenant, https://tickets.test-2.mm.cloud)

- **Pool-first bring-up** (corrects the research draft): `EnableCommunication` only seeds entities; the pool starts `Undeployed` and `DeployWorkload` triggers fired in that state are silently lost (workload `Pending` forever, no error). Pool deploy is REST-only (`POST …/v1/Pool/deploy?poolRtId=…` — no octo-cli command); then (re-)run `DeployWorkload -id 670…002`. Also documented in the `octo` hub + command reference (Pools section).
- **`RefreshCatalogs` covers CK MODEL catalogs only** — blueprint catalogs have no refresh API anywhere (engine `RefreshAllCatalogCachesAsync` never exposed). New blueprint ids/versions stay invisible until the asset-repo pod restarts (`kubectl --context test-2 -n octo rollout restart deploy/octo-mesh-asset-rep-services`); only the index is cached — content of already-listed versions is fetched live from Pages (`InstallBlueprint -f`).
- **kubectl access to test-2 exists** via Rancher kubeconfig download (`rancher.mm.cloud`, no VPN; downloaded yaml must be merged into `~/.kube/config`). The kubectl-free signals remain documented as the fallback.
- CI-agent gotchas in publishing.md: octo-ckc 3.3.x `-lce false` crashes on cold-cache agents (configure via `~/.octo-ckc/settings.json` instead); `octo-bpm -c publish` soft-fails with exit 0 (grep for "published successfully").

## [0.16.0] — 2026-06-10

### TL;DR

One new skill: **`octo-app-builder`** — the end-to-end recipe for building a complete OctoMesh-powered application (custom CK model → CK catalog → blueprint → HTTP-API pipelines on the Mesh Adapter → operator-deployed Application web app). Every command, format, and pitfall in it was extracted from a real build-and-ship run on 2026-06-09 (the one-time-ticket demo: blueprint-installed, operator-deployed, browser-verified on a live tenant) — which also served as a field validation of the 0.15.0 skill set.

### Added

**New skill `octo-app-builder`** (SKILL.md + 3 references)
- The verified build sequence: CK model authoring (3-file layout, `${System}`/`${this}` reference syntax) → `octo-ckc Compile`/`Publish` into the local CK catalog → scratch-dataflow pipeline iteration → blueprint authoring (`ckModelDependencies`, seed entities with stable hand-assigned rtIds, `requires:` environment gate) → local blueprint catalog install → `InstallBlueprint` + `DeployDataFlow` + `DeployWorkload` → verification matrix.
- `references/blueprint-authoring.md` — CK source syntax, manifest fields, seed-data format, `${octo.*}` (apply-time) vs `{{domain.*}}` (deploy-time) variables, catalog layouts, lifecycle commands, ownership stamps.
- `references/http-api-pipelines.md` — verbatim, live-verified pipeline YAML for the three core API patterns (create entity, list without sensitive fields, conditional read-and-update), HTTP route/request/response semantics (response = full final DataContext; `Project@1 clear: true` as the only shaping tool), scratch-iteration loop, debugging via adapter logs.
- `references/app-workload.md` — web UI as `System.Communication/Application` workload: the property-walker chart contract (PORT/UPSTREAM_URL/probe-on-`/`), proxy-server app shape, image double-tagging for the injected `docker.mm.cloud` registry prefix + `kind load`, the Application seed entity, deploy/triage loop.
- Routing row in the `octo` hub, README + CLAUDE.md structure entries.

**Temporary tenants without user interaction** (`octo` skill)
- `references/temp-tenants.md` — verified end-to-end workflow (2026-06-10, local env) for agents to create, use, and delete a throwaway tenant with **zero interactive logins**: `LogInClientCredentials` (machine token via `OCTO_CLI_CLIENT_ID`/`OCTO_CLI_CLIENT_SECRET`) + an `-apic`-flagged client in `octosystem` that mirrors (same id/secret/scopes) into every new tenant synchronously at create time. Covers the one-time client setup, why `-np` is mandatory on `Create` (machine tokens carry no user to provision), the authorization facts (tenant create/delete require only the `octo_api.full_access` scope claim — no user subject, no roles), and mirror backfill for pre-existing tenants.
- New SKILL.md section "Temporary Tenants (Non-Interactive)", safety-rule exception allowing `-y` deletion of session-created `tmp-` tenants, and trigger keywords for temporary tenant / headless auth.

**Platform pitfalls newly documented (discovered during the validation build)**
- Local blueprint catalog cache (`~/.octo/blueprint-catalog/cache/local-blueprint-catalog-cache.json`) only rebuilds when the file is *missing* — stale cache hides new blueprints from `ListBlueprints`.
- Pipeline registration rotation: after `ImportRt -r` on a live dataflow, `DeployDataFlow` can remove an unchanged pipeline while re-registering a changed one (symptom: 200/empty body in ~0.1 ms on one route).
- `SetPrimitiveValue@1` fails the whole pipeline on missing source paths — optional CK attributes need `If@1` guards.
- `SetPipelineExecutionResult@1` does not shape `FromHttpRequest@1` responses; without a final `Project@1 clear: true` the response leaks the request body and lookup results.

### Validation notes (0.15.0 rework, field-tested)

The one-time-ticket build ran against the skill set in anger: hub routing, context discovery, `ImportCk`/`ImportRt -w`, `preflight --for-import`, communication workflows, and the pipeline-expert node references all held up — pipeline YAML authored from the references worked on first deploy except for the pitfalls above, which are now documented. No factual errors found in the 0.15.0 content during this run.

## [0.15.0] — 2026-06-09

### TL;DR

Full overhaul of the plugin against the OctoMesh platform state of 2026-06-09 (the skills had last been updated 2026-04-11). An exhaustive audit found **58 factual discrepancies** in the five existing skills — **12 of them breaking** (following the docs would fail outright) — all fixed and re-verified against source code and live `octo-cli` help output. The `octo` skill gains ~70 previously undocumented CLI commands (blueprints, CK catalogs, stream-data archives, groups, client mirrors, workloads, AI services). `pipeline-expert` replaces two removed nodes and documents 20+ new ones. **Three new skills** cover platform pieces that emerged since the plugin was created: `octo-mcp` (MCP server development), `refinery-studio` (Angular frontend), and `octo-operator` (Kubernetes operator + Helm). The whole plugin is modernized to the current Claude Code plugin spec: prose-first descriptions under the listing cap, SKILL.md bodies under 500 lines, `$schema`-validated manifests, corrected versioning guidance, plus a new README and this changelog.

### Added

**New skills**
- **`octo-mcp`** — developing/extending the OctoMesh MCP server (`octo-mcp-service`, ~181 tools): the three tool families, `*ClientContext` helper pattern, `[McpRisk]` risk classification + confirm-gate convention, mandatory test conventions (~525 tests), the adding-a-new-tool checklist, file-transfer architecture, local run/connect instructions.
- **`refinery-studio`** — Angular development on the Data Refinery Studio: verified tech stack (Angular 21.2, Apollo Angular 13, Kendo 23.2, TS 5.9), multi-tenant routing, `OctoGraphQlDataSource` list-view pattern, GraphQL codegen workflow, LCARS two-tier theme token system, `octo-frontend-libraries` linking, common pitfalls. Includes `references/lcars-theme.md` and `references/data-source-and-components.md`.
- **`octo-operator`** — the .NET 10 KubeOps Communication Operator: edge vs central deployment, Helm values layering (context < base < overrides), release-name contract (`{tenantId}-{workloadRtId}`), secret injection tiers, CRD generation, TUnit + Microsoft.Testing.Platform test workflow, kind developer loop (cross-referencing octo-devtools), and the `octo-helm-core` chart repo. Includes `references/operator-internals.md` with the full `OperatorOptions` env-var table.

**octo**
- Documented (each verified via `octo-cli <Command> --help`): `ListContexts`, `LogInClientCredentials` (CI/headless auth via `OCTO_CLI_CLIENT_ID`/`OCTO_CLI_CLIENT_SECRET`), `Config`, `GetTenants`; 9 blueprint commands; 8 CK catalog/library commands (`ListCatalogs` … `FixAll`); 9 archive-lifecycle/rollup commands; 5 client-mirror commands; `GetPools`; 4 workload commands; `SetPipelineDebug`/`GetPipelineDebug`; `MovePipelines`; `EnableAi`/`DisableAi` (with `EnableCommunication`-first and `-aisu` prerequisites); 10 group, 5 email-domain-group-rule, 5 external-tenant-user-mapping, and 4 admin-provisioning identity commands; `AddOctoTenantIdentityProvider`.
- New flags: `--aiServicesUri (-aisu)` on `AddContext`/`Config`, `--autoProvision (-apic)` on `AddClientCredentialsClient`, `-asr`/`-dgid` on all identity-provider Add commands.
- Documented `pipeline_validate.py`; System.StreamData CK type hierarchy + blueprint CK types for rt_explorer; the `::` association meta-query syntax (`…::totalCount`/`::exists`); StreamData roles (`StreamDataAdminRole` required for archive lifecycle) and the `DataModelManagement` role.
- Routing rows for the three new sibling skills.

**octo-devtools**
- **Non-interactive service management as the agent default**: `Start-Octo -nonInteractive $true` + standalone `Stop-Octo` (signal-file based); explicit rule never to use `Invoke-BuildAndStartOcto` from an agent session.
- Local Kubernetes (kind) group: `Install-OctoKubernetes`, `Deploy-OctoOperator`, `Get-OctoKubernetesStatus`, `Uninstall-OctoKubernetes`, `Import-OctoImageToKind`, `Add-/Remove-OctoLocalCaTrust` — with the docker-compose mutual-exclusivity note.
- `Register-OctoCliContext` as the recommended context/auth setup (installations `local|test-2|staging-1|prod-1|prod-2`); `Invoke-OctoCliLoginStaging/Production` marked legacy.
- Infrastructure backup cmdlets (`Backup-/Restore-/Get-/Remove-OctoInfrastructureBackup`), `Compare-CkVersions`, `Compare-Pipelines`, `Register-AiBastion`/`Get-AiBastionStatus`, `Get-BranchAvailability`, `Remove-KubeConfig`, `Invoke-SetDebugConfiguration`.
- Start-Octo AI/MCP service flags (`-aiService`, `-aiWorker`, `-mcpService`, `-dataRefineryStudio`, `-frontendLibraries`) with verified defaults and ports.

**octo-agent**
- Blueprint debugging (System/BlueprintInstallation|History|Backup CK types, `BlueprintOperationFailed` events, `LibraryStatus`/`FixAll` as diagnostics).
- CK migration internals: post-chain schema-only bridge, `CreateBackup` default false, error code 66 (multi-version conflict), GitHub catalog MSBuild toggles, `EnsureCkModelInstalledAsync` pre-2026-06-02 silent-skip bug history.
- CrateDB `Runtime.Engine.CrateDb` project split; 3-node cluster note; services table now includes MCP (5017/5016), AI services (5019/5018), AI worker (5023/5022).
- OIDC persistent-grant debugging (per-tenant since AB#1586 — see Fixed), AD-group sync behavior, Hangfire 1s polling default, mongorestore-EOF pattern, `Compare-CkVersions`.
- New `octo-distributedEventHub` reference section: the four messaging patterns and `AddDistributionEventHub` registration.

**octo-commit**
- Explicit review checkpoint: never push or open a PR without explicit user approval in the current session ("I'll look at it later" = STOP).
- Task work-item type (default prefix `New`, based on a 422/237 New/Fix tally of repo history); all six real ADO teams; `az repos pr create --work-items`; initial-push `-u` requirement; full repo-remotes table in new `references/repo-remotes.md` with every remote verified.

**pipeline-expert**
- New nodes (every property verified against C# configuration classes): `SetPipelineExecutionResult@1` (the only way pipeline OutputData is persisted — prominent "why is OutputData empty?" callout), `Group@1`, `ToDiscord@1`, `DeployPipeline@1`, `UpdateRtEntityIfNewer@1`, `BackfillFromRtEntity@1`, `ApplyDataPointMappings@1`, `BuildMappingTargets@1`, `GenerateDataPointMappings@1`, `MapToRecordArray@1`, `UpdateRecordArrayItem@1`, `ValidateDataPointCoverage@1`, `SimulateEnergyMeasurements@1`, and six Zenon nodes (`ReadZenonArchiveInfo/Data`, `ListZenonProjects`, `Get/SetZenonDynamicProperty(-ies)`).
- `ToPipelineDataEvent@1`/`FromPipelineDataEvent@1` await-result mode; `For@1` `countPath`; `AnthropicAiQuery@1` MCP integration (`ApiKeyConfigurationName`, `McpServerUrl`, `MaxToolRounds`, `McpToolNames`, `ConversationHistoryPath`); `Simulation@1` Energy.* simulator keys; pipeline debug toggle + DataFlow-level operations in the deployment workflow.

**Plugin/repo level**
- `README.md` (skill overview + installation), this `CHANGELOG.md`.
- Manifests: `$schema`, `displayName`, `homepage`, `repository`, `keywords`, author email; `claude plugin validate --strict` passes and is documented as the pre-release gate.

### Changed
- All 8 frontmatter descriptions rewritten prose-first ("what + key use case" first, `Trigger on:` tail) and brought under the 1536-char listing cap — `pipeline-expert`'s old keyword-dump description sat at the cap and was being silently truncated.
- `octo` SKILL.md restructured 616 → 494 lines, `pipeline-expert` 661 → 497 (both under the 500-line guideline); exhaustive flag/property detail moved into `references/`.
- `environments.md` rewritten around `Register-OctoCliContext` installations and current `*.octo-mesh.com` cluster domains (legacy `*.meshmakers.cloud` domains retained as documented legacy).
- `ListContexts` replaces `UseContext` (without `-n`) as the documented way to list contexts.
- `octo-commit` `allowed-tools` tightened from broad grants (`Bash(git:*)`, `Bash(az:*)`, `Bash(gh:*)`, `Bash(dotnet:*)`, `Bash(npm:*)`) to the specific subcommands the workflow uses.
- Co-Authored-By convention documented as model-specific (`Claude <model name> <noreply@anthropic.com>`).
- `CLAUDE.md` versioning guidance corrected: semver bump per release (not per commit); when both manifests declare a version, `plugin.json` wins.

### Fixed
Breaking documentation errors (following the old docs failed outright):
- **octo**: removed dead commands `DeployAdapter` (replaced by `DeployWorkload`), `GetServiceHooks`/`CreateServiceHook`/`UpdateServiceHook`/`DeleteServiceHook` (removed from platform 2026-02-28), and `Detach` (never registered in the CLI).
- **octo-devtools**: `Start-Octo` parameter model was entirely wrong — the documented `-noBot`/`-noReporting`/`-noIdentity`… switches do not exist; real interface is Boolean flags (`-botService $false`, …). `AspNetDeveloperCertificate` is a module, not a cmdlet (real functions: `New-/Test-/Remove-AspNetDeveloperCertificate`). `Invoke-OctoCliReconfigureLogLevel` has three mandatory parameters. `Remove-GlobalNuGetPackages` takes no parameters.
- **octo-agent**: MongoDB replica set is `rs`, not `rs0`; CK model compile table corrected (System ← engine, System.Notification ← common-services, System.StreamData ← engine-mongodb, System.UI ← admin-panel); `AddCkModelSystemBotV3`; `Dump`/`Restore` use `*.tar.gz`, not `.json`; build chain now shows `octo-communication-controller-services` as explicit step 9 (feeds `octo-ai-services`); all framework references are net10.0.
- **octo-commit**: WIQL queries use `az boards query --wiql` (`az boards work-item query` does not exist); team is "Solutions Team" (plural); the docs repo is `reikla/ai-docs`, not `reikla/docs`.
- **pipeline-expert**: `SaveInTimeSeries@1` no longer exists → `SaveStreamDataInArchive@1` (+ `SaveTimeRangeStreamDataInArchive@1`); `EnrichWithMongoData@1` no longer exists → `BackfillFromRtEntity@1`; cron expressions are standard 5-field (the documented 6-field with-year format was wrong); `octo-adapter-eda` does not exist locally (EDA nodes moved to an external-adapter note); `AnthropicAiQuery@1` `apiKey` is optional, not required; `sortOrders` uses `attributeName`, not `attributePath`; `GetPipelineConfigByWellKnownName@1`, `FromExecutePipelineCommand@1`, and `Distinct@1` are SDK nodes available on all adapters; `Simulation@1` is an Extract node.
- Research-input correction surfaced during verification: OIDC persistent grants are stored **per-tenant** (CK type `System.Identity/PersistedGrant`, since AB#1586) — the identity-services CLAUDE.md claiming "always system tenant" is stale relative to its own source; this skill documents the verified per-tenant behavior.

### Removed
- All references to the dead commands listed under Fixed, including the legacy `GetPool`/`DeployPoolAdapters`/`UndeployPoolAdapters` trio.
- The committed-docs claim that `UseContext` is the primary context-listing mechanism.

## [0.14.0] and earlier

Pre-changelog era (2026-02-26 → 2026-04-11); see git history.
