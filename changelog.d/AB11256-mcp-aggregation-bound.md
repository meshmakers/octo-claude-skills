### Changed

- **`octo-mcp`** — the aggregation tools of the MCP server are bounded by the engine's `RuntimeAggregationBound`
  (AB#11256) instead of a count query of their own: new settings `DynamicTools:AggregationBound:MaxEntities` and
  `DynamicTools:AggregationBound:MaxGroups`, error `ASSET1009`; `DynamicTools:MaxAggregationEntityCount` is a
  deprecated alias.
