---
name: octo-mcp
description: "Develop and extend the OctoMesh MCP server (octo-mcp-service) — the Model Context Protocol server exposing ~181 tools that mirror octo-cli plus generic CK CRUD and aggregation/stream-data queries, used by AI assistants to administer OctoMesh tenants without the CLI or GraphQL. Use when adding or modifying MCP tools, classifying tool risk, wiring *ClientContext helpers, building file-transfer flows, or following the mandatory test conventions. Trigger on: MCP tool development, octo-mcp-service, adding MCP tools, McpRisk, MCP server, model context protocol server work in OctoMesh."
---

# OctoMesh MCP Server Development

## Purpose

Guide for developing and extending **`octo-mcp-service`** (repository `octo-mcp-service`), the OctoMesh **Model Context Protocol** server. It exposes **~177 tools** (181 distinct `[McpServerTool]` methods today) that mirror the full `octo-cli` command surface plus generic CK-type CRUD and aggregation/stream-data queries. AI assistants connect over HTTP and administer tenants — identity, blueprints, communication, time-series, reporting, file transfer — without invoking the CLI or writing GraphQL.

This skill is for **working on the server itself** (adding/changing tools), not for *using* it as a client. The single most valuable workflow is the **Adding a New Tool checklist** below.

**Ground truth lives in the repo's own `CLAUDE.md`** — it is rich and authoritative. Read it before any substantial change. This skill is the fast operational overview that points at the right conventions.

## The Three Tool Families

Know which family you are touching before you write code — they have different code paths, conventions, and cost profiles, and must not be merged.

| Family | Talks to | Helper pattern | Lives in |
|---|---|---|---|
| **1. Platform-admin** | Backend services over HTTP via `Meshmakers.Octo.Sdk.ServiceClient` | `*ClientContext.TryBuild` | most `Tools/*Tools.cs` |
| **2. Generic CK CRUD + schema** | Runtime engine (MongoDB) directly via `ITenantRepository` | none (direct) | `RuntimeEntityCrudTools`, `SchemaDiscoveryTools` |
| **3. Aggregation + stream-data** | Engine directly (`ITenantRepository` / `ITenantContext.GetStreamDataRepository()`) | `AggregationMapper`, `StreamDataContext` | `RuntimeAggregationTools`, `StreamDataAggregationTools`, `StreamDataMetadataTools` |

**Decision:** mirrors an `octo-cli` command → Family 1 (`*ClientContext`). Runtime/CRUD read-write or schema discovery → Family 2. Aggregation, stream-data, or persisted-query execution → Family 3 (`AggregationMapper`, never `*ClientContext`).

For the full architecture rationale, aggregation internals, persisted-query dispatch, and archive-path traversal, read `references/architecture.md`.

## The `*ClientContext` Helper Pattern (Family 1)

Every SDK-backed tool starts the same way — **never call the factory directly**:

```csharp
var ctx = IdentityClientContext.TryBuild(server, tenantId);
if (ctx.Error != null)
{
    return new MyResponse { IsSuccess = false, ErrorMessage = ctx.Error };
}
// ctx.Client is the IIdentityServicesClient; ctx.TenantId is the resolved tenant
```

`TryBuild` is an `internal sealed record` factory that: pulls the session access token (`McpSessionContext.TryGetAccessToken`), returns `"Not authenticated. Call 'authenticate' first."` if missing, resolves the tenant via `ITenantResolutionService`, then builds a **fresh per-request** SDK client through `IOctoServiceClientFactory`. It returns a `(Client, TenantId, Error)` triple.

Six context helpers in `src/McpServices/Services/`:

| Context | Backing SDK client | Tenant routing |
|---|---|---|
| `IdentityClientContext` | `IIdentityServicesClient` | per-tenant (`{tenantId}/v1`) |
| `AssetClientContext` | `IAssetServicesClient` | per-tenant |
| `CommunicationClientContext` | `ICommunicationServicesClient` | per-tenant, falls back to system |
| `StreamDataClientContext` | `IStreamDataServicesClient` | system (`api/v1`), tenant per call |
| `ReportingClientContext` | `IReportingServicesClient` | per-tenant, falls back to system |
| `AiClientContext` | `IAiServicesClient` | per-tenant (`enable_ai` / `disable_ai`, URL `OctoServiceUrls:AiServiceUrl`) |
| `BotClientContext` | `IBotServicesClient` | system-scoped |

