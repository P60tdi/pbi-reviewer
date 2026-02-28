from __future__ import annotations

import re

import networkx as nx

TABLE_COLUMN_RE = re.compile(r"(?:'(?P<tq>[^']+)'\[|(?P<t>[A-Za-z0-9_ ]+)\[)(?P<c>[^\]]+)\]")
MEASURE_RE = re.compile(r"\[(?P<m>[^\]]+)\]")


def extract_dax_dependencies(dax_expression: str) -> tuple[set[str], set[str]]:
    columns: set[str] = set()
    measures: set[str] = set()

    for match in TABLE_COLUMN_RE.finditer(dax_expression):
        table = (match.group("tq") or match.group("t") or "").strip()
        col = match.group("c").strip()
        if table and col:
            columns.add(f"{table}[{col}]")

    for match in MEASURE_RE.finditer(dax_expression):
        candidate = match.group("m").strip()
        if not candidate:
            continue
        if any(c.endswith(f"[{candidate}]") for c in columns):
            continue
        measures.add(f"[{candidate}]")

    return measures, columns


def build_measure_dependency_graph(measure_expressions: dict[str, str]) -> nx.DiGraph:
    graph = nx.DiGraph()
    local_name_to_fq = {m[m.index("[") :]: m for m in measure_expressions}
    for fq_measure, expression in measure_expressions.items():
        graph.add_node(fq_measure)
        referenced_measures, _ = extract_dax_dependencies(expression)
        for local_measure in referenced_measures:
            target_fq = local_name_to_fq.get(local_measure)
            if target_fq:
                graph.add_edge(fq_measure, target_fq)
    return graph


def resolve_transitive_measure_usage(
    seed_measures: set[str],
    measure_expressions: dict[str, str],
) -> set[str]:
    graph = build_measure_dependency_graph(measure_expressions)
    local_name_to_fq = {m[m.index("[") :]: m for m in measure_expressions}
    used: set[str] = set()

    for seed in seed_measures:
        seed_fq = seed if seed in measure_expressions else local_name_to_fq.get(seed)
        if not seed_fq:
            continue
        used.add(seed_fq)
        used.update(nx.descendants(graph, seed_fq))
    return used

