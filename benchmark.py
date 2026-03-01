import time
import tracemalloc
import random

# Импортируем ваши алгоритмы
from algorithms import (
    build_graph,
    mst_prim,
    mst_kruskal,
    connected_components,
    bfs_path,
    dijkstra_path
)


# Тестовый узел с координатами
class MockNode:
    def __init__(self, x, y):
        self.x = x
        self.y = y


def generate_nodes(n, max_coord=100.0):
    return [MockNode(random.uniform(0, max_coord), random.uniform(0, max_coord)) for _ in range(n)]


def measure_performance(func, *args, **kwargs):
    """
    Универсальная функция-обертка.
    Она запускает переданный алгоритм, замеряет время и пиковое потребление памяти.
    """
    # Начинаем следить за памятью
    tracemalloc.start()

    # Засекаем время и запускаем алгоритм
    t_start = time.perf_counter()
    result = func(*args, **kwargs)
    t_end = time.perf_counter()

    # Получаем данные о памяти (текущая, пиковая)
    current_mem, peak_mem = tracemalloc.get_traced_memory()

    # Останавливаем слежку и очищаем память профилировщика
    tracemalloc.stop()

    # Переводим байты в мегабайты (МБ)
    peak_mem_mb = peak_mem / (1024 * 1024)
    elapsed_time = t_end - t_start

    return result, elapsed_time, peak_mem_mb


def run_benchmarks():
    node_counts = [100, 500, 1000, 2000]
    radius = 20.0
    random.seed(42)

    print("=" * 70)
    print(f"{'Алгоритм':<20} | {'Вершины':<8} | {'Время (сек)':<15} | {'Память (МБ)':<15}")
    print("=" * 70)

    for n in node_counts:
        nodes = generate_nodes(n)

        # 1. Построение графа
        (edges, adj), t_build, m_build = measure_performance(build_graph, nodes, use_complete=False, radius=radius)
        print(f"{'build_graph':<20} | {n:<8} | {t_build:<15.4f} | {m_build:<15.4f}")

        # 2. Остовные деревья
        _, t_prim, m_prim = measure_performance(mst_prim, adj)
        print(f"{'mst_prim':<20} | {n:<8} | {t_prim:<15.4f} | {m_prim:<15.4f}")

        _, t_kruskal, m_kruskal = measure_performance(mst_kruskal, edges, n)
        print(f"{'mst_kruskal':<20} | {n:<8} | {t_kruskal:<15.4f} | {m_kruskal:<15.4f}")

        # 3. Компоненты связности
        _, t_cc, m_cc = measure_performance(connected_components, adj)
        print(f"{'connected_comps':<20} | {n:<8} | {t_cc:<15.4f} | {m_cc:<15.4f}")

        # Выбираем случайные точки для поиска пути
        src, dst = random.randint(0, n - 1), random.randint(0, n - 1)

        # 4. Поиск пути
        _, t_bfs, m_bfs = measure_performance(bfs_path, adj, src, dst)
        print(f"{'bfs_path':<20} | {n:<8} | {t_bfs:<15.4f} | {m_bfs:<15.4f}")

        _, t_dij, m_dij = measure_performance(dijkstra_path, adj, src, dst)
        print(f"{'dijkstra_path':<20} | {n:<8} | {t_dij:<15.4f} | {m_dij:<15.4f}")

        print("-" * 70)


if __name__ == "__main__":
    print("Запуск комплексного профилирования (Скорость + Память)...")
    run_benchmarks()