Tenant lifecycle tools: `create_tenant` takes `scratch` (SDK flag; the service accepts it only for a client-credentials caller of the direct parent; `restore_tenant` has none - restore into a scratch tenant with its child token), `delete_tenant` takes `disableFeatures` (switches off the enabled capabilities with the session's token for the child through the SDK `TenantFeatureDisabler`, then deletes; works for a **user** session whose token can be exchanged for the child, a client-credentials session uses octo-cli `Delete --disable-features`).

For rare `Bot`/`AdminPanel` one-offs (e.g. `reconfigure_log_level`) there is no helper — grab the factory via `server.Services.GetRequiredService<IOctoServiceClientFactory>()`.

**CRITICAL: never share SDK clients across requests.** They cache `ServiceUri` on first use, so a reused client routes the wrong tenant on the second call. `TryBuild` returns a fresh client every time — always go through it.

## Tool Signature & Response Envelope

```csharp
[McpServerTool(Name = "my_snake_case_tool")]
[McpRisk(McpRiskLevel.Medium)]   // omit for Low
[Description("Equivalent to octo-cli MyCommand. Plus what it does.")]
public static async Task<MyResponse> MyTool(
    McpServer server,
    [Description("Required arg description.")] string requiredArg,
    [Description("Optional arg.")] bool? optionalArg = null,
    [Description("Tenant to operate on. Falls back to URL route.")] string? tenantId = null)
```

- `static async Task<TResponse>`; first param is `McpServer server` (**not** `IMcpServer`).
- Every parameter needs a `[Description]` — these become the AI's documentation.
- `tenantId` is the **last** optional parameter on tenant-scoped tools.
- Tool `Name` is `snake_case` mirroring the CLI verb (CLI `CreateTenant` → MCP `create_tenant`).

Response envelope (minimum fields):

```csharp
public class MyResponse
{
    public bool IsSuccess { get; set; }
    public string? ErrorMessage { get; set; }
    public string? Message { get; set; }
    public string? TenantId { get; set; }
    // ... tool-specific payload
}
```

- **Never throw** out of a tool — catch and put `ex.Message` into `ErrorMessage`.
- **Never write to `Console` or `ILogger`** for user-visible output — the MCP transport does not surface stdout to the client. Use `Message` / `ErrorMessage`.
- **Return SDK DTOs as-is** (`UserDto`, `ClientDto`, …); the framework serialises them. For composite payloads add a wrapper DTO in `src/McpServices/Models/<Domain>Responses.cs`, grouped by domain — not one file per type.

**CS1591 breaks the build.** `TreatWarningsAsErrors` is on, so every public type/property/method on a new tool class needs an XML doc summary.

## Entity Query Paging — default 100, hard max 1000

The Family-2/3 tools read the engine directly, so the asset repository's API guard against unbounded queries never sees them. They bound themselves through `Services/QueryPaging.cs`:

| Tool | Page size | Skip |
|---|---|---|
| `query_entities`, `query_entities_simple` | `limit` | `offset` |
| `navigate_associations` | `take` | `skip` |
| `get_association_tree` (root entities) | `rootTake` | `rootSkip` |
| `get_association_tree` (children per node and target type) | `childTake` | via `navigate_associations` `skip` |
| `execute_runtime_query` (`RtSimpleRtQuery` entities, `RtGroupingAggregationRtQuery` groups) | `take` | `skip` |
| `query_entities_grouping` (groups) | `take` | `skip` |

- No page size → `DynamicToolOptions.GetEffectiveDefaultQueryLimit()`: the configured `DefaultQueryLimit` (100 by default), lowered to the effective maximum when that is smaller.
- Page size above `GetEffectiveMaxQueryResultLimit()` (1000 unless configured lower) → **refused** before any session or engine call, with an error that names the limit (`limit 5000 exceeds the maximum of 1000; page with offset ...`). Never silently cap. A page size below 1, a negative skip and a skip above `int.MaxValue` minus the maximum are refused too. `execute_runtime_query` checks `take` before it loads the persisted query, so an oversized `take` is refused for every subtype.
- `MaxQueryResultLimit` can be lowered in config, never raised: `DynamicToolOptions.MaxPageSize` (1000) is a constant, a higher value is ignored, logged at startup and reported by the health check (Degraded).
- Every entity result carries `Paging` (`QueryPagingInfo`: `skip`, `take`, `defaultTakeApplied`, `maxTake`, `returnedCount`, `hasMore`, `nextSkip`, `hint`); for `execute_runtime_query` the `RtSimpleRtQuery` and `RtGroupingAggregationRtQuery` results. `hasMore` compares with the engine's total count when it reports one, else it is true for a full page. Clients page with `nextSkip` until `hasMore` is false.
- **Children of `get_association_tree`**: every association-target query (each node, each target type of the role, every depth) reads one page of `childTake` (`QueryPaging.ResolveChildren`: default 100, maximum 1000, larger refused before any engine call: `childTake 5000 exceeds the maximum of 1000; ...`). Every node whose children were loaded carries `childPaging`: one entry per target type with `targetCkTypeId` and a `QueryPagingInfo` block. When `hasMore` is true, the hint names the continuation: `navigate_associations` with the node's `ckTypeId` and `rtId`, the same `ckRoleId` and `direction`, `targetTypeId`, `skip = nextSkip` and the resolved `tenantId` (already paged; the tenant makes it work on the tenantless endpoint too). `maxDepth` is between 0 and `DynamicTools:MaxAssociationTreeDepth` (default 5), refused otherwise; `maxDepth` 0 returns the roots only. A node budget bounds the whole tree (`DynamicTools:MaxAssociationTreeNodes`, default 5000; the caller's `maxNodes` can only lower it): once used up no further child query runs, the result has `truncated: true`, and every node not expanded has `childrenNotLoaded: true` and a `childPaging` hint (`navigate_associations`, `skip=0`).
- **Aggregation and grouping**: the engine aggregates in memory over every matching entity document and needs `skip`/`take` = null, so paging is no bound there. `query_entities_aggregation`, `query_entities_grouping` and the aggregation subtypes of `execute_runtime_query` read only through `Services/RuntimeAggregationReader.ReadAsync`, which opens the engine's `RuntimeAggregationBound` (always enforced, no separate count query). Limits: `DynamicTools:AggregationBound:MaxEntities` (default: the effective `MaxQueryResultLimit`, 1000; `DynamicTools:MaxAggregationEntityCount` is its deprecated alias) and `DynamicTools:AggregationBound:MaxGroups` (default 1000). Above a limit the call is refused with `ASSET1009` and an `aggregationLimit` block (CK type, limit kind, limit, `foundAtLeast` = limit + 1 or more, setting); the caller narrows the filter. A new aggregating tool uses the reader too: `GetRtEntitiesByTypeAsync` with an aggregation called directly is unbounded in this service. The groups are paged with `take`/`skip` and the paging block; the scalar aggregation returns one row and no paging block.

