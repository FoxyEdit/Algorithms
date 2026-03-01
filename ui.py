import random
import time
from typing import Dict, List, Tuple, Optional

import flet as ft
import flet.canvas as cv

from config import COLORS, ICONS, NODE_RADIUS
from models import Node
from algorithms import (
    build_graph,
    mst_prim,
    mst_kruskal,
    connected_components,
    bfs_path,
    dijkstra_path,
)

# Алгоритмы в выпадающем списке
ALG_OPTIONS = [
    ("bfs",        "Волновой (BFS) — A→B"),
    ("dijkstra",   "Дейкстра — A→B"),
    ("mst_prim",   "MST (Прима)"),
    ("mst_kruskal","MST (Крускала)"),
    ("components", "Компоненты связности"),
]

# Цвета для компонент связности
COMP_COLORS = [
    COLORS.RED_400, COLORS.BLUE_400, COLORS.GREEN_400, COLORS.DEEP_PURPLE_400,
    COLORS.ORANGE_400, COLORS.TEAL_400, COLORS.BROWN_400, COLORS.PINK_400, COLORS.CYAN_400,
]


def main(page: ft.Page):
    page.title = "Граф: адаптивная вёрстка, выбор A→B"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 10

    # Текущий размер рабочего поля
    DEFAULT_W, DEFAULT_H = 1000, 620
    ws_w, ws_h = DEFAULT_W, DEFAULT_H

    nodes: List[Node] = []
    node_controls: Dict[int, ft.GestureDetector] = {}

    canvas = cv.Canvas(shapes=[], width=ws_w, height=ws_h)
    workspace = ft.Stack(
        width=ws_w,
        height=ws_h,
        controls=[canvas],
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
    )

    # состояние
    use_complete = ft.Switch(label="Полный граф", value=False)
    radius_slider = ft.Slider(
        min=30, max=250,
        divisions=22,
        value=140,
        label="{value}",
        width=260,
    )
    n_slider = ft.Slider(
        min=3, max=120,
        divisions=117,
        value=25,
        label="кол-во: {value}",
        width=220,
    )
    algo_dd = ft.Dropdown(
        label="Алгоритм",
        value="dijkstra",
        options=[ft.dropdown.Option(k, t) for k, t in ALG_OPTIONS],
        width=260,
    )
    run_btn = ft.ElevatedButton("Запустить", icon=ICONS.PLAY_ARROW)
    gen_btn = ft.OutlinedButton("Сгенерировать", icon=ICONS.AUTO_AWESOME)
    clear_btn = ft.OutlinedButton("Очистить", icon=ICONS.DELETE_OUTLINE)
    recalc_btn = ft.TextButton("Пересчитать", icon=ICONS.REFRESH)

    status = ft.Text("Готово.", size=13, color=COLORS.BLUE_GREY_700)

    # выбор A/B
    selected_a: Optional[int] = None
    selected_b: Optional[int] = None
    src_chip = ft.Chip(
        label=ft.Text("A: —"),
        leading=ft.Icon(ICONS.FLAG_OUTLINED),
        bgcolor=COLORS.GREY_200,
    )
    dst_chip = ft.Chip(
        label=ft.Text("B: —"),
        leading=ft.Icon(ICONS.FLAG_OUTLINED),
        bgcolor=COLORS.GREY_200,
    )
    reset_sel_btn = ft.TextButton("Сбросить A/B", icon=ICONS.CANCEL)

    # данные для рисования
    base_edges: List[Tuple[int, int, float]] = []
    result_edges: List[Tuple[int, int]] = []
    highlight_color = COLORS.RED_600

    # Вспомогательные функции

    def _fmt_ms(ms: float) -> str:
        """Красиво форматирует время в миллисекундах."""
        if ms >= 1000:
            return f"{ms/1000:.3f} s"
        if ms >= 1:
            return f"{ms:.3f} ms"
        return f"{ms*1000:.1f} µs"


    def update_selection_chips():
        src_chip.label = ft.Text(f"A: {selected_a}" if selected_a is not None else "A: —")
        dst_chip.label = ft.Text(f"B: {selected_b}" if selected_b is not None else "B: —")
        page.update()

    def pos_to_bounds(x: float, y: float):
        return (
            max(NODE_RADIUS, min(ws_w - NODE_RADIUS, x)),
            max(NODE_RADIUS, min(ws_h - NODE_RADIUS, y)),
        )

    def set_node_colors_default():
        for nd in nodes:
            nd.color = COLORS.BLUE_GREY_200
            node_controls[nd.idx].content.bgcolor = nd.color

    def color_selected_nodes():
        if selected_a is not None:
            nodes[selected_a].color = COLORS.AMBER_400
            node_controls[selected_a].content.bgcolor = nodes[selected_a].color
        if selected_b is not None:
            nodes[selected_b].color = COLORS.RED_400
            node_controls[selected_b].content.bgcolor = nodes[selected_b].color

    def redraw():
        shapes: List[cv.CanvasObject] = []

        for i, j, _ in base_edges:
            ni, nj = nodes[i], nodes[j]
            shapes.append(
                cv.Line(
                    ni.x, ni.y, nj.x, nj.y,
                    paint=ft.Paint(stroke_width=1, color=COLORS.GREY_400),
                )
            )

        for u, v in result_edges:
            nu, nv = nodes[u], nodes[v]
            shapes.append(
                cv.Line(
                    nu.x, nu.y, nv.x, nv.y,
                    paint=ft.Paint(
                        stroke_width=4,
                        color=highlight_color,
                        stroke_cap=ft.StrokeCap.ROUND,
                    ),
                )
            )

        canvas.shapes = shapes
        page.update()

    def rebuild_edges_and_redraw(auto_run: bool = False):
        nonlocal base_edges
        base_edges, _ = build_graph(nodes, use_complete.value, radius_slider.value)
        redraw()
        if auto_run and algo_dd.value in ("bfs", "dijkstra") \
                and selected_a is not None and selected_b is not None:
            run_algorithm()

    def resize_workspace(new_w: int, new_h: int):
        nonlocal ws_w, ws_h
        new_w = max(320, new_w)
        new_h = max(260, new_h)

        if new_w == ws_w and new_h == ws_h:
            return

        # коэффициенты масштаба
        sx = new_w / ws_w if ws_w else 1.0
        sy = new_h / ws_h if ws_h else 1.0

        for nd in nodes:
            nd.x *= sx
            nd.y *= sy
            nd.x, nd.y = pos_to_bounds(nd.x, nd.y)
            gd = node_controls.get(nd.idx)
            if gd:
                gd.left = nd.x - NODE_RADIUS
                gd.top = nd.y - NODE_RADIUS

        # обновляем размеры поля
        ws_w, ws_h = new_w, new_h
        workspace.width = ws_w
        workspace.height = ws_h
        canvas.width = ws_w
        canvas.height = ws_h

        rebuild_edges_and_redraw(auto_run=True)

    def run_algorithm(_=None):
        nonlocal result_edges, highlight_color
        result_edges = []

        # Подсветка выбранных вершин
        set_node_colors_default()
        color_selected_nodes()

        # Для BFS/Дейкстры без A/B смысла считать нет
        if algo_dd.value in ("bfs", "dijkstra") and (selected_a is None or selected_b is None):
            status.value = "Выберите A и B (клик по вершинам)."
            redraw()
            return

        # 1) время построения графа (рёбра + список смежности)
        t0 = time.perf_counter()
        edges, adj = build_graph(nodes, use_complete.value, radius_slider.value)
        graph_ms = (time.perf_counter() - t0) * 1000.0
        n = len(nodes)

        # 2) время выполнения выбранного алгоритма
        t1 = time.perf_counter()
        status_msg = "Готово."

        if algo_dd.value == "bfs":
            t0 = time.perf_counter()
            result_edges, steps = bfs_path(adj, selected_a, selected_b)
            algo_ms = (time.perf_counter() - t0) * 1000.0
            highlight_color = COLORS.DEEP_PURPLE
            status_msg = (
                "BFS: пути нет."
                if steps is None
                else f"BFS: длина (в шагах) = {steps}."
            )

        elif algo_dd.value == "dijkstra":
            t0 = time.perf_counter()
            result_edges, length = dijkstra_path(adj, selected_a, selected_b)
            algo_ms = (time.perf_counter() - t0) * 1000.0
            highlight_color = COLORS.RED_600
            status_msg = (
                "Дейкстра: пути нет."
                if length is None
                else f"Дейкстра: длина = {length:.1f}."
            )

        elif algo_dd.value == "mst_prim":
            if len(edges) == 0 and n > 1:
                status.value = "Нет рёбер (увеличьте радиус или включите полный граф)."
                redraw()
                return
            t0 = time.perf_counter()
            result_edges, total = mst_prim(adj)
            algo_ms = (time.perf_counter() - t0) * 1000.0
            highlight_color = COLORS.GREEN_500
            status_msg = f"MST (Прима): вес = {total:.1f}, рёбер = {len(result_edges)}."

        elif algo_dd.value == "mst_kruskal":
            if len(edges) == 0 and n > 1:
                status.value = "Нет рёбер (увеличьте радиус или включите полный граф)."
                redraw()
                return
            t0 = time.perf_counter()
            result_edges, total = mst_kruskal(edges, n)
            algo_ms = (time.perf_counter() - t0) * 1000.0
            highlight_color = COLORS.GREEN_700
            status_msg = f"MST (Крускала): вес = {total:.1f}, рёбер = {len(result_edges)}."

        elif algo_dd.value == "components":
            t0 = time.perf_counter()
            comps = connected_components(adj)
            algo_ms = (time.perf_counter() - t0) * 1000.0
            for ci, comp in enumerate(comps):
                col = COMP_COLORS[ci % len(COMP_COLORS)]
                for v in comp:
                    nodes[v].color = col
                    node_controls[v].content.bgcolor = col
            highlight_color = COLORS.BLUE
            status_msg = f"Компоненты: {len(comps)}."
            result_edges = []

        algo_ms = (time.perf_counter() - t1) * 1000.0

        if algo_ms is not None:
            status.value += f"  ⏱ {algo_ms:.3f} ms (граф: {graph_ms:.3f} ms)."

        redraw()

    def make_node_control(node: Node) -> ft.GestureDetector:
        circle = ft.Container(
            width=26,
            height=26,
            bgcolor=node.color,
            border_radius=NODE_RADIUS,
            alignment=ft.alignment.center,
            content=ft.Text(str(node.idx), size=11, weight=ft.FontWeight.BOLD),
        )
        gd = ft.GestureDetector(content=circle, mouse_cursor=ft.MouseCursor.MOVE)
        gd.left = node.x - NODE_RADIUS
        gd.top = node.y - NODE_RADIUS

        def on_pan_update(e: ft.DragUpdateEvent):
            node.x += e.delta_x
            node.y += e.delta_y
            node.x, node.y = pos_to_bounds(node.x, node.y)
            gd.left = node.x - NODE_RADIUS
            gd.top = node.y - NODE_RADIUS
            rebuild_edges_and_redraw(auto_run=True)

        def on_tap(_):
            nonlocal selected_a, selected_b
            if selected_a is None:
                selected_a = node.idx
            elif selected_b is None and node.idx != selected_a:
                selected_b = node.idx
            else:
                selected_a = node.idx
                selected_b = None

            update_selection_chips()
            set_node_colors_default()
            color_selected_nodes()
            page.update()

            if algo_dd.value in ("bfs", "dijkstra") and \
                    selected_a is not None and selected_b is not None:
                run_algorithm()

        gd.on_pan_update = on_pan_update
        gd.on_tap = on_tap
        return gd

    def randomize_nodes():
        nonlocal nodes, node_controls, selected_a, selected_b
        nodes = []
        node_controls = {}
        workspace.controls = [canvas]

        count = int(n_slider.value)
        for i in range(count):
            x = random.uniform(NODE_RADIUS, ws_w - NODE_RADIUS)
            y = random.uniform(NODE_RADIUS, ws_h - NODE_RADIUS)
            node = Node(i, x, y)
            nodes.append(node)
            ctrl = make_node_control(node)
            node_controls[i] = ctrl
            workspace.controls.append(ctrl)

        selected_a = None
        selected_b = None
        update_selection_chips()
        rebuild_edges_and_redraw()

    # Обработчик UI

    def on_algo_change(e):
        if algo_dd.value in ("bfs", "dijkstra") \
                and selected_a is not None and selected_b is not None:
            run_algorithm()
        else:
            status.value = "Готово."
            page.update()

    def on_radius_change(e):
        rebuild_edges_and_redraw(auto_run=True)

    def on_complete_change(e):
        rebuild_edges_and_redraw(auto_run=True)

    def on_reset_selection(e):
        nonlocal selected_a, selected_b
        selected_a = None
        selected_b = None
        set_node_colors_default()
        update_selection_chips()
        rebuild_edges_and_redraw()

    def clear_workspace(_):
        nonlocal nodes, node_controls, base_edges, result_edges, selected_a, selected_b
        nodes = []
        node_controls = {}
        base_edges = []
        result_edges = []
        selected_a = None
        selected_b = None
        workspace.controls = [canvas]
        canvas.shapes = []
        status.value = "Очищено."
        update_selection_chips()
        page.update()

    # Верхние панели

    top_bar = ft.Row(
        controls=[
            gen_btn, clear_btn, recalc_btn,
            ft.VerticalDivider(),
            ft.Icon(ICONS.SCATTER_PLOT), ft.Text("Вершины:"), n_slider,
            ft.VerticalDivider(),
            ft.Text("Радиус:"), radius_slider, use_complete,
            ft.VerticalDivider(),
            ft.Text("Алгоритм:"), algo_dd, run_btn,
        ],
        alignment=ft.MainAxisAlignment.START,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        wrap=True,
    )

    sel_bar = ft.Row(
        controls=[src_chip, dst_chip, reset_sel_btn, ft.Container(width=20), status],
        alignment=ft.MainAxisAlignment.START,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        wrap=True,
    )

    page.add(
        ft.Column(
            controls=[
                ft.Text(
                    "Выберите A и B — путь строится автоматически для BFS/Дейкстры.",
                    size=13,
                    color=COLORS.BLUE_GREY_600,
                ),
                top_bar,
                workspace,
                sel_bar,
            ],
            expand=True,
            spacing=8,
        )
    )

    # Привязка событий
    gen_btn.on_click = lambda e: randomize_nodes()
    clear_btn.on_click = clear_workspace
    recalc_btn.on_click = lambda e: rebuild_edges_and_redraw(auto_run=True)
    algo_dd.on_change = on_algo_change
    radius_slider.on_change = on_radius_change
    use_complete.on_change = on_complete_change
    run_btn.on_click = run_algorithm
    reset_sel_btn.on_click = on_reset_selection

    # Работа с ресайзом окна

    def get_win_size():
        win = getattr(page, "window", None)
        w = getattr(win, "width", None) if win else None
        h = getattr(win, "height", None) if win else None

        w = w or getattr(page, "window_width", None)
        h = h or getattr(page, "window_height", None)

        w = w or getattr(page, "width", None)
        h = h or getattr(page, "height", None)

        return int(w or 1024), int(h or 768)

    def on_resize(e):
        win_w, win_h = get_win_size()
        new_w = max(320, win_w - 40)
        new_h = max(260, int(win_h * 0.6))
        resize_workspace(new_w, new_h)

    page.on_resize = on_resize

    # Старт
    randomize_nodes()
    page.update()
    on_resize(None)  # первая подгонка размеров
