# SDK Node Reference

All nodes from `octo-sdk`. Use `NodeName@Version` syntax in YAML (e.g., `ForEach@1`).

## Control Flow

### ForEach@1

Iterate over array elements, execute child transformations per item.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `iterationPath` | string | required | JSONPath to array to iterate |
| `keyPath` | string | `$.key` | Where current item is stored |
| `fullDocumentPath` | string | `$.full` | Where full original document is preserved |
| `mergePath` | string | `$.key` | Path to collect iteration result from |
| `targetPath` | string | `$` | Where to write collected results |
| `maxDegreeOfParallelism` | int | 0 | 0=CPU count, -1=unlimited, >0=explicit limit |
| `path` | string | `$` | Source path |
| `targetValueWriteMode` | enum | Overwrite | Overwrite/Append/Prepend/Merge |
| `targetValueKind` | enum | Simple | Simple/Array |
| `documentMode` | enum | Extend | Extend/Replace |
| `transformations` | array | required | Child nodes to execute per item |

```yaml
- type: ForEach@1
  iterationPath: $.Items
  targetPath: $.Results
  fullDocumentPath: $.full
  keyPath: $.key
  mergePath: $.key
  maxDegreeOfParallelism: 4
  transformations:
    - type: SetPrimitiveValue@1
      valuePath: $.key.Name
      targetPath: $.key.processed
```

### For@1

Execute child nodes a specified number of times. Produces an array of outputs, one per iteration.

> **Context model:** For@1 **deep-clones the parent context** for each iteration. Unlike ForEach@1, it does NOT create `$.full`/`$.key` child paths. Inside For@1 child nodes, access data directly (e.g., `$.body.count`, NOT `$.full.body.count`).

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `count` | uint | optional | Static number of iterations. Used when `countPath` is not set |
| `countPath` | string | optional | JSONPath to dynamically resolve iteration count from data context. Takes precedence over `count` |
| `indexTargetPath` | string | optional | Path to store current 0-based index in each iteration's context |
| `path` | string | `$` | Source path |
| `targetPath` | string | `$` | Where to write results |
| `maxDegreeOfParallelism` | int | 0 | Parallelism control (0=CPU count, -1=unlimited, >0=explicit) |
| `transformations` | array | required | Child nodes per iteration |

> Either `count` or `countPath` should be provided. When both are set, `countPath` takes precedence. `countPath` must resolve to a non-negative integer; null or negative values cause a runtime error.

```yaml
# Static count: run 4 times
- type: For@1
  count: 4
  targetPath: $.customers
  transformations:
    - type: Simulation@1
      simulations:
        - targetPath: $.customer.firstName
          simulatorKey: Person.FirstName
        - targetPath: $.customer.lastName
          simulatorKey: Person.LastName

# Dynamic count: read iteration count from HTTP request body
- type: For@1
  countPath: $.body.count
  indexTargetPath: $.index
  targetPath: $.results
  transformations:
    - type: FormatString@1
      format: "Item-{$.index}"
      targetPath: $.name
```

### If@1

Conditional execution — run child nodes only when condition is true.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | required | Path to value to compare |
| `operator` | enum | Equal | Equal, NotEqual, Contains, LessThan, LessEqualsThan, GreaterThan, GreaterEqualsThan, StartsWith, EndsWith, RegexMatch |
| `value` | object | optional | Static comparison value |
| `valuePath` | string | optional | Dynamic comparison value path |
| `valueType` | enum | optional | Type for comparison (String, Int, Double, Boolean, DateTime) |
| `transformations` | array | required | Child nodes to execute if true |

```yaml
- type: If@1
  path: $.key.Status
  operator: Contains
  value: REL
  valueType: String
  transformations:
    - type: PrintDebug@1
```

### Switch@1

Multi-branch conditional — match value against cases.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | required | Path to value to switch on |
| `cases` | array | required | Array of case objects |
| `default` | array | optional | Transformations if no case matches |
| `valueType` | enum | String | Type for comparison |

Each case has `value` (single or array of values) and `transformations`.

```yaml
- type: Switch@1
  path: $.key.Type
  valueType: Int
  cases:
    - value: 1
      transformations:
        - type: SetPrimitiveValue@1
          value: "TypeA"
          targetPath: $.key.label
    - value: [2, 3]
      transformations:
        - type: SetPrimitiveValue@1
          value: "TypeBC"
          targetPath: $.key.label
  default:
    - type: SetPrimitiveValue@1
      value: "Unknown"
      targetPath: $.key.label
```

### SelectByPath@1

Select and transform multiple paths with independent configurations.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `selectPath` | array | required | Array of path property configurations |

Each entry: `path`, `targetPath`, `targetValueWriteMode`, `targetValueKind`, `documentMode`, `transformations`.

```yaml
- type: SelectByPath@1
  selectPath:
    - path: $.source1
      targetPath: $.output1
      targetValueWriteMode: Overwrite
    - path: $.source2
      targetPath: $.output2
```

### Group@1

A purely structural, no-op container for grouping nodes in the graphical editor (like a named region). It has **NO effect on the pipeline data or execution** — running nodes inside a Group is identical to listing them inline (children run in order on the same data context, no re-clone, no reallocation; enclosing ForEach `$.full` aliases stay visible). Nestable. The schema emits an `x-nodeKind: group` extension so the editor can collapse it.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `transformations` | array | required | Grouped child nodes, executed in order on the same context |
| `name` | string | optional | Display label shown in the editor |

```yaml
- type: Group@1
  name: "Compute totals"
  transformations:
    - type: Math@1
      # ...
    - type: SumAggregation@1
      # ...
```

### Fail@1