**A new tool that returns runtime entities** calls `QueryPaging.Resolve(server, take, skip, "<takeArg>", "<skipArg>")` first, passes `paging.Skip`/`paging.Take` to the engine, returns `paging.ToInfo(returned, totalCount)` and states default, maximum and paging in its description (`RuntimeEntityCrudTools.PagingDescription`). Test it like `Tools/RuntimeQueryPagingTests`: no limit → take 100, 1000 accepted, 1001 refused without an engine call, skip forwarded.

## Risk Classification — `[McpRisk]`

`[McpRisk(McpRiskLevel.Low|Medium|High)]` (in `src/McpServices/Models/`) classifies a tool's blast radius. The AI Adapter worker calls `get_tool_risk_metadata` once at session start and uses the result to drive its **user-facing approval gate**. `ToolRiskRegistry` reflects over the assembly at startup; tools without the attribute resolve as **Low**.

**This is metadata, not authorisation** — authorisation is delegated to the backend services via the propagated OAuth token.

| Level | Use for | Worker behaviour |
|---|---|---|
| **Low** (default, omit attr) | read-only, schema introspection, narrow single-instance create/update | runs without prompting |
| **Medium** | single-instance deletes, schema-driven actions, bulk reads | logs/audits, does not pause |
| **High** | bulk delete, dropping a CK type/attribute/enum value, prod deploy, force-push, blueprint install/uninstall/apply-update | pauses on PreToolUse for approval |

