"""Shared foundation for OctoMesh GraphQL exploration scripts.

Provides context loading, authentication, and GraphQL query execution
using the connection info from ~/.octo-cli/contexts.json.
"""
import json
import os
import sys
import requests


def load_context():
    """Read ~/.octo-cli/contexts.json and return the effective context as a dict.

    The effective context mirrors octo-cli's own resolution order so scripts and
    octo-cli agree on the same context without touching global state:
      1. the OCTO_CLI_CONTEXT environment variable, if set (octo-cli honors the
         same variable, and its `--context` flag is per-process — export the
         variable to make a whole session, scripts included, target one context);
      2. otherwise the persisted ActiveContext.
    Selecting via OCTO_CLI_CONTEXT never mutates the file, so parallel sessions
    pinned to different contexts do not race each other.

    Returns a dict with "OctoToolOptions" and "Authentication" keys,
    matching the structure expected by get_graphql_url() and get_token().
    Exits with a clear error if the file is missing, malformed, or the requested
    context is absent.
    """
    path = os.path.join(os.path.expanduser("~"), ".octo-cli", "contexts.json")
    if not os.path.isfile(path):
        print(f"Error: contexts file not found at {path}", file=sys.stderr)
        print("Run 'octo-cli -c AddContext -n <name> -isu <url> -asu <url> -tid <tenant>' to create a context,", file=sys.stderr)
        print("then authenticate with 'octo-cli -c LogIn -i --context <name>'.", file=sys.stderr)
        sys.exit(1)
    try:
        with open(path) as f:
            config = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error: failed to parse {path}: {e}", file=sys.stderr)
        sys.exit(1)

    contexts = config.get("Contexts", {})

    override = os.environ.get("OCTO_CLI_CONTEXT", "").strip()
    if override:
        selected_name, source = override, "OCTO_CLI_CONTEXT"
    else:
        selected_name, source = config.get("ActiveContext"), "active context"

    if not selected_name:
        print("Error: no context selected (no active context, OCTO_CLI_CONTEXT unset).", file=sys.stderr)
        print("Set OCTO_CLI_CONTEXT=<name>, or activate one with 'octo-cli -c UseContext -n <name>'.", file=sys.stderr)
        sys.exit(1)

    selected = contexts.get(selected_name)
    if not selected:
        print(f"Error: {source} '{selected_name}' not found in contexts.", file=sys.stderr)
        print("List available contexts with 'octo-cli -c ListContexts'.", file=sys.stderr)
        sys.exit(1)

    return {
        "OctoToolOptions": selected.get("OctoToolOptions", {}),
        "Authentication": selected.get("Authentication", {}),
    }


def get_graphql_url(context, tenant_override=None):
    """Build the GraphQL endpoint URL from the active context.

    Returns: https://{AssetServiceUrl}tenants/{TenantId}/GraphQL
    """
    opts = context["OctoToolOptions"]
    base = opts["AssetServiceUrl"].rstrip("/")
    tenant = tenant_override or opts["TenantId"]
    return f"{base}/tenants/{tenant}/GraphQL"


def get_token(context):
    """Extract the access token from the active context.

    Exits with error if missing or empty.
    """
    token = context.get("Authentication", {}).get("AccessToken")
    if not token:
        print("Error: no access token found in active context.", file=sys.stderr)
        print("Run 'octo-cli -c LogIn -i' to authenticate.", file=sys.stderr)
        sys.exit(1)
    return token


def graphql_query(context, query, variables=None, tenant_override=None, verify_ssl=True):
    """Execute a GraphQL query and return the 'data' dict.

    Handles HTTP errors, auth failures, GraphQL errors, and connection errors.
    Exits with actionable error messages on failure.

    Args:
        verify_ssl: If False, skip TLS certificate verification (for local dev
                    with self-signed certs). Also automatically disabled for
                    localhost URLs.
    """
    url = get_graphql_url(context, tenant_override)

    # Auto-disable SSL verification for localhost (self-signed certs)
    if verify_ssl and ("://localhost" in url or "://127.0.0.1" in url):
        verify_ssl = False

    if not verify_ssl:
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    token = get_token(context)
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    payload = {"query": query}
    if variables:
        payload["variables"] = variables

    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=30, verify=verify_ssl)
    except requests.ConnectionError as e:
        if "SSL" in str(e) or "CERTIFICATE_VERIFY_FAILED" in str(e):
            print(f"Error: SSL certificate verification failed for {url}", file=sys.stderr)
            print("For local development with self-signed certs, use --insecure.", file=sys.stderr)
        else:
            print(f"Error: cannot connect to {url}", file=sys.stderr)
            print("Check your network and that the AssetServiceUrl is correct in the active context.", file=sys.stderr)
        sys.exit(1)
    except requests.Timeout:
        print(f"Error: request to {url} timed out.", file=sys.stderr)
        sys.exit(1)

    if resp.status_code in (401, 403):
        print(f"Error: authentication failed (HTTP {resp.status_code}).", file=sys.stderr)
        print("Your token may have expired. Run 'octo-cli -c LogIn -i' to re-authenticate.", file=sys.stderr)
        sys.exit(1)

    if resp.status_code != 200:
        print(f"Error: HTTP {resp.status_code} from {url}", file=sys.stderr)
        print(resp.text[:500], file=sys.stderr)
        sys.exit(1)

    body = resp.json()
    if "errors" in body:
        for err in body["errors"]:
            print(f"GraphQL error: {err.get('message', err)}", file=sys.stderr)
        if "data" not in body or body["data"] is None:
            sys.exit(1)

    return body["data"]


