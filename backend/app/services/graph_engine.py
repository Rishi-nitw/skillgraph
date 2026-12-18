from collections import deque
from typing import Any, Dict, List, Set, Tuple
from app.services.skills import PREREQUISITE_SEED, get_skill_category, get_skill_resources, normalize_skill


def has_cycle(nodes: List[str], edges: List[Tuple[str, str]]) -> bool:
    """Detect cycle in directed prerequisite graph using Kahn's algorithm."""
    indegree: Dict[str, int] = {n: 0 for n in nodes}
    adj: Dict[str, List[str]] = {n: [] for n in nodes}
    for src, dst in edges:
        if src in adj and dst in indegree:
            adj[src].append(dst)
            indegree[dst] += 1
    q = deque([n for n, deg in indegree.items() if deg == 0])
    visited = 0
    while q:
        cur = q.popleft()
        visited += 1
        for nxt in adj[cur]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                q.append(nxt)
    return visited != len(nodes)


def build_skill_graph(
    gap_skills: List[Dict[str, Any]],
    extra_prereqs: Dict[str, List[str]] | None = None,
) -> Dict[str, Any]:
    """
    Build a cycle-free React Flow graph (nodes + edges) from gap skills,
    curated prerequisite seed map, and optional LLM-suggested prerequisites.
    """
    skill_map: Dict[str, Dict[str, Any]] = {normalize_skill(s["skill"]): s for s in gap_skills}
    node_set: Set[str] = set(skill_map.keys())
    edge_pairs: List[Tuple[str, str]] = []
    seen_edges: Set[Tuple[str, str]] = set()

    def try_add_edge(prereq: str, target: str) -> None:
        p = normalize_skill(prereq)
        t = normalize_skill(target)
        if not p or not t or p == t:
            return
        if (p, t) in seen_edges:
            return
        candidate_nodes = list(node_set | {p, t})
        candidate_edges = edge_pairs + [(p, t)]
        if not has_cycle(candidate_nodes, candidate_edges):
            node_set.add(p)
            node_set.add(t)
            edge_pairs.append((p, t))
            seen_edges.add((p, t))

    # Merge curated seed prerequisites
    for skill in list(node_set):
        for prereq in PREREQUISITE_SEED.get(skill, []):
            try_add_edge(prereq, skill)

    # Merge LLM-suggested prerequisites (cycle-checked)
    if extra_prereqs:
        for skill, prereqs in extra_prereqs.items():
            norm_skill = normalize_skill(skill)
            if norm_skill in node_set:
                for p in prereqs:
                    try_add_edge(p, norm_skill)

    # Compute topological layers for clean horizontal layout
    indegree: Dict[str, int] = {n: 0 for n in node_set}
    adj: Dict[str, List[str]] = {n: [] for n in node_set}
    for src, dst in edge_pairs:
        adj[src].append(dst)
        indegree[dst] += 1

    depth: Dict[str, int] = {n: 0 for n in node_set}
    q = deque([n for n, deg in indegree.items() if deg == 0])
    while q:
        cur = q.popleft()
        for nxt in adj[cur]:
            depth[nxt] = max(depth[nxt], depth[cur] + 1)
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                q.append(nxt)

    layers: Dict[int, List[str]] = {}
    for n, d in depth.items():
        layers.setdefault(d, []).append(n)

    nodes: List[Dict[str, Any]] = []
    for d in sorted(layers.keys()):
        col = sorted(layers[d])
        for row_idx, name in enumerate(col):
            info = skill_map.get(name, {})
            status = info.get("status", "missing")
            ev_status = info.get("evidence_status", "none")
            if ev_status in ("demonstrated", "verified") and status == "strong":
                color_key = "demonstrated"
            elif status in ("partial", "needs_verification"):
                color_key = "partial"
            elif status == "optional":
                color_key = "optional"
            else:
                color_key = "missing"

            prereqs = [s for s, t in edge_pairs if t == name]
            nodes.append(
                {
                    "id": name,
                    "type": "default",
                    "position": {"x": d * 260 + 40, "y": row_idx * 115 + 40},
                    "data": {
                        "label": name,
                        "skill": name,
                        "category": info.get("category", get_skill_category(name)),
                        "status": status,
                        "color_key": color_key,
                        "evidence_status": ev_status,
                        "current_proficiency": info.get("current_proficiency", 0.0),
                        "required_proficiency": info.get("required_proficiency", 2.0),
                        "gap": info.get("gap", 0.0),
                        "importance": info.get("importance", "prerequisite"),
                        "why_it_matters": info.get("reason") or f"Supports prerequisite progression for your target role.",
                        "prerequisites": prereqs,
                        "resources": get_skill_resources(name),
                    },
                }
            )

    edges: List[Dict[str, Any]] = [
        {
            "id": f"e-{src}-{dst}",
            "source": src,
            "target": dst,
            "animated": True,
        }
        for src, dst in edge_pairs
    ]

    return {"nodes": nodes, "edges": edges, "node_count": len(nodes), "edge_count": len(edges)}
