#!/usr/bin/env python3
# flow_dag_tools/4_visualize_dag.py
"""
Render a FlowForecaster DAG as PNG/SVG with a DOT top-down layout.
"""

import argparse, subprocess, tempfile, shutil
from pathlib import Path
import networkx as nx

DOT = shutil.which("dot")              # part of Graphviz
COLORS = {"task": "#ffcc00", "file": "#99ccff"}

def write_dot(G: nx.DiGraph, path: Path):
    with path.open("w") as fp:
        fp.write("digraph G {\nrankdir=TB;\nnode[shape=box style=filled];\n")
        for n,d in G.nodes(data=True):
            color = COLORS.get(d.get("type"), "#dddddd")
            fp.write(f'"{n}" [fillcolor="{color}"];\n')
        for u, v in G.edges():          # DiGraph ⇒ plain 2-tuple
            fp.write(f'  "{u}" -> "{v}";\n')
        fp.write("}\n")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("graphml", type=Path)
    ap.add_argument("-o", "--out", type=Path, default=Path("dag.png"),
                    help="output image (png/svg/pdf supported by Graphviz)")
    args = ap.parse_args()

    if DOT is None:
        raise RuntimeError("Graphviz 'dot' not found – install graphviz.")

    G = nx.read_graphml(args.graphml)
    with tempfile.NamedTemporaryFile("w+", delete=False, suffix=".dot") as tmp:
        write_dot(G, Path(tmp.name))
        tmp.flush()
        subprocess.check_call([DOT, "-T", args.out.suffix.lstrip("."), tmp.name, "-o", str(args.out)])

    print(f"Wrote {args.out}  (nodes: {G.number_of_nodes()}, edges: {G.number_of_edges()})")

if __name__ == "__main__":
    main()