Ends the **whole** pipeline execution as failed on purpose with the author's message: status `Failed`, failure kind `Failed`, the message as error message. An expected outcome, not a crash — use it instead of exception workarounds (invalid script, failing HTTP call) when a business condition is not met. No node after it runs.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `message` | string | — | The message of the failed execution. Exactly one of `message` / `messagePath` |
| `messagePath` | string (JSONPath) | — | Message from the data context: a string as it is, any other value as compact JSON; no value → `No message found at path '<messagePath>'` (still fails) |
| `code` | string | optional | Put in front of the message |
| `conditionPath` | string (JSONPath) | optional | Fail only when the value is boolean `true`; `false`, `null` or missing → the next node runs with the data unchanged; any other type → ordinary error naming node path and condition path |

- **Message format (fixed):** `<code>: <message>` with `code`, `<message>` without (a blank `code` counts as none). No CK attribute for the code.
- **Secrets:** values registered as secret in the run (e.g. `RevealSecret@1`) are masked as `***` in message and code, also inside an object/array from `messagePath`.
- **Strict schema:** at deploy, only when the controller validates pipeline schemas (`EnablePipelineSchemaValidation`, default off), both, neither, a blank value or an unknown property is rejected and the finding names the node path (e.g. `/transformations/2`). Without it the definition deploys: at run time both or neither fail the node (a blank value counts as not set), an unknown property fails when the adapter loads the pipeline, and a blank `code` is ignored.
- **Loops:** inside `ForEach@1` it ends the whole run, also with `continueOnError: true` (never collected into `errorsPath`); the same through `If@1`, `Switch@1`, `For@1`, `Group@1`.
- **OutputData:** a value stored before by `SetPipelineExecutionResult@1` is still reported on the failed execution, also for a leased run on a pool member (the lease release carries it and the controller stores it).
- **Buffer:** inside `BufferData@1` it ends the scheduled flush (no execution record); the chunk stays unsent and goes out with the next flush, the other chunks are still sent in the same flush (a `Fail@1` that repeats on one chunk holds back only that chunk).
- **Availability:** needs an adapter built with an octo-communication-sdk that has `Fail@1` (AB#9941); an older adapter refuses the node type when it loads the pipeline.
- **HTTP trigger:** answers HTTP 500 with the message in `errorMessage`.
- **Logging:** one warning line with node path and message, no error, no stack trace.

```yaml
- type: SetPipelineExecutionResult@1
  path: $.summary
- type: Fail@1
  conditionPath: $.summary.hasErrors
  code: GAP_SEND_FAILED
  message: no gap requests sent
- type: ApplyChanges@2          # skipped when the run failed
  entityUpdatesPath: $.updates
```

---

## Extract Nodes

### SetPrimitiveValue@1

Inject a primitive value (static or dynamic) into the data context.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `targetPath` | string | required | Where to set value |
| `value` | object | optional | Static value |
| `valuePath` | string | optional | JSONPath to dynamic value (takes precedence) |
| `valueType` | enum | optional | Target type: String, Int, Int64, Double, Boolean, DateTime, TimeSpan, Binary, StringArray, IntArray |
| `documentMode` | enum | Extend | Extend/Replace |
| `targetValueKind` | enum | Simple | Simple/Array |
| `targetValueWriteMode` | enum | Overwrite | Overwrite/Append/Prepend/Merge |

```yaml
- type: SetPrimitiveValue@1
  value: 42
  valueType: Int
  targetPath: $.count

- type: SetPrimitiveValue@1
  valuePath: $.source.Name
  targetPath: $.target.Name
  valueType: String
```

### SetArrayOfPrimitiveValues@1

Inject an array of primitive values.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `targetPath` | string | required | Where to set array |
| `values` | array | required | Array of values |
| `documentMode` | enum | Extend | Extend/Replace |
| `targetValueKind` | enum | Simple | Simple/Array |
| `targetValueWriteMode` | enum | Overwrite | Overwrite/Append/Prepend/Merge |

```yaml
- type: SetArrayOfPrimitiveValues@1
  values: ["a@example.com", "b@example.com"]
  targetPath: $.recipients
```

### WriteJson@1

Inject raw JSON from a string.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `targetPath` | string | required | Where to set JSON |
| `jsonString` | string | required | JSON string to parse and inject |
| `documentMode` | enum | Extend | Extend/Replace |
| `targetValueKind` | enum | Simple | Simple/Array |
| `targetValueWriteMode` | enum | Overwrite | Overwrite/Append/Prepend/Merge |

```yaml
- type: WriteJson@1
  jsonString: '{"key": "value", "count": 5}'
  targetPath: $.config
```

### GetPipelineConfigByWellKnownName@1

Load a pipeline configuration (raw JSON) from the GlobalConfiguration by well-known name. SDK node — available on **all** adapters (not Mesh-specific). The config must be reachable via the pipeline's `Uses` association; otherwise the node throws.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `wellKnownName` | string | optional | Static well-known name |
| `wellKnownNamePath` | string | optional | JSONPath to the name (either `wellKnownName` or `wellKnownNamePath` must be set) |
| `targetPath` | string | required | Where to store the JSON config |
| `documentMode` | enum | Extend | Extend/Replace |
| `targetValueKind` | enum | Simple | Simple/Array |
| `targetValueWriteMode` | enum | Overwrite | Overwrite/Append/Prepend/Merge |

```yaml
- type: GetPipelineConfigByWellKnownName@1
  wellKnownName: EnergyCommunityConfiguration
  targetPath: $.config
```

### Distinct@1

Remove duplicate objects by a unique property value. SDK node (moved from MeshAdapter to `Sdk.Common`) — available on **all** adapters.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `distinctValuePath` | string | required | JSONPath to the unique value |
| `path` | string | `$` | Source array path (inherited) |
| `targetPath` | string | required | Where to write the distinct array |

### GroupBy@1

Group the items of an array by a key (SDK node — available on **all** adapters). Not the editor-only `Group@1`, which has no runtime effect; not `Distinct@1`, which drops all but the first item per key.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | `$` | Source array path (inherited) |
| `keyPath` | string | optional | JSONPath relative to each item; must resolve to a simple value (string, number, boolean). Without it the array must hold scalars and each value is its own key |
| `targetPath` | string | required | Where to write the groups |

Result: `[ { "key": <key>, "items": [ ... ] }, ... ]` — groups in order of the key's first occurrence, items in their original order. Keys are compared by value: strings ordinal and case-sensitive (date-like strings are not parsed), `1` equals `1.0`, `"1"` differs from `1`. Items without a simple value at `keyPath` (missing, `null`, object/array, non-object items) are skipped and counted in **one** warning per run. Non-array or empty source: nothing is written, the pipeline continues. Items are deep-copied; the source array stays unchanged.

```yaml
- type: GroupBy@1
  path: $.states
  keyPath: $.controlUuid
  targetPath: $.stateGroups
- type: ForEach@1          # one iteration per entity: $.key.key, $.key.items
  iterationPath: $.stateGroups
```

### Sort@1

Order the items of an array by one or more keys (SDK node — available on **all** adapters). Stable: items with equal keys keep their input order.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | `$` | Source array path (inherited) |
| `targetPath` | string | `$` | Where to write the sorted array; same as `path` = sort in place |
| `keys` | array | required | At least one `{ keyPath, direction }`; a later key orders items whose earlier keys are equal |
| `keys[].keyPath` | string | required | JSONPath relative to the item, non-empty; `$` = the item itself (array of simple values) |
| `keys[].direction` | enum | `Ascending` | `Ascending` or `Descending` |

Comparison: numbers numerically (`1` equals `1.0`), strings ordinal (case-sensitive, culture-independent: `"B"` before `"a"`), strings that are ISO 8601 date-times or dates (`2024-01-01T10:00:00+02:00`, `2024-01-01`) chronologically as instants (no offset = UTC), `false` before `true`; objects and arrays are not compared by content (equal, input order kept). Mixed types are grouped: ascending numbers, strings, objects, arrays, booleans, date-times; a descending key reverses that type order. **Null and missing keys come last in both directions** and never fail the node. Empty array → empty array; missing or `null` `path` → nothing written, pipeline continues (as `Distinct@1`/`GroupBy@1`); any other non-array value → node fails, error names the node path. Strict schema: unknown properties, missing/empty `keys`, empty `keyPath` or an unknown `direction` are rejected at deploy with the node path only when the controller's `EnablePipelineSchemaValidation` is on (default off); otherwise the pipeline deploys and missing `keys` or an empty `keyPath` fail the node at runtime, naming the node path.

### Take@1

Keep `count` items after skipping `skip` items, in input order (SDK node — available on **all** adapters). "Top N" after `Sort@1`, or paging; JSONPath has no slices.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | `$` | Source array path (inherited) |
| `targetPath` | string | `$` | Where to write the kept items |
| `count` | int | — | Items to keep; `count` or `countPath` is required |
| `countPath` | string | — | JSONPath to the count in the data context; takes precedence over `count` |
| `skip` | int | `0` | Items to skip first |
| `skipPath` | string | — | JSONPath to the skip in the data context; takes precedence over `skip` |

Static `count` ≤ 0 → empty array; `count` beyond the list → whole remaining list; static `skip` ≤ 0 skips nothing; `skip` beyond the length → empty array. The value at `countPath`/`skipPath` must be a non-negative integer (`2.0` = 2): missing, `null`, negative, fractional, above 2^31-1 or non-number fails the node naming node and path (no clamp to 0; `For@1` also fails on a negative `countPath`), checked even when the array is missing. Missing/`null`/non-array input: same rule as `Sort@1`. Strict schema: neither `count` nor `countPath`, or an unknown property, is rejected at deploy with the node path only when `EnablePipelineSchemaValidation` is on (default off); otherwise neither `count` nor `countPath` fails the node at runtime, naming the node path.

```yaml
- type: Sort@1             # top 3 by value
  path: $.readings
  targetPath: $.ranked
  keys:
    - keyPath: $.value
      direction: Descending
- type: Take@1
  path: $.ranked
  targetPath: $.top3
  count: 3                 # or countPath: $.limit, skipPath: $.offset for paging
```

### Count@1

Write the number of items of an array to `targetPath` as an integer (SDK node — available on **all** adapters). No filter: filter the list first, then count it.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | `$` | Source array path (inherited) |
| `targetPath` | string | required | Where to write the count; a JSON number without fraction (`7`, not `7.0`) |

The configured `path` holds an empty array, no value or `null` → `0` is written (unlike `Sort@1`/`Take@1`, the target is always set). An omitted `path` is not a missing value: it defaults to `$`, so an object root fails and an array root is counted. An object or a primitive at `path` fails the node, error names the node path — it is never counted as 1.

Strict schema: a missing, empty or blank `targetPath`, or an unknown property, is rejected at deploy with the node path, but only when `EnablePipelineSchemaValidation` is on (default off). Without it the pipeline deploys, and a missing, empty or blank `targetPath` fails the node at runtime with a `PipelineConfigurationException` naming the node path — it never falls back to `$`. An explicit `targetPath: $` replaces the whole data context with the number.

Write settings: the defaults (`Overwrite`, `Simple`, `Extend`) write the plain number; `targetValueKind: Array` writes `[7]`; `Append`/`Prepend` add the count to the array at `targetPath` (a new one-item array where there is no value, a failure on a non-array).

Top N with count, no `ExecuteCSharp@1`:

```yaml
- type: Sort@1             # highest value first
  path: $.items
  targetPath: $.ranked
  keys:
    - keyPath: $.value
      direction: Descending
- type: Take@1             # keep the top 50
  path: $.ranked
  targetPath: $.top
  count: 50
- type: Count@1            # 50, or fewer when the list is shorter
  path: $.top
  targetPath: $.topCount
```

---

## Trigger Nodes

### FromPipelineDataEvent@1

Receive data from another pipeline within the same DataFlow. The pipeline automatically binds to the DataFlow's shared topic exchange using its own RtId as routing key. Pairs with `ToPipelineDataEvent@1` on the sending pipeline. Works across different adapter instances.

No additional configuration properties. The node consumes **both** the fire-and-forget exchange **and** the command address used by `ToPipelineDataEvent@1`'s await-result mode — so the same receiver handles both calling styles. In await-result mode the pipeline's result is serialized and returned to the caller automatically.

```yaml
triggers:
  - type: FromPipelineDataEvent@1
```

### FromPolling@1

Poll at regular intervals.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `interval` | TimeSpan | required | Polling interval (e.g., `00:01:00`) |
| `input` | object | optional | Static input data passed on each poll |

```yaml
triggers:
  - type: FromPolling@1
    interval: 00:05:00
```

---

## Load Nodes

### ToPipelineDataEvent@1

Send data to another pipeline within the same DataFlow. Routes via the DataFlow's shared topic exchange using the target pipeline's runtime ID. Pairs with `FromPipelineDataEvent@1` on the receiving pipeline.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | `$` | Source data path |
| `targetPath` | string | `$` | Where to place data in the receiver's DataContext |
| `targetPipelineRtId` | string | required | RtId of the target pipeline (must be in the same DataFlow; empty value throws) |
| `awaitResult` | bool | false | When true, send a command and **block until the target pipeline completes**, then place its result at `resultTargetPath` (synchronous request/response over RabbitMQ). When false (default), fire-and-forget pub/sub |
| `timeoutSeconds` | int? | optional | Timeout for the await-result call (only used when `awaitResult: true`) |
| `resultTargetPath` | string | `$.pipelineResult` | Where the target pipeline's result is written (only used when `awaitResult: true`) |

```yaml
# Fire-and-forget (default)
- type: ToPipelineDataEvent@1
  path: $.sensor
  targetPath: $.input
  targetPipelineRtId: aa0000000000000000000003

# Await-result (synchronous request/response)
- type: ToPipelineDataEvent@1
  path: $.request
  targetPath: $.input
  targetPipelineRtId: aa0000000000000000000003
  awaitResult: true
  timeoutSeconds: 30
  resultTargetPath: $.pipelineResult
```

### ToWebhook@1

Send data to an HTTP endpoint via POST.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | required | Data to send |
| `uri` | string | required | Target HTTP endpoint URI |
| `apiKey` | string | optional | Value for `XApiKey` header |
| `timeoutSeconds` | int | 30 | HTTP timeout |

```yaml
- type: ToWebhook@1
  path: $.results
  uri: https://api.example.com/webhook
  apiKey: my-secret-key
  timeoutSeconds: 60
```

### SetPipelineExecutionResult@1

Capture the data-context value at `path` and store it as the pipeline's **OutputData** on the `PipelineExecution` entity (read later via `GetLatestPipelineExecution`). **This is the only way OutputData is persisted** — without this node, nothing is stored (by design, to avoid persisting large results from high-frequency pipelines). This is the common explanation for "why is OutputData empty?".

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | required | Source path whose value becomes OutputData (inherited from `PathNodeConfiguration`) |
| `maxLength` | int | 1048576 | Max serialized length in characters; the result is truncated (with a warning) if it exceeds this |

```yaml
- type: SetPipelineExecutionResult@1
  path: $.result
  # maxLength: 1048576
```

---

## Transform Nodes

### Concat@1

Concatenate string parts (static values and dynamic paths).

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | required | Path to objects to process |
| `parts` | array | required | Array of `{value, valuePath}` objects |
| `concatSubPath` | string | required | Sub-path to store result on each object |

```yaml
- type: Concat@1
  path: $.orders[*]
  concatSubPath: $.compositeKey
  parts:
    - valuePath: $.OrderNumber
    - value: "_"
    - valuePath: $.ItemNumber
```

### FormatString@1

Format string with JSONPath placeholders.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `format` | string | required | Format string with `{$.jsonpath}` placeholders |
| `nullValue` | string | `NULL` | Replacement for null values |
| `targetPath` | string | required | Where to store result |
| `documentMode` | enum | Extend | Extend/Replace |
| `targetValueKind` | enum | Simple | Simple/Array |
| `targetValueWriteMode` | enum | Overwrite | Overwrite/Append/Prepend/Merge |

```yaml
- type: FormatString@1
  format: "Order {$.key.OrderNumber} has {$.key.ItemCount} items"
  targetPath: $.key.summary
```
To log such a text, pass `targetPath` to `messagePath` of `Logger@1` (pattern under Logger@1 below).


### TransformString@1

String manipulation operations.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | required | Source objects path |
| `sourcePath` | string | required | Relative path to string value |
| `targetPath` | string | required | Where to store result |
| `operation` | enum | required | Trim, TrimStart, TrimEnd, ToUpper, ToLower, SubstringFromStart, SubstringFromEnd, Substring |
| `startIndex` | int | 0 | Start index for Substring |
| `length` | int | optional | Length for Substring |

```yaml
- type: TransformString@1
  path: $.items[*]
  sourcePath: $.Name
  targetPath: $.NameUpper
  operation: ToUpper
```

### Hash@1

Compute cryptographic hash.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | required | Source objects path |
| `sourcePath` | string | required | Relative path to value |
| `targetPath` | string | required | Where to store hex hash |
| `algorithm` | enum | required | Md5, Sha1, Sha256, Sha384, Sha512 |
| `inputFormat` | enum | String | String (UTF-8) or Base64 |

```yaml
- type: Hash@1
  path: $.items[*]
  sourcePath: $.Content
  targetPath: $.ContentHash
  algorithm: Sha256
```

### Base64Encode@1 / Base64Decode@1

Encode/decode Base64.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | required | Source objects path |
| `sourcePath` | string | required | Relative path to value |
| `targetPath` | string | required | Where to store result |

```yaml
- type: Base64Encode@1
  path: $.items[*]
  sourcePath: $.RawData
  targetPath: $.EncodedData
```

### Gzip@1 / Gunzip@1

SDK — all adapters. Compress a value with gzip (RFC 1952) and restore it byte-exact. Bytes are **base64 strings** in the data context (the data context has no binary type; same convention as `Hash@1` `inputFormat: Base64`). Never write an `ExecuteCSharp@1` for compression.

`Gzip@1`:

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `valuePath` / `value` | string | exactly one required | Value to compress (path) or a static string |
| `targetPath` | string | required | Where to store the compressed bytes (base64 string); not the root `$` |
| `inputType` | enum | String | `String` (text, encoded with `encoding`; a non-string JSON value is compressed as compact JSON) or `Bytes` (value is a base64 string) |
| `encoding` | enum | Utf8 | Utf8, Utf16, Utf16BigEndian, Utf32, Ascii, Latin1 (no BOM; a character the encoding cannot represent fails the node) |
| `compressionLevel` | enum | Optimal | Optimal, Fastest, SmallestSize |

`Gunzip@1`:

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `valuePath` / `value` | string | exactly one required | Compressed value (base64 string) |
| `targetPath` | string | required | Where to store the restored text or bytes; not the root `$` |
| `outputType` | enum | String | `String` (decoded with `encoding`; invalid bytes fail the node) or `Bytes` (base64 string) |
| `encoding` | enum | Utf8 | as above |
| `maxOutputBytes` | integer | 67108864 (64 MiB) | Fails above this decompressed size (decompression-bomb guard), 1 to 536870912 |

Reads output of any gzip tool, also concatenated members; truncated or corrupt data and a wrong checksum fail the node. Errors are `[<node path>]: <code>: <node> <message>` with codes `COMPRESSION_INVALID_CONFIGURATION`, `COMPRESSION_VALUE_NOT_SET` (missing or null value, never a silent null), `COMPRESSION_INVALID_INPUT`, `COMPRESSION_INVALID_GZIP_DATA`, `COMPRESSION_OUTPUT_TOO_LARGE`, `COMPRESSION_INVALID_TEXT`. The schema is strict and requires exactly one of `value`/`valuePath` and a `targetPath` other than `$`; unknown properties are always rejected at deployment, the rest only when the controller has `EnablePipelineSchemaValidation` on (otherwise the node fails with `COMPRESSION_INVALID_CONFIGURATION` at run time). Do not compress revealed secrets: the output is reversible and not masked.

Verify before store (standard nodes only):

```yaml
- type: Gzip@1
  valuePath: $.xml
  targetPath: $.xmlGz
- type: Gunzip@1
  valuePath: $.xmlGz
  targetPath: $.xmlCheck
- type: If@1
  path: $.xmlCheck
  operator: NotEquals
  valuePath: $.xml
  transformations:
    - type: Fail@1
      code: COMPRESSION_VERIFY_FAILED
      message: Compressed payload does not restore to the original
# then store $.xmlGz (CreateUpdateInfo@1 + ApplyChanges@1)
```

### ConvertDataType@1

Convert value to different type.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | required | Source value path |
| `targetPath` | string | required | Where to store converted value |
| `valueType` | enum | required | String, Int, Int64, Double, Boolean |

```yaml
- type: ConvertDataType@1
  path: $.stringValue
  targetPath: $.intValue
  valueType: Int
```

### DateTime@1

Date/time operations on one value. Source: `octo-communication-sdk/src/Sdk.Pipeline/EtlDataPipeline/Nodes/Transforms/DateTimeNode.cs`.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `operation` | enum | required | See the table below |
| `path` | string | required (except `Now`) | Source date/time value path |
| `targetPath` | string | required | Where to store the result |
| `value` | any | optional | Static operand: a number for `Add*`, a .NET format string for `Format`, an IANA zone id for `ConvertToTimeZone` / `ConvertFromTimeZone` |
| `valuePath` | string | optional | Dynamic operand path; takes precedence over `value`. `DaysBetween` and `CombineDateTime` require it (the second date/time) |

| Operation | Result |
|-----------|--------|
| `Now` | Current UTC instant |
| `StartOfDay`, `ExtractDate` | The value truncated to 00:00 (same Kind) |
| `StartOfMonth` | First day of the value's month at 00:00, **same Kind as the source**, no zone conversion (`2026-12-31T23:59` → `2026-12-01T00:00`) |
| `AddDays`, `AddHours`, `AddMinutes`, `AddSeconds` | The value plus a (negative allowed) number |
| `DaysBetween` | Whole days between `path` and `valuePath` (date part only) |
| `Format` | String, .NET format string in `value`, invariant culture |
| `CombineDateTime` | Date of `path`, time of `valuePath` (UTC) |
| `ExtractTime` | String `HH:mm:ss` |
| `ConvertToTimeZone` | UTC instant → **wall-clock** time of the zone (Kind Unspecified, so it serializes without `Z`). A source without Kind is read as UTC |
| `ConvertFromTimeZone` | **Wall-clock** time of the zone → UTC instant (Kind Utc, serializes with `Z`); the inverse of `ConvertToTimeZone` |
| `FromUnixTimeMilliseconds` | UTC value from Unix milliseconds read at `path` (number or quoted number) |

`ConvertFromTimeZone` reads the clock fields **as written in the value** as local time: a trailing `Z`, a UTC offset such as `+05:00` and no marker at all are all ignored (`2026-07-15T00:00:00+05:00` and `2026-07-15T00:00:00Z` both mean 00:00 local), so the result never depends on the machine's time zone. Fractional seconds are kept. Only ISO 8601 date-times are valid, as in every `DateTime@1` operation: `12:00:00` or `07/15/2026` fail the node instead of being completed. Daylight saving time:

| Local time | Result |
|------------|--------|
| Exists once | Its UTC instant (`Europe/Vienna`: `2026-07-15T00:00` → `2026-07-14T22:00Z`, `2026-01-15T00:00` → `2026-01-14T23:00Z`) |
| Does not exist (spring gap, `2026-03-29T02:30` in Vienna) | **The node fails**, the error names value and zone |
| Ambiguous (autumn repeat, `2026-10-25T02:30` in Vienna) | The **earlier** instant (summer-time offset): `2026-10-25T00:30Z` |

An unknown or empty zone id fails the node. Round trip: `ConvertToTimeZone` followed by `ConvertFromTimeZone` returns the original instant, except for the second pass of the repeated autumn hour (its wall-clock reading equals the first pass and maps to the first).

```yaml
# Vienna midnight of the first day of the current month, as a UTC bound for GetStreamData@1
- type: DateTime@1
  operation: ConvertToTimeZone
  path: $.now
  value: Europe/Vienna
  targetPath: $.localNow
- type: DateTime@1
  operation: StartOfMonth
  path: $.localNow
  targetPath: $.localMonthStart
- type: DateTime@1
  operation: ConvertFromTimeZone
  path: $.localMonthStart
  value: Europe/Vienna          # or valuePath: $.zoneId
  targetPath: $.from
```

Additive history: `ConvertToTimeZone` (11) and `FromUnixTimeMilliseconds` (12) came with AB#5095, `ConvertFromTimeZone` (13) and `StartOfMonth` (14) with AB#6854; all stay in `DateTime@1`, existing pipelines are unaffected.

### Flatten@1

Flatten nested arrays into a single array.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | required | Source path with nested arrays |
| `targetPath` | string | required | Where to store flat array |
| `targetValueWriteMode` | enum | Overwrite | Overwrite/Append |

```yaml
- type: Flatten@1
  path: $.items[*].subItems[*]
  targetPath: $.allSubItems

# Append to existing array
- type: Flatten@1
  path: $.more[*].subItems[*]
  targetPath: $.allSubItems
  targetValueWriteMode: Append
```

### Project@1

Field projection — include or exclude fields.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | required | Objects to project |
| `fields` | array | required | Array of `{path, inclusion}` objects |
| `clear` | bool | false | If true, start empty and include only specified fields |

```yaml
- type: Project@1
  clear: true
  fields:
    - path: $.entityUpdates
      inclusion: true
    - path: $.assocUpdates
      inclusion: true
```

### Map@1

Pivot/transpose arrays into a combined result array.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | required | Source object path |
| `selectPaths` | array | required | Paths containing arrays to pivot |
| `targetPath` | string | required | Where to store pivoted array |

### Join@1

Inner join two arrays by matching key values.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | required | Source records path |
| `keyPath` | string | required | Key field in source records |
| `joinPath` | string | required | Lookup array path |
| `joinKeyPath` | string | required | Key field in lookup records |
| `itemPath` | string | required | Where to attach joined data on each source record |

```yaml
- type: Join@1
  path: $.orders[*]
  keyPath: $.CustomerId
  joinPath: $.customers[*]
  joinKeyPath: $.Id
  itemPath: $.Customer
```

### Math@1

Mathematical operations on numeric values.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | required | Source objects path |
| `itemPath` | string | required | Relative path to numeric value |
| `itemTargetPath` | string | `$.Result` | Where to store result |
| `operation` | enum | required | Add, Subtract, Multiply, Divide, Modulo, Round |
| `value` | double | optional | Static operand |
| `valuePath` | string | optional | Dynamic operand path |
| `decimalPlaces` | int | 0 | For Round operation |
| `roundingMode` | enum | ToEven | For Round only: `ToEven` (banker's rounding on double: 0.005 -> 0.00, 1.005 -> 1.00, 0.125 -> 0.12) or `HalfUp` (commercial, on decimal, away from zero: 0.005 -> 0.01, 1.005 -> 1.01, -1.005 -> -1.01; exact up to 15 significant digits; NaN, Infinity or \|x\| > 7.9e28 skipped with a warning; `decimalPlaces` outside 0..28 fails the node) |
| `targetPath` | string | optional | Write configuration |

```yaml
# Multiply price by quantity
- type: Math@1
  path: $.key.data
  itemPath: $.unitPrice
  operation: Multiply
  valuePath: $.key.data.quantity
  itemTargetPath: $.totalPrice

# Round to 2 decimal places
- type: Math@1
  path: $.key.data
  itemPath: $.totalPrice
  operation: Round
  decimalPlaces: 2
  roundingMode: HalfUp   # money amounts: commercial rounding
  itemTargetPath: $.totalPrice
```

### LinearScaler@1

Linear scaling of numeric values.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | required | Source numeric value path |
| `targetPath` | string | required | Where to store scaled value |
| `scaleInputMin` | double | -1000000 | Input range minimum |
| `scaleInputMax` | double | 1000000 | Input range maximum |
| `scaleOutputMin` | double | -1000000 | Output range minimum |
| `scaleOutputMax` | double | 1000000 | Output range maximum |

Formula: `output = outputMin + (value - inputMin) * ((outputMax - outputMin) / (inputMax - inputMin))`

```yaml
- type: LinearScaler@1
  path: $.rawSensor
  targetPath: $.scaledValue
  scaleInputMin: 0
  scaleInputMax: 4095
  scaleOutputMin: 0
  scaleOutputMax: 100
```

### SumAggregation@1

Weighted sum aggregation with optional filtering.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `targetPath` | string | required | Where to store sum |
| `aggregations` | array | required | Array of aggregation items |

Each aggregation item:
| Property | Type | Description |
|----------|------|-------------|
| `path` | string | Source objects path |
| `aggregationPath` | string | Path to numeric values |
| `value` | double | Multiplier/weight (use -1 for subtraction) |
| `filterPath` | string or null | Filter field path; the key is required, `null` means no filter |
| `comparisonValue` | string or null | Filter value (string comparison); the key is required, `null` without a filter |

```yaml
- type: SumAggregation@1
  targetPath: $.total
  aggregations:
    - path: $.debits[*]
      filterPath: null        # required keys, null = no filter
      comparisonValue: null
      aggregationPath: $.Amount
      value: 1
    - path: $.credits[*]
      filterPath: null
      comparisonValue: null
      aggregationPath: $.Amount
      value: -1
```

### Logger@1

Write one log line per execution: static or DataContext message, chosen level, structured attributes (Dash0 can filter, count and group them, e.g. per tenant).

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `message` | string | - | Static message, logged verbatim (`{0}`, `{name}` are not placeholders). Exactly one of `message`/`messagePath` |
| `messagePath` | string (JSONPath) | - | Message from the DataContext (e.g. a `FormatString@1` result); non-strings as compact JSON |
| `level` | enum | Information | Debug, Information, Warning, Error |
| `attributes` | list | - | At most 20 entries `{ name, value }` or `{ name, valuePath }` (`valuePath` wins); names unique, ignoring case |
| `missingValue` | string | `<missing>` | Logged for a missing or null message or attribute value |

- Body stays `<nodePath>: <message>` (start the message with a stable marker for queries). Every line carries the attribute `NodePath`; `TenantId` and `PipelineRtId` when the execution's `IEtlContext` resolves (always in the mesh adapter and the SDK adapter host). In the JSON log line each attribute is a top-level field.
- Reserved attribute names: `TenantId`, `PipelineRtId`, `NodePath`, `timestamp`, `level`, `logger`, `callsite`, `message`, `trace_id`, `span_id`, `exception.type`, `exception.message`, `exception.stacktrace`, names starting with `{`.
- Missing data never fails the node. Limits: message 2048, attribute value 256 characters (cut text ends with `...[truncated]`). Registered secrets are masked (values, attribute names, JSON property names); other personal data is not, so do not log it.
- Invalid configuration (none/both of `message`/`messagePath`, more than 20 attributes, missing/duplicate/reserved name, attribute without `value`/`valuePath`, unknown level) fails the execution with `PipelineConfigurationException` naming the node path (callers see it wrapped in `DataPipelineException`).
- Existing configurations with only `message` keep body and level `Information`; they now also carry the context attributes.

Pattern FormatString@1 -> Logger@1 (per-item warning, counted per tenant):

```yaml
- type: FormatString@1
  targetPath: $.logText
  format: "EDA_SKIPPED metering point {$.meteringPoint} not found, message {$.messageId}"
- type: Logger@1
  messagePath: $.logText
  level: Warning
  attributes:
    - name: Reason
      value: UnknownMeteringPoint
    - name: MeteringPoint
      valuePath: $.meteringPoint
```

Dash0 (D0QL): `SELECT log_attributes['TenantId'] AS tenant, count() AS lines FROM logs WHERE body LIKE '%: EDA_SKIPPED %' GROUP BY tenant ORDER BY lines DESC`.

### PrintDebug@1

Print entire data context to log for debugging.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `severity` | enum | Information | Debug, Information, Warning, Error |

```yaml
- type: PrintDebug@1
  severity: Debug
```

### ExecuteCSharp@1

Execute dynamic C# code.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `code` | string | required | C# expression or statement |
| `arguments` | array | optional | Script arguments: `{name, valuePath, value, dataType, optional, defaultValue}` |
| `returnType` | enum | required | String, Int, Int64, Boolean, Double, DateTime |
| `timeoutMs` | int | 5000 | Execution timeout |
| `usings` | array | optional | Additional using statements |
| `targetPath` | string | required | Where to store result |

```yaml
- type: ExecuteCSharp@1
  code: "return input1 + input2;"
  arguments:
    - name: input1
      valuePath: $.key.Value1
      dataType: Double
    - name: input2
      valuePath: $.key.Value2
      dataType: Double
  returnType: Double
  targetPath: $.key.sum
  usings:
    - System.Linq
```

**Missing argument paths (AB#9006).** When an argument's `valuePath` does not exist on a record, the script receives `defaultValue`; without one the script variable gets its type's default — null for `String` and the array types, `0`/`false`/`DateTime.MinValue` for `Int`, `Int64`, `Double`, `Boolean`, `DateTime` (the variables are declared non-nullable, so check `dueDate == DateTime.MinValue`, not `dueDate == null`).

- `optional: true` — the path may be absent: no warning, only a debug line per record. Mark every argument whose field legitimately is missing on some records (inside `ForEach@1` especially).
- `defaultValue` — passed when the path is missing **or** holds null. It must be convertible to `dataType`; an inconvertible default fails the node on every execution, also when the path exists.
- Non-optional argument with a missing path — one aggregated **warning per pipeline execution and argument** with the record count (`ExecuteCSharp argument 'dueDate': path '$.key.dueDate' was not found in 1234 record(s) of this execution, null was used ...`), per-record detail at debug level. Older SDK versions logged one warning per record.
- A path that exists with value null is silent, as before; the script gets `defaultValue` or the type's default, as for a missing path.

```yaml
  arguments:
    - name: dueDate
      valuePath: $.key.Attributes.DueDate
      dataType: DateTime
      optional: true          # absent on many records: no warning
    - name: comment
      valuePath: $.key.Attributes.Comment
      dataType: String
      optional: true
      defaultValue: ""        # script gets "" instead of null
```

---

## Buffering Nodes

### BufferData@1

Buffer incoming data with time-based flushing. Uses LiteDB local buffer for offline/slow-connection scenarios.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `path` | string | required | Data to buffer |
| `bufferTime` | TimeSpan | `00:05:00` | Flush interval |
| `keepDataAfterSending` | bool | false | Retain data after sending |
| `transformations` | array | required | Child nodes to execute on flush |

```yaml
- type: BufferData@1
  path: $.sensorData
  bufferTime: 00:10:00
  keepDataAfterSending: false
  transformations:
    - type: ToPipelineDataEvent@1
```

### BufferRetrievalNode@1

Retrieve and process previously buffered data.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `keepDataAfterSending` | bool | false | Retain data after retrieval |

---

## Simulation

### Simulation@1

Generate simulated data values. Implemented as an **Extract node** (source: `octo-sdk/src/Sdk.SimulationNodes/Nodes/Extracts/SimulationNode.cs`), not a Transform node. Useful for testing pipelines without real data sources.

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `locale` | string | `en` | Locale for Bogus data generation |
| `simulations` | array | required | List of simulation property configurations |

Each simulation entry:
| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `targetPath` | string | required | JSONPath where the generated value is written |
| `simulatorKey` | string | required | Simulator type key — must be one of the registered keys below |
| `configuration` | string | `{}` | JSON configuration string for the chosen simulator |

#### Valid simulatorKey Values

**Math generators:**
| Key | Description | Configuration |
|-----|-------------|---------------|
| `Math.IntRandom` | Random integer | `{"min": 1, "max": 100}` |
| `Math.DoubleRandom` | Random double | `{"min": 1.0, "max": 100.0}` |
| `Math.Sinus` | Sine wave | `{"amplitude": 1.0, "frequency": 1.0}` |
| `Math.Triangle` | Triangle wave | `{"amplitude": 1.0, "frequency": 1.0}` |
| `Math.Constant` | Constant value | `{"amplitude": 1.0}` |

**Text generators:**
| Key | Description |
|-----|-------------|
| `Text.Lorem.Word` | Random lorem ipsum word |

**Energy generators:**
| Key | Description | Configuration |
|-----|-------------|---------------|
| `Energy.MeteringPointNumber` | Metering point number | `{"length": 33, "countryCode": "AT"}` |
| `Energy.DateTime` | Date/time in range | `{"startDate": "...", "endDate": "..."}` |
| `Energy.SteppedDateTime` | `startDate + index * stepSize` (UTC) — equally-spaced slot boundaries, e.g. inside a `For@1` loop | `{"startDate": "...", "stepSize": "PT15M", "index": 0}` |
| `Energy.LoadProfile` | Energy (kWh) for one 15-min slot of a BDEW load profile | `{"profile": "H0", "dailyEnergyKwh": 10.0, "slotIndex": 0}` (profiles H0/G0/L0) |
| `Energy.PvProfile` | PV-production energy (kWh) for one 15-min slot | `{"peakKwp": 5.0, "dayOfYear": 172, "slotIndex": 0}` |

**Person generators (Bogus):**
| Key | Description |
|-----|-------------|
| `Person.FirstName` | Random first name |
| `Person.LastName` | Random last name |
| `Person.FullName` | Full name |
| `Person.Email` | Email address |
| `Person.UserName` | Username |
| `Person.Avatar` | Avatar URL |
| `Person.Phone` | Phone number |
| `Person.DateOfBirth` | Date of birth |
| `Person.Gender` | Gender |
| `Person.Company.Name` | Company name |
| `Person.Company.CatchPhrase` | Company catch phrase |
| `Person.Company.Bs` | Company BS |
| `Person.Address.Street` | Street address |
| `Person.Address.State` | State |
| `Person.Address.Suite` | Suite number |
| `Person.Address.City` | City |
| `Person.Address.ZipCode` | Zip code |
| `Person.Address.Geo.Lat` | Latitude |
| `Person.Address.Geo.Lng` | Longitude |

**Address generators (Bogus):**
| Key | Description |
|-----|-------------|
| `Address.Country` | Country name |
| `Address.CountryCode` | Country code |
| `Address.ZipCode` | Zip code |
| `Address.City` | City name |
| `Address.StreetAddress` | Full street address |
| `Address.StreetName` | Street name |
| `Address.BuildingNumber` | Building number |

```yaml
- type: Simulation@1
  locale: en
  simulations:
    - targetPath: $.sensor.Temperature
      simulatorKey: Math.DoubleRandom
      configuration: '{"min": 20.0, "max": 80.0}'
    - targetPath: $.sensor.Pressure
      simulatorKey: Math.Sinus
      configuration: '{"amplitude": 50.0, "frequency": 0.1}'
    - targetPath: $.sensor.OperatorName
      simulatorKey: Person.FullName
    - targetPath: $.sensor.Location
      simulatorKey: Address.City
```
