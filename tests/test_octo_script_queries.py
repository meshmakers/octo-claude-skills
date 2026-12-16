"""Bounded GraphQL queries of the octo skill scripts (skills/octo/scripts/).

The asset repository's runtime query guard counts (mode Warn) or refuses (mode Enforce,
error ASSET1007) a connection that selects items without `first` or with `first` above its
page size (1000 by default), also nested inside an entity. These tests keep every query
the scripts send bounded:

- every connection in every GraphQL string of the scripts carries `first`, a literal
  between 1 and 1000 or a variable declared non-null (`Int!`, so a call that leaves it out
  fails validation instead of sending `first: null`); a connection is a field whose selection
  holds items, edges, nodes, totalCount, pageInfo, aggregation or fieldAggregations;
- the shared pager `fetch_pages` never asks for more than 1000 items per request and
  follows `after` until the limit or the last page;
- `--first` accepts only whole numbers of at least 1.

Run:  python3 -m unittest discover -s tests -v   (standard library only)
"""
import ast
import pathlib
import re
import sys
import types
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "octo" / "scripts"

MAX_PAGE_SIZE = 1000
CONNECTION_MARKERS = {"items", "edges", "nodes", "totalCount", "pageInfo", "aggregation", "fieldAggregations"}

_TOKEN = re.compile(
    r'\s+|,|#[^\n]*'                        # ignored: whitespace, commas, comments
    r'|(?P<str>"(?:\\.|[^"\\])*")'
    r'|(?P<spread>\.\.\.)'
    r'|(?P<punct>[{}()\[\]:!=$@|&])'
    r'|(?P<num>-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)'
    r'|(?P<name>[_A-Za-z][_0-9A-Za-z]*)'
    r'|(?P<fmt>%[sd])'                      # Python %-format placeholder used as a value
)


def _tokenize(text):
    tokens, pos = [], 0
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if not m:
            raise ValueError(f"cannot tokenize GraphQL at {pos}: {text[pos:pos + 30]!r}")
        pos = m.end()
        for kind in ("str", "spread", "punct", "num", "name", "fmt"):
            if m.group(kind) is not None:
                tokens.append((kind, m.group(kind)))
                break
    return tokens


