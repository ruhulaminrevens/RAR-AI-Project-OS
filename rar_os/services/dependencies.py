"""Deterministic roadmap dependency DAG validation, blocker propagation, and optional critical path."""
from collections import defaultdict
import heapq


class DependencyError(ValueError):
    """Raised when a roadmap dependency graph violates DAG invariants."""


def _milestone_order_map(roadmap):
    return {m["id"]: m.get("order", 0) for m in roadmap.get("milestones", [])}


def validate_graph(roadmap):
    """Validate nodes and edges; return deterministic topological order and adjacency maps."""
    nodes = roadmap.get("nodes", [])
    by_id = {}
    for node in nodes:
        nid = node["id"]
        if nid in by_id:
            raise DependencyError(f"Duplicate node ID: {nid}")
        by_id[nid] = node

    deps = {}
    dependents = defaultdict(list)
    for nid, node in by_id.items():
        seen_edges = set()
        node_deps = []
        for dep in node.get("dependencies", []):
            if dep == nid:
                raise DependencyError(f"Self-dependency forbidden: {nid}")
            if dep not in by_id:
                raise DependencyError(f"Dangling dependency: {nid} -> {dep}")
            if dep in seen_edges:
                raise DependencyError(f"Duplicate dependency edge: {nid} -> {dep}")
            seen_edges.add(dep)
            node_deps.append(dep)
            dependents[dep].append(nid)
        deps[nid] = sorted(node_deps)

    for nid in list(dependents):
        dependents[nid] = sorted(dependents[nid])

    # Kahn's algorithm with deterministic tie-breaking by (milestone_order, node_id)
    ms_order = _milestone_order_map(roadmap)
    in_degree = {nid: len(deps[nid]) for nid in by_id}
    heap = [
        (ms_order.get(by_id[nid].get("milestone_id"), 0), nid)
        for nid, deg in in_degree.items()
        if deg == 0
    ]
    heapq.heapify(heap)

    order = []
    while heap:
        _, current = heapq.heappop(heap)
        order.append(current)
        for nxt in dependents.get(current, []):
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                heapq.heappush(heap, (ms_order.get(by_id[nxt].get("milestone_id"), 0), nxt))

    if len(order) != len(by_id):
        cycle = find_cycle(deps)
        raise DependencyError("Dependency cycle detected: " + " -> ".join(cycle))

    # Compute deterministic DAG depth (longest path length from any root in hops)
    depth = {}
    for nid in order:
        depth[nid] = 0 if not deps[nid] else 1 + max(depth[d] for d in deps[nid])

    return {
        "order": order,
        "dependencies": deps,
        "dependents": {nid: dependents.get(nid, []) for nid in sorted(by_id)},
        "depth": depth,
        "node_count": len(by_id),
        "edge_count": sum(len(v) for v in deps.values()),
    }


def find_cycle(deps):
    """Return a deterministic cycle path [a, b, ..., a] for error diagnostics."""
    state = {}  # 0=unvisited, 1=visiting, 2=done
    parent = {}

    for start in sorted(deps):
        if state.get(start, 0) != 0:
            continue
        stack = [(start, iter(deps[start]))]
        state[start] = 1
        while stack:
            node, children = stack[-1]
            try:
                nxt = next(children)
            except StopIteration:
                state[node] = 2
                stack.pop()
                continue
            nxt_state = state.get(nxt, 0)
            if nxt_state == 1:
                cycle = [nxt, node]
                cur = node
                while cur != nxt and cur in parent:
                    cur = parent[cur]
                    cycle.append(cur)
                cycle.reverse()
                return cycle
            if nxt_state == 0:
                parent[nxt] = node
                state[nxt] = 1
                stack.append((nxt, iter(deps.get(nxt, []))))
    return []