Decide the level **when you write the tool** — flipping it later is a behaviour change for any consumer that cached the registry. (Current spread: ~53 High, ~49 Medium, the rest Low by default.)

## Confirm-Gate for Destructive Operations

The CLI uses an interactive `(y/N)` prompt; MCP cannot, so destructive tools take a `confirm` parameter:

```csharp
public static async Task<MyResponse> DeleteThing(
    McpServer server, string thingId,
    [Description("Must be true to actually delete.")] bool confirm = false,
    string? tenantId = null)
{
    if (!confirm)
        return new MyResponse
        {
            IsSuccess = false,
            ErrorMessage = $"Refusing to delete '{thingId}' without confirm=true."
        };
    // ... actually do it
}
```

**CRITICAL:** never default `confirm = true`; never skip the gate inside a batch helper — every destructive call passes through it. Test the refusal path. A High-risk tool typically pairs `[McpRisk(High)]` with a `confirm` gate.

## Adding a New Tool — Step-by-Step Checklist

The core workflow. Paths are relative to the `octo-mcp-service` repository root.

1. **Find the source command.** For a Family-1 tool, locate the equivalent in `octo-cli/src/ManagementTool/Commands/Implementations/**`. Note the SDK method signature, required args, and whether it is destructive.
2. **Pick the family / context.** Family 1 → choose the `*ClientContext` matching the SDK client the CLI uses. Family 2/3 → use `ITenantRepository` / `AggregationMapper` / `StreamDataContext`.
3. **Add a response DTO** if the payload is non-trivial: `src/McpServices/Models/<Domain>Responses.cs` (or `Models/Aggregation/` for Family 3). Reuse existing envelopes where possible.
4. **Write the tool method** in the right `Tools/<Domain>Tools.cs` following the signature pattern. Add `[McpRisk]` and a `confirm` gate if destructive. XML-doc every public member.
5. **New SDK client?** (Bot, AdminPanel) — update `IOctoServiceClientFactory` + `OctoServiceClientFactory` + `OctoServiceUrlOptions` + the test `ToolTestBase`.
6. **Write tests** in `tests/McpServices.Tests/Tools/<Domain>ToolsTests.cs` — see Test Conventions below. Mandatory: happy path, unauthenticated, missing/invalid args, and (if destructive) confirm-required.
7. **`dotnet build src/McpServices/McpServices.csproj -c DebugL`** then **`dotnet test Octo.McpServices.sln -c DebugL`** — all green before commit.
8. **Update `README.md`** Available Tools section only if you added a new tool *category*.
9. **Keep the tool name short.** Unique, `^[a-zA-Z0-9_-]+$`, at most **37 characters**, so a client prefix such as
   `mcp__octomesh-prod1-aidev__` (27) stays within the 64-character limit some clients enforce.
   `tests/McpServices.Tests/Tools/ToolNameRulesTests.cs` checks every registered tool; names that were longer before
   the rule are listed there as an exception list (`KnownOverLongNames`, today only
   `add_active_directory_identity_provider`) and are not renamed, because a rename breaks clients and agent
   definitions. A new tool over 37 characters fails the test.

## Server Name and Agent Tool Lists

