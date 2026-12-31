# OctoMesh CLI — Complete Command Reference

All flags use short form with `-` prefix. Required flags are marked with **(R)**.

> **Secrets never on the command line (octo-cli, AB#8044).** Passwords and client secrets are read from a hidden prompt, from standard input (`--password-stdin` / `-ps`, `--secret-stdin` / `-ss`, `--client-secret-stdin` / `-css`) or from an environment variable. The old arguments `-p`/`--password`, `-s` and `-cs` still work but are **deprecated** (warning; removal date to be announced, AB#8861): the value lands in the shell history, the process list and transcripts. **Never use them and never echo a secret.** A deprecated argument and its stdin flag together are refused (`Use either … not both`). Order: deprecated argument or stdin flag > environment variable > hidden prompt (terminal only; a new secret is asked twice). Exceptions without a prompt: `CreateUser` without a source creates the user without a password; `UpdateIdentityProvider` without a source keeps the stored client secret. Pipe the value from a mode-600 file or a secret store: `octo-cli -c <Command> --password-stdin … < <file>` — never type the literal value into a command. Not affected: `Update/DeleteApiSecret*` `-s` is the stored secret **hash** (an identifier, as `GetApiSecrets*` lists it), not the secret.
>
> | Command | Stdin flag | Environment variable |
> |---|---|---|
> | `ResetPassword`, `Setup`, `CreateUser` | `--password-stdin` (`-ps`) | `OCTO_CLI_NEW_PASSWORD` |
> | `AddClientCredentialsClient`, `AddDeviceCodeClient` | `--secret-stdin` (`-ss`) | `OCTO_CLI_NEW_CLIENT_SECRET` |
> | `AddOAuthIdentityProvider`, `AddAzureEntryIdIdentityProvider`, `UpdateIdentityProvider` | `--client-secret-stdin` (`-css`) | `OCTO_CLI_IDP_CLIENT_SECRET` |
> | `LogInClientCredentials` | `--secret-stdin` (`-ss`) | `OCTO_CLI_CLIENT_SECRET` |
> | `RedeemAiTicket` | – (two tokens) | `OCTO_CLI_AI_ACCESS_TOKEN`, `OCTO_CLI_AI_REFRESH_TOKEN` (`-at`/`-rt` deprecated); real tokens also need the expiries `-aex` and `-rex` (UTC, ISO-8601). Both tokens and both expiries together, or none of the four (dev fake pair); a partial set fails |
>
> `ResetPassword` asks for confirmation before it reads the password; with `--password-stdin` stdin is a pipe, so add `-y`.
>
> **Confirmation prompts:** Destructive commands (Delete, Clean, ClearCache, ResetPassword, RemoveUserFromRole) prompt for confirmation before executing. Add `-y` (`--yes`) to skip the prompt in scripts/CI.

## Context Management

> **`--context <name>` — per-invocation context selection (global flag).** Available on **every** command. Runs that single command against the named context without changing the active one. Resolution order: `--context` > env var `OCTO_CLI_CONTEXT` > persisted active context. The token is loaded from — and, for `LogIn`/`LogInClientCredentials`, written back to — the *selected* context; saves merge per-context onto the file, so parallel invocations against different contexts don't clobber each other. Prefer this (or `OCTO_CLI_CONTEXT` for a whole shell session) over `UseContext` in any agent-driven, scripted, or potentially-parallel flow. Only the full term matches (`--context`/`-context`/`/context`; no abbreviation, case-insensitive).

### AddContext
Create or update a named context with service URLs and tenant.
```
octo-cli -c AddContext -n <name> [-isu <identityServicesUri>] [-asu <assetServicesUri>] [-bsu <botServicesUri>] [-csu <communicationServicesUri>] [-rsu <reportingServicesUri>] [-apu <adminPanelUri>] [-tid <tenantId>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | Name of the context (e.g. `local_mytenant`, `staging_customer1`) | Yes |
| `-isu` | `identityServicesUri` | URI of identity services (e.g. `https://<identity-host>/`) | No |
| `-asu` | `assetServicesUri` | URI of asset repository services (e.g. `https://<asset-repo-host>/`) | No |
| `-bsu` | `botServicesUri` | URI of bot services (e.g. `https://<bot-host>/`) | No |
| `-csu` | `communicationServicesUri` | URI of communication services (e.g. `https://<communication-host>/`) | No |
| `-rsu` | `reportingServicesUri` | URI of reporting services (e.g. `https://<reporting-host>/`) | No |
| `-aisu` | `aiServicesUri` | URI of AI services (e.g. `https://<ai-host>/`) | No |
| `-apu` | `adminPanelUri` | URI of admin panel (e.g. `https://<admin-panel-host>/`) | No |
| `-tid` | `tenantId` | ID of tenant (e.g. `mytenant`) | No |

Context naming convention: `{installation}_{tenantId}` (e.g., `local_mytenant`, `staging_mytenant`, `production_mytenant`).

If this is the first context or no active context is set, it is automatically activated. Each context stores its own authentication tokens independently. `AddContext` only creates/updates the stored context — to run against it without changing the active context, pass `--context <name>` (or set `OCTO_CLI_CONTEXT`) on subsequent commands instead of `UseContext`.<!-- developer-machine --> In the OctoMesh developer shell, `Register-OctoCliContext` wraps `AddContext` + `UseContext` + login for the known installations using the current cluster domains.<!-- /developer-machine -->

### Config
Configures the **active** context's service URLs and tenant in-place (no `-n` — operates on whatever context is active). Same fields as `AddContext` minus `-n`; `-isu` is required.
```
octo-cli -c Config -isu <identityServicesUri> [-asu <assetServicesUri>] [-bsu <botServicesUri>] [-csu <communicationServicesUri>] [-rsu <reportingServicesUri>] [-aisu <aiServicesUri>] [-apu <adminPanelUri>] [-tid <tenantId>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-isu` | `identityServicesUri` | URI of identity services | Yes |
| `-asu` | `assetServicesUri` | URI of asset repository services | No |
| `-bsu` | `botServicesUri` | URI of bot services | No |
| `-csu` | `communicationServicesUri` | URI of communication services | No |
| `-rsu` | `reportingServicesUri` | URI of reporting services | No |
| `-aisu` | `aiServicesUri` | URI of AI services (e.g. `https://<ai-host>/`) | No |
| `-apu` | `adminPanelUri` | URI of admin panel | No |
| `-tid` | `tenantId` | ID of tenant | No |

### UseContext
Switch the **persisted** active context — mutates global state in `~/.octo-cli/contexts.json`, so a parallel session (or a `_train`/CI job) silently inherits the change. Prefer `--context <name>` / `OCTO_CLI_CONTEXT` for agent, scripted, or parallel use; reserve `UseContext` for a human setting a persistent default in an interactive shell. Omit `-n` to list contexts (legacy fallback — prefer `ListContexts`).
```
octo-cli -c UseContext [-n <name>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | Name of the context to activate | No |

### ListContexts
Lists all configured contexts with their identity URL, tenant ID, and auth status (none / authenticated / expired, derived from the token expiry). Tokens themselves are never written to output.
```
octo-cli -c ListContexts [-n <name>] [-j]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | Show details for a single context. Omit to list all. | No |
| `-j` | `json` | Output as raw JSON | No |

### RemoveContext
Remove a named context.
```
octo-cli -c RemoveContext -n <name>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | Name of the context to remove | Yes |

If the removed context was active, another context is automatically promoted.

---

## General

### LogIn
Login to the configured identity services.
```
octo-cli -c LogIn [-i]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-i` | `interactive` | Interactive login by opening a browser for device log-in | No |

### LogInClientCredentials
Non-interactive login using the OAuth2 client_credentials flow — for headless/CI scenarios. Requires a client created with `AddClientCredentialsClient`. The tenant comes from the active context (its `TenantId` must be set). When the credentials are supplied via env vars, the authentication service auto-reacquires tokens on expiry.
```
octo-cli -c LogInClientCredentials [-id <clientId>] [--secret-stdin]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `clientId` | Client ID. Falls back to env var `OCTO_CLI_CLIENT_ID`. | No |
| `-ss` | `secret-stdin` | Read the client secret from standard input. Without it: env var `OCTO_CLI_CLIENT_SECRET`, then a hidden prompt (terminal only). | No |
| `-s` | `secret` | **Deprecated** — secret on the command line. Do not use. | No |
| `-rl` | `replace-login` | Replace the context's login although it holds an interactive login or the `--context` name matched the stored one only by case (AB#9063). Without it the command refuses and changes nothing. | No |

Refuses (exit `-5`, names the matched context) when the target context holds an interactive login (`LogIn`) or when the name given with `--context` / `OCTO_CLI_CONTEXT` matched the stored context only by case (names are matched case-insensitively). Agents use a context of their own for the client (e.g. `agent_<lane>_octosystem`), never a human's context such as `local_octosystem`.

### AuthStatus
Gets authentication status and refreshes an expired token (with a refresh token) without printing it. For client_credentials tokens, the output shows an "Auth Method" line and omits the User Info section (there is no userinfo for these tokens). The access token, its signature and the refresh token are **masked by default**.
```
octo-cli -c AuthStatus
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-st` | `show-token` | Print the raw access token, its signature and the refresh token. **Never in an agent session** (the output lands in the transcript); only interactively by a human who needs the token. | No |

---

## Identity Services

### Setup
Initial identity services setup.
```
octo-cli -c Setup [-e <email>] [--password-stdin]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-e` | `email` | E-Mail of admin | No |
| `-ps` | `password-stdin` | Read the admin password from standard input (else `OCTO_CLI_NEW_PASSWORD`, else hidden prompt, asked twice) | No |
| `-p` | `password` | **Deprecated** — password on the command line. Do not use. | No |

### Users

#### GetUsers
Lists all users. No arguments.
```
octo-cli -c GetUsers
```

#### CreateUser
Runs the CK method `System.Identity/User.CreateUser-1` (GraphQL). Needs identity services 3.5.57+ with `Methods:Identity:EnablePasswordMethods` on; an older service gets a message naming that version — there is no REST fallback. Refusals (`USER_ALREADY_EXISTS`, `USER_NAME_RESERVED`, `PASSWORD_POLICY_VIOLATION` with the failed rules in brackets, e.g. `[PasswordRequiresUpper]`) come from the server as `CODE: message`, exit code -3 (`$?` = 253 in POSIX shells).
```
octo-cli -c CreateUser -un <userName> -e <eMail> [--password-stdin]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-un` | `userName` | User name | Yes |
| `-e` | `eMail` | E-Mail of user | Yes |
| `-ps` | `password-stdin` | Read the password from standard input (else `OCTO_CLI_NEW_PASSWORD`; no prompt — without a source the user has no password) | No |
| `-p` | `password` | **Deprecated** — password on the command line. Do not use. | No |

#### UpdateUser
```
octo-cli -c UpdateUser -un <userName> [-e <eMail>] [-nun <newUserName>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-un` | `userName` | User name | Yes |
| `-e` | `eMail` | E-Mail of user | No |
| `-nun` | `newUserName` | New user name (if renaming) | No |

#### DeleteUser
```
octo-cli -c DeleteUser -un <userName> [-y]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-un` | `userName` | User name | Yes |
| `-y` | `yes` | Skip confirmation prompt | No |

#### ResetPassword
Runs the CK method `System.Identity/User.ResetPassword-1` (GraphQL) for the user looked up by name. Needs identity services 3.5.52+ with `Methods:Identity:EnablePasswordMethods` on; no REST fallback. Refusals (`PASSWORD_POLICY_VIOLATION`, `SHADOW_USER_PASSWORD_NOT_ALLOWED`, `METHOD_FORBIDDEN`) come from the server as `CODE: message`, exit code -3 (`$?` = 253 in POSIX shells).
```
octo-cli -c ResetPassword -un <userName> [--password-stdin] [-y]
# e.g. octo-cli -c ResetPassword -un <userName> --password-stdin -y < ~/.octo-cli/<user>.password
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-un` | `userName` | User name | Yes |
| `-ps` | `password-stdin` | Read the new password from standard input (else `OCTO_CLI_NEW_PASSWORD`, else hidden prompt, asked twice). With stdin, `-y` is needed. | No |
| `-p` | `password` | **Deprecated** — password on the command line. Do not use. | No |
| `-y` | `yes` | Skip confirmation prompt | No |

#### AddUserToRole
```
octo-cli -c AddUserToRole -un <userName> [-r <role>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-un` | `userName` | User name | Yes |
| `-r` | `role` | Existing role name | No |

#### RemoveUserFromRole
```
octo-cli -c RemoveUserFromRole -un <userName> [-r <role>] [-y]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-un` | `userName` | User name | Yes |
| `-r` | `role` | Role name | No |
| `-y` | `yes` | Skip confirmation prompt | No |

### Roles

#### GetRoles
Lists all roles. No arguments.
```
octo-cli -c GetRoles
```

#### CreateRole
```
octo-cli -c CreateRole -n <name>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | Name of role | Yes |

#### UpdateRole
```
octo-cli -c UpdateRole -n <name> [-nn <newRoleName>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | Name of role | Yes |
| `-nn` | `newRoleName` | New name of role | No |

#### DeleteRole
```
octo-cli -c DeleteRole -n <name> [-y]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | Name of role | Yes |
| `-y` | `yes` | Skip confirmation prompt | No |

> **Roles for clients:** users get roles with `AddUserToRole`; client-credentials clients get them with `AddClientToRole -id <clientId> -r <role>` (MCP `add_client_to_role`) or through a group with `AddClientToGroup` (MCP `add_client_to_group`) — see *Client Roles and Groups* below. A role a blueprint seeds (for example for a pipeline's `requiredRoles`) is assigned the same way after the install.

### Clients

#### GetClients
Lists all clients. No arguments.
```
octo-cli -c GetClients
```

#### GetClient
```
octo-cli -c GetClient -id <clientId>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `clientId` | The client ID to retrieve | Yes |

#### GetClientRoles
Lists the roles assigned directly to a client in the tenant of the context (roles inherited from groups are not listed), as a JSON array of `Id` and `Name`, `[]` when there are none. Read-only, prints no secret. An unknown client or tenant ends with a message naming it and exit `-5`; a context whose tenant does not exist usually stops at sign-in (exit `-4`). Use `--context` to read another tenant, e.g. before and after `AddClientToRole`.
```
octo-cli -c GetClientRoles -id <clientId>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `clientId` | The ClientId whose direct roles to list | Yes |

#### AddAuthorizationCodeClient
```
octo-cli -c AddAuthorizationCodeClient -id <clientId> -n <name> -u <clientUri> [-ru <redirectUri>] [-fclo <frontChannelLogoutUri>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `clientId` | Client ID, must be unique | Yes |
| `-n` | `name` | Display name of client | Yes |
| `-u` | `clientUri` | URI of client | Yes |
| `-ru` | `redirectUri` | Redirect URI for login | No |
| `-fclo` | `frontChannelLogoutUri` | Front-channel logout URI for SLO | No |

#### AddClientCredentialsClient
```
octo-cli -c AddClientCredentialsClient -id <clientId> -n <name> [--secret-stdin] [-apic]
# e.g. octo-cli -c AddClientCredentialsClient -id <clientId> -n "<name>" --secret-stdin -apic < ~/.octo-cli/<clientId>.secret
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `clientId` | Client ID, must be unique | Yes |
| `-n` | `name` | Display name of client | Yes |
| `-ss` | `secret-stdin` | Read the client secret from standard input (else `OCTO_CLI_NEW_CLIENT_SECRET`, else hidden prompt, asked twice) | No |
| `-s` | `secret` | **Deprecated** — secret on the command line. Do not use. | No |
| `-apic` | `autoProvision` | If set, this client is auto-provisioned (mirrored) into every new sub-tenant of the calling tenant. Use for service-to-service / CI-CD identities that must reach many tenants with one ClientId/secret pair. | No |

#### AddDeviceCodeClient
```
octo-cli -c AddDeviceCodeClient -id <clientId> -n <name> [--secret-stdin]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `clientId` | Client ID, must be unique | Yes |
| `-n` | `name` | Display name of client | Yes |
| `-ss` | `secret-stdin` | Read the client secret from standard input (else `OCTO_CLI_NEW_CLIENT_SECRET`, else hidden prompt, asked twice) | No |
| `-s` | `secret` | **Deprecated** — secret on the command line. Do not use. | No |

#### UpdateClient
```
octo-cli -c UpdateClient -id <clientId> [-n <name>] [-u <clientUri>] [-ru <redirectUri>] [-fclo <frontChannelLogoutUri>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `clientId` | Client ID | Yes |
| `-n` | `name` | Display name of client | No |
| `-u` | `clientUri` | URI of client | No |
| `-ru` | `redirectUri` | Redirect URI for login | No |
| `-fclo` | `frontChannelLogoutUri` | Front-channel logout URI for SLO | No |

#### DeleteClient
```
octo-cli -c DeleteClient -id <clientId> [-y]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `clientId` | Client ID | Yes |
| `-y` | `yes` | Skip confirmation prompt | No |

#### AddScopeToClient
```
octo-cli -c AddScopeToClient -id <clientId> -n <name>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `clientId` | Client ID | Yes |
| `-n` | `name` | Scope name | Yes |

### Client Roles and Groups

A client-credentials client gets its permissions from roles, exactly like a user: directly assigned roles plus the roles of the groups it belongs to. The roles appear in the client's next access token, so **log in again** (`LogInClientCredentials`) after a change. Typical case: a CI or agent client needs `DataModelManagement` to install blueprints, or an app role that a pipeline lists in `requiredRoles`.

```bash
octo-cli -c AddClientToRole -id ci-deploy -r DataModelManagement     # assign one role by name
octo-cli -c RemoveClientFromRole -id ci-deploy -r DataModelManagement # remove it again (asks unless -y)
octo-cli -c UpdateClientRoles -id ci-deploy -rids <roleId>,<roleId>   # replace ALL direct roles (role IDs, replace-all)
octo-cli -c AddClientToGroup -id <groupRtId> -cid ci-deploy           # inherit the group's roles
octo-cli -c RemoveClientFromGroup -id <groupRtId> -cid ci-deploy
```

| Command | Flags | MCP tool |
|---|---|---|
| `AddClientToRole` | `-id`/`clientId` client ID, `-r`/`role` existing role name (both required) | `add_client_to_role` |
| `RemoveClientFromRole` | `-id`, `-r`, `-y` skip confirmation | `remove_client_from_role` (`confirm=true`) |
| `UpdateClientRoles` | `-id`, `-rids`/`roleIds` comma-separated role IDs (replace-all; `GetRoles` lists the IDs) | `update_client_roles` |
| `AddClientToGroup` | `-id`/`identifier` group runtime ID (`GetGroups`), `-cid`/`clientId` | `add_client_to_group` |
| `RemoveClientFromGroup` | `-id` group runtime ID, `-cid` client ID | `remove_client_from_group` |

To read the roles a client has directly, use `GetClientRoles -id <clientId>` (role IDs and names) or the MCP tool `get_client_roles` (role IDs); both leave out the roles inherited from groups, and `GetClient` does not list roles. Only an administrator of the tenant can assign roles; a client never grants roles to itself.

### Client Mirror Management

Cross-tenant auto-provisioning for ClientCredentials clients (System.Identity CK model 2.6.0 introduced `ClientMirror` plus the `AutoProvisionInChildTenants` / `ProvisionedByParentTenantId` attributes on `Client`). Set the flag with `AddClientCredentialsClient -apic` or `SetClientAutoProvision`; flipping the flag does **not** backfill — call `ProvisionClientInExistingTenants` for that.

#### GetClientMirrors
Lists the sub-tenants a ClientCredentials client has been auto-provisioned into.
```
octo-cli -c GetClientMirrors -id <clientId>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `clientId` | The ClientId whose mirror sub-tenants to list | Yes |

#### GetClientMirrorRoles / SetClientMirrorRoles
A mirror holds no roles of its own; a confidential client-credentials client carries the list of roles its mirrors get
(`Client.MirrorRoleNames`, System.Identity 3.9.0). Identity assigns the listed roles to every mirror, also in child and nested
tenants created later. `SetClientMirrorRoles` is a **dry run by default** (one row per child tenant); `-apply` writes.
```
octo-cli -c GetClientMirrorRoles -id <clientId> [-j]
octo-cli -c SetClientMirrorRoles -id <clientId> -r <role1,role2> [-apply] [-j]
octo-cli -c SetClientMirrorRoles -id <clientId> -clear [-apply]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `clientId` | The original client (a confidential client_credentials client of the context's tenant) | Yes |
| `-r` | `roles` | The complete list of role names, comma-separated; **replaces** the stored list | No |
| `-clear` | `clear` | Clear the list: removes every role identity manages on the mirrors (roles set by hand stay) | No |
| `-apply` | `apply` | Write the list and reconcile the mirrors (without it nothing is written) | No |
| `-j` | `json` | Output as JSON | No |

Rules: the caller needs `TenantManagement` and must hold every built-in role it lists; `TenantManagement`, `UserManagement`,
`SecretManagement`, `AdminPanelManagement`, `AiBudgetAdmin` and `ClientProvisioning` are never mirrored
(`MIRROR_ROLE_NOT_ALLOWED`). Per mirror, a role no longer listed is removed only where identity assigned or adopted it; a role set
by hand stays (`HAND-SET`); a role the child tenant's administrator removed is recorded as declined and not assigned again.

**CD deploy clients** (`ci-deploy-<cluster>`) need only the narrow built-in role `WorkloadDeployment` (System.Identity.Bootstrap
1.14.0, System.Communication 4.26.0): it admits `DeployableWorkload.SetChartVersion-1` and `Deploy-1` only (octo-cli
`UpdateWorkloadChartVersion`, `DeployWorkload`), not pipeline execution, secret rotation or undeploy. Switching a deploy client
from `CommunicationManagement` to `WorkloadDeployment` changes the mirror list and the client's own role in its tenant; where the
platform repositories are available, use the guarded switch script of the deployment repository (dry run, refusals, rollback)
instead of a bare `SetClientMirrorRoles`.

#### SetClientAutoProvision
Flips the `AutoProvisionInChildTenants` flag on an existing client. Flipping to `true` does not auto-backfill.
```
octo-cli -c SetClientAutoProvision -id <clientId> -e <enabled>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `clientId` | The ClientId to set the flag on | Yes |
| `-e` | `enabled` | `true` to enable auto-provisioning into child tenants, `false` to disable | Yes |

#### ProvisionClientInExistingTenants
Backfill: provisions a flagged client into every existing sub-tenant of the active context tenant. Idempotent.
```
octo-cli -c ProvisionClientInExistingTenants -id <clientId>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `clientId` | The ClientId to backfill. Must already have `AutoProvisionInChildTenants` enabled. | Yes |

#### ProvisionClientInTenant
Manually provisions a flagged client into one specific sub-tenant.
```
octo-cli -c ProvisionClientInTenant -id <clientId> -ctid <childTenantId>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `clientId` | The ClientId to provision. Must already have `AutoProvisionInChildTenants` enabled. | Yes |
| `-ctid` | `child-tenant-id` | ID of the child tenant to provision the client into | Yes |

#### UnprovisionClientFromTenant
Removes a single client mirror (drops the child-side client + the parent's tracking row). **Destructive.**
```
octo-cli -c UnprovisionClientFromTenant -id <clientId> -ctid <childTenantId> [-y]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `clientId` | The mirrored ClientId | Yes |
| `-ctid` | `child-tenant-id` | ID of the child tenant whose mirror should be removed | Yes |
| `-y` | `yes` | Skip confirmation prompt | No |

### Identity Providers

#### GetIdentityProviders
Lists all identity providers. No arguments.
```
octo-cli -c GetIdentityProviders
```

#### AddOAuthIdentityProvider
```
octo-cli -c AddOAuthIdentityProvider -n <name> -e <enabled> -cid <clientId> [--client-secret-stdin] -t <type> [-asr <allowSelfRegistration>] [-dgid <defaultGroupRtId>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | Name of identity provider (unique) | Yes |
| `-e` | `enabled` | `true` or `false` | Yes |
| `-cid` | `clientId` | Client ID from provider | Yes |
| `-css` | `client-secret-stdin` | Read the provider client secret from standard input (else `OCTO_CLI_IDP_CLIENT_SECRET`, else hidden prompt, asked twice) | No |
| `-cs` | `clientSecret` | **Deprecated** — secret on the command line. Do not use. | No |
| `-t` | `type` | Provider type: `google`, `microsoft`, `facebook` | Yes |
| `-asr` | `allowSelfRegistration` | Allow self-registration (`true`/`false`) | No |
| `-dgid` | `defaultGroupRtId` | Default group RtId for new users | No |

#### AddOpenLdapIdentityProvider
```
octo-cli -c AddOpenLdapIdentityProvider -n <name> -e <enabled> -h <host> -p <port> -ubdn <userBaseDn> -uan <userAttributeName> [-asr <allowSelfRegistration>] [-dgid <defaultGroupRtId>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | Name (unique) | Yes |
| `-e` | `enabled` | `true` or `false` | Yes |
| `-h` | `host` | Host | Yes |
| `-p` | `port` | Port | Yes |
| `-ubdn` | `userBaseDn` | User base DN (e.g. `cn=users,dc=meshmakers,dc=cloud`) | Yes |
| `-uan` | `userAttributeName` | User name attribute (e.g. `uid`) | Yes |
| `-asr` | `allowSelfRegistration` | Allow self-registration (`true`/`false`) | No |
| `-dgid` | `defaultGroupRtId` | Default group RtId for new users | No |

#### AddAdIdentityProvider
```
octo-cli -c AddAdIdentityProvider -n <name> -e <enabled> -h <host> -p <port> [-asr <allowSelfRegistration>] [-dgid <defaultGroupRtId>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | Name (unique) | Yes |
| `-e` | `enabled` | `true` or `false` | Yes |
| `-h` | `host` | Host | Yes |
| `-p` | `port` | Port | Yes |
| `-asr` | `allowSelfRegistration` | Allow self-registration (`true`/`false`) | No |
| `-dgid` | `defaultGroupRtId` | Default group RtId for new users | No |

#### AddAzureEntryIdIdentityProvider
```
octo-cli -c AddAzureEntryIdIdentityProvider -n <name> -t <tenantId> -e <enabled> -cid <clientId> [--client-secret-stdin] [-asr <allowSelfRegistration>] [-dgid <defaultGroupRtId>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | Name (unique) | Yes |
| `-t` | `tenantId` | Azure Entra ID tenant ID | Yes |
| `-e` | `enabled` | `true` or `false` | Yes |
| `-cid` | `clientId` | Client ID from Azure | Yes |
| `-css` | `client-secret-stdin` | Read the provider client secret from standard input (else `OCTO_CLI_IDP_CLIENT_SECRET`, else hidden prompt, asked twice) | No |
| `-cs` | `clientSecret` | **Deprecated** — secret on the command line. Do not use. | No |
| `-asr` | `allowSelfRegistration` | Allow self-registration (`true`/`false`) | No |
| `-dgid` | `defaultGroupRtId` | Default group RtId for new users | No |

#### AddOctoTenantIdentityProvider
Cross-tenant authentication: allows users from a parent tenant to authenticate.
```
octo-cli -c AddOctoTenantIdentityProvider -n <name> -e <enabled> -ptid <parentTenantId> [-asr <allowSelfRegistration>] [-dgid <defaultGroupRtId>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | Name (unique) | Yes |
| `-e` | `enabled` | `true` or `false` | Yes |
| `-ptid` | `parentTenantId` | Parent tenant ID for cross-tenant auth | Yes |
| `-asr` | `allowSelfRegistration` | Allow self-registration (`true`/`false`) | No |
| `-dgid` | `defaultGroupRtId` | Default group RtId for new users | No |

#### UpdateIdentityProvider
```
octo-cli -c UpdateIdentityProvider -id <identifier> [-n <name>] [-e <enabled>] [-cid <clientId>] [--client-secret-stdin] [-asr <allowSelfRegistration>] [-dgid <defaultGroupRtId>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | ID of identity provider | Yes |
| `-n` | `name` | Name (unique) | No |
| `-e` | `enabled` | `true` or `false` | No |
| `-cid` | `clientId` | Client ID | No |
| `-css` | `client-secret-stdin` | Read the provider client secret from standard input (else `OCTO_CLI_IDP_CLIENT_SECRET`; without a source the stored secret is kept — never a prompt) | No |
| `-cs` | `clientSecret` | **Deprecated** — secret on the command line. Do not use. | No |
| `-asr` | `allowSelfRegistration` | Allow self-registration (`true`/`false`) | No |
| `-dgid` | `defaultGroupRtId` | Default group RtId for new users | No |

#### DeleteIdentityProvider
```
octo-cli -c DeleteIdentityProvider -id <identifier> [-y]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | ID of identity provider | Yes |
| `-y` | `yes` | Skip confirmation prompt | No |

### API Scopes

#### GetApiScopes
Lists all API scopes. No arguments.
```
octo-cli -c GetApiScopes
```

#### CreateApiScope
```
octo-cli -c CreateApiScope -n <name> [-e <enabled>] [-dn <displayName>] [-d <description>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | Scope name (unique) | Yes |
| `-e` | `enabled` | `true` or `false` | No |
| `-dn` | `displayName` | Display name | No |
| `-d` | `description` | Description | No |

#### UpdateApiScope
```
octo-cli -c UpdateApiScope -n <name> [-nn <newName>] [-e <enabled>] [-dn <displayName>] [-d <description>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | Current scope name | Yes |
| `-nn` | `newName` | New scope name | No |
| `-e` | `enabled` | `true` or `false` | No |
| `-dn` | `displayName` | Display name | No |
| `-d` | `description` | Description | No |

#### DeleteApiScope
```
octo-cli -c DeleteApiScope -n <name> [-y]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | Scope name | Yes |
| `-y` | `yes` | Skip confirmation prompt | No |

### API Resources

#### GetApiResources
Lists all API resources. No arguments.
```
octo-cli -c GetApiResources
```

#### CreateApiResource
```
octo-cli -c CreateApiResource -n <name> [-dn <displayName>] [-d <description>] [-s <scopes>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | Resource name (unique) | Yes |
| `-dn` | `displayName` | Display name | No |
| `-d` | `description` | Description | No |
| `-s` | `scopes` | Comma-separated scopes | No |

#### UpdateApiResource
```
octo-cli -c UpdateApiResource -n <name> [-dn <displayName>] [-d <description>] [-s <scopes>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | Resource name | Yes |
| `-dn` | `displayName` | Display name | No |
| `-d` | `description` | Description | No |
| `-s` | `scopes` | Comma-separated scopes | No |

#### DeleteApiResource
```
octo-cli -c DeleteApiResource -n <name> [-y]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | Resource name | Yes |
| `-y` | `yes` | Skip confirmation prompt | No |

### API Secrets

#### GetApiSecretsApiResource
```
octo-cli -c GetApiSecretsApiResource -n <name>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | API resource name | Yes |

#### GetApiSecretsClient
```
octo-cli -c GetApiSecretsClient -cid <clientId>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-cid` | `clientId` | Client ID | Yes |

#### CreateApiSecretApiResource
```
octo-cli -c CreateApiSecretApiResource -n <name> [-e <expirationDate>] [-d <description>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | API resource name | Yes |
| `-e` | `expirationDate` | Expiration date | No |
| `-d` | `description` | Description | No |

#### CreateApiSecretClient
```
octo-cli -c CreateApiSecretClient -cid <clientId> [-e <expirationDate>] [-d <description>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-cid` | `clientId` | Client ID | Yes |
| `-e` | `expirationDate` | Expiration date | No |
| `-d` | `description` | Description | No |

#### UpdateApiSecretApiResource
```
octo-cli -c UpdateApiSecretApiResource -n <name> -s <secretValue> [-e <expirationDate>] [-d <description>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | API resource name | Yes |
| `-s` | `secretValue` | Secret value (sha256 encoded) | Yes |
| `-e` | `expirationDate` | Expiration date | No |
| `-d` | `description` | Description | No |

#### UpdateApiSecretClient
```
octo-cli -c UpdateApiSecretClient -cid <clientId> -s <secretValue> [-e <expirationDate>] [-d <description>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-cid` | `clientId` | Client ID | Yes |
| `-s` | `secretValue` | Secret value (sha256 encoded) | Yes |
| `-e` | `expirationDate` | Expiration date | No |
| `-d` | `description` | Description | No |

#### DeleteApiSecretApiResource
```
octo-cli -c DeleteApiSecretApiResource -n <name> -s <secretValue> [-y]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | API resource name | Yes |
| `-s` | `secretValue` | Secret value (sha256) | Yes |
| `-y` | `yes` | Skip confirmation prompt | No |

#### DeleteApiSecretClient
```
octo-cli -c DeleteApiSecretClient -cid <clientId> -s <secretValue> [-y]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-cid` | `clientId` | Client ID | Yes |
| `-s` | `secretValue` | Secret value (sha256) | Yes |
| `-y` | `yes` | Skip confirmation prompt | No |

### Groups

#### GetGroups
Lists all groups. No arguments.
```
octo-cli -c GetGroups
```

#### GetGroup
```
octo-cli -c GetGroup -id <identifier>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Group ID | Yes |

#### CreateGroup
```
octo-cli -c CreateGroup -n <name> [-d <description>] [-rids <roleIds>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | Group name | Yes |
| `-d` | `description` | Description | No |
| `-rids` | `roleIds` | Comma-separated role IDs | No |

#### UpdateGroup
```
octo-cli -c UpdateGroup -id <identifier> -n <name> [-d <description>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Group ID | Yes |
| `-n` | `name` | Group name | Yes |
| `-d` | `description` | Description | No |

#### DeleteGroup
```
octo-cli -c DeleteGroup -id <identifier>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Group ID | Yes |

#### UpdateGroupRoles
```
octo-cli -c UpdateGroupRoles -id <identifier> -rids <roleIds>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Group ID | Yes |
| `-rids` | `roleIds` | Comma-separated role IDs | Yes |

#### AddUserToGroup
```
octo-cli -c AddUserToGroup -id <identifier> -uid <userId>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Group ID | Yes |
| `-uid` | `userId` | User ID | Yes |

#### RemoveUserFromGroup
```
octo-cli -c RemoveUserFromGroup -id <identifier> -uid <userId>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Group ID | Yes |
| `-uid` | `userId` | User ID | Yes |

#### AddGroupToGroup
```
octo-cli -c AddGroupToGroup -id <identifier> -cgid <childGroupId>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Parent group ID | Yes |
| `-cgid` | `childGroupId` | Child group ID to add | Yes |

#### RemoveGroupFromGroup
```
octo-cli -c RemoveGroupFromGroup -id <identifier> -cgid <childGroupId>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Parent group ID | Yes |
| `-cgid` | `childGroupId` | Child group ID to remove | Yes |

### Email Domain Group Rules

#### GetEmailDomainGroupRules
Lists all email domain group rules. No arguments.
```
octo-cli -c GetEmailDomainGroupRules
```

#### GetEmailDomainGroupRule
```
octo-cli -c GetEmailDomainGroupRule -id <identifier>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Rule ID | Yes |

#### CreateEmailDomainGroupRule
```
octo-cli -c CreateEmailDomainGroupRule -edp <emailDomainPattern> -tgid <targetGroupRtId> [-d <description>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-edp` | `emailDomainPattern` | Email domain pattern (e.g. `meshmakers.com`) | Yes |
| `-tgid` | `targetGroupRtId` | Target group RtId | Yes |
| `-d` | `description` | Description | No |

#### UpdateEmailDomainGroupRule
```
octo-cli -c UpdateEmailDomainGroupRule -id <identifier> [-edp <emailDomainPattern>] [-tgid <targetGroupRtId>] [-d <description>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Rule ID | Yes |
| `-edp` | `emailDomainPattern` | Email domain pattern | No |
| `-tgid` | `targetGroupRtId` | Target group RtId | No |
| `-d` | `description` | Description | No |

#### DeleteEmailDomainGroupRule
```
octo-cli -c DeleteEmailDomainGroupRule -id <identifier>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Rule ID | Yes |

### External Tenant User Mappings

#### GetExternalTenantUserMappings
```
octo-cli -c GetExternalTenantUserMappings [-stid <sourceTenantId>] [-skip <skip>] [-take <take>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-stid` | `sourceTenantId` | Filter by source tenant ID | No |
| `-skip` | `skip` | Number of items to skip | No |
| `-take` | `take` | Number of items to take | No |

#### GetExternalTenantUserMapping
```
octo-cli -c GetExternalTenantUserMapping -id <identifier>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Mapping ID | Yes |

#### CreateExternalTenantUserMapping
```
octo-cli -c CreateExternalTenantUserMapping -stid <sourceTenantId> -suid <sourceUserId> -sun <sourceUserName> [-rids <roleIds>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-stid` | `sourceTenantId` | Source tenant ID | Yes |
| `-suid` | `sourceUserId` | Source user ID | Yes |
| `-sun` | `sourceUserName` | Source user name | Yes |
| `-rids` | `roleIds` | Comma-separated role IDs | No |

#### UpdateExternalTenantUserMapping
```
octo-cli -c UpdateExternalTenantUserMapping -id <identifier> [-rids <roleIds>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Mapping ID | Yes |
| `-rids` | `roleIds` | Comma-separated role IDs | No |

#### DeleteExternalTenantUserMapping
```
octo-cli -c DeleteExternalTenantUserMapping -id <identifier>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Mapping ID | Yes |

### Admin Provisioning

Run from the **system tenant** context (e.g. `local_octosystem`).

#### GetAdminProvisioningMappings
```
octo-cli -c GetAdminProvisioningMappings -ttid <targetTenantId>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-ttid` | `targetTenantId` | Target tenant ID | Yes |

#### CreateAdminProvisioningMapping
```
octo-cli -c CreateAdminProvisioningMapping -ttid <targetTenantId> -stid <sourceTenantId> -suid <sourceUserId> -sun <sourceUserName> [-rids <roleIds>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-ttid` | `targetTenantId` | Target tenant ID | Yes |
| `-stid` | `sourceTenantId` | Source tenant ID | Yes |
| `-suid` | `sourceUserId` | Source user ID | Yes |
| `-sun` | `sourceUserName` | Source user name | Yes |
| `-rids` | `roleIds` | Comma-separated role IDs | No |

#### ProvisionCurrentUser
Provisions the current user as admin in the target tenant. **Required once per child tenant, also for every new tenant** (AB#6836): a root-tenant operator has no implicit rights in a child tenant, and octo-cli's per-tenant token exchange is denied (exit `-4`, message names the tenant and `ProvisionCurrentUser -ttid <tenant>`) until this has run.<!-- developer-machine --> For many tenants: `Invoke-OctoTenantSweep -Context <root-ctx> -AllTenants -CliArguments '-c','ProvisionCurrentUser','-ttid','{tenant}'` (see `tenant-tokens.md`).<!-- /developer-machine -->
```
octo-cli -c ProvisionCurrentUser -ttid <targetTenantId>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-ttid` | `targetTenantId` | Target tenant ID | Yes |

#### DeleteAdminProvisioningMapping
```
octo-cli -c DeleteAdminProvisioningMapping -ttid <targetTenantId> -mid <mappingId>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-ttid` | `targetTenantId` | Target tenant ID | Yes |
| `-mid` | `mappingId` | Mapping ID | Yes |

---

## Asset Repository Services

### Tenants

#### GetTenants
Lists all child tenants. No arguments.
```
octo-cli -c GetTenants
```

#### Create
Creates a new tenant and automatically provisions the current user as admin.
```
octo-cli -c Create -tid <tenantId> [-db <database>] [-np] [--scratch] [--blueprint <Name>-<version>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-tid` | `tenantId` | Tenant ID | Yes |
| `-db` | `database` | Database name; without it the service names the database after the tenant id (with the instance's tenant-database prefix, if configured). Older services require it | No |
| `-np` | `no-provision` | Skip admin provisioning of the current user (flag, no value) | No |
| `-sc` | `scratch` | Scratch tenant: the client-credentials client of the parent that runs the command becomes administrator (`TenantOwners`) of the new tenant; skips user provisioning. HTTP 403 for a user token or without `TenantManagement`; the client must be flagged `-apic` | No |
| `-b` | `blueprint` | Catalog blueprint applied while the tenant is created (`<Name>-<version>`, ids from `ListBlueprints`). One transaction: an unknown or failing blueprint ends the command with exit `-3` and the service's message ("Blueprint application failed: ..."), no tenant is left behind and no user is provisioned. Combines with `-db`, `--scratch`, `-np`; needs octo-cli with this option (SDK `IAssetServicesClient.CreateTenantAsync(child, db, scratch, blueprintId)`) | No |

#### Clean
Resets tenant to factory defaults by deleting CK and RT model.
```
octo-cli -c Clean -tid <tenantId> [-y]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-tid` | `tenantId` | Tenant ID | Yes |
| `-y` | `yes` | Skip confirmation prompt | No |

#### Attach
```
octo-cli -c Attach -tid <tenantId> -db <database>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-tid` | `tenantId` | Tenant ID | Yes |
| `-db` | `database` | Database name | Yes |

#### Delete
```
octo-cli -c Delete -tid <tenantId> [-y] [--disable-features]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-tid` | `tenantId` | Tenant ID | Yes |
| `-y` | `yes` | Skip confirmation prompt | No |
| `-df` | `disable-features` | Switch off every enabled capability (AI Services, Communication, Reporting, Stream Data) with the caller's token for that tenant, then delete. Requires `-y`. Activated archives are listed and keep the tenant undeleted. Child secret: `OCTO_CLI_CHILD_CLIENT_SECRET`, else `OCTO_CLI_CLIENT_SECRET` | No |

#### ClearCache
```
octo-cli -c ClearCache -tid <tenantId> [-y]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-tid` | `tenantId` | Tenant ID | Yes |
| `-y` | `yes` | Skip confirmation prompt | No |

#### UpdateSystemCkModel
```
octo-cli -c UpdateSystemCkModel -tid <tenantId>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-tid` | `tenantId` | Tenant ID | Yes |

### GraphQl
Sends one GraphQL query or mutation to `tenants/<tenant>/GraphQL` with the token for that tenant and writes the response JSON, unmodified, to standard output (banner and log lines go to standard error, so `| jq` and `ConvertFrom-Json` work). Replaces the scripts that read a token out of the context file and call the route with curl or Python. The token is chosen like for every tenant-addressed command: a token of the addressed tenant as is, a token of another tenant exchanged per tenant (cached); never the context token as a fallback. A root-tenant operator needs `ProvisionCurrentUser -ttid <tenant>` once per child tenant.
```
octo-cli -c GraphQl -tid <tenant> -q "{ constructionKit { models(first:1) { totalCount } } }"
octo-cli -c GraphQl -tid <tenant> -f query.graphql -vars @vars.json -on MyQuery
cat query.graphql | octo-cli --context <root-context> -c GraphQl -tid <tenant> -si | jq .data
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-tid` | `tenantId` | Tenant to query (default: the tenant of the context). | No |
| `-q` | `query` | Document text. | One of `-q`, `-f`, `-si` |
| `-f` | `file` | Document from a file. | One of `-q`, `-f`, `-si` |
| `-si` | `stdin` | Document from standard input (also used when input is piped and no other source is given). | One of `-q`, `-f`, `-si` |
| `-vars` | `variables` | Variables as JSON object or `@file`. | No |
| `-on` | `operationName` | Operation to run when the document has several. | No |

Exit codes: `0` success; `-5` GraphQL `errors` (body on standard error, nothing on standard output), missing or ambiguous document, invalid variables; `-4` not provisioned / denied / 403 (message names tenant and cause, nothing is sent); `-3` transport or 5xx. Mutations (for example `runtimeEntities { delete(...) }`) are sent as given: confirm before running them.<!-- developer-machine --> Over many tenants: `Invoke-OctoTenantSweep ... -IncludeOutput -CliArguments '-c','GraphQl','-tid','{tenant}','-q',$q` (see `tenant-tokens.md`).<!-- /developer-machine -->

### Models

#### ImportCk
Schedules import job for construction kit files. To wait for the job to complete, use `-w`.
```
octo-cli -c ImportCk -f <file> [-w]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-f` | `file` | File to import | Yes |
| `-w` | `wait` | Wait for import job to complete | No |

#### ImportRt
Schedules import job for runtime model files. To wait for the job to complete, use `-w`.
```
octo-cli -c ImportRt -f <file> [-r] [-w]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-f` | `file` | File to import (YAML format, see below) | Yes |
| `-r` | `replace` | Replace existing entities (flag, no value) | No |
| `-w` | `wait` | Wait for import job to complete | No |

##### ImportRt YAML Format

The import file uses a specific YAML structure.<!-- developer-machine --> Use `ck_explorer.py preflight <type> --for-import` to generate a template for any CK type with the correct ID format.<!-- /developer-machine -->

```yaml
$schema: https://schemas.meshmakers.cloud/runtime-model.schema.json
dependencies:
  - <ModelName-[major.minor,next-major)>        # e.g. System.Communication-[4.0,5.0)
entities:
  - rtId: <24-hex-character-id>                 # exactly 24 hex chars [0-9a-fA-F]
    ckTypeId: <Model/TypeName-TypeVersion>       # import format (see rules below)
    attributes:
      - id: <Model/AttributeName-AttrVersion>   # full CK attribute ID in import format
        value: <value>
    associations:                               # optional — links to other entities
      - roleId: <Model/RoleName-RoleVersion>    # association role in import format
        targetRtId: <24-hex-id>                 # rtId of the target entity
        targetCkTypeId: <Model/TypeName-TypeVersion>
```

**ImportRt ID format — `ModelName/TypeName-TypeVersion`:**

All IDs in ImportRt YAML (ckTypeId, attribute id, roleId, targetCkTypeId) use the **import format**: model name without version, type/attribute/role name WITH version suffix. This matches the format produced by `ExportRtByDeepGraph`.

| Format | Example | Used in |
|--------|---------|---------|
| Import format (correct for ImportRt) | `System.Communication/Pipeline-1` | ImportRt YAML |
| Fully versioned (CK model listings) | `System.Communication-3.0.0/Pipeline-1` | type listings with model version |
| Fully unversioned | `System.Communication/Pipeline` | runtime queries (GraphQL, MCP query tools) |

**Key rules:**
- **CK type IDs**: `System.Communication/Pipeline-1` (not `System.Communication-3.0.0/Pipeline-1`, not `System.Communication/Pipeline`)
- **Attribute IDs**: `System/Name-1`, `System.Communication/PipelineDefinition-1` (not camelCase property names like `name`)
- **Association role IDs**: `System/ParentChild-1`, `System.Communication/Executes-1`
- **Dependencies** use a version range: `ModelName-[major.minor,next-major)`
- **rtId** must be exactly 24 hex characters matching `^[0-9a-fA-F]{24}$` — letters like `g`-`z` are NOT valid hex

**Example — DataFlow + Pipeline with associations:**

```yaml
$schema: https://schemas.meshmakers.cloud/runtime-model.schema.json
dependencies:
  - System.Communication-[4.0,5.0)
entities:
  - rtId: aaa000000000000000000001
    ckTypeId: System.Communication/DataFlow-1
    attributes:
      - id: System/Name-1
        value: My Data Flow

  - rtId: aaa000000000000000000002
    ckTypeId: System.Communication/Pipeline-1
    associations:
      - roleId: System/ParentChild-1
        targetRtId: aaa000000000000000000001
        targetCkTypeId: System.Communication/DataFlow-1
      - roleId: System.Communication/Executes-1
        targetRtId: <adapter-rtId>
        targetCkTypeId: System.Communication/Adapter-1
    attributes:
      - id: System.Communication/DeploymentState-1
        value: 0
      - id: System/Name-1
        value: My Pipeline
      - id: System/Enabled-1
        value: true
      - id: System.Communication/PipelineDefinition-1
        value: >-
          triggers:
            - type: FromExecutePipelineCommand@1
          transformations:
            - type: GetRtEntitiesByType@1
              ckTypeId: SomeModel/SomeType
              take: 1000                  # bounded read; next page with skip
              targetPath: $.items
```

**Discovering attribute IDs:** the MCP tool `get_type_schema` shows the attributes and associations of a type.<!-- developer-machine --> On a developer machine, `ck_explorer.py preflight <type> --for-import` generates a ready-to-fill YAML template with the correct CK attribute IDs in import format; the standard preflight output (without `--for-import`) also shows the CK attribute ID alongside each property name.<!-- /developer-machine -->

##### ImportRt Troubleshooting

Import failures return a generic error: `Stream contains invalid runtime model so that the schema validation failed.` This message does not indicate which entity or field caused the failure. Common causes:

- **Wrong ID format:** Using fully versioned IDs (`System.Communication-3.0.0/Pipeline-1`) or fully unversioned IDs (`System.Communication/Pipeline`) instead of the import format (`System.Communication/Pipeline-1`).<!-- developer-machine --> Use `ck_explorer.py preflight <type> --for-import` to generate the correct format.<!-- /developer-machine -->
- **Wrong CK type name:** Using old/renamed types (e.g., `System.Communication/MeshPipeline` instead of `System.Communication/Pipeline`). Verify type names with the MCP tool `search_types`<!-- developer-machine --> or `ck_explorer.py types --model <model>`<!-- /developer-machine -->.
- **Wrong attribute ID format:** Using camelCase property names (`pipelineDefinition`) instead of CK attribute IDs (`System.Communication/PipelineDefinition-1`). Look up the correct IDs with the MCP tool `get_type_schema`<!-- developer-machine --> (or `ck_explorer.py preflight <type> --for-import`)<!-- /developer-machine -->.
- **Invalid rtId format:** Must be exactly 24 hex characters matching `^[0-9a-fA-F]{24}$`. Letters g-z are NOT hex. The error message gives no indication of which field failed — always validate rtIds before importing.
- **Missing required associations:** Some types require associations (e.g., Pipeline needs ParentChild to DataFlow and Executes to Adapter). Check with the MCP tool `get_type_schema`<!-- developer-machine --> or `ck_explorer.py preflight <type>`<!-- /developer-machine -->.
- **Missing dependency:** The `dependencies` list must include the CK model(s) used in the file with a valid version range.

**Debugging strategy:** Export an existing working entity with `ExportRtByDeepGraph` and compare the YAML structure to your import file. Try importing entities one at a time to isolate which entity fails.

#### ExportRtByQuery
Exports runtime entities matching a query. **Output is always a ZIP archive** regardless of the file extension specified.
```
octo-cli -c ExportRtByQuery -f <file> -q <queryId>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-f` | `file` | Output file (ZIP archive) | Yes |
| `-q` | `queryId` | Query ID for export | Yes |

#### ExportRtByDeepGraph
Exports runtime entities by following associations from a starting entity. **Output is always a ZIP archive** regardless of the file extension specified — even if you use `.yaml` as the extension, the output is a ZIP containing YAML file(s).
```
octo-cli -c ExportRtByDeepGraph -f <file> -id <runtime-identifiers> -t <ckTypeId>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-f` | `file` | Output file (ZIP archive) | Yes |
| `-id` | `runtime-identifiers` | Semicolon-separated list of RtIds | Yes |
| `-t` | `ckTypeId` | CK type ID as starting point | Yes |

To extract the YAML from the ZIP:
```bash
python3 -c "import zipfile, sys; z=zipfile.ZipFile(sys.argv[1]); [print(z.read(n).decode()) for n in z.namelist()]" export.zip
```

### CK Catalog / Library Management

Browse CK model catalogs, check dependencies/upgrades, import models, and report installed-library status. Import, `FixAll`, catalog refresh and the blueprint install/update/uninstall commands require scope `octo_api` **and** the tenant role **DataModelManagement** (since r3.5.67; the scope `octo_api.data_model_management` alone is no longer enough). A caller without the role gets `403` with code `DataModelManagementRequired`; an administrator of the tenant grants it with `AddUserToRole -un <user> -r DataModelManagement` (users) or `AddClientToRole -id <clientId> -r DataModelManagement` (client-credentials clients; the client needs a new token afterwards).

#### ListCatalogs
Lists available CK model catalog sources. No arguments.
```
octo-cli -c ListCatalogs
```

#### ListCatalogModels
```
octo-cli -c ListCatalogModels [-cn <catalogName>] [-q <search>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-cn` | `catalogName` | Catalog name to filter by | No |
| `-q` | `search` | Search term | No |

#### CheckDependencies
Shows the dependency tree for a CK model from a catalog.
```
octo-cli -c CheckDependencies -cn <catalogName> -m <modelId>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-cn` | `catalogName` | Catalog name | Yes |
| `-m` | `modelId` | Model ID (e.g. `Industry.Energy-2.0.0`) | Yes |

#### CheckUpgrade
Pre-flight check for a CK model upgrade/migration. Same flags as `CheckDependencies`.
```
octo-cli -c CheckUpgrade -cn <catalogName> -m <modelId>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-cn` | `catalogName` | Catalog name | Yes |
| `-m` | `modelId` | Model ID (e.g. `Industry.Energy-2.0.0`) | Yes |

#### LibraryStatus
Shows installed CK model libraries with catalog availability and update status. Tolerant of broken catalog deps: affected rows carry `UnresolvedDependencies` + `HasCatalogInconsistency` instead of failing the whole response.
```
octo-cli -c LibraryStatus [-na] [-io]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-na` | `needs-action` | Show only models that need action | No |
| `-io` | `installed-only` | Show only installed models | No |

The column `INDEXES` says whether the database holds the indexes the installed model declares: `ok`, `<n> failed, <m> missing`, `unknown` (not readable, or an asset repository that is too old to report them; never read it as ok) or `-` (not installed or not `Available`). It changes neither STATE nor ACTION, and `-na` does not list a model because of it.

#### GetIndexStates
Lists the indexes declared by the CK models of the tenant that failed, are missing or have an unknown state. A failed index build does not fail a model import, so run it after an import or update, above all when a unique index matters. Read-only.
```
octo-cli -c GetIndexStates [-m <modelName>] [-t <ckTypeId>] [-all] [-j]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-m` | `modelName` | Only this model, name **without version**, case-sensitive (e.g. `Energy`) | No |
| `-t` | `ckTypeId` | Only this type, without the model version (e.g. `Energy/MeteringPoint`) | No |
| `-all` | `all` | List every declared index, also the applied ones | No |
| `-j` | `json` | One JSON object with the counts, `allCollectionsRead` and `items` | No |

- **Exit codes:** `0` nothing found; `-14` at least one index failed or missing; `-15` none known to be, but a collection could not be read; `-5` no type was checked (misspelled name, a model name with a version, or no `Available` model); `-3` refused, or the asset repository is too old. Linux and macOS shells show `-14` as 242 and `-15` as 241, Git Bash on Windows shows 127 for every negative code (use the JSON there).
- **Fine only when** `failedCount` and `missingCount` are 0 **and** `allCollectionsRead` is `true`.
- **Repair:** clean the duplicates first when a unique index failed, then import a **new version** of the model (raising the version is enough). Importing the installed version again (also with `forceBreakingUpdate`), `ClearCache`, a service restart or a blueprint reinstall builds no index. A service-managed model (`System`, `System.*`) cannot be imported by hand; its index needs a release of the owning service.
- MCP: `get_ck_index_states`. Not the same as the upgrade of the paging indexes.

#### ImportFromCatalog
Imports one or more CK models from a catalog with all dependencies. Background job — use `-w` to wait. The tenant upgrade guard refuses an import that would break an installed model (`CK_UPGRADE_BLOCKED`) unless `-f`.
```
octo-cli -c ImportFromCatalog -cn <catalogName> -m <modelId> [-w]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-cn` | `catalogName` | Catalog name | Yes |
| `-m` | `modelId` | Model ID (e.g. `Industry.Energy-2.0.0`) or a **comma-separated list** imported as one guarded set | Yes |
| `-w` | `wait` | Wait for the import job to complete | No |

**Models that pin each other exactly** (e.g. Basic, Industry.Basic, Industry.Energy, Industry.Fluid, Industry.Maintenance, Industry.Manufacturing) block each other when imported one by one. Import them together without `-f`:
```
octo-cli -c ImportFromCatalog -cn PublicGitHubCatalog -m Basic-2.5.0,Industry.Basic-2.6.0,Industry.Energy-3.6.0,Industry.Fluid-2.5.0,Industry.Maintenance-2.5.0,Industry.Manufacturing-2.6.0 -w
```
The CLI sends one `ResolveDependenciesBatch` and one `ImportFromCatalogBatch` (one job) and orders the set by dependency itself, whatever the order of the list. A blocked single import prints a ready-to-run joint command (requested models + the `suggestedDependentUpdate` of the blockers) — run that instead of `-f`; `-f` is not a safe workaround (a failing forced job can leave models `ResolveFailed`).

#### RefreshCatalogs
Refreshes CK model catalog caches (blueprint catalogs: `RefreshBlueprintCatalogs`).
```
octo-cli -c RefreshCatalogs [-cn <catalogName>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-cn` | `catalogName` | Catalog name to refresh (refreshes all if omitted) | No |

#### FixAll
Imports all CK models that need update or fix. Blocked rows with a catalog update are tried together (models blocked only by each other are imported in one batch); FixAll never forces. Background job.
```
octo-cli -c FixAll [-w] [-y]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-w` | `wait` | Wait for the import job to complete | No |
| `-y` | `yes` | Skip confirmation prompt | No |

### Blueprints

Blueprints package CK models + seed data and install/update/uninstall them per tenant. Blueprint state is stored tenant-locally in `System/BlueprintInstallation` and `System/BlueprintHistory` (System CK 2.2.0); `System/BlueprintBackup` holds the values an update overwrote, only where the installation saves them. The blueprint folder name equals `blueprintId.Name` (no version suffix; the version lives in `blueprint.yaml`). History/preview/update used to live in `octo-bpm` (now removed there). `octo-bpm` (authoring CLI) has `new`, `validate`, `pack`, `list`, `version`, `catalogs`, `get`, `publish`, `unpublish`, `config`; `unpublish` removes a blueprint/version from a catalog (inverse of `publish`; dry-run unless `-f`; `-r <version>` for one version, omit `-r` for all).

#### ListBlueprints
Lists blueprints available across configured catalogs. No arguments.
```
octo-cli -c ListBlueprints
```

#### RefreshBlueprintCatalogs
Refreshes the blueprint catalog caches at the asset repository (always forced, no service restart). `RefreshCatalogs` covers CK model catalogs only. Needs the tenant role `DataModelManagement`. A catalog that fails is reported as Failed without aborting the others; the command then exits non-zero. MCP tool: `refresh_blueprint_catalogs` (optional `catalogName`; returns the result per catalog, `isSuccess: false` when one failed, `errorCode: CatalogNotFound` for an unknown name).
```
octo-cli -c RefreshBlueprintCatalogs [-cn <catalogName>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-cn` | `catalogName` | Blueprint catalog to refresh, e.g. `LocalFileSystemBlueprintCatalog` (refreshes all if omitted) | No |

#### ListBlueprintInstallations
Lists blueprints currently installed on the active tenant (distinct from the catalog list above). No arguments.
```
octo-cli -c ListBlueprintInstallations
```

#### GetBlueprintHistory
Shows the blueprint application history for the current tenant (modes `Initial`, `Update`, `Migration`, `ReApply`; an uninstall writes no entry). No arguments.
```
octo-cli -c GetBlueprintHistory
```

#### InstallBlueprint
Installs a blueprint into the current tenant. CK models are loaded and seed data imported via upsert.
```
octo-cli -c InstallBlueprint -b <blueprintId> [-f] [-aws]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-b` | `blueprintId` | Fully-qualified blueprint id, e.g. `MyBlueprint-1.0.0` | Yes |
| `-f` | `force` | Re-apply seed data via upsert even if the same version is recorded (recovery) | No |
| `-aws` | `allow-without-snapshot` | Install also when the overwritten values cannot be saved; see `UpdateBlueprint` | No |

#### PreviewBlueprintUpdate
Previews the changes an update would make without applying them.
```
octo-cli -c PreviewBlueprintUpdate -tv <targetVersion> [-m <updateMode>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-tv` | `targetVersion` | Fully-qualified target blueprint id, e.g. `MyBlueprint-2.0.0` | Yes |
| `-m` | `updateMode` | `Safe`, `Merge` (default), `Full`, or `Migration` | No |

Also for a blueprint that is **not installed** on the tenant (adoption, AB#8256): the seed is diffed against the tenant's entities
by rtId, whatever their blueprint source - adds, updates with the changed attributes, unchanged, tenant-owned skipped; nothing
is deleted. `BlankedAttributes` lists tenant values the seed would empty: the install keeps those tenant values, they are not
part of the update. `InstallBlueprint` then applies exactly the listed adds and updates and records the installation. Run it
before installing a blueprint into a tenant that already holds its content (manual `ImportRt`). Older services answer with a
placeholder (`EntitiesToAdd 1`, no changes, warning "fresh application").

`BlankedAttributes` (printed as a table, values never shown - only kind and size) and its `Reason`:

| Reason | Meaning |
|---|---|
| `SeedEmpty` | The seed value is empty (`null`, `""`, empty array, empty record). Only then - a non-empty seed is never `SeedEmpty` (AB#8263). |
| `SeedEmptiesJsonField` | The seed is a non-empty JSON text (a configuration in a string attribute, e.g. a dashboard widget `Config`) with an empty string where the tenant's JSON has a filled one. `Incoming` names the first such field: `string (184 chars), empties $.valueAttribute`. The tenant value wins because that field may be a credential. |
| `SeedOmitted` | The seed does not declare the attribute. |
| `ResetToDefault` | The seed omits an attribute with a CK default and the tenant value differs from it; `Incoming` is `default (<value>)`. |

**Forcing the seed value.** A listed attribute keeps the tenant value unless it is confirmed on `UpdateBlueprint`:
`--confirm-blanking <rtId>:<attribute>` (repeatable, one entity/attribute pair each; the preview prints the exact argument) or
`--allow-blanking` for every listed one. A confirmed attribute takes the whole seed value. `InstallBlueprint` has no confirmation
flag: after an adoption install that kept a value, run `UpdateBlueprint -tv <same blueprint id> --confirm-blanking <rtId>:<attribute>`
against the now installed version. Confirm a `SeedEmptiesJsonField` attribute when the new seed clears that field on purpose
(a widget switched from a query value to a formula); keep it when the field is a credential the tenant filled. Confirm related
attributes together (e.g. a widget's `Config` and its emptied `DataSourceRtId`), otherwise the entity is half old, half new.

#### UpdateBlueprint
Applies a blueprint update to the active tenant.
```
octo-cli -c UpdateBlueprint -tv <targetVersion> [-m <updateMode>] [-dr] [-aws]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-tv` | `targetVersion` | Fully-qualified target blueprint id | Yes |
| `-m` | `updateMode` | `Safe`, `Merge` (default), `Full`, or `Migration` | No |
| `-dr` | `dry-run` | Simulate the update without persisting changes | No |
| `-cb` | `confirm-blanking` | `<rtId>:<attribute>` - take the seed value for this attribute although the preview lists it under `BlankedAttributes` (repeatable) | No |
| `-ab` | `allow-blanking` | Take the seed value for every listed blanked attribute (loud warning; prefer `--confirm-blanking`) | No |
| `-aws` | `allow-without-snapshot` | Update also when the overwritten values cannot be saved: there is then no way back to them. An older asset repository ignores it | No |

**Can it be undone, and which values did it overwrite.** Preview, update (also `-dr`) and install answer with a verdict, in the JSON as
`reversibility`: yes, no with one line per cause, or not known (`null`: an older asset repository; never read it as yes). It changes
no exit code. Causes: `NoSnapshot`, `SnapshotTooLarge`, `MigrationMode`, `CkMigration`, `ArchiveChange`,
`PreviousVersionRejectsCkModel`, `PreviousVersionUnavailable`; new ones can follow. `notRestorable` names attributes whose old value is
lost. Where the installation has it switched on (`OCTO_BLUEPRINTSNAPSHOTS__ENABLED` at the asset repository, off by default), the
overwritten values are saved before the first change and the output names the snapshot id. When they cannot be saved, or another
update of the blueprint runs, the operation stops with a code, and the message says whether something was changed:

| Code | Next step |
|---|---|
| `BLUEPRINT_UPDATE_RUNNING` | Another update of the blueprint runs: wait, then repeat |
| `BLUEPRINT_SNAPSHOT_TOO_LARGE`, `BLUEPRINT_SNAPSHOT_FAILED` | Ask the user; with a dump taken, repeat with `--allow-without-snapshot` |

**No command undoes an update.** Snapshots only show the old values. Take a dump directly before the update;
the only complete way back is to restore it. The restore replaces the whole tenant: everything written after the dump is lost, also data
received from other systems.
```
octo-cli -c Dump -tid <tenantId> -f ./before-update.tar.gz
octo-cli -c Restore -tid <tenantId> -db <database> -f ./before-update.tar.gz -w
```
A `*.tar.gz` holds the MongoDB data only. With stream-data archives dump with `--include-archive-data` (`*.octobak.zip`) and
restore with `--restore-archive-data`.

#### ListBlueprintSnapshots
Lists the snapshots of the tenant, newest first, without the values: id, blueprint, from, to, time, state, reversible. Read-only.
```
octo-cli -c ListBlueprintSnapshots [-n <blueprintName>] [-j]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `name` | Only this blueprint, name without version | No |
| `-j` | `json` | JSON array | No |

An empty list does not mean that no update ran: the installation may save nothing. `Pending` = the update still runs, or it failed. The
newest 5 snapshots per blueprint are kept (configurable); uninstalling the blueprint deletes them.

#### GetBlueprintSnapshot
Shows one snapshot: per entity and attribute the value before the update and the value it wrote. Read-only.
```
octo-cli -c GetBlueprintSnapshot -id <snapshotId> [-sk <skip>] [-t <take>] [-j]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `snapshotId` | Id from `ListBlueprintSnapshots` or the output of the update | Yes |
| `-sk` | `skip` | Entities to skip | No |
| `-t` | `take` | Entities to show, 1 to 1000 (default 100) | No |
| `-j` | `json` | JSON object | No |

A missing value names its reason: `(no value)`, `(not saved)`, `(not shown)` (a Secret or another attribute no query returns), `(not written)`.
`NOT SHOWN COMPLETELY` (`isIncomplete`): the caller may not read every type in it. The values can be confidential: show the user
only what the question needs. Both commands need the tenant role `DataModelManagement`; an older asset repository ends them with exit
`-3`. MCP: `list_blueprint_snapshots`, `get_blueprint_snapshot` (the second is refused for every agent mandate).

#### UninstallBlueprint
Removes a blueprint from the active tenant. **Destructive.**
```
octo-cli -c UninstallBlueprint -n <blueprintName> [-c] [-y]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `blueprintName` | Blueprint name without version, e.g. `MyBlueprint` | Yes |
| `-c` | `cascade` | Also uninstall blueprints that depend on the target, and orphan dependencies | No |
| `-y` | `yes` | Skip confirmation prompt | No |

### Time Series / Stream-Data Archives

`EnableStreamData` loads the `System.StreamData` CK model (`Archive` abstract → `RawArchive` / `RollupArchive` / `TimeRangeArchive`, backed by CrateDB). Archive lifecycle mutations require the **StreamDataAdminRole** (auto-provisioned in every tenant alongside `StreamDataWriterRole` / `StreamDataReaderRole`). All `-id` values are the runtime id of the relevant `CkArchive` entity. DateTime args are ISO-8601, parsed as UTC.

#### EnableStreamData
Enable stream data services for the current tenant. No arguments.
```
octo-cli -c EnableStreamData
```

#### DisableStreamData
Disable stream data services for the current tenant. No arguments.
```
octo-cli -c DisableStreamData
```

#### ActivateArchive
Provisions the per-archive CrateDB table and transitions the archive to Activated. Run once after rt-importing the archive entity.
```
octo-cli -c ActivateArchive -id <rtId>
```

#### EnableArchive
Re-enables a previously disabled archive (Disabled → Activated). Re-validates column paths; no DDL. Allowed only from Disabled.
```
octo-cli -c EnableArchive -id <rtId>
```

#### DisableArchive
Disables an archive (→ Disabled, data preserved). Allowed only from Activated.
```
octo-cli -c DisableArchive -id <rtId>
```

#### RetryArchiveActivation
Retries activation after a previous DDL failure. Allowed only from Failed.
```
octo-cli -c RetryArchiveActivation -id <rtId>
```

#### DeleteArchive
Drops the per-archive CrateDB table and soft-deletes the archive entity. **Destructive — historical data is lost.**
```
octo-cli -c DeleteArchive -id <rtId> [-y]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Runtime id of the `CkArchive` entity to delete | Yes |
| `-y` | `yes` | Skip confirmation prompt | No |

#### ListRollupsForArchive
Lists every rollup archive attached to a source archive (runtime id, status, schedule, watermark, freeze state, reference time zone and day start).
```
octo-cli -c ListRollupsForArchive -id <archiveRtId>
```
Each line ends with `timeZone=<IANA id>, dayStart=<HH:mm>` (AB#7362): a gas-day rollup reads `timeZone=Europe/Vienna, dayStart=06:00` (days of 23/24/25 hours across DST); `dayStart=00:00` is midnight days; `<none>` means no reference time zone (fixed-size UTC buckets) or a server that does not report it.

#### FreezeRollupArchive
Freezes a rollup archive at a timestamp. Monotonic — rejected if the new value is earlier than the current FrozenUntil. The orchestrator stops producing buckets whose bucketEnd falls in the frozen range; already-aggregated rows are preserved.
```
octo-cli -c FreezeRollupArchive -id <rtId> -u <until>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Runtime id of the `CkRollupArchive` entity to freeze | Yes |
| `-u` | `until` | Inclusive upper bound, ISO-8601 (e.g. `2026-05-11T14:00:00Z`) | Yes |

#### UnfreezeRollupArchive
Clears FrozenUntil on a rollup archive. Idempotent.
```
octo-cli -c UnfreezeRollupArchive -id <rtId> [-ag]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Runtime id of the `CkRollupArchive` entity to unfreeze | Yes |
| `-ag` | `acceptGaps` | Acknowledge that unfreezing may produce visible gaps once the orchestrator catches up | No |

#### RewindRollupWatermark
Resets the rollup's watermark (truncated down to the bucket boundary) so subsequent orchestrator ticks re-aggregate the rewound range. **Destructive — rows in that range are temporarily out of sync until the orchestrator catches up.**
```
octo-cli -c RewindRollupWatermark -id <rtId> -t <toBucketEnd>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Runtime id of the `CkRollupArchive` entity to rewind | Yes |
| `-t` | `toBucketEnd` | Target bucket-end (exclusive), ISO-8601; truncated down to the bucket boundary | Yes |

### Operations of Asynchronous CK Methods

A CK method declared `execution.mode: async` (e.g. `System.Bot/TenantRepository.Dump-1`, started by `Dump`) returns an operation handle; its state, progress and result are read through `runtime.operations` of the tenant of the context. Both commands write only the answer to standard output (banner and logs, incl. the `-w` progress, go to standard error), so `-j` can be piped to `jq`. The caller who started an operation and tenant administrators can read it; operations are kept 7 days after they ended by default (configurable on the platform). An unknown, expired or foreign id is `OPERATION_NOT_FOUND` (exit -3). Operations cannot be cancelled.

#### GetOperation
Shows one operation: state, stage, percent, stage parameters (e.g. `jobId`), result (JSON) or error (code + parameters), timestamps. Read only.
```
octo-cli -c GetOperation -id <operationId> [-w] [-j]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `operationId` | Id of the operation (printed by the command that started it, e.g. `Dump`) | Yes |
| `-w` | `wait` | Wait until the operation has succeeded or failed, printing its progress; exit -3 when it failed (Ctrl+C only stops waiting) | No |
| `-j` | `json` | Output the operation as JSON | No |

#### ListOperations
Lists operations of asynchronous CK methods, newest first: the caller's own, or every caller's with `-a`. Read only.
```
octo-cli -c ListOperations [-m <methodId>] [-s <state>] [-since <time>] [-a] [-sk <n>] [-t <n>] [-j]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-m` | `methodId` | Only operations of this method, e.g. `System.Bot/TenantRepository.Dump-1` | No |
| `-s` | `state` | `Accepted`, `Running`, `Succeeded` or `Failed` | No |
| `-since` | `since` | Only operations accepted at or after this time (ISO 8601, UTC without offset) | No |
| `-a` | `allOwners` | Every caller's operations (tenant administrators; otherwise `OPERATION_QUERY_REFUSED`) | No |
| `-sk` | `skip` | Number of operations to skip (default 0) | No |
| `-t` | `take` | Page size 1–200 (default 50) | No |
| `-j` | `json` | Output the page as JSON | No |

### Fixup Scripts

#### CreateFixupScript
```
octo-cli -c CreateFixupScript -e <enabled> -n <name> -f <file> -o <orderNumber> [-r]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-e` | `enabled` | `true` or `false` | Yes |
| `-n` | `name` | Script name | Yes |
| `-f` | `file` | Script file to import | Yes |
| `-o` | `orderNumber` | Execution order number | Yes |
| `-r` | `replace` | Replace existing script (flag, no value) | No |

---

## Bot Services

### Tenant Backup

#### Dump
Dumps a tenant to a file and downloads it; always waits for the dump.
```
octo-cli -c Dump -tid <tenantId> -f <file> [-iad]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-tid` | `tenantId` | Tenant ID | Yes |
| `-f` | `file` | Backup file (`*.tar.gz`, or `*.octobak.zip` with `-iad`) | Yes |
| `-iad` | `include-archive-data` | Also bundle the CrateDB archive rows (larger `*.octobak.zip`) | No |

- **Tenant of the context** (`-tid` = the context's tenant): runs the asynchronous CK method `System.Bot/TenantRepository.Dump-1` — prints `Dump operation '<operationId>' accepted`, then one progress line per change (state, stage `QUEUED` / `DUMPING_DATABASE` / `EXPORTING_ARCHIVES` / `STORING_ARTIFACT`, percent, `jobId`), waits `retryAfterSeconds` between reads, then downloads the result's job. Re-read later with `GetOperation -id <operationId>`.
- **Fallback to the job API** (as older versions): when the asset repository rejects the method document (no System.Bot 3.7.0 / no operation handles) or no handler is live (`METHOD_HANDLER_NOT_AVAILABLE`), and always for another tenant (e.g. a child tenant from the parent's context — the method runs only with a token of its own tenant).
- **Failures** (exit -3, nothing downloaded): `DUMP_FAILED` (`jobId`, maybe `reason=another-dump-running`), `DUMP_INTERRUPTED`, `METHOD_OUTCOME_UNKNOWN` (`reason=handler-lost`: the bot service stopped; start a new dump), `METHOD_FORBIDDEN` (needs `TenantManagement`).

#### Restore
Restores a tenant from a dump file. To wait for the job to complete, use `-w`.
```
octo-cli -c Restore -tid <tenantId> -db <database> -f <file> [-oldDb <oldDatabaseName>] [-w]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-tid` | `tenantId` | Tenant ID | Yes |
| `-db` | `database` | Database name | Yes |
| `-f` | `file` | Backup file (*.tar.gz) | Yes |
| `-oldDb` | `oldDatabaseName` | Old database name (if different) | No |
| `-w` | `wait` | Wait for restore job to complete | No |

- Runs through the job API (`Restore-1` does not report failed archives, unchecked rollups and warnings yet). Its job status
  read is deprecated: the command logs one warning naming `GET system/v1/jobs` (expected, no action needed).

#### Job API and the asynchronous methods (bot service)
The bot job API `system/v1/jobs` is deprecated. In the tenant of the context `Dump`, `ExportArchiveData` and
`ImportArchiveData` run through the asynchronous methods `System.Bot/TenantRepository.Dump-1`, `ExportArchiveData-1` and
`ImportArchiveData-1`: they print `<Kind> operation '<operationId>' accepted` and the progress, read no job status, and
download from `<tenant>/v1/jobs/download`. `ImportArchiveData` without `-w` ends after the start (follow it with
`GetOperation -id <operationId> -w`). Another tenant (`-tid <child>` from the parent's context) and a service without the
method use the job API. A command that calls a deprecated job endpoint (`Restore`, `ImportCk`, `ImportRt`, `ExportRt*`,
`RunFixupScripts`, `FixAll`, `ImportFromCatalog`, `ReprotectSecrets`, `RestoreSecretSweepDump`) logs one warning per
endpoint; the command still works.

#### RunFixupScripts
Runs fixup scripts for current tenant. To wait for the job to complete, use `-w`.
```
octo-cli -c RunFixupScripts [-w]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-w` | `wait` | Wait for fixup scripts job to complete | No |

### Paging Index Upgrade

A tenant database can still hold paging indexes in the old form, for example after a restore of an old dump. `GetIndexUpgradeState` shows them, `StartIndexUpgrade` starts the job that rebuilds them. Both run the CK methods `System.Bot/TenantRepository.GetIndexUpgradeState-1` and `StartIndexUpgrade-1` in the tenant of the context, which needs **System.Bot 3.11.0 or newer** and a running bot service; the target tenant does not. There is no fallback to another API. They cover only the paging indexes, not every index a model declares.

**Who reaches which tenant** (role `TenantManagement` in the tenant of the context):

| Login | State | Start while the build window is open | Start while the build window is closed or switched off |
|---|---|---|---|
| User of the system tenant | Every tenant | Every tenant | Every tenant |
| User of another tenant | Own tenant and direct children | Own tenant and direct children | Refused: `INDEX_UPGRADE_WINDOW_CLOSED` |
| Client credentials or delegated token | Tenant of the context only | Tenant of the context only | Refused: `INDEX_UPGRADE_WINDOW_CLOSED` |

Any other target is refused with `METHOD_FORBIDDEN`, whether the tenant exists or not.

#### GetIndexUpgradeState
Shows whether the paging indexes are upgraded, how the last upgrade ended and whether a job is pending or running. Read only.
```
octo-cli -c GetIndexUpgradeState [-tid <tenantId> | -all] [-j]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-tid` | `tenantId` | Tenant to read (default: the tenant of the context); not together with `-all` | No |
| `-all` | `all` | Every tenant of the installation (context of the system tenant), or the tenant of the context and its direct children (any other context) | No |
| `-j` | `json` | Output the states as JSON | No |

- **Reasons of a collection that is not upgraded:** `Managed` (the next upgrade changes it), `ModelNotAvailable` (no upgrade can change it until the named model is Available), `Orphaned` (no type uses the collection, no upgrade can change it), `Unknown` (the model data could not be read).
- **0 of 0 collections** counts as upgraded, but means that the database is empty or missing, for example after a failed restore.
- **`-all`** lists a tenant that cannot be read with its reason, reads the others all the same and then ends with exit -3. The text output of `-all` names only the collections that are not upgraded; the JSON output names all of them.
- **`-j`** always prints an array, also for one tenant. Fields per tenant: `tenantId`, `notReadReason`, `isUpgraded`, `legacyIndexCount`, `jobId`, `jobState`, `lastRun` (`status`, `trigger`, `jobId`, `startedAt`, `endedAt`, `durationMs`, `error`, `warning`) and `collections` (`collectionName`, `isUpgraded`, `legacyIndexCount`, `upgradedIndexCount`, `legacyCategory`, `modelId`). Standard output carries only the answer, logs go to standard error. A refused call for one tenant prints nothing to standard output.
- **Exit codes:** 0 read; -3 refused, not available, or at least one tenant of `-all` not read; -5 `-all` together with `-tid`.

#### StartIndexUpgrade
Starts the upgrade of one tenant at once, prints the job id and does not wait. Mutating: ask the user first.
```
octo-cli -c StartIndexUpgrade -tid <tenantId>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-tid` | `tenantId` | Tenant to upgrade; must be named, also for the tenant of the context | Yes |

> **Do not start by hand on a shared staging or production cluster** before an octo-mesh chart with the value `services.bot.indexUpgrade.maxConcurrent` is deployed there. Closing the build window does not stop a job started by hand; only the value 0 does, and an older chart cannot set it. The CLI cannot check this. The rebuild of a large collection slows down every tenant of the installation, so on a production installation get the same approval as for opening the build window.

- **Follow the job** with `GetIndexUpgradeState -tid <tenantId>`; there is no `-w`.
- **A job is already pending or running:** a caller who may start gets the id of that job and the note that no second job was created. While the build window is closed, everyone except a user of the system tenant gets `INDEX_UPGRADE_WINDOW_CLOSED` instead, **without a hint at the job** (the command help does not say this). The job is kept: check with `GetIndexUpgradeState` before you conclude that nothing runs.
- **`INDEX_UPGRADE_SWITCHED_OFF`:** the installation runs with `maxConcurrent` 0. Nobody can start, not even a user of the system tenant; the state can still be read.
- **Exit codes:** 0 started, or the existing job reported; -3 refused or not available (no job was created); -5 blank tenant id.

---

## Communication Services

All communication commands accept plain runtime object IDs — the SDK handles composite RtEntityId construction internally. Most flags have a short form (shown in the tables); `--json` is `-j`, `--identifier` is `-id`. `GetAdapters` / `GetDeploymentSites` return human-readable enum names (e.g. `Online`, `Offline`), not integers.

#### EnableCommunication
Enables communication controller for current tenant. No arguments.
```
octo-cli -c EnableCommunication
```

#### DisableCommunication
Disables communication controller for current tenant. No arguments.
```
octo-cli -c DisableCommunication
```

### Adapters

#### GetAdapters
Gets all adapters for the current tenant.
```
octo-cli -c GetAdapters [-j]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-j` | `json` | Output as raw JSON | No |

#### GetAdapter
Get adapter configuration, including linked pipelines. Credentials in the adapter and pipeline configurations (members named like password, secret, apiKey, accessToken, privateKey, connectionString) are **masked by default**.
```
octo-cli -c GetAdapter -id <rtId> [-j]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Runtime object ID of the adapter | Yes |
| `-j` | `json` | Output as raw JSON | No |
| `-ss` | `show-secrets` | Print the credentials in clear text. **Never in an agent session** (the output lands in the transcript). Here `-ss` is `--show-secrets`, not the `--secret-stdin` of the login and client commands. | No |

#### GetAdapterNodes
Aggregated node descriptors from all connected adapters.
```
octo-cli -c GetAdapterNodes [-j]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-j` | `json` | Output as raw JSON | No |

#### GetPipelineSchema
Get the JSON Schema describing valid pipeline YAML for an adapter. The schema defines all available node types and their configuration properties.
```
octo-cli -c GetPipelineSchema -aid <rtId> [-o <path>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-aid` | `adapterId` | Runtime object ID of the adapter | Yes |
| `-o` | `outputFile` | File path to write the schema to | No |

#### GetDeploymentSites
Gets all deployment sites (formerly "pools") of the current tenant. Renamed from `GetPools` (AB#4924).
```
octo-cli -c GetDeploymentSites [-j]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-j` | `json` | Output as raw JSON | No |

> **Note:** There is no manual adapter-deploy command. The legacy `DeployAdapter`, `GetPool`, `DeployPoolAdapters`, and `UndeployPoolAdapters` were removed (2026-05-13); adapters are Helm-deployed by the Communication Operator when a deployment site is deployed. Use the **Workloads** commands below to (re)deploy adapter/application workloads.

#### DeployDeploymentSite
Triggers the deploy of a deployment site. The Communication Operator creates the deployment site resources; workloads are deployed separately with `DeployWorkload`.
```
octo-cli -c DeployDeploymentSite -id <deploymentSiteRtId>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `deploymentSiteRtId` | Runtime object ID of the deployment site | Yes |

#### UndeployDeploymentSite
Undeploys a deployment site; the operator removes its resources once nothing runs in it. Asks for confirmation unless `-y` is given.
```
octo-cli -c UndeployDeploymentSite -id <deploymentSiteRtId> [-y]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `deploymentSiteRtId` | Runtime object ID of the deployment site | Yes |
| `-y` | `yes` | Skip the confirmation prompt | No |

> **Order matters (live-verified 2026-06-10):** on a freshly comm-enabled tenant the deployment site starts `Undeployed`. `DeployWorkload` triggers fired while the deployment site is undeployed are **silently lost** — the workload's DeploymentState sits in `Pending` forever with no pod and no error. Deploy the deployment site first (`DeployDeploymentSite -id <deploymentSiteRtId>`, the default site of a new tenant is `670000000000000000000001`; `GetDeploymentSites -j` then shows `Online`/`Deployed`), then (re-)run `DeployWorkload -id <adapterRtId>`.

### Pipelines

#### GetPipelineStatus
Get the deployment state of a pipeline.
```
octo-cli -c GetPipelineStatus -id <rtId> [-j]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Runtime object ID of the pipeline | Yes |
| `-j` | `json` | Output as raw JSON | No |

#### DeployPipeline
Deploy a pipeline definition to the corresponding adapter.
```
octo-cli -c DeployPipeline -aid <rtId> -pid <rtId> -f <path>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-aid` | `adapterId` | Runtime object ID of the adapter | Yes |
| `-pid` | `pipelineId` | Runtime object ID of the pipeline | Yes |
| `-f` | `file` | Path to the pipeline definition file (YAML/JSON) | Yes |

#### ExecutePipeline
Execute a pipeline. Returns an execution ID and metadata.
```
octo-cli -c ExecutePipeline -id <rtId> [-f <path>]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Runtime object ID of the pipeline | Yes |
| `-f` | `inputFile` | Path to a pipeline input file | No |

#### GetPipelineExecutions
List execution history for a pipeline (status, duration, errors).
```
octo-cli -c GetPipelineExecutions -id <rtId> [-j]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Runtime object ID of the pipeline | Yes |
| `-j` | `json` | Output as raw JSON | No |

#### GetLatestPipelineExecution
Get the most recent execution for a pipeline.
```
octo-cli -c GetLatestPipelineExecution -id <rtId> [-j]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Runtime object ID of the pipeline | Yes |
| `-j` | `json` | Output as raw JSON | No |

#### GetPipelineDebugPoints
Get the debug node tree for a specific pipeline execution.
```
octo-cli -c GetPipelineDebugPoints -id <rtId> -eid <guid> [-j]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Runtime object ID of the pipeline | Yes |
| `-eid` | `executionId` | GUID of the execution to inspect | Yes |
| `-j` | `json` | Output as raw JSON | No |

#### GetPipelineDebug
Gets a pipeline's debug-capture state (independent of executing it).
```
octo-cli -c GetPipelineDebug -id <rtId> [-j]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Runtime object ID of the pipeline | Yes |
| `-j` | `json` | Output as raw JSON | No |

#### SetPipelineDebug
Enables or disables debug capture for a pipeline.
```
octo-cli -c SetPipelineDebug -id <rtId> -e <enabled>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Runtime object ID of the pipeline | Yes |
| `-e` | `enabled` | `true` to enable debug capture, `false` to disable | Yes |

#### MovePipelines
Reassigns one or more pipelines from their current adapter to a new target adapter. Each pipeline is moved atomically; per-pipeline failures do not abort the batch (results print line by line, the command exits non-zero if any fail). Source and target adapter must share the same CkTypeId.
```
octo-cli -c MovePipelines -ids <rtId,rtId,...> -aid <rtId> [-rd] [-y]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-ids` | `pipelineRtIds` | Comma-separated list of pipeline runtime object IDs to move | Yes |
| `-aid` | `targetAdapterRtId` | Runtime object ID of the new owning adapter | Yes |
| `-rd` | `redeploy` | Re-deploy each pipeline onto the new adapter after the move (a redeploy failure does not roll the move back) | No |
| `-y` | `yes` | Skip confirmation prompt | No |

### Triggers

#### DeployTriggers
Deploy all pipeline triggers for the tenant.
```
octo-cli -c DeployTriggers
```
No flags.

#### UndeployTriggers
Undeploy all pipeline triggers for the tenant.
```
octo-cli -c UndeployTriggers
```
No flags.

### Data Flows

#### DeployDataFlow
Deploy a data flow.
```
octo-cli -c DeployDataFlow -id <rtId>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Runtime object ID of the data flow | Yes |

#### UndeployDataFlow
Undeploy a data flow.
```
octo-cli -c UndeployDataFlow -id <rtId>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Runtime object ID of the data flow | Yes |

#### GetDataFlowStatus
Get aggregated status of a data flow, including state, pipeline states, and statistics.
```
octo-cli -c GetDataFlowStatus -id <rtId> [-j]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `identifier` | Runtime object ID of the data flow | Yes |
| `-j` | `json` | Output as raw JSON | No |

### Workloads

A workload is an Adapter or Application; deploys flow through its parent pool, executed by the Communication Operator (Helm).

#### GetWorkloadsByChart
Lists every Adapter / Application in the active tenant whose ChartName matches.
```
octo-cli -c GetWorkloadsByChart -cn <chartName>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-cn` | `chartName` | Helm chart name to filter by, e.g. `octo-mesh-adapter` | Yes |

#### UpdateWorkloadChartVersion
Sets ChartVersion on a single workload. Does **not** trigger a deploy — call `DeployWorkload` afterwards if needed.
```
octo-cli -c UpdateWorkloadChartVersion -id <rtId> -cv <chartVersion>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `workloadRtId` | The workload's runtime object ID | Yes |
| `-cv` | `chartVersion` | New chart version (SemVer, e.g. `1.2.3` or `1.2.3-beta.1`) | Yes |

#### UpdateWorkloadResources
Shows, sets or clears the typed CPU and memory settings (`CpuRequest`, `CpuLimit`, `MemoryRequest`, `MemoryLimit`, System.Communication 4.10.0) of one adapter or application. Does **not** trigger a deploy — call `DeployWorkload` afterwards. Without a value flag it only shows the current values (the way to read them for an application; `GetAdapter` shows them for an adapter under `resources`). A flag without a value (or `""`) clears that attribute; the other three stay as they are. Quantities (`250m`, `0.5`, `512Mi`, `1Gi`) and request <= limit are checked before anything is written, with the controller's messages. Precedence at deploy: chart default < these settings < explicit `valuesYaml` / `values[]` overrides (an override wins and the controller reports it in `LastDeploymentWarning`). Adapter pools are sized with `PoolMember*` settings instead. Needs System.Communication 4.10.0 in the tenant.
```
octo-cli -c UpdateWorkloadResources -id <rtId> [-cr <cpuRequest>] [-cl <cpuLimit>] [-mr <memoryRequest>] [-ml <memoryLimit>]
octo-cli -c UpdateWorkloadResources -id <rtId> -mr 512Mi      # set one value
octo-cli -c UpdateWorkloadResources -id <rtId> -ml            # clear the memory limit
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `workloadRtId` | Runtime object ID of the adapter or application | Yes |
| `-cr` | `cpu-request` | CPU request, e.g. `250m`; no value clears | No |
| `-cl` | `cpu-limit` | CPU limit, e.g. `1`; no value clears | No |
| `-mr` | `memory-request` | Memory request, e.g. `512Mi`; no value clears | No |
| `-ml` | `memory-limit` | Memory limit, e.g. `1Gi`; no value clears | No |

#### DeployWorkload
Triggers a deploy of one workload through its parent pool.
```
octo-cli -c DeployWorkload -id <rtId>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `workloadRtId` | The workload's runtime object ID | Yes |

#### UndeployWorkload
Undeploys one workload through its parent pool. **Destructive — the operator helm-uninstalls the chart.**
```
octo-cli -c UndeployWorkload -id <rtId> [-y]
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-id` | `workloadRtId` | The workload's runtime object ID | Yes |
| `-y` | `yes` | Skip confirmation prompt | No |

---

## AI Services

The AI Adapter is managed per tenant. **`EnableAi` requires the communication controller to be enabled first** (run `EnableCommunication`; the server returns HTTP 409 otherwise), and the active context must have an AI service URL set via `-aisu` on `Config`/`AddContext`<!-- developer-machine --> (local default `https://localhost:5019/`)<!-- /developer-machine -->.

A blueprint whose `ckModelDependencies` list `System.Communication` or `System.Ai` gets Communication (and for `System.Ai` also AI) enabled by the platform on `Create --blueprint` (API `blueprintId`), `InstallBlueprint`, force re-apply and `UpdateBlueprint` — only for that tenant, only when that blueprint version is installed at the time of the event, never for the system tenant, never disabled; CK-to-CK dependencies are not followed (AB#9578). This needs services with AB#9578 (an older asset repository sends no dependencies, and nothing is enabled). After the operation wait a few minutes (AI waits for Communication, up to about 4 minutes, and stays off with a warning if Communication does not come in time), check with `GetTenantFeatures` and enable by hand what is still off. `EnableCommunication` / `EnableAi` also remain for tenants without such a blueprint and after a manual `Disable*`.

#### EnableAi
Enables the AI Adapter for the current tenant. No arguments.
```
octo-cli -c EnableAi
```

#### DisableAi
Disables the AI Adapter for the current tenant. The seeded AgentConfig and CK model are not removed; re-enabling is idempotent. No arguments.
```
octo-cli -c DisableAi
```

---

## Reporting Services

#### EnableReporting
Enables reporting services for current tenant. No arguments.
```
octo-cli -c EnableReporting
```

#### DisableReporting
Disables reporting services for current tenant. No arguments.
```
octo-cli -c DisableReporting
```

---

## Diagnostics

#### ReconfigureLogLevel
```
octo-cli -c ReconfigureLogLevel -n <serviceName> -minL <minLogLevel> -maxL <maxLogLevel> -ln <loggerName>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-n` | `serviceName` | Service: `Identity`, `AssetRepository`, `Bot`, `CommunicationController`, `AdminPanel`, `Reporting` | Yes |
| `-minL` | `minLogLevel` | Min level: `Trace`, `Debug`, `Info`, `Warn`, `Error`, `Fatal`, `Off` | Yes |
| `-maxL` | `maxLogLevel` | Max level: `Trace`, `Debug`, `Info`, `Warn`, `Error`, `Fatal`, `Off` | Yes |
| `-ln` | `loggerName` | Logger: `Microsoft.*`, `Meshmakers.*`, `Masstransit.*`, `*` | Yes |

---

## DevOps

#### GenerateOperatorCertificates
```
octo-cli -c GenerateOperatorCertificates -o <output> -s <serverName> -n <namespace>
```
| Flag | Long | Description | Required |
|---|---|---|---|
| `-o` | `output` | Directory path for certificate output | Yes |
| `-s` | `serverName` | Service/server name (e.g. `octo-mesh-op1-communication-operator`) | Yes |
| `-n` | `namespace` | Namespace (e.g. `octo-operator-system`) | Yes |
