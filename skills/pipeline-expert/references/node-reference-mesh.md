# Mesh Adapter Node Reference

Nodes provided by the **Mesh Adapter** (`octo-mesh-adapter`) — one of several adapter implementations sharing the unified `System.Communication/Adapter` CK type. These nodes are available on any adapter that includes the Mesh Adapter SDK. Use `NodeName@Version` syntax in YAML (e.g., `GetRtEntitiesByType@1`).

## Cross-tenant settings (`targetTenant`, `targetTenants`)

A pipeline is registered in one tenant and, without these settings, reads and writes only that tenant. A few data
nodes can reach **another tenant of the same subtree** (a Parent, a Sibling under the same parent or a Child of the pipeline's tenant). Both conditions must hold, otherwise the node fails with
`CROSS_TENANT_FORBIDDEN` and nothing of the target is read or written:

1. the target is in the **relation** the node names, computed from the platform's tenant registry at run time;
2. the node's identity holds the right **in the target**, proven by the identity service (token exchange) and
   evaluated with the target's own roles. Roles of the pipeline's tenant never cross over.

| Node | Setting |
|---|---|
| `GetRtEntitiesByType@1`, `GetRtEntitiesById@1`, `GetRtEntitiesByWellKnownName@1` | `targetTenant` (read one other tenant) |
| `GetRtEntitiesByType@1`, `GetRtEntitiesById@1` | `targetTenants` (read several child tenants) |
| `ApplyChanges@2` | `targetTenant` (write one other tenant), `targetTenants` (one-way master-data sync into the children) |
| `ApplyChanges@1`, every other node | none — the key is unknown and fails the pipeline when it is loaded |

**`targetTenant`**

| Property | Type | Description |
|---|---|---|
| `relation` | enum | required: `Parent` (the parent; no id), `Sibling` (another child of the same parent), `Child` (a direct child) |
| `tenantId` | string | `Sibling`/`Child`: the target tenant |
| `tenantIdPath` | string | instead of `tenantId`: JSONPath to the id in the data context; only with `identity: Caller` (refused at deploy with `ServiceAccount` or `System`; at run time only with a verified caller) |

A `Parent` with an id, a `Sibling`/`Child` without one, or both `tenantId` and `tenantIdPath` is a configuration error.

**`targetTenants`**

| Property | Type | Description |
|---|---|---|
| `relation` | enum | required, only `Child` |
| `tenantIds` | string[] | optional; without it every registered direct child at run time (registry cached up to 30 s); an empty list is an error |
| `onRefused` | enum | read nodes only: `Fail` (default; one refused tenant fails the execution, nothing of any tenant is read) or `Report` (refused tenants listed in `RefusedTenants`, the others read). `System` identity and configuration errors fail also with `Report` |

`targetTenant` and `targetTenants` cannot be combined. `GetRtEntitiesByWellKnownName@1` has no `targetTenants`.

**Always refused**: the system tenant as source or target (two top-level tenants are no siblings), grandparents,
cousins, nephews, grandchildren and deeper, unregistered or detached tenants, the own tenant through the setting.
Ids are trimmed and compared case-insensitively. "Not registered", "outside the relation" and "no right" give the
same message; the reason is only in the adapter log.

**Identity** (`identity` of the node):

| Identity | Proof in the target | Provisioned in the target |
|---|---|---|
| `Caller` with a user | caller token exchanged for a token of the target | Child target: user mapping of the parent user; Parent/Sibling target: source tenant permits the target + grant of the user |
| `Caller` without a user (schedule, watch, event) | falls back to `ServiceAccount`; a `tenantIdPath` is refused | as below |
| `ServiceAccount` | service-account token exchanged for a token of the target | shadow client `xt_{sourceTenant}_{clientId}`: public, no secret, token exchange as only grant, no redirect URIs, no offline access, with the target's roles; Parent/Sibling target: source tenant permits the target; mirrored clients refused |
| `System` | — | always refused, at deploy (controller) and at run time |

Controller gate (runs on deploy and on every push path; an offending pipeline goes to `Error`): `identity: System` with a target setting is refused; `ServiceAccount` with a
`tenantIdPath` is refused whatever the path; `Caller` with a `tenantIdPath` deploys with a warning and is refused at
run time unless a verified caller exists (never for a schedule, watch or event).

**Read with `targetTenant`**: the read runs on the target with the proven session; Hidden attributes are judged with
the target's CK model. Output shape as without the setting.

```yaml
- type: GetRtEntitiesByType@1
  ckTypeId: Acme.Accounting/Account
  identity: Caller
  targetTenant:
    relation: Parent
  take: 1000                         # page size; next page with skip
  targetPath: $.accounts
```

**Read with `targetTenants` (consolidation)**: every target is opened before the first read; paging, filters and sort
orders apply per tenant. Output at `targetPath`:

```json
{
  "Items": [ { "RtId": "...", "Attributes": { "InvoiceAmount": 100.0 }, "SourceTenantId": "companya" } ],
  "TotalCount": 3,
  "Tenants": [ { "TenantId": "companya", "TotalCount": 2 }, { "TenantId": "companyb", "TotalCount": 1 } ],
  "RefusedTenants": [ { "TenantId": "companyc", "ErrorCode": "CROSS_TENANT_FORBIDDEN" } ]
}
```

```yaml
- type: GetRtEntitiesByType@1
  ckTypeId: Acme.Accounting/Invoice
  identity: Caller
  targetTenants:
    relation: Child
    onRefused: Report
  take: 1000                         # per tenant; next page with skip
  targetPath: $.invoices
- type: SumAggregation@1
  targetPath: $.figures.companya
  aggregations:
    - path: $.invoices.Items[*]
      filterPath: $.SourceTenantId
      comparisonValue: companya
      aggregationPath: $.Attributes.InvoiceAmount
      value: 1
```

**Write with `targetTenant`** (`ApplyChanges@2`): the target is opened first (also in a dry run, before any check);
the batch is judged with the target's CK model and without the run's method marker (MethodOnly attributes, inserts of
a type whose method replaces the generic create and identity association edges are refused); every association end
must be inserted by the batch or exist in the target (else `CROSS_TENANT_FORBIDDEN`); one transaction in the target.
An engine validation error in the target fails with `CROSS_TENANT_WRITE_FAILED` (`VALIDATION_FAILED`); an own-tenant
write still only logs it.

```yaml
- type: ApplyChanges@2
  entityUpdatesPath: $._inserts
  identity: Caller
  targetTenant:
    relation: Sibling
    tenantIdPath: $.invoice.Items[0].Attributes.RecipientTenantId
```

**Master-data sync with `targetTenants`** (`ApplyChanges@2`, `relation: Child`, no `onRefused`):

- runs in the source (group) tenant behind `FromWatchRtEntity@1` on its own entities, as `ServiceAccount`;
- the copy keeps the source RtId and gets the System record `RtSyncOrigin` (`SourceTenantId`, `SourceRtId`,
  `SyncedAt`; System 2.10.0), stamped by the node (any origin in the input is dropped); idempotency key = source
  tenant + source RtId; per entity: no copy → insert, own copy → update, DELETE → delete the copy;
- an entity under that RtId without this source's origin refuses the whole target (`SYNC_OWNED_ENTITY`);
- one transaction per target; failed targets do not stop the others; afterwards the node fails with
  `CROSS_TENANT_WRITE_FAILED` naming each failed target with its code (`CROSS_TENANT_FORBIDDEN`, `SYNC_OWNED_ENTITY`,
  `ATTRIBUTE_WRITE_RESTRICTED`, `VALIDATION_FAILED`, `WRITE_CONFLICT`, `WRITE_FAILED`) and the written ones;
- not supported: `associationUpdatesPath`, `onDuplicateKey: Report`, record array item updates, secret clears
  (configuration error before any target is opened); dry run lists the plan per target;
- in the child, nobody else may set `RtSyncOrigin` or change, delete or archive a copy (engine rule for every writer,
  `SYNC_OWNED_ENTITY`); change the data in the source.

Deletions in the source: the default delete archives (update event, `$.Document.RtState` `1`); an erase is a delete
event only with `includeDeletes: true` (`$.UpdateType` `8`, `$.Document` null, id at `$.DocumentRtId`). Enums are
numbers in the data context:

```yaml
triggers:
  - type: FromWatchRtEntity@1
    ckTypeId: Acme.Crm/Contact
    updateTypes: All
    includeDeletes: true
transformations:
  - type: If@1                       # erased
    path: $.UpdateType
    operator: Equals
    valueType: Integer
    value: 8
    transformations:
      - type: CreateUpdateInfo@1
        targetPath: $._erased
        targetValueKind: Array
        updateKind: DELETE
        ckTypeId: Acme.Crm/Contact
        rtIdPath: $.DocumentRtId
      - type: ApplyChanges@2
        identity: ServiceAccount
        entityUpdatesPath: $._erased
        targetTenants:
          relation: Child
  - type: If@1                       # archived (default delete)
    path: $.Document.RtState
    operator: Equals
    valueType: Integer
    value: 1
    transformations:
      - type: CreateUpdateInfo@1
        targetPath: $._archived
        targetValueKind: Array
        updateKind: DELETE
        ckTypeId: Acme.Crm/Contact
        rtIdPath: $.DocumentRtId
      - type: ApplyChanges@2
        identity: ServiceAccount
        entityUpdatesPath: $._archived
        targetTenants:
          relation: Child
  - type: If@1                       # created or changed
    path: $.UpdateType
    operator: NotEquals
    valueType: Integer
    value: 8
    transformations:
      - type: If@1
        path: $.Document.RtState
        operator: NotEquals
        valueType: Integer
        value: 1
        transformations:
          - type: CreateUpdateInfo@1
            targetPath: $._sync
            targetValueKind: Array
            updateKind: UPDATE
            ckTypeId: Acme.Crm/Contact
            rtIdPath: $.DocumentRtId
            attributeUpdates:
              - attributeName: name
                attributeValueType: String
                valuePath: $.Document.Attributes.Name
          - type: ApplyChanges@2
            identity: ServiceAccount
            entityUpdatesPath: $._sync
            targetTenants:
              relation: Child
```

The same sync contract (key, owner marker, per-target transaction, failure report) is reused by other target writers,
first by the PostgreSQL target (AB#8674). Public page: docs.meshmakers.cloud, Technology Guide, Identity & Access
Management, "Pipelines across a Tenant Subtree".

## Extract Nodes

**Read cap of runtime reads (AB#8911).** `GetRtEntitiesByType@1` (by CK type) and `GetQueryById@1` (simple runtime queries) without `take` read the whole result today, in bounded pages of at most `RuntimeReadGuard:MaxTake` (default 1000). The operator can cap them in the mesh adapter's configuration (section `RuntimeReadGuard`, helm `runtimeReadGuard.*`; the caps `DefaultTake` and `MaxResultTake` are unset by default, mode `Warn`; mode `Off` caps nothing): `DefaultTake` is used for a read without `take`, a `take` above `MaxResultTake` is cut to it (mode `Warn`, warning event 41003 "Runtime-entity read capped", result may be incomplete while `TotalCount` stays the full number), and in mode `Enforce` a read without `take` (and without `DefaultTake`) or above `MaxResultTake` (else `MaxTake`) fails the node with the error code **`RUNTIME_READ_UNBOUNDED`** (node, CK type, take, limit). Write every such node with a **`take` of at most 1000 (at most `MaxResultTake` when the operator set a lower one) and page with `skip`, advancing `skip` by the number of entities the read returned**; `validate_pipeline_definition` warns (`RUNTIME_READ_WITHOUT_TAKE`) for these nodes without `take`, with a negative `take` or above 1000, the definition stays valid. Not capped: `GetRtEntitiesByWellKnownName@1` (reads exactly the entities of the names it resolves), interface reads (take required anyway), aggregation queries, `GetAssociationTargets@1`. Current limits, defaults and the error text: [Query Limits](https://docs.meshmakers.cloud/docs/technologyGuide/dataAccess/runtime/queryLimits#pipeline-reads) — read them there, do not copy them into pipelines or docs.

### GetRtEntitiesByType@1

Retrieve runtime entities by CK type ID, or by CK **interface** ID (all implementing types, see below).

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `ckTypeId` | string | optional | CK type ID (e.g., `Industry.Basic/Machine`) |
| `ckTypeIdPath` | string | optional | JSONPath to CK type ID |
| `ckInterfaceId` | string | optional | Runtime ID of a CK interface (e.g., `System/Named`; `System/Named-1` is accepted too) — instead of `ckTypeId`/`ckTypeIdPath`, exactly one of the two. `take` becomes required (see below) |
| `skip` | int | optional | Number of items to skip |
| `take` | int | optional | Number of items to take |
| `fieldFilters` | array | optional | Field filter conditions |
| `sortOrders` | array | optional | Sort order specifications |
| `targetPath` | string | required | Where to store results |
| `documentMode` | enum | Extend | Extend/Replace |
| `targetValueKind` | enum | Simple | Simple/Array |
| `targetValueWriteMode` | enum | Overwrite | Overwrite/Append/Prepend/Merge |
| `targetTenant` | object | optional | Read another tenant of the subtree (Parent, Sibling or Child; see *Cross-tenant settings*) |
| `targetTenants` | object | optional | Read several child tenants (see *Cross-tenant settings*) |

Each `sortOrders` entry has `attributeName` (the attribute to sort by — **not** `attributePath`) and `sortOrder` (`Ascending`/`Descending`). `GetAssociationTargets@1` uses the same `SortOrderDto` shape.

```yaml
- type: GetRtEntitiesByType@1
  ckTypeId: Industry.Basic/Machine
  targetPath: $.machines
  take: 100
  fieldFilters:
    - attributePath: Status
      operator: Equals
      comparisonValue: Active
  sortOrders:
    - attributeName: CreatedAt      # attributeName, not attributePath
      sortOrder: Descending
```

#### By CK interface (`ckInterfaceId`)

Returns the entities of **all types that implement a CK interface** (derived types included) in one global order — one pipeline for everything that is `Named`, without a node per type. The result shape is the same as for a type (`Items`, `TotalCount`; `$.key.CkTypeId` names the concrete type of every item). Needs the Mesh Adapter release that contains AB#6933 and the engine release of AB#7019.

```yaml
- type: GetRtEntitiesByType@1
  ckInterfaceId: System/Named        # runtime id; System/Named-1 works too
  skip: 0                            # default 0
  take: 50                           # REQUIRED with an interface
  fieldFilters:
    - attributePath: Name            # only members of the interface and system fields
      operator: Equals
      comparisonValue: Pump 1
  sortOrders:
    - attributeName: Name
      sortOrder: Ascending
  targetPath: $.named
```

Rules (v1): exactly one of `ckTypeId`/`ckTypeIdPath` and `ckInterfaceId`; `take` required, `skip + take` at most **1000**; filters and sort orders only on interface members (and `rtId`, `ckTypeId`, `rtCreationDateTime`, `rtChangedDateTime`, `rtVersion`, `rtWellKnownName`, `rtCreatedBy`); no text search, aggregation, navigation (`->`) or geospatial filter; at most 64 collection roots. A deep page costs about (`skip + take`) x the number of collections the implementers live in — **filter instead of paging deep, and index the sort field** (`indexes:` in the implementing CK type; without an index there is no latency promise). Runs with the caller's rights like the type variant (`identity`, default `Caller`): types the caller may not read neither appear nor count. A failed node carries stable, language-neutral data (class `RtEntitySelectionException`: `Code`, `Reason`, `MessageNumber`, `Parameters`), not text to parse: `NODE_CONFIGURATION_INVALID` with reason `CK_TYPE_AND_CK_INTERFACE_BOTH_SET` / `CK_TYPE_OR_CK_INTERFACE_REQUIRED` / `CK_INTERFACE_ID_INVALID` / `TAKE_REQUIRED_FOR_INTERFACE` / `PAGING_NEGATIVE`, or `INTERFACE_QUERY` with message number 7019 and the engine's reason (`UnknownInterface`, `TextSearchNotSupported`, `AggregationNotSupported`, `NavigationNotSupported`, `TooManyCollectionRoots`, `PageTooLarge`, `UnknownMember`) and parameters.

### GetRtEntitiesById@1

Retrieve specific entities by their IDs.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `ckTypeId` | string | optional | CK type ID |
| `ckTypeIdPath` | string | optional | JSONPath to CK type ID |
| `rtIds` | array | optional | Collection of runtime IDs |
| `rtIdsPath` | string | optional | JSONPath to runtime IDs |
| `skip` | int | optional | Skip count |
| `take` | int | optional | Take count |
| `fieldFilters` | array | optional | Field filters |
| `targetPath` | string | required | Where to store results |
| `targetTenant` | object | optional | Read another tenant of the subtree (Parent, Sibling or Child; see *Cross-tenant settings*) |
| `targetTenants` | object | optional | Read several child tenants (see *Cross-tenant settings*) |

```yaml
- type: GetRtEntitiesById@1
  ckTypeId: Industry.Basic/Machine
  rtIdsPath: $.machineIds
  targetPath: $.machines
```

### GetRtEntitiesByWellKnownName@1

Look up entities by well-known name. Enriches source data with matching entity IDs and optionally generates insert operations for missing entities. The three target paths are required properties of the schema: write all of them, or `validate_pipeline_definition` rejects the node. Worked upsert example: [CSV import with upsert](pipeline-examples.md#7-csv-import-with-upsert-per-natural-key).

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `ckTypeId` | string | optional | CK type ID |
| `ckTypeIdPath` | string | optional | JSONPath to CK type ID |
| `path` | string | required | Source data path (applies to each item) |
| `wellKnownNamePath` | string | required | Path to well-known name in source |
| `rtIdTargetPath` | string | **required** (`$.rtId` in the UI) | Where to write found RtId |
| `ckTypeIdTargetPath` | string | **required** (`$.ckTypeId` in the UI) | Where to write CkTypeId |
| `modOperationPath` | string | **required** (`$.modOperation` in the UI) | Where to write mod operation (0=Insert, 1=Update) |
| `generateInsertOperation` | bool | false | Generate Insert op if entity not found |
| `attributeTargetPath` | string | optional | Path to write entity attributes as dictionary |
| `targetTenant` | object | optional | Look up in another tenant of the subtree (Parent, Sibling or Child; see *Cross-tenant settings*); no `targetTenants` |

```yaml
- type: GetRtEntitiesByWellKnownName@1
  ckTypeId: Industry.Manufacturing/ProductionOrder
  path: $.orders[*]
  wellKnownNamePath: $.OrderNumber
  rtIdTargetPath: $.rtId
  ckTypeIdTargetPath: $.ckTypeId
  modOperationPath: $.modOperation
  generateInsertOperation: true
```

### GetOrCreateRtEntitiesByType@1

Find an entity by field filters or generate a new ID if not found.

> **fieldFilters attributePath casing:** The `attributePath` value is **case-sensitive** and passed directly to the MongoDB query engine without normalization. Use **PascalCase** matching the database field names (same casing as GraphQL query results: `Name`, `SerialNumber`, `MachineState`). For system properties, use their exact names: `RtWellKnownName`, `RtId`, `CkTypeId`.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `ckTypeId` | string | optional | CK type ID |
| `ckTypeIdPath` | string | optional | JSONPath to CK type ID |
| `fieldFilters` | array | required | Filters to find entity |
| `rtIdTargetPath` | string | `$.rtId` | Where to write RtId |
| `ckTypeIdTargetPath` | string | `$.ckTypeId` | Where to write CkTypeId |
| `modOperationPath` | string | `$.modOperation` | Where to write mod operation |

```yaml
- type: GetOrCreateRtEntitiesByType@1
  ckTypeId: Industry.Basic/Sensor
  fieldFilters:
    - attributePath: SerialNumber          # PascalCase — matches DB field name
      operator: Equals
      comparisonValuePath: $.key.serial
  rtIdTargetPath: $.key.rtId
  modOperationPath: $.key.modOp

# System property filter example:
- type: GetOrCreateRtEntitiesByType@1
  ckTypeId: Basic/Tree
  fieldFilters:
    - attributePath: RtWellKnownName       # system property, PascalCase
      comparisonValue: "My Container"
  rtIdTargetPath: $.parentRtId
  modOperationPath: $.parentModOp
```

### GetAssociationTargets@1

Retrieve target entities through association relationships.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `graphDirection` | enum | optional | Inbound, Outbound, or Any |
| `graphDirectionPath` | string | optional | JSONPath to direction |
| `originRtIdPath` | string | optional | JSONPath to origin RtId |
| `originRtId` | string | optional | Static origin RtId |
| `originCkTypeId` | string | optional | Static origin CK type |
| `originCkTypeIdPath` | string | optional | JSONPath to origin type |
| `targetCkTypeId` | string | optional | Static target CK type |
| `targetCkTypeIdPath` | string | optional | JSONPath to target type |
| `associationRoleId` | string | optional | Static association role |
| `associationRoleIdPath` | string | optional | JSONPath to role |
| `fieldFilters` | array | optional | Field filters on targets |
| `sortOrders` | array | optional | Sort orders |
| `path` | string | `$` | Source data path (inherited) |
| `targetPath` | string | required | Where to store results |

```yaml
- type: GetAssociationTargets@1
  graphDirection: Outbound
  originRtIdPath: $.Document.RtId
  originCkTypeId: Industry.Basic/Alarm
  targetCkTypeId: Industry.Basic/Machine
  targetPath: $.Machine
  associationRoleId: Industry.Basic/EventSource
```

### GetQueryById@1

Execute a saved query by its runtime ID.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `queryRtId` | string | required | The saved query entity ID |
| `skip` | int | optional | Skip count |
| `take` | int | optional | Take count |
| `fieldFilters` | array | optional | Additional field filters |
| `targetPath` | string | required | Where to store QueryResult |

Handles all three query types: `RtSimpleRtQuery`, `RtAggregationRtQuery`, and `RtGroupingAggregationRtQuery`. QueryResult contains a `Rows` array; each row has `RtId`, `CkTypeId`, and a `Values` array. For aggregation/grouping queries, **`RtId` and `CkTypeId` on a row may be null** (there is no single source entity). Throws a `MeshAdapterPipelineExecutionException` if the query is not found. The query cache is disabled for this node, so it always reads fresh data.

```yaml
- type: GetQueryById@1
  queryRtId: 688b047f5f17dc195d83ca1d
  targetPath: $.query
  take: 100
  fieldFilters:
    - attributePath: state
      operator: Equals
      comparisonValue: 0
```

### GetPipelineConfigByWellKnownName@1

> **This is an SDK node, not Mesh-specific.** It lives in `octo-sdk/src/Sdk.Common/EtlDataPipeline/Nodes/Extracts/` and is available on **all** adapters. See `node-reference-sdk.md` for its full property table. (Listed here only because pipelines commonly combine it with the Mesh extract nodes below.)

### GetPipelineConfigByCkTypeId@1

Retrieve all pipeline configurations matching a CK type ID.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `ckTypeId` | string | optional | Static CK type ID |
| `ckTypeIdPath` | string | optional | JSONPath to CK type ID |
| `targetPath` | string | required | Where to store config array |

Refuses the type id `System.Communication/SecretDefault` before it reads anything (platform-only, see `VerifyCaptcha@1`).

### RevealSecret@1

The only node that writes the plaintext of a `Secret` attribute into the data context; every other read sees
`{"isSet": true|false}`. Use it only when the pipeline itself must send the secret somewhere (an SMTP password,
an API key header). Not for CAPTCHA secrets: use `VerifyCaptcha@1`.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `ckTypeId` / `ckTypeIdPath` | string | one required | CK type of the entity |
| `rtId` / `rtIdPath` | string | one required | Entity id |
| `attributeName` | string | required | Secret attribute; a dotted path reaches a Secret inside a single `Record`; record arrays are refused |
| `targetPath` | string | `$` | Where the plaintext is written (masked as `***` in debug points, logs and the execution result) |
| `identity` | `Caller` \| `ServiceAccount` | `Caller` | Identity the entity is read as; `System` is refused |

Not set, or encrypted with a key the adapter's key ring lacks, writes `null`.

**Refused for platform-only secrets.** `RevealSecret@1` fails before it reads when the type is
`System.Communication/SecretDefault` or the attribute is the Application's `SecretDefaults`, for `Caller` and
`ServiceAccount` alike. A secret default is supplied once by the operator for every tenant an Application serves,
and no tenant identity, tenant administrators included, may obtain it; a node that put it into the data context would
hand it to every pipeline author of every served tenant. Platform nodes such as `VerifyCaptcha@1` use it and return
only a result.

### GetNotificationTemplate@1

Retrieve notification template (subject and body) by name.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `notificationTemplateName` | string | optional | Static template name |
| `notificationTemplateNamePath` | string | optional | JSONPath to name |
| `subjectTargetPath` | string | required | Where to write subject |
| `targetPath` | string | required | Where to write body template |

```yaml
- type: GetNotificationTemplate@1
  notificationTemplateName: alarm-notification
  targetPath: $.body
  subjectTargetPath: $.subject
```

### BackfillFromRtEntity@1

Backfill missing attributes on a list of `EntityUpdateInfo<RtEntity>` items from each item's persistent MongoDB entity, using the target archive's column spec to decide which attributes are needed. **Replaces the removed `EnrichWithMongoData@1`** — the contract is now archive-driven (no per-attribute config). Designed to sit immediately before `SaveStreamDataInArchive@1` in event-sourced pipelines where each upstream event carries only one attribute; the result is a complete row snapshot that satisfies the archive's NOT NULL columns.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `archiveRtId` | string | required | RtId of the target `CkArchive`. Its `Columns` list is the schema that drives backfill — every column not yet populated on an update item is loaded from the persistent entity by its `RtId` |
| `path` | string | `$` | Source path for the `EntityUpdateInfo` list (inherited from `PathNodeConfiguration`) |

```yaml
- type: BackfillFromRtEntity@1
  path: $._updates
  archiveRtId: cc0000000000000000000aa1
```

### DetectStreamDataGaps@1

Finds, per series of one windowed stream data archive (time-range or rollup; a raw archive fails the node), the missing ranges `[start, end)` and the missing slot count over the half-open period `[from, to)`, without a row limit for the caller. Reads only the given archive. The UTC offset of `from`/`to` sets the day boundary (no time zone option): local July 2026 is `2026-07-01T00:00:00+02:00` .. `2026-08-01T00:00:00+02:00`. Optional validity periods per series (`validityPeriods` / `validityPeriodsPath`, `[{ rtId, from, to? }]`, half-open) restrict the check and cut the ranges at their boundaries, so one range per series can be re-requested in one request.

The full contract (every property with default and errors, the result shape, the storage limits it handles internally, and an example with metering points) is on the documentation page **DetectStreamDataGaps@1** (Technology Guide > Communication > Data Flows > Nodes > Extract, https://docs.meshmakers.cloud/docs/technologyGuide/communication/dataFlows/nodes/extract/detectStreamDataGaps_1) — read it there instead of copying it here; the source of truth is `DetectStreamDataGapsNodeConfiguration.cs` (see "Source Code Research" in `SKILL.md`).

```yaml
- type: DetectStreamDataGaps@1
  archiveRtId: cc0000000000000000000aa1
  rtIdsPath: $.participations[*].rtId
  from: 2026-07-01T00:00:00+02:00
  to:   2026-08-01T00:00:00+02:00
  expectedInterval: 00:15:00          # default: the archive's period
  validityPeriodsPath: $.participations
  targetPath: $.gaps                  # series[].ranges[] with start, end, missingCount
```

---

## Transform Nodes

### CreateUpdateInfo@1

Create `EntityUpdateInfo` objects for database operations (Insert/Update/Delete).

> **WARNING: Attribute Name Casing** — `attributeName` is the attribute name in camelCase as `get_type_schema` lists it (`name`, `machineState`, `operatingHours`; a type's `name: DueDate` is `dueDate`). Do NOT assume PascalCase. An Insert sets every attribute the type does not mark `isOptional: true`; no validation tool reports a missing one. Look up the correct names with the MCP tool `get_type_schema`<!-- developer-machine --> (or `ck_explorer.py preflight <type>`)<!-- /developer-machine -->.

> **Intended workflow:** Use `GetOrCreateRtEntitiesByType@1` or `GetRtEntitiesByWellKnownName@1` upstream to resolve/generate RtIds (via `rtIdTargetPath`), then pass the ID here via `rtIdPath`. This makes the RtId available for `CreateAssociationUpdate` path references downstream. `generateRtId: true` only fills an empty `rtIdPath` value inside the update item, never the path itself: a later node may read `<targetPath>.RtId`, never its `rtIdPath` (the `generateRtId` rule of the pipeline-expert skill).

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `updateKind` | enum | optional | Insert, Update, or Delete |
| `updateKindPath` | string | optional | JSONPath to operation type |
| `rtIdPath` | string | optional | JSONPath to RtId |
| `rtId` | string | optional | Static RtId |
| `generateRtId` | bool | false | New RtId when the `rtIdPath` value is empty; only in the update item, not written to `rtIdPath` |
| `ckTypeId` | string | optional | CK type ID |
| `ckTypeIdPath` | string | optional | JSONPath to CK type ID |
| `timestampPath` | string | optional | JSONPath to timestamp |
| `rtWellKnownNamePath` | string | optional | JSONPath to well-known name |
| `attributeUpdates` | array | optional | Attributes to set |
| `recordArrayItemUpdates` | array | optional | **Atomic** updates of single RecordArray records, no read of the entity (`updateKind: UPDATE` only; see below) |
| `path` | string | `$` | Source data path (inherited) |
| `targetPath` | string | required | Where to write EntityUpdateInfo |
| `targetValueWriteMode` | enum | Overwrite | Overwrite/Append/Prepend/Merge |
| `targetValueKind` | enum | Simple | Simple/Array |

Each `attributeUpdate`:
| Property | Type | Description |
|----------|------|-------------|
| `attributeName` | string | Attribute name |
| `attributeValueType` | enum | String, Int, Int64, Double, Boolean, DateTime, TimeSpan, Enum |
| `valuePath` | string | JSONPath to value (takes precedence) |
| `value` | object | Static value |

```yaml
- type: CreateUpdateInfo@1
  targetPath: $.key.entityUpdate
  updateKind: INSERT
  ckTypeId: Industry.Manufacturing/ProductionOrder
  rtWellKnownNamePath: $.key.OrderNumber
  attributeUpdates:
    - attributeName: orderNumber
      attributeValueType: String
      valuePath: $.key.OrderNumber
    - attributeName: status
      attributeValueType: Enum
      value: 1
    - attributeName: plannedQuantity
      attributeValueType: Double
      valuePath: $.key.Quantity
```

**Atomic RecordArray item update (`recordArrayItemUpdates`).** Changes single records of a RecordArray attribute in ONE atomic database update (`$set` + `arrayFilters`), **without reading the entity first**. Use it whenever several pipeline executions can change different records of the same entity in parallel (e.g. `FromPipelineDataEvent@1` consumers writing `Loxone/Control.States`). **Read-modify-write of a RecordArray** (`GetRtEntitiesByType@1` → `UpdateRecordArrayItem@1/@2` → `attributeUpdates` with the whole array → `ApplyChanges@2`) is **unsafe under parallel executions**: each execution writes back the whole array it read, so a concurrent change of another record is lost. The item update never rewrites other records or members; two executions on the SAME record: last write wins.

```yaml
- type: CreateUpdateInfo@1
  targetPath: $._updates
  targetValueKind: Array
  updateKind: UPDATE
  ckTypeId: Loxone/Control
  rtIdPath: $.controlRtId
  recordArrayItemUpdates:
    - attributeName: states            # RecordArray attribute of the entity
      matchAttributeName: externalId   # record member that identifies the record (String/Integer/Integer64/Enum; not writable here)
      updatesPath: $.states            # optional: one item update per element; match/value paths are relative to the element
      matchValuePath: $.pollUuid       # or matchValue: <static>
      attributeUpdates:                # scalar members of the matched record
        - attributeName: currentValue
          valuePath: $.value           # or value: <static>; =now() = UTC now as ISO-8601 text
        - attributeName: lastUpdate
          value: =now()
- type: ApplyChanges@2
  entityUpdatesPath: $._updates
```

Rules: an empty match value skips that entry with a node warning; a record that matches nothing (or a missing entity) writes nothing and `ApplyChanges@2` logs the engine warning (partial misses of a multi-entry update are silent); the engine validates against the CK before writing — unknown attribute/member, a value of the wrong type, the match member as target and every `Secret` member are refused with a message naming type, attribute and member; ordinary `attributeUpdates` for other attributes can be combined (same statement), a whole-array update of the same attribute in the same update is refused as ambiguous; several infos of one entity in one `ApplyChanges@2` keep all item updates; display name rules referencing the RecordArray are not recomputed. Needs the engine/adapter release of AB#7445/AB#7442.

### CreateAssociationUpdate@1

Create `AssociationUpdateInfo` for creating or deleting associations between entities.

> **RtId referencing:** Use `originRtIdPath`/`targetRtIdPath` to read RtIds that were resolved upstream by `GetOrCreateRtEntitiesByType@1` or `GetRtEntitiesByWellKnownName@1` (via their `rtIdTargetPath`). Only create associations on INSERT (check the `modOperationPath` value from the upstream GetOrCreate node).

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `updateKind` | enum | optional | CREATE or DELETE |
| `updateKindPath` | string | optional | JSONPath to kind |
| `originRtIdPath` | string | optional | JSONPath to origin RtId |
| `originRtId` | string | optional | Static origin RtId |
| `originCkTypeId` | string | optional | Static origin CK type |
| `originCkTypeIdPath` | string | optional | JSONPath to origin type |
| `targetRtIdPath` | string | optional | JSONPath to target RtId |
| `targetRtId` | string | optional | Static target RtId |
| `targetCkTypeId` | string | optional | Static target CK type |
| `targetCkTypeIdPath` | string | optional | JSONPath to target type |
| `associationRoleId` | string | optional | Static role ID |
| `associationRoleIdPath` | string | optional | JSONPath to role |
| `path` | string | `$` | Source data path (inherited) |
| `targetPath` | string | required | Where to write result |
| `targetValueWriteMode` | enum | Overwrite | Overwrite/Append |
| `targetValueKind` | enum | Simple | Simple/Array |

```yaml
- type: CreateAssociationUpdate@1
  targetPath: $.key.assocUpdates
  targetValueWriteMode: Append
  targetValueKind: Array
  updateKind: CREATE
  originRtIdPath: $.key.childUpdate.RtId
  originCkTypeId: Industry.Manufacturing/ProductionOrderItem
  targetRtIdPath: $.key.parentUpdate.RtId
  targetCkTypeId: Industry.Manufacturing/ProductionOrder
  associationRoleId: System/ParentChild
```

### CreateFileSystemUpdate@1

Create file system items with binary content. The file is created as `System.Files/FileSystemItem` under the `System.Files/FolderRoot` with the given well-known name. While a tenant is not migrated yet (file entities still `System.Reporting`), the root is looked up in `System.Reporting/FolderRoot` as fallback and the item is created as `System.Reporting/FileSystemItem`; pipeline configuration is identical. The result written to `targetPath` carries the `ckTypeId` actually used.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `rtIdPath` | string | optional | JSONPath to RtId |
| `generateRtId` | bool | false | Auto-generate RtId |
| `fileName` | string | optional | Static file name |
| `fileNamePath` | string | optional | JSONPath to file name |
| `generateFileName` | bool | false | Auto-generate from content type |
| `contentType` | string | optional | MIME content type |
| `contentTypePath` | string | optional | JSONPath to content type |
| `contentLength` | long | optional | Static content length |
| `contentLengthPath` | string | optional | JSONPath to length |
| `rootFolderWellKnownName` | string | required | Well-known name of the folder root (`System.Files/FolderRoot`, fallback `System.Reporting/FolderRoot`) |
| `path` | string | `$` | Source path for base64 content (inherited) |
| `targetPath` | string | required | Where to write result |

### GetFileSystemContent@1

Read the bytes of a stored file back into the pipeline (read counterpart of `CreateFileSystemUpdate@1`). Looks the item up as `System.Files/FileSystemItem` first and falls back to `System.Reporting/FileSystemItem` while the tenant is not migrated yet.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `rtIdPath` | string | required | JSONPath to the RtId of the file item |
| `targetPath` | string | required | Where to write the base64 content |
| `fileNameTargetPath` / `contentTypeTargetPath` / `contentLengthTargetPath` | string | optional | Where to write file name, content type, byte length |

### CreateZipArchive@1 (persist mode)

With `persistAsFileSystemItem: true` the ZIP is stored as a file item and its RtId (string) is written to `targetPath`. Props: `rootFolderWellKnownName` (required, folder root: `System.Files/FolderRoot`, fallback `System.Reporting/FolderRoot`), `fileName`/`fileNamePath`, `contentType` (default `application/zip`), `generateRtId` (default true). Type resolution is identical to `CreateFileSystemUpdate@1`.

### DataMapping@1

Map source values to target values based on configured mappings.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `sourceValueType` | enum | required | Source value type (Int, String, Double, etc.) |
| `targetValueType` | enum | required | Target value type |
| `mappings` | array | required | Mapping rules |
| `path` | string | `$` | Source data path (inherited). **The shape decides:** one value maps that value; a wildcard, recursive descent or filter path maps every addressed element in place (see below) |
| `targetPath` | string | `$` | Where to write the mapped value. With a multi-match `path`: the same path or left out |

Each mapping: `{sourceValue, targetValue, description}`. The first matching entry wins.

```yaml
- type: DataMapping@1
  path: $.key.Direction
  targetPath: $.key.entityType
  sourceValueType: Int
  targetValueType: String
  mappings:
    - sourceValue: 1
      targetValue: EnergyCommunity/Consumer
    - sourceValue: 2
      targetValue: EnergyCommunity/Producer
```

**Whole arrays — no `ForEach@1`, no script (AB#6589).** A `path` that can address several values (`[*]`, `..`, `[?(@.k=='v')]`) maps **every addressed element in place**:

```yaml
# GetStreamData@1 result: Values[5] holds the integer enum key of Amount.Unit in every row
- type: DataMapping@1
  path: $.sd.Rows[*].Values[5]
  targetPath: $.sd.Rows[*].Values[5]   # the same path, or leave targetPath out
  sourceValueType: Int
  targetValueType: String
  mappings:
    - { sourceValue: 1, targetValue: kWh }
    - { sourceValue: 2, targetValue: MWh }
```

| With a multi-match `path` | Behaviour |
|---------------------------|-----------|
| `targetPath` | Same path or left out. Any other value fails the node, naming the node and both paths |
| `null` element | Skipped |
| Element without a matching mapping | Stays unchanged |
| Everything outside the matches | Untouched |
| Path matches nothing | Warning, the chain continues |
| Element not readable as `sourceValueType` | Node error naming the element's position among the matches. **Not atomic:** earlier elements are already mapped, the execution ends and its data is discarded |
| `targetValueWriteMode` / `targetValueKind` / `documentMode` | Do not apply (in-place write): keep the defaults `Overwrite` / `Simple` / `Extend`, any other value fails the node |

An index is not a wildcard: `$.rows[1].unit` stays a single-value path. Measured with 123,000 rows: ~1.3x faster than `ForEach@1` with one `DataMapping@1` per row, about a third less extra memory — it replaces the loop or script, it does not make a huge array free. Source: `octo-mesh-adapter/src/MeshAdapter.Sdk/Nodes/Transform/DataMappingNode.cs`.

### FilterLatestUpdateInfo@1

Filter duplicate entity updates, keeping only the latest for each entity.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | `$` | Source path for updates (inherited) |
| `targetPath` | string | required | Where to write filtered updates |

```yaml
- type: FilterLatestUpdateInfo@1
  path: $._entityUpdates
  targetPath: $._entityUpdates
```

### Distinct@1

> **Now an SDK node, available on all adapters** (moved from MeshAdapter.Sdk to `Sdk.Common`). Documented here for continuity; it is not Mesh-specific.

Remove duplicate objects based on a unique property value.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `distinctValuePath` | string | required | JSONPath to unique value |
| `path` | string | `$` | Source array path (inherited) |
| `targetPath` | string | required | Where to write distinct array |

### PlaceholderReplace@1

Replace `${placeholder}` patterns in strings.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `replaceRules` | array | required | Replacement rules |
| `path` | string | `$` | Source template string path (inherited) |
| `targetPath` | string | required | Where to write result |

Each rule: `{placeholder, path}` — placeholder is the name without `${}`.

```yaml
- type: PlaceholderReplace@1
  path: $.body
  targetPath: $.resultBody
  replaceRules:
    - placeholder: MachineName
      path: $.Machine.Attributes.Name
    - placeholder: AlarmDate
      path: $.Document.Attributes.Time
```

### CheckDuplicate@1

Check whether an entity with a given attribute value already exists in the database.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `ckTypeId` | string | required | CK type to search for duplicates |
| `attributeName` | string | required | Attribute name to match against |
| `valuePath` | string | required | JSONPath to the value to check |
| `existingEntityPath` | string | optional | Where to write the existing entity if found |
| `targetPath` | string | required | Where to write boolean result (`true` = duplicate found) |

```yaml
- type: CheckDuplicate@1
  ckTypeId: Industry.Basic/Machine
  attributeName: SerialNumber
  valuePath: $.key.serial
  existingEntityPath: $.key.existing
  targetPath: $.key.isDuplicate
```

### ComputeFileHash@1

Compute a SHA-256 hash of base64-encoded file data.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | `$` | Source path for base64 file data |
| `targetPath` | string | required | Where to write the hex hash string |

```yaml
- type: ComputeFileHash@1
  path: $.fileData
  targetPath: $.fileHash
```

### ImportFromCsv@1

Parse a CSV file and produce an array of typed objects. The file is sourced from `$.files[]` (populated by `FromHttpRequest@2` for multipart uploads; worked example: [CSV import with upsert](pipeline-examples.md#7-csv-import-with-upsert-per-natural-key)).

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `fileIndex` | int | 0 | Index in `$.files[]` array |
| `delimiter` | string | `;` | Column delimiter character |
| `encoding` | string | `utf-8` | File encoding |
| `hasHeaderRow` | bool | true | Whether first data row is a header |
| `skipRows` | int | 0 | Number of rows to skip before header/data |
| `columnMappings` | array | required | Column-to-property mappings |
| `targetPath` | string | required | Where to write the parsed array |

Each `columnMapping`:
| Property | Type | Description |
|----------|------|-------------|
| `sourceColumn` | string | Source column name (matches header) |
| `sourceIndex` | int | Source column index (zero-based, alternative to name) |
| `targetProperty` | string | Output JSON property name |
| `dataType` | enum | `String`, `Int`, `Double`, `Boolean`, `DateTime` |
| `dateFormat` | string | Date format for DateTime parsing (e.g., `dd.MM.yyyy`) |
| `numberCulture` | string | Culture for number parsing (e.g., `de-AT`) |

```yaml
- type: ImportFromCsv@1
  fileIndex: 0
  delimiter: ";"
  hasHeaderRow: true
  targetPath: $.rows
  columnMappings:
    - sourceColumn: OrderNumber
      targetProperty: OrderNumber
      dataType: String
    - sourceColumn: Quantity
      targetProperty: Quantity
      dataType: Double
      numberCulture: de-AT
    - sourceColumn: Date
      targetProperty: Date
      dataType: DateTime
      dateFormat: "dd.MM.yyyy"
```

### ConvertToCsv@1

Turn an array of records into ONE CSV document (text or base64). Generic: header row, RFC 4180 quoting, per-column number/date format, optional UTF-8 BOM and base64 output for nodes that store or attach a file. Mesh adapter. Sibling of `RenderDelimitedText@1` (fixed layouts, **no** quoting) — pick this one when you need real CSV.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | required | JSONPath of the source **array**; each element must be an object |
| `targetPath` | string | required | Receives the document (text, or base64 with `outputAsBase64`) |
| `delimiter` | string | `;` | Exactly one character; never a line break or `"` |
| `lineEnding` | enum | `CrLf` | `CrLf` or `Lf` (never taken from the OS) |
| `includeHeader` | bool | true | Header row first |
| `quoting` | enum | `Minimal` | `Minimal` (only values that need it), `Text` (strings, dates and header; numbers and booleans bare), `All` (every non-empty cell) |
| `trailingDelimiter` | bool | false | Every row, header included, ends with the delimiter |
| `trailingNewLine` | bool | true | Line end after the last row |
| `byteOrderMark` | bool | false | UTF-8 BOM in front (Excel needs it) |
| `outputAsBase64` | bool | false | Base64 of the UTF-8 bytes (BOM included) instead of text — the content `CreateFileSystemUpdate@1` stores as a file-system item; `SendEMail@2` then attaches the stored item by its BinaryId (it cannot attach base64 directly) |
| `contentLengthTargetPath` | string | — | Optional path for the byte length (a long) of the UTF-8 document |
| `culture` | string | invariant | Culture of all numbers and dates, e.g. `de-AT` (decimal comma, German day/month names); `""` = invariant; unknown culture fails the node |
| `columns` | array | all scalar properties | Output columns in order; an explicit empty list is an error |

Each `columns` entry:
| Property | Type | Description |
|----------|------|-------------|
| `header` | string | Header text; defaults to the last name of `valuePath` |
| `valuePath` | string | Relative, single-valued JSONPath (wildcard, filter, recursive descent are refused). Mutually exclusive with `value` |
| `value` | string | Constant text in every row (no `format`/`decimals`/`factor`/`timeZone`/`culture` on a constant) |
| `dataType` | enum | `Auto` (default), `String`, `Number`, `Boolean`, `DateTime` |
| `format` | string | .NET format string for Number / DateTime / Auto (`0.###`, `0.000`, `dd.MM.yyyy HH:mm`); an error on String and Boolean |
| `decimals` | int | 0–28, round half away from zero, before formatting |
| `factor` | decimal | Multiplied before rounding (unit conversion, e.g. `4`) |
| `timeZone` | string | IANA id, DateTime only; a value without an offset is read as **UTC** |
| `culture` | string | Overrides the node's culture for this column |
| `required` | bool | An empty cell fails the node |

Rules worth knowing:
- The column property is **`dataType`, not `type`** — `type` inside a pipeline definition is taken by the serializer and never reaches the column.
- A number without `format`/`decimals`/`factor` and without a culture keeps its raw JSON token (`0.50` stays `0.50`). `0.###` writes `14` and `0.546`; `0.000` writes `14.000`.
- A string source value is always **read** invariant (`"1234.5"` is 1234.5), whatever the output culture is.
- With a decimal comma use a delimiter other than `,`.
- An empty array writes a header-only document with explicit `columns`, an empty string without; the write is never skipped. A source that is not an array, or a record that is not an object, fails.

```yaml
# Grid-operator layout: BOM, LF, quoted text, trailing ';', Vienna time, up to 3 decimals, kW = 4 x kWh
- type: ConvertToCsv@1
  path: $.rows
  targetPath: $.csv
  contentLengthTargetPath: $.csvLength
  lineEnding: Lf
  quoting: Text
  trailingDelimiter: true
  byteOrderMark: true
  outputAsBase64: true
  columns:
    - { header: Datum, valuePath: $.from, dataType: DateTime, format: "dd.MM.yyyy HH:mm", timeZone: Europe/Vienna }
    - { header: kWh, valuePath: $.kwh, decimals: 3, format: "0.###" }
    - { header: kW, valuePath: $.kwh, factor: 4, decimals: 3, format: "0.###" }
    - { header: Status, value: VALID }
```

### RenderDelimitedText@1

Render an array of records into ONE delimited-text document for **fixed layouts** (reserved fields, no escaping convention). Mesh adapter. Use `ConvertToCsv@1` for real CSV with quoting.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | required | JSONPath of the source array; each element must be an object |
| `targetPath` | string | required | Receives the document as one string |
| `delimiter` | string | `\|` | Exactly one character |
| `lineEnding` | enum | `Lf` | `Lf` or `CrLf` |
| `trailingNewLine` | bool | true | Line end after the last row |
| `onDelimiterInValue` | enum | `Fail` | `Fail`, `Replace` or `Strip` for a value containing the delimiter, CR or LF |
| `replacement` | string | `""` | Substitute for `Replace` |
| `columns` | array | required | Entries with `value` (constant), `valuePath` (relative) or neither (empty reserved field), `required` |

**No quoting by design**; numbers keep their raw JSON token, booleans are `True`/`False`; an empty input array writes an empty string.

### ReplyToTeamsChannel@1

Send a message card to a Microsoft Teams channel via an Incoming Webhook URL.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `webhookUrl` | string | optional | Static Incoming Webhook URL |
| `webhookUrlPath` | string | optional | JSONPath to webhook URL |
| `messageBody` | string | optional | Static message body (supports `${jsonPath}` placeholders) |
| `messageBodyPath` | string | optional | JSONPath to message body |
| `title` | string | optional | Card header title |
| `themeColor` | string | `0076D7` | Card theme color (hex without `#`) |
| `continueOnError` | bool | true | Continue pipeline if send fails |

```yaml
- type: ReplyToTeamsChannel@1
  webhookUrlPath: $.config.teamsWebhookUrl
  title: "New Alert"
  messageBodyPath: $.alertMessage
  themeColor: "FF0000"
```

### QueryResultToMarkdownTable@1

Convert QueryResult objects to Markdown table format.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | `$` | Source path for QueryResult (inherited) |
| `targetPath` | string | required | Where to write Markdown table |

### MinMax@1

Find object with minimum or maximum value in array.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `valuePath` | string | required | JSONPath to comparable value |
| `mode` | enum | Min | Min or Max |
| `path` | string | `$` | Source array path (inherited) |
| `targetPath` | string | required | Where to write selected object |

### MakeHttpRequest@1

Make HTTP requests and store response.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `method` | string | GET | HTTP method (GET, POST, PUT, DELETE, PATCH, HEAD, OPTIONS) |
| `url` | string | optional | Static URL |
| `urlPath` | string | optional | JSONPath to URL |
| `body` | string | optional | Static request body |
| `bodyPath` | string | optional | JSONPath to body |
| `pathParameters` | array | optional | URL path parameters: `{name, value, valuePath}` |
| `headerParameters` | array | optional | HTTP headers: `{name, value, valuePath}` |
| `targetPath` | string | required | Where to store response |

```yaml
- type: MakeHttpRequest@1
  method: POST
  url: https://api.example.com/data
  bodyPath: $.payload
  headerParameters:
    - name: Authorization
      valuePath: $.auth.token
    - name: Content-Type
      value: application/json
  targetPath: $.response
```

Never use it to call a CAPTCHA or other verification endpoint with a secret: the pipeline would have to reveal the
secret first, and the URL is the pipeline author's choice. For Cloudflare Turnstile use `VerifyCaptcha@1`, which
supports only that provider; another provider needs a platform node of its own, not a revealed secret.

### VerifyCaptcha@1

Verifies a CAPTCHA token with the **tenant's own secret, else the platform's secret default**, and writes only the
verdict. The secret never enters the data context, a debug point, a log line or the execution result; the provider
endpoint is fixed in code (no URL setting), so a pipeline cannot send the secret elsewhere.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `provider` | enum | required | `Turnstile` (Cloudflare) |
| `tokenPath` | string | required | JSONPath to the token the client submitted |
| `remoteIpPath` | string | optional | JSONPath to the client IP, passed to the provider |
| `tenantSecret` | object | optional | The tenant override: `ckTypeId`, one of `rtId` / `rtIdPath` / `wellKnownName`, `attributeName` (a `Secret` attribute) |
| `defaultKey` | string | required | Well-known name of the `System.Communication/SecretDefault` used when no tenant secret is set |
| `targetPath` | string | required | Where the verdict is written |
| `timeoutSeconds` | int | 10 | 1 to 60; no answer in time is `verification-unavailable` |
| `identity` | `Caller` \| `ServiceAccount` | `Caller` | Identity the tenant secret is read as; `System` is refused. The default is always read by the platform itself |

Output at `targetPath`, exactly: `valid` (bool), `source` (`tenant` / `default` / `none`, never a value), and only when
`valid` is false `reason`: `not-configured` (neither secret set, no HTTP call), `invalid-token` (empty token, or the
provider refused the token), `verification-unavailable` (provider error, timeout, unusable answer, or a set tenant
secret that cannot be decrypted).

**Deployment default vs tenant override.**
- *Default*: an operator adds it once on the Application after the install (`SecretDefaults` entry, key =
  `defaultKey`; Studio *Further attributes* or GraphQL with the secret as a variable — a blueprint seed declares no
  entry) and deploys, or a CD writes it from a secret store. The Communication Controller projects it into the
  Application's tenant and its whole subtree; `AllowedTenantIds` absent or empty = that whole set, a non-empty list
  only narrows it. A Pending or Deployed Application is a source: the projection runs on deploy, on every tenant load (a
  tenant created later receives it without a redeploy) and on `POST {tenant}/v1/secretDefaults/reconcile`;
  undeploying the Application withdraws it, a redeploy the deploy guard refuses keeps the defaults already projected,
  and removing the entry or narrowing `AllowedTenantIds` removes it from every tenant it no longer reaches at the next
  projection, but not while the Application is in Error (until a redeploy succeeds; undeploy to withdraw). The projection is best effort
  per tenant: a tenant without System.Communication 4.15.0, an unresolvable tenant or a failed write is a
  Warning/Error event linked to the Application while the deploy succeeds, so a successful deploy does not prove that
  every tenant has the value: check the Application's events after the deploy, fix the cause and deploy again for a
  skipped or failed tenant. `SecretDefault.Value` is Hidden (System.Communication 4.16.0 and later): no GraphQL, REST
  or MCP read, not even `isSet`; the presence of the `SecretDefault` entity is the "set" signal. Pipelines reach it
  only through `defaultKey`, in the executing tenant; where it is missing the node answers `not-configured` (or uses
  the override).
- *Override*: a Secret attribute of the tenant's own configuration entity (`tenantSecret`). When it is set it wins;
  clearing it falls back to the default. An override encrypted with a key id the adapter's key ring lacks counts as
  not set (an error naming the key id goes to the log) and falls back to the default; any other override that cannot
  be decrypted does **not** fall back (`verification-unavailable`).
- `tenantSecret` naming the `SecretDefault` type or the Application's `SecretDefaults` is refused.
- Two entities with the same well-known name (two `SecretDefault`s with the `defaultKey`, or two tenant entities
  found by `wellKnownName`) are refused: none of them is used (an error goes to the log), so the node treats that
  secret as not set.

```yaml
- type: FromHttpRequest@2          # trigger
  path: /verify-captcha
  method: Post
  allowAnonymous: true             # public form: read the override as ServiceAccount
  requiredRoles: []
# transformations:
- type: VerifyCaptcha@1
  provider: Turnstile
  tokenPath: $.body.captchaToken
  tenantSecret:
    ckTypeId: SecretDefaultDemo/CaptchaConfiguration
    wellKnownName: CaptchaConfiguration
    attributeName: CaptchaSecret
  defaultKey: demo-captcha-secret
  targetPath: $.verdict
  identity: ServiceAccount
```

Check `valid` first; `reason` exists only when it is false. Then branch on `reason`: `invalid-token` = the client
may solve the CAPTCHA again; `not-configured` = the operator must act; `verification-unavailable` = retry later, and
if it persists the operator must act (the provider is down or a secret is wrong or unreadable). Never branch on the
provider's own codes, which are not output. End the pipeline with `Project@1` `clear: true` so the response holds
the verdict only. Full worked sample (Application, override type, route, verify commands):
`octo-communication-controller-services/samples/Blueprints/SecretDefaultDemo/` (controller PR #96). Test with Cloudflare's
public test secrets (`1x0000000000000000000000000000000AA` passes, `2x0000000000000000000000000000000AA` fails, token
`XXXX.DUMMY.TOKEN.XXXX`), never a real key.

### StatisticalAnomalyDetection@1

Detect anomalies using statistical methods.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `detectors` | array | required | Detector configurations |
| `resetStatistics` | bool | false | Reset on each run |
| `path` | string | `$` | Source data path (inherited) |
| `targetPath` | string | required | Where to write anomaly results |

Each detector: `{groupByPath, path, contextPath, method (ZScore/IQR/PercentChange/MovingAverage), threshold (3.0), minSamples (10), maxSamples (1000), windowSize (10)}`.

### MachineLearningAnomalyDetection@1

Time series anomaly detection using ML.NET (spike/change point).

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `detectors` | array | required | ML detector configurations |
| `resetStatistics` | bool | false | Reset on each run |
| `path` | string | `$` | Source data path (inherited) |
| `targetPath` | string | required | Where to write results |

Each detector: `{groupByPath, path, contextPath, detectSpikes (true), detectChangePoints (true), spikeConfidence (95), changePointConfidence (95), pValueHistoryLength (30), changeHistoryLength (10), minDataPoints (20), maxDataPoints (1000)}`.

### ImportFromExcel@1

Import hierarchical data from Excel files (TreePath or TreeColumn import).

### PdfOcrExtraction@1

Extract text and data from PDFs using OCR.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `pageNumbers` | int[] | optional | Specific pages to process |
| `language` | string | `en` | OCR language (en, de, fr, es, it, pt, nl, ru, zh, ja, ko, ar) |
| `extractTables` | bool | false | Extract table data |
| `tablesOutputPath` | string | optional | Where to store tables |
| `extractBarcodes` | bool | false | Extract barcodes |
| `barcodesOutputPath` | string | optional | Where to store barcodes |
| `includeConfidence` | bool | false | Include OCR confidence score |
| `confidenceOutputPath` | string | optional | Where to store confidence |
| `continueOnError` | bool | false | Continue if extraction fails |
| `path` | string | `$` | Source path for base64 PDF (inherited) |
| `targetPath` | string | required | Where to write extracted text |

### GenerateAndStoreReport@1

Generate a report via the reporting service and store it in the file system. The node authenticates as the adapter and calls `{tenantId}/v1/reports/generateAndStore`, or `generateAndStoreWithRelatedEntity` when a related entity is set.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `fileSystemFolderUri` | string | `/` | Folder path for reports (required, not empty) |
| `reportDefinitionUri` | string | required | URI of report template |
| `reportFileNamePrefix` | string | required | Prefix for generated file; date and time are added to the name |
| `outputFormat` | enum | `Pdf` | `Pdf`, `PdfA` (PDF/A-2b), `Xlsx` or `Docx`, case-insensitive; an unknown value makes the definition unreadable. Left out or `null` means `Pdf` |
| `relatedRtIdPath` / `relatedRtId` | string / id | optional | JSONPath to / static RtId of the related entity |
| `relatedCkTypeId` / `relatedCkTypeIdPath` | string | optional | Static related CK type / JSONPath to it |
| `reportParameters` | array | optional | Report parameters: `{name, value, valuePath}`. The name `outputFormat` is reserved and fails the node |
| `targetPath` | string | required | Where to store the response: `{fileSystemRtId, reportUri, outputFormat}` |

`Pdf` (or no `outputFormat`) sends no format parameter, so the node works against every report service. Any other format is sent as `outputFormat`, and the node then requires the answer to confirm exactly that format: an answer without it, with another one, or one that is not a JSON object fails the execution and writes nothing to `targetPath` (a report service without the parameter ignores it and stores a PDF). For these formats every failed request fails the execution too (any non-success status, an exception while sending or reading); for `Pdf` a failed request is logged and the branch stops, the next node does not run. The service refuses `PdfA`, `Xlsx` and `Docx` when a report item fails (nothing is stored); `Pdf` keeps the error text in the document. Read the stored file with `GetFileSystemContent@1` and `rtIdPath: <targetPath>.fileSystemRtId` (with `targetPath: $.report`: `$.report.fileSystemRtId`).

```yaml
- type: GenerateAndStoreReport@1
  reportDefinitionUri: /demo/invoice.trdp
  fileSystemFolderUri: /invoices
  reportFileNamePrefix: invoice-
  outputFormat: PdfA
  targetPath: $.report
- type: GetFileSystemContent@1
  rtIdPath: $.report.fileSystemRtId
  targetPath: $.file.data
```

### AnthropicAiQuery@1

**Deprecated** for new pipelines — keeps running unchanged, use `LlmQuery@1` for new pipelines; no removal date.

Query Claude AI for document analysis, information extraction, and (optionally) live OctoMesh data queries via MCP.

**Required: a question** — either `question` inline or a `promptTemplateName` whose template has a `UserTemplate`. **An API key must resolve** — the node fails before the API call without one. It comes from `apiKeyConfigurationName` (preferred: references an `AiConfiguration` CK entity; the key is never exposed in the pipeline data context) or from the inline `apiKey`; each of the two properties is optional on its own. **There is no default model**: set `aiModel` on the AiConfiguration (recommended), `DefaultModelId` on the prompt template, or `model` on the node — otherwise the node fails with "AI model is required".

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `question` | string | optional* | Question/prompt for the AI. *Required unless `promptTemplateName` supplies a `UserTemplate`; overrides the template's text |
| `promptTemplateName` | string | optional | Well-known name of a `System.Ai/AiPromptTemplate` with `PromptPurpose: KnowledgeGeneration` (System.Ai 4.7.0+). Loads system prompt, question and model settings from it — see *Prompt by name* below |
| `apiKeyConfigurationName` | string | optional | Name of the `AiConfiguration` entity in GlobalConfiguration to load `apiKey`, `mcpServerUrl`, `aiModel`, `maxTokens`, `temperature` from. **Takes precedence over the node's values** — preferred, secure |
| `apiKey` | string | optional | Inline Anthropic API key (nullable). Avoid — exposes the key in the pipeline definition |
| `model` | string | none | Claude model ID. Order: template `DefaultModelId` → AiConfiguration `aiModel` → `model` |
| `dataPaths` | string[] | optional | Additional context paths to include in the query |
| `systemPrompt` | string | (built-in default) | System prompt. Overrides the template's `SystemPromptFragment`; without both, the built-in default text applies |
| `maxTokens` | int | 1000 | Max response tokens. Order: template → AiConfiguration → node |
| `temperature` | double | 0.1 | Response temperature (0.0-1.0). Order: template → AiConfiguration → node |
| `responseFormat` | string | `json` | Expected format: `json` or `text` |
| `jsonFormatSample` | string | (built-in sample) | Example JSON structure for structured responses (not used when `jsonSchema` is set) |
| `jsonSchema` | string | optional | JSON Schema (as a JSON string) the answer must satisfy; only with `responseFormat: json`. See *Guaranteed JSON* below |
| `maxJsonRepairAttempts` | int | 1 | Repair calls when a `jsonSchema` answer is invalid (hard cap 2, `0` = none). Ignored without `jsonSchema` |
| `schemaEnforcement` | string | `provider` | `provider` (default, unchanged behaviour): schema sent for constrained decoding + local validation. `validateOnly`: no schema sent (first and repair calls), local repair + validation + repair calls only. Case-insensitive; any other value is refused when the definition is read. See *Guaranteed JSON* below |
| `includeRawResponse` | bool | false | Store the raw AI response |
| `rawResponseOutputPath` | string | optional | Where to store the raw response |
| `continueOnError` | bool | false | Continue the pipeline if the query fails |
| `mcpServerUrl` | string | optional | OctoMesh MCP server URL (e.g. `https://<mcp-host>`). When set, Claude can call MCP tools to query live OctoMesh data; the tenant ID is appended automatically as `{url}/{tenantId}/mcp` |
| `mcpServiceAccountConfigName` | string | optional | `ServiceAccountConfiguration` whose token authenticates the MCP calls. **Without it (or `mcpDelegateToCaller`) MCP is not called at all** — see *MCP needs an identity* below |
| `mcpDelegateToCaller` | bool | false | Run the MCP calls as the calling user (delegated token via `mcpServiceAccountConfigName`; same as `identity: Caller`). Fail-closed: no caller token or no delegated token fails the node. Needs a trigger with a caller (`FromHttpRequest@2`, not anonymous) |
| `maxToolRounds` | int | 10 | Max MCP tool-use rounds (loop guard) |
| `mcpToolNames` | string[] | optional | Whitelist of MCP tool names to expose (reduces context; e.g. `["query_entities_simple"]`). If unset, all tools are available |
| `conversationHistoryPath` | string | optional | JSONPath to a conversation-history array (entries `{role, content}`) for multi-turn conversations |
| `usageOutputPath` | string | optional | Where to write the token usage and cost estimate of all API calls of this execution. See *Usage* below |
| `cacheSource` | bool | false | Send the source content as its own block with a prompt-cache breakpoint. See *Source caching* below |
| `path` | string | `$` | Source path for main content (inherited) |
| `targetPath` | string | required | Where to store the response |

```yaml
- type: AnthropicAiQuery@1
  apiKeyConfigurationName: anthropic-prod   # references an AiConfiguration entity (supplies aiModel)
  question: "Extract the invoice number and total from this document"
  systemPrompt: "You are a document analysis assistant."
  responseFormat: json
  jsonFormatSample: '{"invoiceNumber": "string", "total": 0.0}'
  path: $.documentText
  targetPath: $.extractedData
```

**MCP needs an identity.** The MCP service only answers authenticated calls. An MCP URL — `mcpServerUrl` on the node or, more often, `mcpServerUrl` inherited from the AiConfiguration of `apiKeyConfigurationName` — is used **only** when the node also has an identity: `mcpServiceAccountConfigName` (service account) or `mcpDelegateToCaller: true` / `identity: Caller` (calling user, together with `mcpServiceAccountConfigName`). Without one the node **skips MCP**: no call to the MCP service, one warning per execution — `[<node path>]: AnthropicAiQuery@1 skips MCP: an MCP server URL is configured … but no identity to call it with — set 'mcpServiceAccountConfigName' …` — and the query runs **without tools** (a no-tools instruction is added to the system prompt so the model does not invent tool results). If an AI step must use live data, set `mcpServiceAccountConfigName`; if it should not, the warning is harmless but tells you the AiConfiguration hands it an MCP URL. In **service-account mode** (no delegation) the MCP calls run with the token of **exactly** the account `mcpServiceAccountConfigName` names — never another account's and never the adapter's own identity — and with that account configured but **no token obtainable** (missing or broken `ServiceAccountConfiguration`, token request refused), the node writes one warning — `MCP ServiceAccountConfiguration '<name>' did not yield an access token (…); no MCP call is made and the query runs without tools.` — makes **no** MCP call and runs the query without tools; the pipeline does not fail. With **delegation** (`mcpDelegateToCaller` / `identity: Caller`) and a resolved MCP URL, a missing caller token, a missing `mcpServiceAccountConfigName` or a failed delegated token **fails the node** (fail-closed). **MCP server allow-list:** the service-account or delegated token goes only to an MCP server on the adapter's allow-list `OCTO_ADAPTER__MCPSERVERALLOWLIST` (chart value `mcpServerAllowList`, e.g. `https://mcp.<domain>`), empty by default. A server not on it (or any server while the list is empty) gets no token and no call: one warning names its host and the setting, and the query runs without tools. This applies to the node's `mcpServerUrl` and the AiConfiguration's `mcpServerUrl` (https only, plain http only on loopback; encoded separators and dot segments in the path never match); it is set only by the cluster (`operator.mcpServerAllowList` of the communication operator), never by tenant data or an adapter's ValueOverride.

```yaml
- type: AnthropicAiQuery@1
  apiKeyConfigurationName: anthropic-prod      # AiConfiguration also supplies mcpServerUrl
  mcpServiceAccountConfigName: ai-assistant    # identity for the MCP calls - without it: no tools
  mcpToolNames: [query_entities_simple]
  question: "Which invoices are open?"
  responseFormat: text
  targetPath: $.answer
```

**Guaranteed JSON (`jsonSchema`).** With a schema (and `responseFormat: json`) the node asks the API for constrained decoding with the schema, then validates the parsed answer against the full schema after cheap local repairs (JSON extracted from prose, naked quotes, trailing commas, unclosed brackets, repeated keys). If it still does not parse or validate, it makes at most `maxJsonRepairAttempts` repair calls that send only the broken answer, the errors and the schema — the original prompt and source content are not sent again as inputs (the broken answer itself may of course quote parts of the content). An answer that stays invalid **fails the node** with the violated JSONPath(s), e.g. `$.sections[1].sortOrder: PropertyRequired` (`continueOnError` applies as usual). Keywords the API does not support for constrained decoding (`minimum`/`maximum`, `minLength`/`maxLength`/`pattern`, `minItems`/`maxItems`, …) are enforced only by the local validation. The copy sent to the API also sets `additionalProperties: false` on every object, so the model emits only the declared properties — a schema that needs free-form keys (maps, `patternProperties`) cannot be satisfied; use fixed property names or an array of key/value objects. Without `jsonSchema` nothing of this runs.

**`schemaEnforcement`.** `provider` (default) is the behaviour above. `validateOnly` sends no `output_config` in the first call and in repair calls; the schema is still parsed before the first call and named in the prompt, and the local repairs, validation, repair calls and the JSONPath error are the same. Use it for a schema the provider cannot compile (large extraction contracts with many optional or nullable fields) or a model without structured outputs. **Automatic fallback (Anthropic Messages API only):** with `provider`, a schema with more than 24 optional properties (not in `required`) or more than 16 union-typed properties (`type` array or `anyOf`), counted over all object schemas, runs as `validateOnly` and logs one Info line with the counts and limits; the API would refuse it with HTTP 400. At exactly 24/16 the schema is sent as before.

```yaml
- type: AnthropicAiQuery@1
  apiKeyConfigurationName: anthropic-prod
  question: "Write a wiki page from the source text."
  path: $.sourceText
  responseFormat: json
  jsonSchema: '{"type":"object","properties":{"title":{"type":"string"},"sections":{"type":"array","minItems":1,"items":{"type":"object","properties":{"heading":{"type":"string"},"sectionContent":{"type":"string"}},"required":["heading","sectionContent"]}}},"required":["title","sections"]}'
  maxJsonRepairAttempts: 1
  targetPath: $.page
```

**Prompt by name (`promptTemplateName`).** The node reads an `AiPromptTemplate` (`PromptPurpose: KnowledgeGeneration`) by its well-known name from the pipeline's configuration hand-over — the same way as the AiConfiguration of `apiKeyConfigurationName`, so **the pipeline needs a `Uses` association to the template entity** (like it has one to its AiConfiguration). From the template: `SystemPromptFragment` (+ `FewShotExamples`, appended in `<examples>…</examples>`) → system prompt, `UserTemplate` → question, `DefaultModelId` / `Temperature` / `MaxTokens` → model settings. Inline `question` / `systemPrompt` override the template's texts only. The node fails before any API call, naming the template, when it is not handed over (no `Uses` edge), is another CK type, has another `PromptPurpose`, or has no `UserTemplate` while the node sets no `question`. **Limitation:** the adapter caches the hand-over when the pipeline is registered — after changing a prompt, **redeploy the pipeline**. A node without `promptTemplateName` behaves exactly as before.

```yaml
- type: AnthropicAiQuery@1
  apiKeyConfigurationName: anthropic-prod
  promptTemplateName: knowledge-ingest     # AiPromptTemplate, Uses edge from this pipeline
  path: $.sourceText
  responseFormat: json                     # add jsonSchema (as above) for guaranteed JSON
  targetPath: $.page
```

**Usage (`usageOutputPath`).** The node sums the `usage` of every API call of one execution — tool rounds and JSON repair calls included — and writes it to `usageOutputPath`:

```json
{ "model": "claude-sonnet-4-6", "calls": 2, "inputTokens": 1240, "outputTokens": 610,
  "cacheReadInputTokens": 5200, "cacheCreationInputTokens": 0,
  "estimatedCostUsd": 0.01443, "priceListDate": "2026-10" }
```

`inputTokens` is the uncached part only; the prompt size is the sum of the three input fields. `estimatedCostUsd` is an **estimate** from the adapter's built-in Anthropic list prices (first-party API, cache writes at the 5-minute rate); it is `null` for a model the adapter does not know (a warning is logged). Only calls with a successful HTTP response are counted; a failed API request adds nothing. With `continueOnError: true` the usage is written for a failed query too — but only if at least one call succeeded: when the first request already fails, `calls` stays 0 and `usageOutputPath` is **not written**, so downstream nodes must not assume it exists. Without `usageOutputPath` nothing is written.

**Source caching (`cacheSource`).** With `cacheSource: true` the main content (the value at `path`) is sent as its own block with a prompt-cache breakpoint; the `dataPaths` context and the question follow in a second block. The text the model reads is unchanged. The cache is a **prefix match** (tools, then system prompt, then messages), so a call reads the source from the cache (`cacheReadInputTokens` > 0) only when tools, system prompt and source are identical:
- every MCP tool round of one execution (each round resends the whole conversation, so a large source is otherwise paid again per round);
- repeated runs of the **same** node over the same source within 5 minutes — e.g. reviewer rounds that only change the draft passed in `dataPaths`.

A generation node and a verification node with different system prompts (different templates) do **not** share the cached source. The first call pays 1.25× input for the cache write, so it pays off from the second hit. Sources below the model's minimum cacheable length (512–4096 tokens) are not cached. Put the large, stable document into `path` and what changes between calls into `dataPaths`.

```yaml
- type: AnthropicAiQuery@1
  description: Review the draft against the source (runs once per reviewer round)
  apiKeyConfigurationName: anthropic-prod
  promptTemplateName: knowledge-verify
  path: $.sourceText          # large and identical in every round -> cached
  dataPaths: [$.page]         # the draft changes per round -> after the breakpoint, does not break the hit
  cacheSource: true
  usageOutputPath: $.usage.verify
  targetPath: $.check
```

### LlmQuery@1

One LLM query node for two provider APIs: `provider: Anthropic` (default; the Anthropic Messages API, directly or through a compatible endpoint such as Claude on Microsoft Foundry) and `provider: OpenAiCompatible` (the OpenAI Chat Completions API: OpenAI, Azure OpenAI, Ollama, vLLM, LiteLLM — any endpoint that serves `{baseUrl}/chat/completions`). Prompt, prompt template, MCP tools, guaranteed JSON, usage and secret masking work as for `AnthropicAiQuery@1`. `AnthropicAiQuery@1` is deprecated for new pipelines — keeps running unchanged, use `LlmQuery@1` for new pipelines; no removal date.

**Required:** a question (`question`, or a `promptTemplateName` whose template has a `UserTemplate`) and a model — there is no default model: set `aiModel` on the AiConfiguration (recommended), `DefaultModelId` on the prompt template, or `model` on the node, otherwise the node fails with "AI model is required". The key comes **only** from the `AiConfiguration` named by `apiKeyConfigurationName` (the pipeline needs a `Uses` association to it); there is no inline `apiKey`, so set `apiKeyConfigurationName` in every `LlmQuery@1` node.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `provider` | enum | `Anthropic` | `Anthropic` or `OpenAiCompatible`. `OpenAiCompatible` needs the `providerEndpoint` of the AiConfiguration (below) |
| `apiKeyConfigurationName` | string | required in practice | Without it the node has no key and no `providerEndpoint`. With `provider: OpenAiCompatible` (also a keyless Ollama) it fails before any request with "LlmQuery@1 with provider OpenAiCompatible needs the providerEndpoint of AiConfiguration ''. No request was sent.", whatever `continueOnError` says. With `provider: Anthropic` it fails with "API key is required. Set 'apiKeyConfigurationName' to an AiConfiguration that holds an 'apiKey' or a 'providerEndpoint'."; with `continueOnError: true` that error is only logged and the data goes on. Well-known name of the `AiConfiguration` with `apiKey` and/or the sealed `providerEndpoint`; its `aiModel`, `maxTokens`, `temperature`, `mcpServerUrl` win over the node's values |
| `keySource` | enum | `Configured` | `Configured` = the AiConfiguration's key. `Central` = the central Meshmakers key through the AI service's LLM gateway (see *Central key* below); `provider: Anthropic` only |
| `model` | string | none | Model id as the provider expects it; on Microsoft Foundry and Azure OpenAI the **deployment name**. Order: template → AiConfiguration `aiModel` → `model` |
| `promptTemplateName` | string | optional | Well-known name of a `System.Ai/AiPromptTemplate` (system prompt, question, model, temperature, maxTokens); needs a `Uses` association like the AiConfiguration |
| `question` | string | optional* | Task for the model. *Required unless the template supplies one; overrides the template's text |
| `systemPrompt` | string | (built-in default) | Overrides the template's text. Unset without a template = built-in default; empty string = no system prompt |
| `path` | string | `$` | Main content (inherited) |
| `dataPaths` | string[] | optional | Further paths appended to the prompt as context |
| `conversationHistoryPath` | string | optional | Array of `{role, content}` entries sent as earlier messages |
| `maxTokens` | int | 4096 | Max response tokens. Order: template → AiConfiguration → node |
| `temperature` | double | unset | 0.0-2.0 (Anthropic accepts 0-1); unset = not sent, the model's default applies. Order: template → AiConfiguration → node. See *Temperature* |
| `responseFormat` | string | `json` | `json` or `text`; any other value is refused when the definition is read |
| `jsonFormatSample` | string | empty | Optional example JSON appended to the prompt (not used with `jsonSchema`) |
| `jsonSchema` | string | optional | JSON Schema the answer must satisfy (provider structured outputs, then validation) — as for `AnthropicAiQuery@1` |
| `maxJsonRepairAttempts` | int | 1 | Repair calls for a schema-invalid answer (cap 2, `0` = none) |
| `schemaEnforcement` | string | `provider` | `provider` or `validateOnly`, as for `AnthropicAiQuery@1` (`validateOnly` sends no `response_format` to an OpenAI-compatible endpoint either); the automatic validate-only fallback applies only with provider `Anthropic` |
| `includeRawResponse` / `rawResponseOutputPath` | bool / string | false / unset | Also write the raw model answer |
| `usageOutputPath` | string | optional | Summed token usage of every call (tool rounds and repairs included) plus `estimatedCostUsd` |
| `cacheSource` | bool | false | Main content as its own block with a prompt-cache breakpoint. **Anthropic only**; no effect with `OpenAiCompatible` |
| `mcpServerUrl` | string | optional | MCP server base URL (`{url}/{tenantId}/mcp`); the AiConfiguration's `mcpServerUrl` wins |
| `mcpServiceAccountConfigName` | string | optional | `ServiceAccountConfiguration` the MCP calls authenticate with. Without an identity no MCP call is made (warning, query runs without tools). The token goes only to a server on the adapter's MCP server allow-list (`OCTO_ADAPTER__MCPSERVERALLOWLIST`, empty by default), as for `AnthropicAiQuery@1` |
| `identity` | enum | `ServiceAccount` | `ServiceAccount` or `Caller` (MCP on the calling user's delegated token; fail-closed; needs a trigger with a caller token such as `FromHttpRequest@2`) |
| `mcpToolNames` | string[] | all tools | Tool allowlist; it also limits which tools the model may call |
| `maxToolRounds` | int | 10 | Tool rounds before the query fails |
| `maxToolResultChars` | int | 50000 | Max characters of one tool result passed to the model (at least 1); longer results are cut and marked |
| `continueOnError` | bool | false | Continue the pipeline when the query fails (not for an invalid or missing `providerEndpoint`, see below) |
| `targetPath` | string | required | Where the answer is written (inherited) |

```yaml
- type: LlmQuery@1
  provider: OpenAiCompatible          # default Anthropic
  apiKeyConfigurationName: azure-openai   # AiConfiguration with providerEndpoint (and aiModel)
  question: "Summarise the document in three sentences."
  path: $.document.text
  responseFormat: text
  targetPath: $.ai.summary
```

#### The provider endpoint (`providerEndpoint` of the AiConfiguration)

Where the request goes is **not a node setting**. It is the optional attribute `ProviderEndpoint` of `System.Communication/AiConfiguration` (System.Communication 4.20.0), a **Secret** holding the endpoint and the key issued for it as one JSON text:

```json
{"baseUrl":"https://<resource>.services.ai.azure.com/anthropic","apiKey":"<key>"}
```

- **Set either `ApiKey` or `ProviderEndpoint`.** With `providerEndpoint` set, the AiConfiguration's `apiKey` is **never** used — not even for a keyless endpoint — so a key never travels to a URL it was not configured for. `apiKey` absent or empty in the JSON = keyless endpoint (no key header).
- **`Anthropic`** without `providerEndpoint` sends `apiKey` to `https://api.anthropic.com`; with it, requests go to `{baseUrl}/v1/messages` (key as `x-api-key`).
- **`OpenAiCompatible`** requires `providerEndpoint`; requests go to `{baseUrl}/chat/completions` (key as `Authorization: Bearer`, keyless = no header). Without it the node fails before any request.
- **`baseUrl` rules:** absolute; `https`, plain `http` only on a loopback address; no user info, no query, no fragment.
- **Strict parsing:** a JSON object with `baseUrl` (text) and optional `apiKey` (text), nothing else. Not JSON, another shape, an unknown or repeated member or a `baseUrl` that breaks the rules **fails the node before any request, whatever `continueOnError` says**; the message names the AiConfiguration and the rule, never the value. The URL is logged, the key never. Blueprints and seeds must omit it (a secret is not exported); set it on the tenant's AiConfiguration.

| Target | `provider` | `baseUrl` | `model` |
|--------|------------|-----------|---------|
| Anthropic direct | `Anthropic` | none (`apiKey` on the AiConfiguration) | Claude model id |
| Claude on Microsoft Foundry | `Anthropic` | `https://<resource>.services.ai.azure.com/anthropic` | deployment name |
| OpenAI | `OpenAiCompatible` | `https://api.openai.com/v1` | OpenAI model id |
| Azure OpenAI (v1 API) | `OpenAiCompatible` | `https://<resource>.openai.azure.com/openai/v1` | deployment name |
| Ollama (keyless) | `OpenAiCompatible` | `https://<ollama-host>:11434/v1`, the host as the adapter reaches it (no `apiKey`) | e.g. `qwen2.5:7b-instruct` |

Plain `http` works for loopback only, so an Ollama in the cluster needs https. `AnthropicAiQuery@1` does not read `providerEndpoint`.

#### Central key (`keySource: Central`)

Every model call goes to `{Adapter:LlmGatewayUrl}/llm/anthropic/v1/messages` (env `OCTO_ADAPTER__LLMGATEWAYURL`) with the pipeline service account token (scope `ai.llm.invoke`, masked in logs); the AI service forwards it with the central key, meters it and charges the tenant's spend cap. The tenant needs AI enabled and `SetAiSpendCap` with key source `CentralKey`.

- **Fail closed before any request**: a provider other than `Anthropic`; an AiConfiguration (`apiKeyConfigurationName`) that sets `apiKey`, `baseUrl` or `providerEndpoint` (the error names the attribute, never the value); no valid gateway URL (absolute http/https, no user info, query or fragment); no gateway token. No tenant key is ever sent.
- The AiConfiguration may still supply model, `maxTokens`, `temperature` and the MCP server; without one, set `model` on the node.
- Gateway refusals (spend cap reached, meter unavailable, key source not `CentralKey`, AI not enabled) fail the query with the gateway's reason.
- These errors honour `continueOnError` (unlike `AnthropicAiQuery@1`, whose central-key configuration errors always fail).

```yaml
- type: LlmQuery@1
  keySource: Central
  model: claude-sonnet-4-6
  question: "Summarise the document."
  path: $.document.text
  responseFormat: text
  targetPath: $.ai.summary
```

#### Precedence, temperature and limits

- **Settings:** model, `maxTokens` and `temperature` resolve prompt template → AiConfiguration → node; `mcpServerUrl` AiConfiguration → node. An AiConfiguration carries the CK defaults `MaxTokens` 4000 and `Temperature` 0.1, and these **win over the node's `maxTokens` and `temperature`**: with `apiKeyConfigurationName` set, 4000 / 0.1 apply unless the template or the AiConfiguration says otherwise. To change them, change the AiConfiguration (or use a prompt template).
- **Temperature refused:** when the provider answers HTTP 400 naming the temperature (newer models accept none or only their default), the node asks **once more without it**, logs one warning and keeps it off for the rest of the run; a second refusal fails the query. The refused request is not counted in `usageOutputPath`.
- **Guaranteed JSON with `OpenAiCompatible`:** the schema goes out as `json_schema`, `strict` only when the schema meets OpenAI strict-mode rules (every property in `required`, `additionalProperties: false`, no `allOf`/`oneOf`/`not`/conditionals); the node validates and repairs the answer either way.
- **Cost:** `estimatedCostUsd` comes from the built-in Anthropic price list by model name, so it is `null` (with a warning) for OpenAI, Azure OpenAI and local models.
- **Ollama ignores the token limit** the node sends (`max_completion_tokens`): `maxTokens` and the truncation error are not enforced there. Small local models are weak at tool calls; thinking models spend output tokens before answering, so keep `maxTokens` generous.

#### Migrating from AnthropicAiQuery@1

Change `type: AnthropicAiQuery@1` to `type: LlmQuery@1`; `provider` defaults to `Anthropic`, so nothing else is needed for the provider. Check the differences:

- **No inline `apiKey`** — move the key to an AiConfiguration and set `apiKeyConfigurationName`.
- **`identity: Caller`** instead of `mcpDelegateToCaller: true`.
- **`keySource: Central` stays** — keep it, drop `apiKey`; the AiConfiguration must not set `apiKey`, `baseUrl` or `providerEndpoint`.
- **`temperature`** range 0.0-2.0 (was 0.0-1.0).
- **Other node defaults:** `temperature` unset (was 0.1), `maxTokens` 4096 (was 1000), `jsonFormatSample` empty (was a built-in sample). Values from a template or an AiConfiguration win as before.
- New: `provider`, the AiConfiguration's `providerEndpoint`, `maxToolResultChars`. The MCP client name in the handshake is `OctoMesh-LlmQueryNode`.

### McpToolCall@1

Calls **one allowlisted tool** on the tenant's OctoMesh MCP service, deterministically — no model decides — as a configured **service account**. Use it for the write after an AI step: `LlmQuery@1` reads (optionally with MCP tools) and returns schema-valid JSON, then `McpToolCall@1` writes it through e.g. `knowledge_upsert_page`, so the tool's content guard and versioning apply.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `allowedTools` | string[] | **required** | Exact MCP tool names this node may call. There is no "call any tool" mode |
| `toolName` | string | one of | The tool to call. Exactly one of `toolName` / `toolNamePath` |
| `toolNamePath` | string | one of | JSONPath to a string naming the tool (e.g. chosen earlier). Still checked against `allowedTools` |
| `argumentsPath` | string | optional | JSONPath to a JSON **object** sent as the tool arguments. Unset = `{}` |
| `executionIdArgument` | string | optional | Name of a top-level tool argument that receives the **id of the current pipeline execution** (GUID string), e.g. `runRef` for `knowledge_upsert_page`, so the page version references the exact run. Replaces an argument of the same name from `argumentsPath`. An empty name or one with leading/trailing spaces is a configuration error |
| `aiConfigurationName` | string | **required** | `AiConfiguration` whose `mcpServerUrl` is used (needs a `Uses` association). The tenant is appended: `{url}/{tenantId}/mcp`. https only (plain http only on loopback) |
| `mcpServerUrl` | string | **refused** | A node-level URL fails the node with an error naming `aiConfigurationName`; there is no fallback URL |
| `mcpServiceAccountConfigName` | string | **required** | `ServiceAccountConfiguration` the call runs as (e.g. `knowledge-curator`); the pipeline must link it with a `Uses` association, any other name fails the node |
| `targetPath` | string | `$` | Where the tool result is written: `structuredContent` if the tool sends it; else a **single** text content that starts with `{` or `[` parsed as JSON; else the text (several texts joined by newlines). A text like `42` or `true` stays a string |
| `timeoutSeconds` | int | 90 | Timeout of the MCP calls |
| `continueOnError` | bool | false | Continue when the **call** fails. Never applies to configuration errors or allowlist violations |

```yaml
- type: LlmQuery@1
  description: Generate the page as JSON (read-only tools)
  apiKeyConfigurationName: AiConfig
  promptTemplateName: knowledge-ingest
  path: $.sourceText
  responseFormat: json
  jsonSchema: '{"type":"object","properties":{"slug":{"type":"string"},"title":{"type":"string"},"sections":{"type":"array","items":{"type":"object","properties":{"heading":{"type":"string"},"sectionContent":{"type":"string"},"sortOrder":{"type":"integer"}},"required":["heading","sectionContent","sortOrder"]}}},"required":["slug","title","sections"]}'
  targetPath: $.page
- type: McpToolCall@1
  description: Write the page as knowledge-curator
  allowedTools: [knowledge_upsert_page]
  toolName: knowledge_upsert_page
  argumentsPath: $.page               # passed unchanged: keys must match the tool's parameters (slug, title, sections)
  aiConfigurationName: AiConfig       # supplies McpServerUrl (Uses association)
  mcpServiceAccountConfigName: knowledge-curator
  executionIdArgument: runRef         # the page version records this execution's id
  targetPath: $.write
```

Behaviour:
- **Execution id:** `executionIdArgument` writes the id of the execution that runs the node. Every pipeline start has its own id, so in a pipeline started by `ToPipelineDataEvent@1` (e.g. a dedicated write pipeline) it is the called pipeline's id, not the caller's. Without an execution id the argument is sent unchanged and a warning is logged.
- **Before any network call** the node checks the configuration, the tool name against `allowedTools` (exact, case-sensitive), that the arguments are an object and that a URL resolves. A tool outside the list fails with *"MCP tool 'x' is not in this node's allowedTools [...]. The tool was not called."*
- **MCP server allow-list:** the token goes only to a server on the adapter's allow-list `OCTO_ADAPTER__MCPSERVERALLOWLIST` (chart value `mcpServerAllowList`, e.g. `https://mcp.<domain>`; set only by the cluster value `operator.mcpServerAllowList` of the communication operator, which passes it with `--set` also when empty, so no ValueOverride of the adapter can set it). It is **empty by default**: then the node fails before any token is requested, naming the host and the setting. Until a cluster lists its MCP service, the shipped System.Ai.Knowledge pipelines (lint, platform-updates, write-page, apply-proposal) fail this way. Every refusal (no list entry, node `mcpServerUrl`, unlinked account, http to a non-loopback host) ignores `continueOnError`.
- **Fail-closed identity:** without a token for `mcpServiceAccountConfigName` the tool is never called — MCP is never called unauthenticated. The missing token counts as a call failure: with `continueOnError: false` the node fails; with `continueOnError: true` the pipeline continues **without the write**, so later nodes run although nothing was written. Credentials stay in the `ServiceAccountConfiguration` — never put a token or secret into the pipeline YAML. What the account may write is decided by its roles and the MCP service, not by the pipeline.
- **Errors:** a protocol error fails with *"MCP error {code} on tool 'x': {message}"* (e.g. `-32602` for unknown tool or invalid parameters); a tool that returns an error result fails with *"MCP tool 'x' returned an error: {text}"* (e.g. a content-guard refusal). Error messages never contain the token.

### ApplyDataPointMappings@1

Evaluate `System.Communication/DataPointMapping` entities for a source entity, apply their mXparser expressions, and produce `EntityUpdateInfo` for the mapped target entities. Used for live data acquisition (e.g. Loxone control → target attribute).

Output: **one `EntityUpdateInfo` per target entity**, not one per mapping — mappings of the same source value onto the same target (e.g. `IsOn` and `DimmingLevel` of one luminaire on Loxone state `activeMoodsNum`) are merged into one update, and all items of one invocation share one `RtChangedDateTime`. A downstream `SaveStreamDataInArchive@1` therefore writes one row per entity and state change. Older adapter versions emitted one update per mapping (duplicate archive rows a few ms apart).

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `sourceRtIdPath` | string | optional | JSONPath to the source entity's RtId |
| `sourceCkTypeIdPath` | string | optional | JSONPath to the source entity's CkTypeId |
| `sourceValuePath` | string | optional | JSONPath to the polled source value — the default mapping input and the `value` variable in expressions |
| `sourceStateNamePath` | string | optional | JSONPath to the incoming state name. When set, only mappings whose `SourceAttributePath` equals it are applied (multi-state sources like Loxone controls). If unset, all mappings for the source are applied |
| `targetPath` | string | required | Where to write the produced update items |

### BuildMappingTargets@1

Resolve all active DataPointMappings into `MappingTarget` records (external identifiers) so an external adapter can acquire data. Generic for Loxone/MQTT/OPC-UA/Modbus. Each target is a plain identifier, or a `identifier|stateName|stateId` triple for sub-state sources.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `sourceCkTypeId` | string | required | CkTypeId of the source entities mappings map from (e.g. `Loxone/Control`) |
| `sourceIdentifierAttribute` | string | required | Attribute on the source holding the external id (e.g. `LoxoneUuid`) |
| `statesAttribute` | string | optional | RecordArray attribute holding sub-states; enables triple output |
| `stateKeyAttribute` | string | optional | State-name attribute within each state record (required when `statesAttribute` is set) |
| `stateValueAttribute` | string | optional | State-id/UUID attribute within each state record (required when `statesAttribute` is set) |
| `defaultAttributePath` | string | `currentValue` | Attribute path that maps to the main value; produces a plain identifier |
| `targetPath` | string | required | Where to write the target list |

### GenerateDataPointMappings@1

Deterministic, rule-based DataPointMapping suggestion generator — the **non-AI alternative to `AnthropicAiQuery@1`** for mapping generation (the output shape is identical, so the downstream GetOrCreate + CreateUpdateInfo + CreateAssociationUpdate pipeline consumes either). Matches source containers to targets by name/normalized/regex/manual strategy, walks the hierarchy to reach controls, and evaluates control rules per (rule, state) pair.

Key config: `sourceContainerCkTypeId`, `sourceControlCkTypeId` (required); optional `sourceCategoryCkTypeId`, `hierarchyAssociationRoleId` (default `System/ParentChild`); `targetCkTypeId` (required); `statesAttribute` (default `States`), `stateNameAttribute` (default `Name`), `defaultSourceAttributePath` (default `CurrentValue`); `containerMatchingStrategies` (ordered, first match wins: `ExactName`/`NormalizedName`/`Regex`/`Manual`); `controlMappingRules` (each `{id, when{controlType,stateName,categoryType,categoryNameRegex,controlNameRegex}, map{targetAttribute,expression,childTargetCkTypeId,childTargetAssociationRoleId}}`); optional `statisticsTargetPath`; `targetPath` (required). Read the config source for the full strategy/rule shapes before authoring rules.

### ValidateDataPointCoverage@1

Traverse a tree hierarchy and, for every node, evaluate which target attribute paths are covered by inbound `MapsTo` DataPointMappings against per-CK-type `CoverageRule` profiles. Emits a JSON report (per-node `status`: ok/warning/error/info) suitable for persisting via `SetPipelineExecutionResult@1` so the Studio can colour-code the tree.

Key config: `rootRtId` or `rootRtIdPath`, `rootCkTypeId` (required); `childRoleId` (default `System/ParentChild`), `childCkTypeId` (default `Basic/TreeNode`), `maxDepth` (default 16); `mappingRoleId` (default `System.Communication/MapsTo`), `mappingCkTypeId` (default `System.Communication/DataPointMapping`), `includeDisabledMappings` (default false); `rules` (list of `CoverageRule {ckTypeId, requiredAttributes[], recommendedAttributes[], requiredAssociations[{associationRoleId, targetCkTypeId}]}`); `targetPath` (required).

### MapToRecordArray@1

Convert a JSON key/value map into a CK RecordArray — each map entry becomes one record with a key attribute and a value attribute.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `ckRecordId` | string | required | Semantic-versioned full name of the CK record type (e.g. `Loxone/LoxoneState`) |
| `keyAttributeName` | string | required | Record attribute that receives the map key |
| `valueAttributeName` | string | required | Record attribute that receives the map value |
| `path` | string | `$` | Source map (inherited) |
| `targetPath` | string | required | Where to write the RecordArray |

### UpdateRecordArrayItem@1

Find one record in a CK RecordArray by a key attribute match and update specified attributes without overwriting the whole array (the array is rebuilt from existing items + the patched item). If no record matches, it is skipped.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `matchAttributeName` | string | required | Record attribute to match against (e.g. `Name`, `ExternalId`) |
| `matchValue` | string | optional | Static value to match |
| `matchValuePath` | string | optional | JSONPath to the match value (takes precedence over `matchValue`) |
| `attributeUpdates` | array | required | Each `{attributeName, value, valuePath}` (`valuePath` wins over `value`) |
| `path` | string | `$` | Source RecordArray (inherited) |
| `targetPath` | string | required | Where to write the updated array |

### UpdateRecordArrayItem@2

Update **several** records of one CK RecordArray in one in-memory pass and write the modified array once. Use it to store a batch of changes on one entity with one read and one write: `GroupBy@1` (changes per entity) → `ForEach@1` over the groups → read the entity once → `UpdateRecordArrayItem@2` → `CreateUpdateInfo@1` → one `ApplyChanges@2` for all entities. `@1` stays unchanged.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | `$` | Source RecordArray (inherited), e.g. `$.key.Attributes.States` |
| `updatesPath` | string | required | Array of changes; every item addresses one record |
| `matchAttributeName` | string | required | Record attribute to match (e.g. `ExternalId`) |
| `itemMatchValuePath` | string | required | JSONPath **relative to each change** to the value that selects the record |
| `attributeUpdates` | array | required | Each `{attributeName, value, valuePath}`; `valuePath` is **relative to each change** and wins over `value`; `value: =now()` = current UTC time |
| `targetPath` | string | required | Where to write the modified array |

Behavior: several changes for one record apply in input order (last wins per attribute); untouched records and the array order are kept; the source array is not modified; match is case-insensitive on the text of the value, first record wins on duplicate keys, PascalCase/camelCase keys are both found and updated in place; unmatched changes are skipped with **one** warning per run (count only); nothing is written to `targetPath` if no change matched, the updates are empty or a path is not an array.

```yaml
- type: UpdateRecordArrayItem@2
  path: $.key.Attributes.States
  updatesPath: $.full.key.items          # items of a GroupBy@1 group seen from the inner ForEach
  matchAttributeName: ExternalId
  itemMatchValuePath: $.pollUuid
  targetPath: $.updates._updatedStates
  attributeUpdates:
    - attributeName: CurrentValue
      valuePath: $.value
    - attributeName: LastUpdate
      value: =now()
```

Recipe "N updates of one entity in one batch": do **not** build one update per change and hand them all to one `ApplyChanges@2` — it merges updates of the same entity attribute by attribute and the later one wins, each update carries the whole array with the stale values of the other records, so all but the last change are lost. Group (`GroupBy@1`), apply all changes of an entity with `UpdateRecordArrayItem@2`, emit one update per entity. This does not protect against two **executions** (e.g. parallel `FromPipelineDataEvent@1` messages) changing the same entity between read and write — the later write wins and the other change is lost: the read-modify-write of a RecordArray is **unsafe under parallel executions**. For that case use `CreateUpdateInfo@1` `recordArrayItemUpdates` (atomic item update, no read), see above.

### SimulateEnergyMeasurements@1

Generate per-15-min-slot `EnergyMeasurement` Insert candidates (and their parent `ParentChild` association candidates) for a set of MeteringPoints over a time window, using BDEW H0/G0/L0 load-profile or PV-curve math. Output flows into `UpdateRtEntityIfNewer@1` (dedup) → `ApplyChanges@2` (RT write) → `SaveTimeRangeStreamDataInArchive@1` (archive write).

Key config: `startDate`, `numDays` (required); `energyMeasurementCkTypeId`, `timeRangeCkRecordId`, `amountCkRecordId`, `parentAssociationRoleId` (required); `amountUnit` (default 1), `dataQuality` (default 1); `entityUpdatesOutputPath`, `associationUpdatesOutputPath` (required); `meteringPoints` (≥1 entry of `{meteringPointRtId, meteringPointCkTypeId, profileKind ("Load:H0"/"Load:G0"/"Load:L0"/"PV"), profileParameter (daily kWh or peak kWp), obisCodes[]}`).

---

## Load Nodes

### ApplyChanges@1

Apply EntityUpdateInfo changes to MongoDB with conflict handling and deduplication.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | required | Source path for entity update infos |

```yaml
- type: ApplyChanges@1
  path: $._entityUpdates
```

### ApplyChanges@2

Apply both entity and association updates with transactional support.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `entityUpdatesPath` | string | optional | JSONPath to entity updates |
| `associationUpdatesPath` | string | optional | JSONPath to association updates |
| `targetTenant` | object | optional | Write into another tenant of the subtree (Parent, Sibling or Child; see *Cross-tenant settings*) |
| `targetTenants` | object | optional | One-way master-data sync into the child tenants (see *Cross-tenant settings*) |

```yaml
- type: ApplyChanges@2
  entityUpdatesPath: $.entityUpdates
  associationUpdatesPath: $.assocUpdates
```

### SaveStreamDataInArchive@1

Route the source entities into a single named CrateDB `CkArchive` (no auto fan-out — one archive per node). **Replaces the removed `SaveInTimeSeries@1`** (breaking YAML rename, same `@1` version, plus a new required `archiveRtId`).

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `archiveRtId` | string | **required** | RtId of the `CkArchive` that receives the data points. The archive must exist on the tenant and be in status **`Activated`** at runtime — otherwise the node throws `ArchiveNotActivatedException` |
| `path` | string | `$` | Source path for the entity update infos (inherited) |

```yaml
- type: SaveStreamDataInArchive@1
  path: $._entityUpdates
  archiveRtId: cc0000000000000000000aa1   # must be an Activated CkArchive
```

> Archives are managed via octo-cli (`ActivateArchive`, `DisableArchive`, `EnableStreamData`, etc.) — hand off to the `octo` skill. Attribute capture is type-agnostic: every column the archive declares becomes a queryable CrateDB column; there is no per-attribute "stream data" flag.

### SaveTimeRangeStreamDataInArchive@1

Write externally pre-aggregated time-range data points into a `TimeRangeArchive`. Each upstream entity must carry window boundaries (default top-level attributes `From`/`To`). Re-deliveries of the same `(from, to, rtId, ckTypeId)` upsert.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `archiveRtId` | string | **required** | RtId of the target `TimeRangeArchive` (must be Activated; raw/rollup archives are rejected) |
| `fromAttributePath` | string | `From` | Attribute carrying the inclusive UTC window start. Supports dot notation for record attributes (e.g. `TimeRange.From`) |
| `toAttributePath` | string | `To` | Attribute carrying the exclusive UTC window end |
| `path` | string | `$` | Source path (inherited) |

### UpdateRtEntityIfNewer@1

Filter a list of `EntityUpdateInfo` candidates by comparing each against the existing RT entity with the same `RtWellKnownName`. Strictly-newer candidates go to the RT-write path; older ones are kept (with the existing RtId) on the all-output path so a downstream archive write can still land the corrected slot. Implements the time-range-archive "keep the most recent on the RT entity, full series in the archive" semantics.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `inputPath` | string | **required** | JSONPath to the candidate `EntityUpdateInfo` list |
| `filteredOutputPath` | string | **required** | Where the RT-write list is written (Insert + strictly-newer Update) |
| `outputPathAll` | string | **required** | Where the complete list (including skipped, with existing RtId) is written for the archive write |
| `comparisonAttributePath` | string | **required** | Attribute holding the monotonic comparison value (typically a UTC DateTime). Supports dot notation for record attributes (e.g. `TimeRange.From`) |
| `candidateAssociationsInputPath` | string | optional | JSONPath to candidate parent `AssociationUpdateInfo` list (for filtering association inserts) |
| `filteredAssociationsOutputPath` | string | optional | Where the filtered association list is written (required when `candidateAssociationsInputPath` is set) |

### SendEMail@1

Send emails with Markdown-to-HTML conversion and optional attachments.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `serverConfiguration` | string | required | Global config key for SMTP settings |
| `cssConfiguration` | string | optional | Global config key for CSS styling |
| `subjectPath` | string | required | JSONPath to email subject |
| `toPath` | string | required | JSONPath to recipient addresses (array) |
| `ccPath` | string | optional | JSONPath to CC addresses |
| `ccAddresses` | array | optional | Static CC addresses |
| `bccPath` | string | optional | JSONPath to BCC addresses |
| `bccAddresses` | array | optional | Static BCC addresses |
| `attachmentRtIdPath` | string | optional | JSONPath to attachment RtId |
| `attachmentRtId` | string | optional | Static attachment RtId |
| `attachmentFileName` | string | optional | File name for attachment |
| `attachmentContentType` | string | `application/octet-stream` | MIME type |
| `path` | string | required | Source path for email body (Markdown) |

```yaml
- type: SendEMail@1
  serverConfiguration: sendgrid
  subjectPath: $.resultSubject
  path: $.resultBody
  toPath: $.recipients
```

### SftpUpload@1

Upload a file to a remote SFTP server. The file content is referenced by RtId from MongoDB large binary storage.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `serverConfiguration` | string | required | Global config key for SFTP server credentials |
| `remoteDirectory` | string | required | Target directory path on the SFTP server |
| `fileName` | string | optional | Static file name for the upload |
| `fileNamePath` | string | optional | JSONPath to file name |
| `fileRtId` | string | optional | Static RtId of binary file in MongoDB storage |
| `fileRtIdPath` | string | optional | JSONPath to binary file RtId |
| `path` | string | `$` | Source data path |

```yaml
- type: SftpUpload@1
  serverConfiguration: sftp-server
  remoteDirectory: /exports/reports
  fileNamePath: $.report.fileName
  fileRtIdPath: $.report.fileRtId
```

### PostgreSqlWrite@1

Upsert or delete rows of a table of an **external PostgreSQL database** by key. All rows of one execution are written in **one transaction**: a rejected row rolls the batch back, no row is written and the execution ends as Failed with the database error (SQLSTATE, condition name, constraint, row index; never a row value or the password). No retry. Implemented in the communication SDK package `Meshmakers.Octo.Sdk.PostgreSqlNodes` and registered by the Mesh Adapter.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `serverConfiguration` | string | required | Well-known name of a `System.Communication/PostgreSqlConfiguration` linked to the pipeline with `Uses` (`Host`, `Port`, `Database`, `Username`, `Password` (Secret), `TlsMode`) |
| `table` | string | required | `table` or `schema.table`; ASCII letters, digits, `_`, `$`; quoted, so case-sensitive |
| `operation` | enum | required | `Upsert` or `Delete`, no default |
| `path` | string | required | Rows: an array is one batch, an object is one row; an empty array is a no-op |
| `keyColumns` | list | required | Columns that identify a row; each must also be listed in `columns` |
| `columns` | list | required | `column` plus exactly one of `value` (constant) and `valuePath` (relative to the row); optional `dbType` (`Text`, `Boolean`, `Integer`, `BigInt`, `Numeric`, `DoublePrecision`, `Uuid`, `Date`, `Time`, `Timestamp`, `TimestampTz`, `Json`, `Jsonb`) casts the value |

```yaml
- type: PostgreSqlWrite@1            # upsert: needs a unique constraint on exactly the key columns
  path: $.customers
  serverConfiguration: crm-database
  table: sales.customer
  operation: Upsert
  keyColumns: [tenant, customer_no]
  columns:
    - column: tenant
      value: north
    - column: customer_no
      valuePath: $.number
    - column: name
      valuePath: $.name
    - column: revenue
      valuePath: $.revenue
      dbType: Numeric

- type: PostgreSqlWrite@1            # delete: uses only the key columns, the rest is ignored
  path: $.obsoleteCustomers
  serverConfiguration: crm-database
  table: sales.customer
  operation: Delete
  keyColumns: [tenant, customer_no]
  columns:
    - column: tenant
      value: north
    - column: customer_no
      valuePath: $.number
```

Rules and limits:

- A missing or null value is written as `NULL`; a key column without a value fails the node before it connects. A Secret attribute reads as a marker and is refused (`RevealSecret@1` first). When a batch holds a key twice, the last row wins.
- `TlsMode` is `VerifyFull` (0, certificate chain and host name verified), `Require` (1, encrypted, certificate **not** verified) or `Disable` (2); clear-text password authentication is served only with `VerifyFull`. `Port` unset or 0 means 5432. A changed configuration applies after the pipeline is deployed again.
- One unpooled connection per execution: write the rows as one array instead of running the node per element of a `ForEach@1`. The key is `dbType`, not `type` (the YAML deserializer reserves `type`).
- Honours dry run: the node checks its configuration and the rows, resolves the connection configuration, and connects and writes nothing (so a dry run does not prove the server is reachable).
- **No ownership check** (an upsert overwrites, a delete removes any row with that key), no full sync, no retry of a failed execution and no resume of a watch, changes of associations alone do not trigger `FromWatchRtEntity@1`.
- To mirror entities, watch with `FromWatchRtEntity@1` (`includeDeletes: true` with `Delete` in `updateTypes`), upsert on a change, and delete on both kinds of deletion: the default delete arrives as an update with `$.Document.RtState` `1` (key `$.Document.RtId`), an erase as `$.UpdateType` `8` with `$.Document` null and only `$.DocumentRtId`, so the table needs an `RtId` key column. Branch with `If@1` as in "Deletions in the source" above.

### GrafanaProvisionTenant@1

Provision a Grafana organization and OctoMesh datasource for the current tenant. Creates the org if it does not exist and configures the datasource.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `serverConfiguration` | string | required | Global config key for GrafanaConfiguration entity |
| `tenantIdPath` | string | optional | JSONPath to tenant ID (defaults to pipeline's tenant) |
| `targetPath` | string | required | Where to write the provisioning result |

```yaml
- type: GrafanaProvisionTenant@1
  serverConfiguration: grafana-main
  targetPath: $.grafanaResult
```

### GrafanaDeprovisionTenant@1

Deprovision (delete) a Grafana organization for the current tenant, removing all datasources and dashboards.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `serverConfiguration` | string | required | Global config key for GrafanaConfiguration entity |
| `tenantIdPath` | string | optional | JSONPath to tenant ID (defaults to pipeline's tenant) |
| `targetPath` | string | required | Where to write the deprovision result |

```yaml
- type: GrafanaDeprovisionTenant@1
  serverConfiguration: grafana-main
  targetPath: $.grafanaResult
```

### DeployPipeline@1

Deploy another pipeline **within the same DataFlow** to its assigned adapter, via the Communication Controller REST API. Cannot deploy itself; the target must be in the same DataFlow.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `pipelineRtId` | string | optional | Static RtId of the pipeline to deploy |
| `pipelineRtIdPath` | string | optional | JSONPath to the pipeline RtId |
| `serviceAccountConfigName` | string | `ServiceAccountConfig` | Well-known name of the `ServiceAccountConfiguration` entity used for OAuth2 auth |

### ToDiscord@1

Post a message, embed, and/or single file attachment to a Discord channel via the Bot API, using a `DiscordConfiguration` CK entity (bot token + optional guild id) resolved by name. Threads are channels — pass a thread snowflake as `channelId` to post into a thread. **Prerequisite:** a `System.Communication/DiscordConfiguration` entity (and `System.Files` loaded when sending attachments; `System.Reporting` works as fallback on a tenant that is not migrated yet). Most fields follow the `{Field}` + `{Field}Path` convention (the `*Path` variant reads from the data context).

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `serverConfiguration` | string | required | Global config key for the `DiscordConfiguration` entity |
| `channelId` / `channelIdPath` | string | optional | Discord channel (or thread) snowflake |
| `content` / `contentPath` | string | optional | Message content |
| `embedTitle` / `embedTitlePath` | string | optional | Embed title |
| `embedDescription` / `embedDescriptionPath` | string | optional | Embed description |
| `embedColor` (int) / `embedColorPath` | — | optional | Embed color (24-bit RGB int; path accepts `0xRRGGBB`/`#RRGGBB`/decimal) |
| `attachmentFileSystemItemRtId` / `…Path` | string | optional | RtId of a `System.Files/FileSystemItem` (fallback `System.Reporting/FileSystemItem`) to attach (the bound binary is posted — **not** a raw binary RtId) |
| `attachmentFilename` / `attachmentFilenamePath` | string | optional | Override the sent filename |
| `mentionPolicy` | enum | `None` | `None`/`Users`/`Roles`/`UsersAndRoles`/`All`/`Custom` — controls which mentions can ping |
| `allowedMentionsPath` | string | optional | Raw Discord `allowed_mentions` object (only when `mentionPolicy: Custom`) |
| `timeoutSeconds` | int | 30 | HTTP timeout |
| `targetPath` | string | required | Where to write the result |

**Attachment filename precedence:** `attachmentFilename` override → FileSystemItem `Name` attribute → FileSystemItem `Content.Filename`.

---

## Trigger Nodes

### FromHttpRequest@2

Trigger pipeline on HTTP requests. **Use `@2`; `FromHttpRequest@1` is deprecated** (same `method` and `path`, no security properties). Pipelines and examples that still use `@1` keep working; the DataContext paths below are the same for both versions.

**Authenticated by default.** Without `allowAnonymous` the adapter answers `401` without a valid bearer token of the tenant's identity service, `403` for a token of another tenant (client-credentials tokens included, unless the environment sets `ServiceTokenEnforcement=Warn`) and `403` when the caller holds none of `requiredRoles`. The caller's `Authorization` header never reaches the DataContext.

> **Warning:** `allowAnonymous: true` makes the route callable by anyone who knows the URL, without identity, tenant or role check, and **every `FromHttpRequest@1` route is public** the same way. Use a public route only on purpose (webhooks, public forms, one-time links for people without an account), return only what an anonymous caller may see, and verify the caller in the pipeline where possible (signature, secret in the link, `VerifyCaptcha@1`).

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `method` | enum | required | HTTP method (`GET`, `POST`, `PUT`, `DELETE`; `Get`/`Post`/... are accepted too) |
| `path` | string | required | URL path pattern |
| `allowAnonymous` | bool | false | Accept requests without a valid access token |
| `requiredRoles` | string[] | `[]` | Roles that grant access, any one is enough; empty = any caller with a valid token |

The response is the final data root minus the request envelope (`path`, `method`, `principal`, `headers`, `body`, `bodyEncoding`, `query`, `files`, `formData`, `contentType`, `contentLength`); shape it with `Project@1` and `clear: true`.

**DataContext placement:** The trigger populates the DataContext with these paths:

| Path | Content |
|------|---------|
| `$.body` | JSON request body (parsed object for JSON, string for text, base64 for binary) |
| `$.query` | Query parameters as object (e.g., `$.query.page`). Array values if same key appears multiple times |
| `$.files` | Array of uploaded files (multipart/form-data only). Each: `{fileName, contentType, length, data, encoding}` where `data` is base64 |
| `$.formData` | Form fields from multipart/form-data (e.g., `$.formData.fieldName`) |
| `$.path` | Request path (lowercase) |
| `$.method` | HTTP method (uppercase) |
| `$.contentType` | Request Content-Type header |
| `$.bodyEncoding` | `"base64"` (only present for binary content) |

```yaml
triggers:
  - type: FromHttpRequest@2
    path: /createBillingItems
    method: POST

# In transformations, access the request data:
# $.body.someField      — JSON body field
# $.query.page          — query parameter
# $.files[0].data       — first uploaded file (base64)
# $.formData.fieldName  — form field value
```

### FromWatchRtEntity@1

Trigger pipeline on real-time entity changes (MongoDB change streams).

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `updateTypes` | enum | required | Insert, Update, Delete, Replace (comma-separated for multiple) |
| `ckTypeId` | string | required | Entity type to watch |
| `rtId` | string | optional | Specific entity to watch |
| `beforeFieldFilters` | array | optional | Filters on state before change |
| `fieldFilters` | array | optional | Filters on state after change |
| `includeDeletes` | bool | false | Opt-in for delete events: only with `true` **and** `Delete` in `updateTypes` does a delete run the pipeline (`$.UpdateType` 8, `$.Document` null, id at `$.DocumentRtId`). Without pre-images on the collection the watch must name the collection root and no field filter, otherwise the trigger does not start |

The trigger places the changed entity into `$.Document` in the data context and its id at `$.DocumentRtId`.

```yaml
triggers:
  - type: FromWatchRtEntity@1
    updateTypes: Insert
    ckTypeId: Industry.Basic/Alarm
```

### FromExecutePipelineCommand@1

Trigger pipeline on manual execution command (via service API or UI). The pipeline must belong to a DataFlow. The adapter listens on a DataFlow-scoped message queue for execution requests.

> **Now an SDK node** (moved to `Sdk.Common`) — available on **all** adapters (Edge and Mesh), not Mesh-only. The DataFlow requirement still holds.

No additional properties.

```yaml
triggers:
  - type: FromExecutePipelineCommand@1
```

### FromSendNotification@1

Trigger pipeline when notification service sends a message.

No additional properties.

```yaml
triggers:
  - type: FromSendNotification@1
```

### FromPipelineTriggerEvent@1

Trigger pipeline on a cron schedule via a **PipelineTrigger** entity. The PipelineTrigger is a child of the pipeline's DataFlow and has a `CronExpression` attribute and a `Triggers` association linking to one or more target pipelines.

**How it works:** The Bot Service evaluates the cron expression and sends a `PipelineTriggerSchedule` message to a pipeline-specific RabbitMQ queue. The pipeline **must** include `FromPipelineTriggerEvent@1` as a trigger — this registers the adapter as a consumer on that queue. Without it, the scheduled message is sent but never consumed.

The cron expression is interpreted in the **server's local timezone** (`TimeZoneInfo.Local`, e.g. `Europe/Vienna`). Cron format: standard 5-field `minute hour dayOfMonth month dayOfWeek` (no year field; e.g. `0 * * * *` = top of every hour), scheduled via the MassTransit/Hangfire recurring scheduler.

No additional properties.

```yaml
triggers:
  - type: FromPipelineTriggerEvent@1
  - type: FromExecutePipelineCommand@1  # optional: also allow manual runs
```

### FromEmail@1

Trigger pipeline on incoming emails via IMAP polling.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `serverConfiguration` | string | required | Global config key for IMAP settings |
| `pollingIntervalSeconds` | int | 60 | Check interval |
| `onlyUnread` | bool | true | Only process unread emails |
| `markAsRead` | bool | true | Mark processed as read |
| `deleteAfterProcessing` | bool | false | Delete after processing |
| `senderFilter` | string | optional | Filter by sender (contains) |
| `subjectFilter` | string | optional | Filter by subject (contains) |

```yaml
triggers:
  - type: FromEmail@1
    serverConfiguration: imap-config
    pollingIntervalSeconds: 120
    onlyUnread: true
    senderFilter: notifications@example.com
```

### FromMicrosoftGraph@1

Poll Microsoft Teams channels for new messages via Microsoft Graph API.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `serverConfiguration` | string | required | Global config key for MicrosoftGraphConfiguration entity (OAuth2 settings) |
| `teamId` | string | required | Microsoft Teams team ID (GUID) |
| `channelId` | string | required | Microsoft Teams channel ID |
| `pollingIntervalSeconds` | int | 120 | How often to check for new messages |
| `senderFilter` | string | optional | Filter by sender display name (contains match) |

```yaml
triggers:
  - type: FromMicrosoftGraph@1
    serverConfiguration: ms-graph-config
    teamId: "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
    channelId: "19:xxxx@thread.tacv2"
    pollingIntervalSeconds: 60
```

---

## Domain-Specific Nodes

### SAP Nodes

**SapLogin@1** — Authenticate to SAP system.
- `sapConfiguration`: string (required) — Global config key for SAP credentials

**GetProductionOrderList@1** — Retrieve production order list.
- `productionPlant`: string — Plant code
- `orderNumberStart`: string — Starting order number
- `targetPath`: string — Where to store results

**GetProductionOrderDetails@1** — Retrieve detailed order info.
- `path`: string — Order number path
- `readHeader`: bool — Include header
- `readOperations`: bool — Include operations
- `targetPath`: string — Where to store details

### Zenon Nodes

Shipped by the **Zenon Adapter** (`octo-plug-zenon`), config records under `src/Octo.Edge.Adapter.Zenon.WindowsService/Nodes/`. The variable/AML nodes:

**FromZenonAml@1** (trigger) — Trigger on Zenon AML data.

**ReadZenonAmlMessages@1** — Read AML messages from Zenon.

**SetZenonVariables@1** — Write variable values to Zenon.
- `dataPointConfigurations`: array — each `{variablePath, valuePath, valueType}`

```yaml
- type: SetZenonVariables@1
  dataPointConfigurations:
    - variablePath: $.Tag.Attributes.Tag
      valuePath: $.Document.Attributes.PlannedQuantity
      valueType: Double
    - variablePath: $.TagArtNr.Attributes.Tag
      valuePath: $.Document.Attributes.ArticleNumber
      valueType: String
```

**Archive (historian) nodes.** Both inherit `SourceTargetPathNodeConfiguration` (`path`/`targetPath` + write modifiers):

**ReadZenonArchiveInfo@1** — List the archives available in the Zenon runtime; writes them to `targetPath`. No extra properties.

**ReadZenonArchiveData@1** — Query archived values for variables over a time window. Each literal property has an optional `*Path` JSONPath override read from the object at `path`.
- `archiveName` / `archiveNamePath` — archive to query (required, else node errors)
- `variableNames` (string[]) / `variableNamesPath` — variables to read (required)
- `startTimeOffset` (default `-1h`) / `startTimeOffsetPath`, `endTimeOffset` (default `now`) / `endTimeOffsetPath` — offsets like `-30m`, `-7d`, or `now`
- `raster` (int) / `rasterPath` — aggregation raster

**Editor dynamic-property nodes.** Operate on the Zenon Editor via `IZenonEditorApi`. All inherit `SourceTargetPathNodeConfiguration`; the inputs below are JSONPaths into the object at `path` (defaults are relative keys, not `$`-rooted):

**ListZenonProjects@1** — List Editor projects to `targetPath`. No extra properties.

**GetZenonDynamicProperties@1** — List the child dynamic-property nodes under a path.
- `projectIdOrNamePath` (default `projectIdOrName`), `pathPath` (default `path`)

**GetZenonDynamicProperty@1** — Read a single dynamic-property value (and optional parameter).
- `projectIdOrNamePath` (default `projectIdOrName`), `pathPath` (default `path`), `targetParameterPath` (default `$.parameter`)

**SetZenonDynamicProperty@1** — Write a dynamic-property value (with type coercion). **Mutating.**
- `projectIdOrNamePath` (default `projectIdOrName`), `pathPath` (default `path`), `typePath` (default `type`), `valuePath` (default `value`)

### Modbus Nodes

Shipped by the **Modbus Adapter** (`octo-plug-modbus`), node classes under `src/Communication.Plugs.Modbus/Nodes/`,
configuration records under `src/Communication.Plugs.Modbus/Configuration/` (`V2/` for @2). Full reference:
octo-documentation `technologyGuide/communication/dataFlows/nodes/extract/readModbusRegister_2.md`.

**ReadModbusRegister@1** — legacy: `serverConfigurations` (each `server`, `timeStampPath`, `mappings` of
`register`/`valueType`/`registerType`). Kept unchanged; new pipelines use @2.

**ReadModbusRegister@2** — reads holding/input registers from Modbus TCP devices and writes decoded, scaled values
to `<device targetPath>.<point name>` (time of the read to `timeStampPath`, default `$.timestamp`).
- Node: `devices` (required), `continueOnDeviceError` (default `false`: the first unreadable device fails the run;
  `true`: other devices are still read and a status list goes to `deviceStatusPath`, default `$.modbusDeviceStatus`,
  entries `name`, `host`, `port`, `unitId`, `status` `ok`/`error`, `error`)
- Device: `host` (required), `name`, `port` (502), `unitId` (1), `profile` + `profilePoints` (subset) and/or inline
  `points` (an inline point with a profile point's name replaces it), `addressBase` (`1` for 1-based manual addresses
  like 40001), `addressOffset` (added to every address, e.g. `174` for SolarEdge meter 2), `targetPath` (`$`),
  `maxBlockSize` (125), `maxGap` (0), `timeoutMs` (3000, also covers connecting and `connectDelayMs`), `retries` (1),
  `connectDelayMs` (0), `wordOrder`/`byteOrder` (`big`), `notImplemented`/`notImplementedValues`, `documentMode`,
  `targetValueWriteMode`
- Point: `name`, `address` (required, decimal or `0x…`), `registerType` (`holding` | `input`), `dataType` (`u16`
  default, `i16`, `u32`, `i32`, `u64`, `i64`, `f32`, `f64`, `string` + `length`, SunSpec `acc32`, `acc64`, `sunssf`),
  `wordOrder`, `byteOrder`, `scale`/`offset` or `scaleFactorRegister` (SunSpec exponent, read in the same run),
  `unit`, `notImplemented` (`sunspec` | `none`), `notImplementedValues`
- Shipped profiles: `huawei-sun2000`, `solaredge-inverter` (port 1502), `solaredge-meter`, `solaredge-battery`
  (`huawei-sun2000` and `solaredge-battery` carry unverified assumptions). Own profiles: YAML files in the directory
  of `OCTO_MODBUS__PROFILEDIRECTORY`, in Helm via the chart value `modbusProfiles` (ConfigMap).
- One TCP connection per host and port, shared by every unit ID, device entry and run (single-connection devices
  such as a SolarEdge inverter serving inverter, meter and battery). Configuration errors are reported before any
  device is contacted; read errors name device, register range and cause (timeout, connection refused, Modbus
  exception code). "Not implemented" values, NaN and infinity become `null` with a warning.

```yaml
- type: ReadModbusRegister@2
  continueOnDeviceError: true
  devices:
    - name: huawei
      host: 192.168.10.20
      profile: huawei-sun2000
      profilePoints: [activePower, totalYield]
      targetPath: $.huawei
    - name: heat-meter
      host: 192.168.10.40
      unitId: 7
      targetPath: $.heat
      points:
        - { name: flowTemperature, registerType: input, address: 0x0010, dataType: f32, wordOrder: little }
        - { name: energy, registerType: input, address: 0x0020, dataType: u32, scale: 0.001 }
```

### EDA Energy Nodes (external adapter — not in this monorepo, cannot be verified locally)

> **`EdaParseMessage@1`, `EdaStartProcess@1`, `ExtractProcesses@1`, `AggregateConsumptionRecord@1`, `FilterEnergyData@1`, `SearchExistingEnergyQuantities@1` ship in a separate EDA adapter repo (`octo-adapter-eda`) that is NOT checked out in this monorepo.** Their property names and behavior cannot be confirmed against source here. The shape below is from pipeline-examples.md usage only — verify against the EDA adapter's `pipeline-schema.json` or source before relying on it.

- `EdaParseMessage@1` — parse EDA messages; observed properties `messageRtIdPath`, `messageTypePath`, `processRtIdPath`, `rawMessagePath`, `targetPath`.
- `EdaStartProcess@1`, `ExtractProcesses@1`, `AggregateConsumptionRecord@1`, `FilterEnergyData@1`, `SearchExistingEnergyQuantities@1` — EDA process orchestration and energy-data filtering (properties unverified).

### Microsoft Teams Nodes

**FromMicrosoftGraph@1** (trigger) — Poll Teams channels for new messages via Graph API. See Trigger Nodes section above.

**ReplyToTeamsChannel@1** — Send message card to Teams via Incoming Webhook. See Transform Nodes section above.

### Grafana Nodes

**GrafanaProvisionTenant@1** — Provision Grafana org and datasource for tenant. See Load Nodes section above.

**GrafanaDeprovisionTenant@1** — Deprovision Grafana org for tenant. See Load Nodes section above.

### Notification Nodes

**SendEMail@1** — See Load Nodes section above.