How Claude Code agents reach this server (AB#11110):

- **One fixed server name, in user scope.** The `octo-claude-pm` plugin ships no OctoMesh server. Each developer
  registers the knowledge server of their tenant once, in user scope and under exactly the name
  `octomesh-knowledge`, then signs in with `/mcp`:

  ```bash
  claude mcp add --transport http -s user octomesh-knowledge https://<mcp-host>/<tenant>/mcp
  ```

  Agents address its tools as `mcp__octomesh-knowledge__<tool>`; under another name they do not see them.
- **Explicit names, no wildcard.** An agent's `tools:` list filters MCP tools, but Claude Code still injects the
  instructions of every connected server. Agents that should use the knowledge pages list exactly
  `mcp__octomesh-knowledge__knowledge_search` and `mcp__octomesh-knowledge__knowledge_get`; never
  `mcp__octomesh-knowledge__*`, which would also hand over the administration tools. A session without an agent and
  subagents without a `tools:` list still see every tool of the server, behind the permission prompt.
- **Short names for agent tools.** With the 25-character prefix `mcp__octomesh-knowledge__`, a tool an agent
  definition names keeps to 39 characters (`ToolNameRulesTests.AgentKnowledgeTools_FitTheUserServerPrefix`).
- **Missing tools.** The knowledge-first server instructions end with `KnowledgeFirst.ToolsUnavailableText`: a session
  that cannot call `knowledge_search`, neither from its tool list nor after loading it as a deferred tool, says once
  that the knowledge tools are not available and does not call the server broken.
- Which agents get the two tools is decided in `octo-claude-pm` (if installed, its `agent-operating-rules` apply).

## Mandatory Test Conventions

Tests live in `tests/McpServices.Tests/` (xUnit + Moq + FluentAssertions), **one test file per `Tools/` class**. There are ~525 tests today across 35 tool files — roughly **2.4+ tests per tool**. Do not lower the ratio; every tool ships with its tests in the same commit.

Per-tool minimum coverage:
- **Happy path** — mock the SDK client, return a realistic DTO, assert `IsSuccess = true` and that the right SDK method was called with the right args.
- **Unauthenticated** — `GivenUnauthenticated()`, assert `IsSuccess = false`, `ErrorMessage` contains `"Not authenticated"`, **no** SDK call.
- **Missing required args** — pass empty/null, assert a validation error, no SDK call.
- **Destructive without confirm** — assert refusal when `confirm` is absent.

`ToolTestBase : TestBase` provides the mock `McpServer`, `IMcpSessionTokenStore`, `IOctoServiceClientFactory`, the 7 per-SDK-client mocks (`MockIdentityClient`, `MockAssetClient`, …, `MockAdminPanelClient`), the real `FileTransferStore`, and helpers `GivenAuthenticated()` / `GivenUnauthenticated()` / `GivenTokenExpired()`.

```csharp
public class MyToolsTests : ToolTestBase
{
    public MyToolsTests() { GivenAuthenticated(); }

    [Fact]
    public async Task MyTool_HappyPath_CallsSdk()
    {
        MockIdentityClient.Setup(c => c.DoSomething("x")).ReturnsAsync(new SomeDto());
        var result = await MyTools.MyTool(MockServer.Object, "x");
        result.IsSuccess.Should().BeTrue();
        MockIdentityClient.Verify(c => c.DoSomething("x"), Times.Once);
    }
}
```

**Test pitfalls:**
- `CkTypeId` is `Name-VersionUint`, not SemVer — `new CkTypeId("MyType-1")` works; `"MyType-1.0.0"` throws.
- `OctoObjectId` must be a 24-char hex string (e.g. `"507f1f77bcf86cd799439011"`).
- Moq matchers must use the declared type-param — `It.IsAny<IEnumerable<T>>()`, not `It.IsAny<List<T>>()`.

**CI runs the suite in `Release`** (not `DebugL`) against published NuGet packages. When you suspect a config-sensitive break, mirror it locally with `dotnet test Octo.McpServices.sln -c Release`. Real-service tests go in a separate `*SystemTests` project (the CI glob excludes `*SystemTests.csproj`).

## Generic CK Method Tool — `invoke_ck_method`

`invoke_ck_method(ckTypeId, methodId, rtId?, parameters?, idempotencyKey?, tenantId?)` (`Tools/CkMethodTools.cs`) calls one
method of a CK type that has no dedicated tool, typically an app method such as a booking. It is a Family-1 tool: one
GraphQL method mutation on the tenant's asset repository (`runtime.<type>s.<method>`), sent with the caller's own
tenant-aware token through `IOctoServiceClientFactory.CreateTenantClient` and an SDK `CkMethodClientBase`. The asset
repository's method gateway authorizes the call (method roles, `allowSelf`, scopes, target, parameter validation) exactly as
for a GraphQL caller.

- **Invariant:** never more than the same caller could do with one GraphQL method call on the same tenant — no engine,
  dispatcher or bus access, no service identity, no retry with another token. Narrower than GraphQL is allowed, wider never.
- **Document:** built like the generated SDK method clients (`MethodClientCodeGenerator`); every name comes from the resolved
  CK definition and is checked against the GraphQL name pattern, while `rtId`, the parameters (one JSON object, at most
  256 KiB) and the idempotency key go only into the variables.
- **Refused before any call** (decided from the resolved definition, fail closed): methods of System models (model name of
  the concrete or declaring type starts with `System`, any case, also when inherited — they have dedicated tools with their
  own risk class and confirm gate), knowledge page types and types derived from them (only the knowledge tools write
  them), methods with a `sensitive` result or parameter, abstract or unknown types and methods, a missing or superfluous
  `rtId`, malformed or oversized parameters.
- **Result:** success → `invocationId` plus `result` (raw JSON) or the `operation` handle of an asynchronous method (no MCP
  tool reads operation results yet; read them through GraphQL). A refusal
  of the server → `methodError` with `code`, `parameters` and `details` exactly as in the GraphQL error's `extensions`, plus
  `declared` (the method lists the code in its `errors`). So an agent sees the same declared code as a GraphQL caller.
- **`CONCURRENT_CHANGE`** is the recommended code a method declares when its conditional write lost against a concurrent
  call (e.g. a slot booked twice: unique index plus `ApplyChanges@2` with `onDuplicateKey: Report`). It is a declared method
  code, not a platform constant.
- **Risk:** `[McpRisk(Medium)]`, the class of the generic CRUD write tools. Tests (`CkMethodToolsTests`) compare the declared
  code with the GraphQL wire answer of the same refused call and cover one abuse case each (other tenant, method without
  rights, undeclared method, oversized and malformed parameters, injection, System methods, sensitive result,
  unauthenticated, undeclared codes). Details: `octo-mcp-service/docs/ck-method-clients.md`.

## File-Transfer Architecture

Binary payloads do **not** go through tool parameters — a separate HTTP channel does. The JSON-RPC tool call hands out an opaque transfer id plus a one-time transfer key; bytes flow through `FileTransferController` (`src/McpServices/Routing/`) at `/file-transfer/upload` and `/file-transfer/download`. The id travels only in the `X-Transfer-Id` header — never in the path or query (the old `/file-transfer/{upload,download}/{id}` routes answer 404).

- `IFileTransferStore` / `FileTransferStore` — disk-backed buffers under `Path.GetTempPath()/octo-mcp-file-transfer/<random>/`; ids are random 128-bit GUIDs that expire in 30 min. Keeps only the SHA-256 hash of each live key.
- `FileTransferHandout` — the one way a tool hands out a transfer: `ReserveUpload` / `RegisterDownload` register it for the caller (`McpSessionContext.GetFileTransferOwner(server)`) and issue its key. A new tool that creates a transfer goes through it, never through the store directly.
- `FileTransferSweeper` — `BackgroundService` purging expired entries every 5 min.
- `FileTransferController` — `PUT /file-transfer/upload` (5 GiB cap, streaming, `Content-Type` header required) and `GET /file-transfer/download` (range support, single-use).

**Request authentication — id plus key or token:**

- **One-time key** — every transfer-creating tool returns `transferKey`, `transferKeyHeader` (`X-Transfer-Key`) and `transferKeyExpiresAtUtc`. Lifetime `Mcp:FileTransferKeyLifetime` (default 5 min, > 0 and at most 10 min, validated at start, never longer than the transfer). Works **once**, bound to creator principal, tenant, transfer and direction (an upload key does not open a download).
- **Or the creator's bearer token** (`Authorization: Bearer <token>`, transport policy checked in the service). Another principal or tenant gets **404**, like an unknown id. The token also works after the key expired or was used (resume of an aborted download).
- **Every key failure gets 401 with one identical body** (missing, wrong, expired, used, foreign, wrong direction, foreign token). Never add a distinguishing error.
- **A failed transfer needs a new tool call**: an accepted key stays spent even if the PUT/GET then fails; a failed PUT also ends the reservation.
- Never put id or key into a URL, log, span or error body; the tool `Message` names the header, never the key. Examples use placeholders only.

Upload-then-import flow (URL built from `McpServiceOptions.PublicUrl`, default `https://localhost:5017`):

```
prepare_file_upload(fileName) → { transferId, uploadUrlPath: "/file-transfer/upload", transferIdHeader: "X-Transfer-Id",
                                  transferKey, transferKeyHeader: "X-Transfer-Key", transferKeyExpiresAtUtc }
curl -X PUT "<publicUrl>/file-transfer/upload" -H "X-Transfer-Id: <transferId>" -H "X-Transfer-Key: <transferKey>" \
     -H "Content-Type: application/octet-stream" --data-binary @model.yaml
import_ck_model(transferId, tenantId) → store.GetUpload(transferId, McpSessionContext.GetFileTransferOwner(server)) gives the disk path (only for the owner that reserved the upload; a foreign id answers like an unknown id) → SDK import → store.DeleteUpload
```

Export-then-download mirrors it: `export_runtime_model_by_query` runs an asset job, downloads to a temp file, `FileTransferHandout.RegisterDownload(...)`, returns `downloadUrlPath` (`/file-transfer/download`) with the same id/key fields; the client GETs with `X-Transfer-Id` + `X-Transfer-Key` (or the bearer token); the download is single-use (deleted after the first complete GET). Details, invariant and abuse-case tests: `octo-mcp-service/docs/file-transfer.md` (section *Security*) and the README section *File I/O Flow*.

**CRITICAL: do NOT add base64-in-tool-parameter as an alternative.** The file-transfer endpoints are the only sanctioned mechanism — base64 in JSON-RPC blows up token budgets and memory.

## Auth, Tenant Resolution & MCP Resources

- **OAuth Device flow:** the `authenticate` tool issues a device code; the user logs in via browser; `check_auth_status` polls until tokens land in `IMcpSessionTokenStore`, keyed by the `Mcp-Session-Id` HTTP header.
- **Per-request token injection:** `McpSessionContext.TryGetAccessToken(server)` → fed into the factory by the `*ClientContext` helpers.
- **Tenant resolution order:** explicit `tenantId` param → route param on `/{tenantId}/mcp` → error. **Never store tenant state on the session** — stateless multi-tenancy is the design.
- **MCP Resources:** `[McpServerResourceType]` classes in `src/McpServices/Resources/` (`CkSchemaResources`, `KnowledgeResources`) are exposed via `resources/list` + `resources/read` so the worker can materialise schema/knowledge into context instead of repeated `get_*` tool calls.

## Run Locally & Connect a Client

Built on **.NET 10 (net10.0)**; default build config is **DebugL** (local NuGet from `../nuget/`, `OctoVersion=999.0.0`).

```bash
# build just the server
dotnet build src/McpServices/McpServices.csproj -c DebugL

# run the dev server directly (https 5017 / http 5016)
cd src/McpServices && dotnet run --environment Development
```

Or start it as part of the full stack with octo-tools (default-on):

```powershell
Start-Octo -mcpService $true -nonInteractive $true
```

`Start-Octo` launches the built `Meshmakers.Octo.Backend.McpServices.dll` with `--urls=https://*:5017;http://*:5016`. (Ports verified in `launchSettings.json` and `Start-Octo.psm1`.) **Read-only** here — never run mutating MCP calls or live-service commands from this skill.

A client connects over HTTP to `https://localhost:5017/mcp` (tenant via tool param) or `https://localhost:5017/{tenantId}/mcp` (tenant in route), authenticates with the `authenticate` + `check_auth_status` device flow, then calls tools.

## Things NOT to Do

- Don't bypass `*ClientContext` helpers (Family 1) — they enforce auth + tenant + factory routing uniformly.
- Don't add a tool without tests in the same commit.
- Don't accept base64 file content as a tool parameter — use file-transfer endpoints.
- Don't default `confirm` to `true`, and don't skip the gate in batch helpers.
- Don't write to `Console`/`ILogger` for user-visible output.
- Don't share SDK clients across requests.
- Don't load runtime entities without a page size, and don't cap a too-large page size silently — refuse it (see *Entity Query Paging*).
- Don't "fix" `AggregationFunctionDto` to PascalCase — the lowercase `count/sum/avg/min/max/integral` is intentional (see references).

## References

- **`references/architecture.md`** — full three-family rationale, aggregation internals (`AggregationMapper`, lowercase `AggregationFunctionDto`, `StreamDataContext` cascade, filter operators), persisted-query dispatch, archive-path/rollup introspection, and the project layout map.
