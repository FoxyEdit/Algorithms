import math
import heapq
from collections import deque
from typing import List, Tuple, Dict, Optional

from models import Node


def build_graph(
    nodes: List[Node],
    use_complete: bool,
    radius: float,
) -> Tuple[List[Tuple[int, int, float]], Dict[int, List[Tuple[int, float]]]]:
    """
    Строит граф по ебанным вершинам.

    nodes — список вершин с координатами
    use_complete — если True, соединяем каждую пару вершин
    radius — если False, соединяем только те, что ближе radius. Да тофтология

    Возвращает двух пидоров:
      edges — список рёбер (i, j, вес)
      adj — список смежности: вершина -> [(сосед, вес), ...]
    """
    n = len(nodes)
    edges: List[Tuple[int, int, float]] = []
    adj: Dict[int, List[Tuple[int, float]]] = {i: [] for i in range(n)}

    for i in range(n):
        for j in range(i + 1, n):
            dx = nodes[i].x - nodes[j].x
            dy = nodes[i].y - nodes[j].y
            w = math.hypot(dx, dy)  # расстояние между точками

            if use_complete or w <= radius:
                edges.append((i, j, w))
                adj[i].append((j, w))
                adj[j].append((i, w))

    return edges, adj


def mst_prim(adj: Dict[int, List[Tuple[int, float]]]) -> Tuple[List[Tuple[int, int]], float]:
    # Минимальное остовное дерево по Приму. Работает и не со связанными вершинами. Строит лес с белками.
    n = len(adj)
    if n == 0:
        return [], 0.0

    used = [False] * n
    res: List[Tuple[int, int]] = []
    total = 0.0

    for start in range(n):
        if used[start]:
            continue
        used[start] = True
        pq: List[Tuple[float, int, int]] = []  # (вес, откуда, куда)

        for v, w in adj[start]:
            heapq.heappush(pq, (w, start, v))

        while pq:
            w, u, v = heapq.heappop(pq)
            if used[v]:
                continue
            used[v] = True
            res.append((u, v))
            total += w

            for to, ww in adj[v]:
                if not used[to]:
                    heapq.heappush(pq, (ww, v, to))

    return res, total


def mst_kruskal(edges: List[Tuple[int, int, float]], n: int) -> Tuple[List[Tuple[int, int]], float]:
    # Минимальное остовное дерево по Крускалу.
    parent = list(range(n))
    rank = [0] * n

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> bool:
        ra, rb = find(a), find(b)
        if ra == rb:
            return False
        if rank[ra] < rank[rb]:
            parent[ra] = rb
        elif rank[ra] > rank[rb]:
            parent[rb] = ra
        else:
            parent[rb] = ra
            rank[ra] += 1
        return True

    res: List[Tuple[int, int]] = []
    total = 0.0

    for u, v, w in sorted(edges, key=lambda e: e[2]):
        if union(u, v):
            res.append((u, v))
            total += w

    return res, total


def connected_components(adj: Dict[int, List[Tuple[int, float]]]):
    # Поиск компонент связности обычный BFS по всем вершинам. Возвращает список гандонов множеств вершин.
    n = len(adj)
    seen = [False] * n
    comps = []

    for s in range(n):
        if seen[s]:
            continue
        q = deque([s])
        seen[s] = True
        comp = {s}

        while q:
            u = q.popleft()
            for v, _ in adj[u]:
                if not seen[v]:
                    seen[v] = True
                    comp.add(v)
                    q.append(v)
        comps.append(comp)
    return comps

def bfs_path(
    adj: Dict[int, List[Tuple[int, float]]],
    src: int,
    dst: int
) -> Tuple[List[Tuple[int, int]], Optional[int]]:
    # BFS-путь из src в dst. Возвращает список рёбер пути и длину в шагах. БЛЯТЬ КОЛИЧЕСТВО.
    n = len(adj)
    prev = [-1] * n
    dist: List[Optional[int]] = [None] * n

    dist[src] = 0
    q = deque([src])

    while q:
        u = q.popleft()
        if u == dst:
            break
        for v, _ in adj[u]:
            if dist[v] is None:
                dist[v] = dist[u] + 1
                prev[v] = u
                q.append(v)

    if dist[dst] is None:
        return [], None

    path: List[Tuple[int, int]] = []
    cur = dst
    while prev[cur] != -1:
        path.append((prev[cur], cur))
        cur = prev[cur]
    path.reverse()
    return path, dist[dst]


def dijkstra_path(
    adj: Dict[int, List[Tuple[int, float]]],
    src: int,
    dst: int
) -> Tuple[List[Tuple[int, int]], Optional[float]]:
    # Заебаться искать кратчайший путь по весам рёбер Дейкстра.
    n = len(adj)
    dist = [math.inf] * n
    prev = [-1] * n

    dist[src] = 0.0
    pq: List[Tuple[float, int]] = [(0.0, src)]

    while pq:
        d, u = heapq.heappop(pq)
        if d != dist[u]:
            continue
        if u == dst:
            break
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                prev[v] = u
                heapq.heappush(pq, (nd, v))

    if math.isinf(dist[dst]):
        return [], None

    path: List[Tuple[int, int]] = []
    cur = dst
    while prev[cur] != -1:
        path.append((prev[cur], cur))
        cur = prev[cur]
    path.reverse()
    return path, dist[dst]