def propagate_blockers(roadmap, node_statuses):
    """Compute direct and transitive blockers for each node given projected statuses."""
    graph = validate_graph(roadmap)
    deps = graph["dependencies"]
    order = graph["order"]
    blocking_states = {"BLOCKED", "STALE", "UNKNOWN"}
    completed_states = {"VERIFIED_DONE", "NOT_APPLICABLE"}

    blocked_by = {}
    unmet_deps = {}
    transitive_blocked = {}

    for nid in order:
        direct_unmet = []
        direct_blockers = []
        trans = set()
        for dep in deps[nid]:
            dep_status = node_statuses.get(dep, "UNKNOWN")
            if dep_status not in completed_states:
                direct_unmet.append(dep)
            if dep_status in blocking_states:
                direct_blockers.append(dep)
                trans.add(dep)
            if transitive_blocked.get(dep):
                trans.update(transitive_blocked[dep])
                if dep not in direct_blockers and dep_status not in completed_states:
                    direct_blockers.append(dep)
        unmet_deps[nid] = sorted(direct_unmet)
        blocked_by[nid] = sorted(direct_blockers)
        transitive_blocked[nid] = sorted(trans)

    return {
        "order": order,
        "unmet_dependencies": unmet_deps,
        "direct_blockers": blocked_by,
        "transitive_blockers": transitive_blocked,
    }


def critical_path(roadmap):
    """Compute estimate-based critical path ONLY when explicit estimate_hours exist on all nodes."""
    graph = validate_graph(roadmap)
    nodes = {n["id"]: n for n in roadmap.get("nodes", [])}
    if not nodes:
        return {"available": False, "reason": "No roadmap nodes defined", "path": [], "total_estimate_hours": None}
    missing = sorted(nid for nid, n in nodes.items() if n.get("estimate_hours") is None)
    if missing:
        return {
            "available": False,
            "reason": f"Missing explicit estimate_hours on {len(missing)} node(s); no schedule fabricated",
            "missing_estimates": missing,
            "path": [],
            "total_estimate_hours": None,
        }

    deps = graph["dependencies"]
    best_total = {}
    predecessor = {}
    for nid in graph["order"]:
        est = float(nodes[nid]["estimate_hours"])
        if not deps[nid]:
            best_total[nid] = est
            predecessor[nid] = None
        else:
            best_dep = max(deps[nid], key=lambda d: (best_total[d], d))
            best_total[nid] = best_total[best_dep] + est
            predecessor[nid] = best_dep

    end = max(graph["order"], key=lambda n: (best_total[n], n))
    path = []
    cur = end
    while cur is not None:
        path.append(cur)
        cur = predecessor[cur]
    path.reverse()
    return {
        "available": True,
        "path": path,
        "total_estimate_hours": round(best_total[end], 2),
        "note": "Planning estimate sum only; not a calendar date or delivery commitment.",
    }


def ready_frontier(roadmap, node_statuses):
    """Return unblocked, non-completed nodes ready to execute and flag scope-path overlaps."""
    graph = validate_graph(roadmap)
    nodes = {n["id"]: n for n in roadmap.get("nodes", [])}
    completed = {"VERIFIED_DONE", "NOT_APPLICABLE"}
    ready = []
    for nid in graph["order"]:
        status = node_statuses.get(nid, "NOT_STARTED")
        if status in completed or status == "BLOCKED":
            continue
        if all(node_statuses.get(d, "UNKNOWN") in completed for d in graph["dependencies"][nid]):
            ready.append(nid)

    # Detect potential overlapping scope_paths among ready nodes (single-writer coordination boundary)
    overlaps = []
    for i, left in enumerate(ready):
        left_scopes = set(nodes[left].get("scope_paths", []))
        if not left_scopes:
            continue
        for right in ready[i + 1:]:
            right_scopes = set(nodes[right].get("scope_paths", []))
            shared = sorted(left_scopes & right_scopes)
            if shared:
                overlaps.append({"nodes": [left, right], "shared_paths": shared})

    return {
        "ready_nodes": ready,
        "scope_overlaps": overlaps,
        "note": "Parallel execution requires isolated branches and non-overlapping scopes under single-writer coordination.",
    }
