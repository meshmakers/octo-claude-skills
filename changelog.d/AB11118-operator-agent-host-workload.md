### Changed

- **`octo-operator`** — new section "Agent Host Workloads" (AB#11118, Feature AB#11020): `AgentHostWorkload` /
  `WorkloadTypeDto.AgentHost`, the kind declaration (`DeclareSupportedWorkloadTypesAsync`, no fallback to Adapter), the
  secret tier (only `secrets.rootCa`, no broker, data-store or key-ring secrets whatever `ReceivesClusterSecrets` says),
  the value paths `secrets.hostClientId` / `secrets.hostClientSecret` (Secret tier) and `agentHost.tenantId` /
  `hostId` / `kind`, the owner-only credential file (`defaultMode: 0400`, no `fsGroup` group read), rotation on deploy,
  revoke on undeploy (a failed site-undeploy revoke keeps `HostClientId`, warns and retries), pending deploys held in
  controller process memory only, and the prerequisites (`EnableAi` before the first deploy, ai-services
  `AgentHosts:AllowedHosts`, no identity prefix for the controller's client).