class _Parser:
    """Minimal GraphQL parser: operations, fields with arguments, fragments, selection sets."""

    def __init__(self, text):
        self.tokens = _tokenize(text)
        self.i = 0
        self.fields = []  # (path, arguments dict name -> raw token value, child field names)
        self.variables = {}  # variable name -> True when declared non-null at the top level

    def peek(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else (None, None)

    def take(self, value=None):
        tok = self.peek()
        if value is not None and tok[1] != value:
            raise ValueError(f"expected {value!r}, got {tok[1]!r}")
        self.i += 1
        return tok

    def parse(self):
        while self.i < len(self.tokens):
            kind, value = self.peek()
            if value == "{":
                self.selection_set(())
            elif value in ("query", "mutation", "subscription", "fragment"):
                self.take()
                while self.peek()[1] not in ("{", None):
                    if self.peek()[1] == "(":
                        self.variable_definitions()
                    else:
                        self.take()
                self.selection_set(())
            else:
                raise ValueError(f"unexpected token {value!r}")
        return self.fields

    def skip_group(self, open_, close):
        depth = 0
        while True:
            _, value = self.take()
            if value == open_:
                depth += 1
            elif value == close:
                depth -= 1
                if depth == 0:
                    return

    def variable_definitions(self):
        """`($a: T, $b: [U!]!)`: record per variable whether its type ends with a top-level `!`."""
        self.take("(")
        while self.peek()[1] != ")":
            self.take("$")
            _, name = self.take()
            self.take(":")
            depth, last = 0, None
            while not (depth == 0 and self.peek()[1] in ("$", ")", "=")):
                _, value = self.take()
                depth += {"[": 1, "]": -1}.get(value, 0)
                last = value
            if self.peek()[1] == "=":  # default value
                self.take()
                self.value()
            self.variables[name] = last == "!"
        self.take(")")

    def arguments(self):
        args = {}
        self.take("(")
        while self.peek()[1] != ")":
            _, name = self.take()
            self.take(":")
            args[name] = self.value()
        self.take(")")
        return args

    def value(self):
        kind, value = self.peek()
        if value == "$":
            self.take()
            return ("var", self.take()[1])
        if value in ("[", "{"):
            self.skip_group(value, "]" if value == "[" else "}")
            return ("complex", None)
        self.take()
        return (kind, value)

    def selection_set(self, path):
        names = []
        self.take("{")
        while self.peek()[1] != "}":
            kind, value = self.peek()
            if kind == "spread":
                self.take()
                if self.peek()[1] == "on":
                    self.take()
                    self.take()
                if self.peek()[1] == "{":
                    names.extend(self.selection_set(path))
                else:
                    self.take()  # named fragment spread
                continue
            _, name = self.take()
            if self.peek()[1] == ":":  # alias
                self.take()
                _, name = self.take()
            args = self.arguments() if self.peek()[1] == "(" else {}
            while self.peek()[1] == "@":  # directives
                self.take()
                self.take()
                if self.peek()[1] == "(":
                    self.arguments()
            children = self.selection_set(path + (name,)) if self.peek()[1] == "{" else []
            self.fields.append((path + (name,), args, children))
            names.append(name)
        self.take("}")
        return names


def unbounded_connections(query_text):
    """Connections of `query_text` without a valid `first`: a list of (field path, reason)."""
    problems = []
    parser = _Parser(query_text)
    for path, args, children in parser.parse():
        if not CONNECTION_MARKERS.intersection(children):
            continue
        where = ".".join(path)
        first = args.get("first")
        if first is None:
            problems.append((where, "no first"))
        elif first[0] == "num":
            number = float(first[1])
            if number != int(number) or not 1 <= number <= MAX_PAGE_SIZE:
                problems.append((where, f"first {first[1]} outside 1..{MAX_PAGE_SIZE}"))
        elif first[0] == "var":
            if not parser.variables.get(first[1], False):
                problems.append((where, f"first ${first[1]} is not declared non-null"))
        else:
            problems.append((where, f"first is not a number or a variable ({first[1]!r})"))
    return problems


def _looks_like_graphql(text):
    stripped = text.lstrip()
    return bool(re.match(r"(query|mutation|subscription)\b[^{]*\{|\{\s*[_A-Za-z]", stripped)) and "}" in stripped


def script_queries():
    """Every GraphQL string literal of the scripts: (file, line, text)."""
    found = []
    for path in sorted(SCRIPTS.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        docstrings = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)):
                doc = ast.get_docstring(node, clean=False)
                if doc is not None and node.body and isinstance(node.body[0], ast.Expr):
                    docstrings.add(id(node.body[0].value))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings:
                if _looks_like_graphql(node.value):
                    found.append((path.name, node.lineno, node.value))
    return found


class ScriptQueriesAreBoundedTest(unittest.TestCase):
    def test_scripts_contain_queries(self):
        files = {name for name, _, _ in script_queries()}
        # Guards against the scan silently finding nothing (for example after a rename).
        self.assertTrue({"rt_explorer.py", "ck_explorer.py", "_verify_data_layer.py"} <= files, files)

    def test_every_connection_has_first_within_the_page_size(self):
        problems = []
        for name, line, text in script_queries():
            for where, reason in unbounded_connections(text):
                problems.append(f"{name}:{line} {where}: {reason}")
        self.assertEqual(problems, [], "unbounded connections:\n" + "\n".join(problems))