def collect_connection(connection):
    """Extract node list from a Relay-style connection (edges[].node).

    Returns an empty list if connection is None or has no edges.
    """
    if not connection or "edges" not in connection:
        return []
    return [edge["node"] for edge in connection["edges"] if edge.get("node")]


# ---------------------------------------------------------------------------
# Bounded queries and paging
# ---------------------------------------------------------------------------

# Largest page the scripts request. The asset repository's runtime query guard
# counts (mode Warn) or refuses (mode Enforce, error ASSET1007) a connection that
# selects items without `first` or with `first` above its page size (1000 by
# default). Every connection in a script query therefore carries `first`, and
# more items are read page by page with `after`.
MAX_PAGE_SIZE = 1000


def positive_int(value):
    """argparse type for --first: a whole number of at least 1.

    `first` counts with its absolute value on the server, so a negative number
    would request that many items; zero would be read as "not set" by callers.
    """
    import argparse
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise argparse.ArgumentTypeError(f"expected a whole number, got {value!r}")
    if number < 1:
        raise argparse.ArgumentTypeError(f"expected a number of at least 1, got {number}")
    return number


def connection_nodes(connection):
    """Nodes of a connection, from `edges[].node` or `items` (whichever is selected)."""
    if not connection:
        return []
    if "edges" in connection:
        return collect_connection(connection)
    return [item for item in (connection.get("items") or []) if item is not None]


def _follow_path(data, path):
    """Walk `path` (keys and list indices) into `data`; None when a step is missing."""
    current = data
    for step in path:
        if current is None:
            return None
        if isinstance(step, int):
            if not isinstance(current, list) or len(current) <= step:
                return None
            current = current[step]
        else:
            if not isinstance(current, dict):
                return None
            current = current.get(step)
    return current


def fetch_pages(context, query, path, variables=None, limit=None, tenant_override=None,
                verify_ssl=True, first_var="first", after_var="after", page_size=MAX_PAGE_SIZE):
    """Read a connection page by page and return its nodes.

    `query` declares the variables named by `first_var` (Int) and `after_var`
    (String), passes them to the connection at `path` (a list of keys and list
    indices below `data`) and selects `pageInfo { hasNextPage endCursor }`.
    Every request asks for at most `page_size` (<= MAX_PAGE_SIZE) items; pages
    are read until `limit` nodes are collected (None: all of them) or the
    server reports no next page.

    Returns a dict:
      nodes        the collected nodes (at most `limit`),
      totalCount   totalCount of the first page, when selected,
      hasNextPage  True when more items exist than were returned,
      firstPage    the `data` of the first response (for fields outside the connection),
      connection   the connection of the first response, or None when the
                   server returned none (for example an abstract CK type).
    """
    if limit is not None and limit < 1:
        raise ValueError("limit must be at least 1")
    page_size = max(1, min(page_size, MAX_PAGE_SIZE))
    variables = dict(variables or {})
    variables.pop(after_var, None)

    nodes = []
    first_page = None
    first_connection = None
    has_next = False
    while True:
        remaining = None if limit is None else limit - len(nodes)
        variables[first_var] = page_size if remaining is None else min(page_size, remaining)
        data = graphql_query(context, query, variables=variables,
                             tenant_override=tenant_override, verify_ssl=verify_ssl)
        connection = _follow_path(data, path)
        if first_page is None:
            first_page = data
            first_connection = connection
        if connection is None:
            break
        page_nodes = connection_nodes(connection)
        nodes.extend(page_nodes)
        page_info = connection.get("pageInfo") or {}
        has_next = bool(page_info.get("hasNextPage"))
        cursor = page_info.get("endCursor")
        if not has_next:
            break
        if limit is not None and len(nodes) >= limit:
            break
        if not page_nodes or not cursor:
            # No progress possible; stop instead of looping on the same page.
            break
        variables[after_var] = cursor

    if limit is not None and len(nodes) > limit:
        nodes = nodes[:limit]
        has_next = True
    total = first_connection.get("totalCount") if isinstance(first_connection, dict) else None
    return {
        "nodes": nodes,
        "totalCount": total,
        "hasNextPage": has_next,
        "firstPage": first_page,
        "connection": first_connection,
    }


def warn_truncated(connection, what):
    """Print a warning to stderr when a nested connection read with `first` has more items.

    Nested connections inside a list (attributes of an entity, cells of a row,
    attributes of a CK type) are read with one bounded page per parent; this
    makes a cut-off visible instead of silent.
    """
    if isinstance(connection, dict) and (connection.get("pageInfo") or {}).get("hasNextPage"):
        print(f"Warning: only the first {MAX_PAGE_SIZE} {what} are shown.", file=sys.stderr)
