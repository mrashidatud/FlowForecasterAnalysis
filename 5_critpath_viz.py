#!/usr/bin/env python3
# flow_dag_tools/5_critpath_viz.py
"""
Compute the critical path *and* emit a colour-coded diagram:
    • every node / edge carries its exec_time / io_time
    • nodes + edges on the critical path are drawn in red
"""

import argparse, subprocess, tempfile, shutil
from pathlib import Path
import networkx as nx
from dag_utils import load_graph, critical_path

DOT = shutil.which("dot")            # Graphviz

COL_NODE      = {"task": "#ffcc00", "file": "#99ccff"}
COL_NODE_HOT  = "#ff5555"
COL_EDGE      = "#555555"
COL_EDGE_HOT  = "#ff0000"

# ─────────────────────────────────────────────────────────────
def parse_cp(path_list):
    """Return (hot_nodes, hot_edges) from critical_path() output."""
    hot_nodes = set()
    hot_edges = set()
    for seg in path_list:
        if "⇒" in seg:
            u, rest = seg.split("⇒(", 1)
            time, v = rest.split("s)⇒")
            hot_nodes.update([u, v])
            hot_edges.add((u, v))
        else:
            hot_nodes.add(seg)
    return hot_nodes, hot_edges

def write_dot(G, hot_nodes, hot_edges, dotfile: Path):
    with dotfile.open("w") as fp:
        fp.write("digraph G {\n  rankdir=TB;\n  "
                 "node [shape=box style=filled fontname=\"Helvetica\"];\n")
        # nodes
        for n, d in G.nodes(data=True):
            base_col = COL_NODE.get(d.get("type"), "#dddddd")
            col = COL_NODE_HOT if n in hot_nodes else base_col
            label = f"{n}\\n{d['exec_time']}s"
            fp.write(f'  "{n}" [label="{label}" fillcolor="{col}"];\n')
        # edges
        for u, v, ed in G.edges(data=True):
            col = COL_EDGE_HOT if (u, v) in hot_edges else COL_EDGE
            label = f"{ed['io_time']:.2f}s"
            fp.write(f'  "{u}" -> "{v}" [color="{col}" label="{label}"];\n')
        fp.write("}\n")

# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("annot_graphml", type=Path,
                    help="GraphML that already holds exec_time/io_time")
    ap.add_argument("-o", "--out", type=Path, default=Path("dag_cp.png"),
                    help="png | svg | pdf  (by suffix)")
    args = ap.parse_args()

    if DOT is None:
        raise RuntimeError("Graphviz 'dot' not found – install it.")

    G = load_graph(args.annot_graphml)
    total, cp_list = critical_path(G)
    hot_nodes, hot_edges = parse_cp(cp_list)

    with tempfile.NamedTemporaryFile("w", delete=False, suffix=".dot") as tmp:
        write_dot(G, hot_nodes, hot_edges, Path(tmp.name))
        tmp.flush()
        subprocess.check_call(
            [DOT, "-T", args.out.suffix.lstrip("."), tmp.name, "-o", str(args.out)]
        )

    print(f"Wrote {args.out}  (end-to-end {total:.2f}s)")