class CheckerTest(unittest.TestCase):
    """The checker itself: it must find what the guard would count or refuse."""

    def test_top_level_items_without_first(self):
        q = 'query { runtime { runtimeEntities(ckId: "A/B") { items { rtId } } } }'
        self.assertEqual(unbounded_connections(q), [("runtime.runtimeEntities", "no first")])

    def test_nested_association_without_first(self):
        q = '''query($ckId: String!, $rtId: OctoObjectId!) { runtime {
            runtimeEntities(ckId: $ckId, rtId: $rtId, first: 1) { edges { node {
              associations { definitions(direction: OUTBOUND) { items { targetRtId } } }
            } } } } }'''
        self.assertEqual(
            unbounded_connections(q),
            [("runtime.runtimeEntities.edges.node.associations.definitions", "no first")],
        )

    def test_first_above_the_page_size_and_zero(self):
        q = '{ constructionKit { types(first: 1001) { edges { node { description } } } enums(first: 0) { totalCount } } }'
        self.assertEqual(
            unbounded_connections(q),
            [("constructionKit.types", "first 1001 outside 1..1000"), ("constructionKit.enums", "first 0 outside 1..1000")],
        )

    def test_count_only_selection_without_first_is_a_connection_too(self):
        q = 'query { runtime { runtimeEntities(ckId: "A/B") { totalCount } } }'
        self.assertEqual(unbounded_connections(q), [("runtime.runtimeEntities", "no first")])

    def test_alias_and_inline_fragment(self):
        q = '{ runtime { all: runtimeEntities(ckId: "A/B") { ... on X { items { rtId } } } } }'
        self.assertEqual(unbounded_connections(q), [("runtime.runtimeEntities", "no first")])

    def test_python_format_placeholder_is_not_a_bound(self):
        q = '{ constructionKit { types(first: %d) { edges { node { description } } } } }'
        self.assertEqual(unbounded_connections(q), [("constructionKit.types", "first is not a number or a variable ('%d')")])

    def test_nullable_variable_is_not_a_bound(self):
        q = 'query($first: Int, $after: String) { runtime { runtimeEntities(ckId: "A/B", first: $first) { items { rtId } } } }'
        self.assertEqual(unbounded_connections(q), [("runtime.runtimeEntities", "first $first is not declared non-null")])

    def test_undeclared_variable_is_not_a_bound(self):
        q = '{ runtime { runtimeEntities(ckId: "A/B", first: $first) { items { rtId } } } }'
        self.assertEqual(unbounded_connections(q), [("runtime.runtimeEntities", "first $first is not declared non-null")])

    def test_bounded_query_passes(self):
        q = '''query($first: Int!, $after: String, $cols: [String!]) { runtime {
            runtimeEntities(ckId: "A/B", first: $first, after: $after) {
              pageInfo { hasNextPage endCursor }
              items { attributes(first: 1000) { items { value } } }
            } } }'''
        self.assertEqual(unbounded_connections(q), [])

    def test_introspection_is_not_a_connection(self):
        q = '{ __schema { queryType { fields { name type { name kind } } } } }'
        self.assertEqual(unbounded_connections(q), [])


def _import_common():
    """Import _octo_common without the third-party `requests` package (CI has only the standard library)."""
    if "requests" not in sys.modules:
        stub = types.ModuleType("requests")

        class _Err(Exception):
            pass

        stub.ConnectionError = _Err
        stub.Timeout = _Err
        stub.post = None
        sys.modules["requests"] = stub
    sys.path.insert(0, str(SCRIPTS))
    try:
        import _octo_common
    finally:
        sys.path.remove(str(SCRIPTS))
    return _octo_common


