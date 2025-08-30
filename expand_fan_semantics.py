#!/usr/bin/env python3
# expand_fan_semantics.py  (v3.2 – sequential one-to-one, no duplicates)

from __future__ import annotations
import argparse, ast, re
from pathlib import Path
import networkx as nx
from dag_utils import load_graph

FOUT, FIN = "__fanout", "__fanin"

def as_int(val) -> int:
    if isinstance(val, (int, float)): return int(val)
    try: obj = ast.literal_eval(str(val))
    except Exception: return 1
    while isinstance(obj, (list, tuple)): obj = obj[0] if obj else 1
    return int(obj or 1)

def clones_of(G, base, suffix):
    pat = re.compile(re.escape(base)+re.escape(suffix)+r"(\d+)$")
    return sorted((n for n in G if pat.search(n)),
                  key=lambda n:int(pat.search(n).group(1)))

def base(n): return n.split(FOUT)[0].split(FIN)[0]

# ───────── fan-out ───────────────────────────────────────────
def _fan_out(G, src, dst, edata):
    n = as_int(edata.get("num_destinations",1))
    if n<=1: return
    dst1 = f"{dst}{FOUT}1"; nx.relabel_nodes(G,{dst:dst1},copy=False)

    in_e  = list(G.in_edges (dst1,data=True))
    out_e = list(G.out_edges(dst1,data=True))
    G.remove_edge(src,dst1)

    for i in range(1,n+1):
        clone = f"{dst}{FOUT}{i}"
        if clone not in G: G.add_node(clone,**G.nodes[dst1])
        G.add_edge(src,clone,**edata)

        for p,_,d2 in in_e:
            if p!=src and d2.get("type")!="sequential":
                G.add_edge(p,clone,**d2)
        for _,succ,d2 in out_e:
            if d2.get("type")!="sequential":
                G.add_edge(clone,succ,**d2)

# ───────── fan-in ────────────────────────────────────────────
def _fan_in(G, src, dst, edata):
    n = as_int(edata.get("num_sources",1))
    if n<=1: return
    src1 = f"{src}{FIN}1"; nx.relabel_nodes(G,{src:src1},copy=False)

    in_e  = list(G.in_edges(src1,data=True))
    out_e = [(s,d2) for _,s,d2 in G.out_edges(src1,data=True) if s!=dst]
    G.remove_edge(src1,dst)

    for i in range(1,n+1):
        clone = f"{src}{FIN}{i}"
        if clone not in G: G.add_node(clone,**G.nodes[src1])

        for p,_,d2 in in_e:
            if d2.get("type")!="sequential":
                G.add_edge(p,clone,**d2)
        for succ,d2 in out_e:
            if d2.get("type")!="sequential":
                G.add_edge(clone,succ,**d2)

        G.add_edge(clone,dst,**edata)

# ───────── sequential repair ─────────────────────────────────
def _repair_seq(G: nx.DiGraph, seq_edges):
    """
    Sequential edge fix-up:
      • remove *any* sequential edge between the clone sets
      • add exactly clone-i → clone-i
    """
    for u_orig, v_orig, edata in seq_edges:
        # All clones (or the single non-cloned vertex)
        cu = clones_of(G, base(u_orig), FOUT) or \
             clones_of(G, base(u_orig), FIN)  or [u_orig.replace(base(u_orig), f"{base(u_orig)}{FOUT}1" if f"{base(u_orig)}{FOUT}1" in G else u_orig)]
        cv = clones_of(G, base(v_orig), FOUT) or \
             clones_of(G, base(v_orig), FIN)  or [v_orig.replace(base(v_orig), f"{base(v_orig)}{FIN}1"  if f"{base(v_orig)}{FIN}1"  in G else v_orig)]

        # 1️⃣ remove any pre-existing sequential edge between the two sets
        for x in cu:
            for y in cv:
                if G.has_edge(x, y) and G.edges[x, y].get("type") == "sequential":
                    G.remove_edge(x, y)

        # 2️⃣ insert exactly one edge per index (wrap if counts differ)
        m = max(len(cu), len(cv))
        for i in range(m):
            G.add_edge(cu[i % len(cu)],
                       cv[i % len(cv)],
                       **edata)

# ───────── driver ───────────────────────────────────────────
def expand(G0:nx.DiGraph)->nx.DiGraph:
    G=G0.copy(); seq=[]
    for u,v,d in list(G.edges(data=True)):
        t=d.get("type")
        if t=="fan-out": _fan_out(G,u,v,d)
        elif t=="fan-in": _fan_in(G,u,v,d)
        elif t=="sequential": seq.append((u,v,d))
    _repair_seq(G,seq); return G

if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("graphml",type=Path)
    ap.add_argument("-o","--out",type=Path,default=Path("fan_expanded.graphml"))
    args=ap.parse_args()
    G0=load_graph(args.graphml); G=expand(nx.DiGraph(G0))
    nx.write_graphml(G,args.out)
    print(f"Wrote {args.out}  (nodes {G.number_of_nodes()}, edges {G.number_of_edges()})")
