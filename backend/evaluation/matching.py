"""Three-Stage Exact Integer Event-Matching Protocol (DEC-M5)."""

from __future__ import annotations

from collections import deque
from fractions import Fraction
from typing import Sequence

from backend.evaluation.models import DiscreteInterval, MatchedPair, MatchingResult


def interval_intersection(a: DiscreteInterval, b: DiscreteInterval) -> int:
    """Exact integer intersection length |A ∩ B| for 1-based inclusive intervals."""
    return max(0, min(a.end, b.end) - max(a.start, b.start) + 1)


def _is_iou_eligible(inter: int, union: int, threshold_frac: Fraction) -> bool:
    """Exact integer IoU check: inter / union >= p / q  <=>  inter * q >= p * union."""
    if inter <= 0 or union <= 0:
        return False
    return inter * threshold_frac.denominator >= threshold_frac.numerator * union


def _solve_max_card_and_max_inter(
    n_gt: int,
    n_pred: int,
    edges: list[tuple[int, int, int]],
    blocked_gt: set[int],
    blocked_pred: set[int],
) -> tuple[int, int]:
    """Compute (m_star, o_star) on residual bipartite graph via Min-Cost Max-Flow."""
    # Node indices: 0=S, 1..n_gt=GT, n_gt+1..n_gt+n_pred=Pred, n_gt+n_pred+1=T
    source = 0
    sink = n_gt + n_pred + 1
    num_nodes = sink + 1

    # Each edge: [to, cap, cost, rev_idx]
    adj: list[list[list[int]]] = [[] for _ in range(num_nodes)]

    def add_edge(u: int, v: int, cap: int, cost: int) -> None:
        adj[u].append([v, cap, cost, len(adj[v])])
        adj[v].append([u, 0, -cost, len(adj[u]) - 1])

    for i in range(n_gt):
        if i not in blocked_gt:
            add_edge(source, 1 + i, 1, 0)
    for j in range(n_pred):
        if j not in blocked_pred:
            add_edge(1 + n_gt + j, sink, 1, 0)
    for i, j, inter in edges:
        if i not in blocked_gt and j not in blocked_pred:
            add_edge(1 + i, 1 + n_gt + j, 1, -inter)

    total_flow = 0
    total_cost = 0
    inf = 10**18

    while True:
        dist = [inf] * num_nodes
        parent_node = [-1] * num_nodes
        parent_edge = [-1] * num_nodes
        in_queue = [False] * num_nodes

        dist[source] = 0
        q: deque[int] = deque([source])
        in_queue[source] = True

        while q:
            u = q.popleft()
            in_queue[u] = False
            for idx, (v, cap, cost, _) in enumerate(adj[u]):
                if cap > 0 and dist[u] + cost < dist[v]:
                    dist[v] = dist[u] + cost
                    parent_node[v] = u
                    parent_edge[v] = idx
                    if not in_queue[v]:
                        q.append(v)
                        in_queue[v] = True

        if dist[sink] == inf:
            break

        total_flow += 1
        total_cost += dist[sink]
        v = sink
        while v != source:
            u = parent_node[v]
            e_idx = parent_edge[v]
            rev_idx = adj[u][e_idx][3]
            adj[u][e_idx][1] -= 1
            adj[v][rev_idx][1] += 1
            v = u

    return total_flow, -total_cost


def match_events_exact(
    ground_truth: Sequence[DiscreteInterval],
    predictions: Sequence[DiscreteInterval],
    iou_threshold: float = 0.1,
) -> MatchingResult:
    """Run the DEC-M5 Three-Stage Exact Integer Event-Matching Protocol."""
    if not (0.0 < iou_threshold <= 1.0):
        raise ValueError(f"iou_threshold must be in (0, 1], got {iou_threshold}")

    gt_sorted = tuple(sorted(ground_truth, key=lambda iv: (iv.start, iv.end)))
    pred_sorted = tuple(sorted(predictions, key=lambda iv: (iv.start, iv.end)))
    n_gt = len(gt_sorted)
    n_pred = len(pred_sorted)

    if n_gt == 0 or n_pred == 0:
        return MatchingResult(
            iou_threshold=iou_threshold,
            m_star=0,
            o_star=0,
            matched_pairs=(),
            unmatched_gt_indices=tuple(range(n_gt)),
            unmatched_pred_indices=tuple(range(n_pred)),
        )

    thresh_frac = Fraction(str(iou_threshold))
    edges: list[tuple[int, int, int]] = []
    for i, g in enumerate(gt_sorted):
        for j, p in enumerate(pred_sorted):
            inter = interval_intersection(g, p)
            if inter > 0:
                union = g.length + p.length - inter
                if _is_iou_eligible(inter, union, thresh_frac):
                    edges.append((i, j, inter))

    if not edges:
        return MatchingResult(
            iou_threshold=iou_threshold,
            m_star=0,
            o_star=0,
            matched_pairs=(),
            unmatched_gt_indices=tuple(range(n_gt)),
            unmatched_pred_indices=tuple(range(n_pred)),
        )

    # Stage 1 & Stage 2: Exact m_star and o_star
    m_star, o_star = _solve_max_card_and_max_inter(n_gt, n_pred, edges, set(), set())

    # Stage 3: Deterministic Lexicographic Tie-Breaking
    locked_gt: set[int] = set()
    locked_pred: set[int] = set()
    locked_pairs: list[MatchedPair] = []
    locked_inter_sum = 0

    for i, j, inter in edges:
        if i in locked_gt or j in locked_pred:
            continue
        test_gt = locked_gt | {i}
        test_pred = locked_pred | {j}
        m_res, o_res = _solve_max_card_and_max_inter(n_gt, n_pred, edges, test_gt, test_pred)
        if len(locked_pairs) + 1 + m_res == m_star and locked_inter_sum + inter + o_res == o_star:
            locked_gt.add(i)
            locked_pred.add(j)
            locked_inter_sum += inter
            g = gt_sorted[i]
            p = pred_sorted[j]
            union = g.length + p.length - inter
            locked_pairs.append(
                MatchedPair(
                    gt_index=i,
                    pred_index=j,
                    gt_interval=g,
                    pred_interval=p,
                    intersection=inter,
                    union=union,
                    iou=inter / union,
                )
            )

    unmatched_gt = tuple(i for i in range(n_gt) if i not in locked_gt)
    unmatched_pred = tuple(j for j in range(n_pred) if j not in locked_pred)

    return MatchingResult(
        iou_threshold=iou_threshold,
        m_star=m_star,
        o_star=o_star,
        matched_pairs=tuple(locked_pairs),
        unmatched_gt_indices=unmatched_gt,
        unmatched_pred_indices=unmatched_pred,
    )