class FetchPagesTest(unittest.TestCase):
    def setUp(self):
        self.common = _import_common()
        self.calls = []
        self.total = 2500

        def fake_query(context, query, variables=None, tenant_override=None, verify_ssl=True):
            variables = dict(variables or {})
            self.calls.append(variables)
            first = variables["first"]
            start = int(variables.get("after") or 0)
            end = min(start + first, self.total)
            items = [{"n": n} for n in range(start, end)]
            return {"runtime": {"runtimeEntities": {
                "totalCount": self.total,
                "pageInfo": {"hasNextPage": end < self.total, "endCursor": str(end)},
                "items": items,
            }}}

        self.original = self.common.graphql_query
        self.common.graphql_query = fake_query

    def tearDown(self):
        self.common.graphql_query = self.original

    def fetch(self, **kwargs):
        return self.common.fetch_pages({}, "q", ["runtime", "runtimeEntities"], **kwargs)

    def test_reads_everything_in_pages_of_at_most_1000(self):
        result = self.fetch()
        self.assertEqual(len(result["nodes"]), 2500)
        self.assertEqual([c["first"] for c in self.calls], [1000, 1000, 1000])
        self.assertEqual([c.get("after") for c in self.calls], [None, "1000", "2000"])
        self.assertFalse(result["hasNextPage"])
        self.assertEqual(result["totalCount"], 2500)

    def test_limit_above_the_page_size_is_paged_not_sent(self):
        result = self.fetch(limit=1500)
        self.assertEqual(len(result["nodes"]), 1500)
        self.assertEqual([c["first"] for c in self.calls], [1000, 500])
        self.assertTrue(result["hasNextPage"])

    def test_small_limit_is_one_request(self):
        result = self.fetch(limit=50)
        self.assertEqual([c["first"] for c in self.calls], [50])
        self.assertEqual(len(result["nodes"]), 50)
        self.assertTrue(result["hasNextPage"])

    def test_page_size_is_capped(self):
        self.fetch(limit=3000, page_size=5000)
        self.assertTrue(all(c["first"] <= 1000 for c in self.calls))

    def test_custom_variable_names_for_nested_paging(self):
        def fake_nested(context, query, variables=None, tenant_override=None, verify_ssl=True):
            self.calls.append(dict(variables))
            done = variables.get("assocAfter") is not None
            return {"e": {"edges": [{"node": {"defs": {
                "pageInfo": {"hasNextPage": not done, "endCursor": "c1"},
                "items": [{"k": 2}] if done else [{"k": 1}],
            }}}]}}

        self.common.graphql_query = fake_nested
        result = self.common.fetch_pages({}, "q", ["e", "edges", 0, "node", "defs"], variables={"rtId": "x"},
                                         first_var="assocFirst", after_var="assocAfter")
        self.assertEqual(result["nodes"], [{"k": 1}, {"k": 2}])
        self.assertEqual(self.calls[0], {"rtId": "x", "assocFirst": 1000})
        self.assertEqual(self.calls[1], {"rtId": "x", "assocFirst": 1000, "assocAfter": "c1"})

    def test_missing_connection_returns_none(self):
        self.common.graphql_query = lambda *a, **k: {"runtime": {"runtimeEntities": None}}
        result = self.fetch(limit=10)
        self.assertIsNone(result["connection"])
        self.assertEqual(result["nodes"], [])

    def test_stops_without_cursor(self):
        def no_cursor(context, query, variables=None, tenant_override=None, verify_ssl=True):
            self.calls.append(dict(variables))
            return {"runtime": {"runtimeEntities": {"pageInfo": {"hasNextPage": True}, "items": [{"n": 1}]}}}

        self.common.graphql_query = no_cursor
        result = self.fetch()
        self.assertEqual(len(self.calls), 1)
        self.assertTrue(result["hasNextPage"])


class PositiveIntTest(unittest.TestCase):
    def test_accepts_and_rejects(self):
        import argparse
        common = _import_common()
        self.assertEqual(common.positive_int("5000"), 5000)
        for bad in ("0", "-5000", "x", "1.5"):
            with self.assertRaises(argparse.ArgumentTypeError):
                common.positive_int(bad)


if __name__ == "__main__":
    unittest.main()
