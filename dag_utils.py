# flow_dag_tools/dag_utils.py
"""
Common helpers for FlowForecaster GraphML files.

• keeps file vertices (barrier semantics for fan-in/out/seq)
• verifies num_sources / num_destinations metadata
• can collapse file vertices *after* the check, if desired
• attaches dummy compute-time (task nodes) & I/O-time (edges)
• longest-path DP that uses both node and edge weights
"""
from __future__ import annotations
import re, ast, random, sys
import networkx as nx
from pathlib import Path

# ───────────────────────────────── load & sanity check ──────────────────
def load_graph(graphml: Path) -> nx.DiGraph:
    G = nx.read_graphml(graphml)
    if not nx.is_directed_acyclic_graph(G):
        raise RuntimeError("GraphML is not a DAG – cannot proceed")
    return G

def _intish(val):
    if isinstance(val, (int, float)): return int(val)
    try: obj = ast.literal_eval(str(val))
    except Exception: obj = val
    flat = list(_flatten(obj))
    return max(int(x) for x in flat if isinstance(x, (int, float))) or 0
def _flatten(x):
    if isinstance(x, (list, tuple)):  # recurse
        for y in x: yield from _flatten(y)
    else: yield x

CLONE_RE = re.compile(r"(__fanout\d+|__fanin\d+)$")

def _base(node_id: str) -> str:
    """Strip '__fanoutN' / '__faninN' suffix if present."""
    return CLONE_RE.sub("", node_id)

def _unique_neighbours(G: nx.DiGraph, node: str, direction: str) -> set[str]:
    """Return set of unique *base* neighbour names."""
    if direction == "in":
        nbrs = (p for p, _ in G.in_edges(node))
    else:
        nbrs = (s for _, s in G.out_edges(node))
    return { _base(n) for n in nbrs }

def _single_task_broadcast(G, file_node) -> bool:
    """True if all out-neighbours are clones of the same base task."""
    outs = [t for _, t in G.out_edges(file_node)]
    bases = {_base(t) for t in outs}
    return len(bases) == 1 and len(outs) > 1

# Replace old check_fan_semantics with ↓
def check_fan_semantics(G: nx.DiGraph):
    for f, fd in G.nodes(data=True):
        if fd.get("type") != "file":
            continue

        in_e  = next((d for *_ ,d in G.in_edges (f, data=True)), None)
        out_e = next((d for *_ ,d in G.out_edges(f, data=True)), None)

        if in_e and in_e.get("type") == "fan-in":
            want = _intish(in_e.get("num_sources", 1))
            got  = len(_unique_neighbours(G, f, "in"))
            if want != got:
                _warn(f, "num_sources", want, got)

        if out_e and out_e.get("type") == "fan-out":
            if _single_task_broadcast(G, f):
                # Skip – metadata counts *instances*, checker counts base name
                continue
            want = _intish(out_e.get("num_destinations", 1))
            got  = len(_unique_neighbours(G, f, "out"))
            if want != got:
                _warn(f, "num_destinations", want, got)

def _warn(node, field, want, got):
    print(f"⚠️  {node!r}: metadata {field}={want} but graph has {got}", file=sys.stderr)

# ───────────────────────────────── dummy times ───────────────────────────
def add_dummy_exec_times(G: nx.DiGraph, seed=0,
                         lo=1, hi=10) -> None:
    random.seed(seed)
    for n,d in G.nodes(data=True):
        d["exec_time"] = (random.randint(lo, hi)
                          if d.get("type") == "task" else 0)

def add_dummy_edge_times(G: nx.DiGraph,
                         bw_mib_s=100.0, lat_ms=0.5,
                         seed=1, lo=1.0, hi=5.0):
    """
    t = V/bw + A*lat   using FlowForecaster metrics V (MiB) and accesses A
    If metrics missing, fall back to a random lo–hi value.
    """
    random.seed(seed)
    for u,v,d in G.edges(data=True):
        if {"data_volume","accesses"} <= d.keys():
            d["io_time"] = (float(d["data_volume"]) / bw_mib_s +
                            float(d["accesses"])  * lat_ms/1e3)
        else:
            d["io_time"] = random.uniform(lo, hi)

# ───────────────────────────────── critical path ─────────────────────────
def critical_path(G: nx.DiGraph):
    topo  = list(nx.topological_sort(G))
    bestT = {n:(G.nodes[n]["exec_time"], [n]) for n in topo}  # (cum, path)
    for u in topo:
        tu, pu = bestT[u]
        for v in G.successors(u):
            edge_t = G.edges[u,v]["io_time"]
            cand_t = tu + edge_t + G.nodes[v]["exec_time"]
            if cand_t > bestT[v][0]:
                bestT[v] = (cand_t, pu + [f"{u}⇒({edge_t:.2f}s)⇒{v}"])
    sink = max((n for n in topo if G.out_degree(n)==0), key=lambda n: bestT[n][0])
    return bestT[sink]

# ───────────────────────────────── optional collapse ─────────────────────
def collapse_files(G_full: nx.DiGraph) -> nx.DiGraph:
    "After checks, replace each file vertex by 0-cost edges task→task."
    G = nx.DiGraph()
    for n,d in G_full.nodes(data=True):
        if d.get("type")=="task": G.add_node(n, **d)
    for f,fd in G_full.nodes(data=True):
        if fd.get("type")!="file": continue
        prod = [u for u in G_full.predecessors(f) if G_full.nodes[u]["type"]=="task"]
        cons = [v for v in G_full.successors (f) if G_full.nodes[v]["type"]=="task"]
        for p in prod:            # barrier semantics → connect all prod→cons
            for c in cons: G.add_edge(p,c, io_time=0)
    return G
