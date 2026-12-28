# Ruta destino: rpi-qnmr/pcb/route_board.py
"""Rutea automáticamente qnmr-probe.kicad_pcb con un ruteador de laberinto.

- Plano de masa en B.Cu para la red GND.
- A* en rejilla de 0,5 mm, dos capas (F.Cu / B.Cu) con vías.
- Orden: alimentación primero (pistas anchas), luego señal, RF al final.

Uso:
    python3 route_board.py
"""
import heapq
import math
import os
import random

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "qnmr-probe.kicad_pcb")

GRID = 0.5                 # mm
BOARD_W, BOARD_H = 120.0, 80.0
NX, NY = int(BOARD_W / GRID) + 1, int(BOARD_H / GRID) + 1
EDGE = 0.6                 # margen al borde
CLEARANCE = 0.3            # mm

WIDTH_SIGNAL = 0.2
WIDTH_POWER = 0.3
VIA_COST = 8              # coste en celdas de una vía

ORDER_PRIORITY = ["TX_EN", "SPI_MISO", "SPI_MOSI", "SPI_SCLK", "SPI_CS",
                  "TX_PWM", "PHASE", "+5V", "3V3", "PROBE", "RX_IN",
                  "LNA_OUT", "MIX_IN", "RF_TX", "RF0", "RF1", "AMP_OUT"]
SKIP_NETS = {"GND"}        # GND va por el plano (con vías de cosido en pads SMD)


def to_cell(x, y):
    return int(round(x / GRID)), int(round(y / GRID))


def mm(v):
    return pcbnew.ToMM(v)


class Grid:
    def __init__(self):
        self.blocked = [dict(), dict()]
        self.pad_cells = set()
        for ix in range(NX):
            for iy in range(NY):
                x, y = ix * GRID, iy * GRID
                if x < EDGE or x > BOARD_W - EDGE or y < EDGE or y > BOARD_H - EDGE:
                    self.blocked[0][(ix, iy)] = ""
                    self.blocked[1][(ix, iy)] = ""

    def block(self, ix, iy, layer, owner):
        key = (ix, iy)
        cur = self.blocked[layer].get(key)
        if cur == "":
            return
        if cur is None or owner == "":
            self.blocked[layer][key] = owner

    def block_rect(self, x0, y0, x1, y1, owner, layers=(0, 1)):
        i0, j0 = to_cell(min(x0, x1), min(y0, y1))
        i1, j1 = to_cell(max(x0, x1), max(y0, y1))
        for ix in range(i0, i1 + 1):
            for iy in range(j0, j1 + 1):
                for layer in layers:
                    self.block(ix, iy, layer, owner)

    def block_pad(self, pad, owner, expand=CLEARANCE):
        bb = pad.GetBoundingBox()
        self.block_rect(mm(bb.GetLeft()) - expand, mm(bb.GetTop()) - expand,
                        mm(bb.GetRight()) + expand, mm(bb.GetBottom()) + expand,
                        owner)

    def block_track(self, start, end, width, layer, owner):
        x0, y0 = mm(start.x), mm(start.y)
        x1, y1 = mm(end.x), mm(end.y)
        r = width / 2 + 0.4       # margen + holgura para pistas de otro ancho
        length = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(length / (GRID / 2)))
        for k in range(steps + 1):
            t = k / steps
            self.block_rect(x0 + (x1 - x0) * t - r, y0 + (y1 - y0) * t - r,
                            x0 + (x1 - x0) * t + r, y0 + (y1 - y0) * t + r,
                            owner, layers=(layer,))

    def via_ok(self, ix, iy, net):
        if (ix, iy) in self.pad_cells:
            return False
        for dx in (-2, -1, 0, 1, 2):
            for dy in (-2, -1, 0, 1, 2):
                if (ix + dx, iy + dy) in self.pad_cells:
                    return False
                for layer in (0, 1):
                    if self.blocked[layer].get((ix + dx, iy + dy)) not in (net, None):
                        return False
        return True


def astar(grid, starts, goals, net):
    """starts/goals: conjuntos de nodos (ix, iy, layer). Devuelve camino o None."""
    goal_cells = {(g[0], g[1]) for g in goals}

    def h(ix, iy):
        return min(abs(ix - g[0]) + abs(iy - g[1]) for g in goals)

    heap = []
    dist = {}
    prev = {}
    for node in starts:
        ix, iy, layer = node
        if grid.blocked[layer].get((ix, iy)) not in (net, None):
            continue
        dist[node] = 0
        heapq.heappush(heap, (h(ix, iy), 0, node))
    while heap:
        f, g, node = heapq.heappop(heap)
        if g > dist.get(node, 1e18):
            continue
        ix, iy, layer = node
        if node in goals:
            path = [node]
            while node in prev:
                node = prev[node]
                path.append(node)
            return path[::-1]
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx_, ny_ = ix + dx, iy + dy
            if not (0 <= nx_ < NX and 0 <= ny_ < NY):
                continue
            owner = grid.blocked[layer].get((nx_, ny_))
            if owner not in (net, None):
                continue
            nnode = (nx_, ny_, layer)
            nd = g + 1
            if nd < dist.get(nnode, 1e18):
                dist[nnode] = nd
                prev[nnode] = node
                heapq.heappush(heap, (nd + h(nx_, ny_), nd, nnode))
        other = 1 - layer
        if grid.via_ok(ix, iy, net):
            nnode = (ix, iy, other)
            nd = g + VIA_COST
            if nd < dist.get(nnode, 1e18):
                dist[nnode] = nd
                prev[nnode] = node
                heapq.heappush(heap, (nd + h(ix, iy), nd, nnode))
    return None


def runs(path):
    """Agrupa el camino en tramos rectos: [(layer, (x0,y0), (x1,y1))]."""
    out = []
    i = 0
    while i < len(path):
        ix, iy, layer = path[i]
        j = i
        while (j + 1 < len(path) and path[j + 1][2] == layer and
               (path[j + 1][0] == ix or path[j + 1][1] == iy)):
            j += 1
        if j > i:
            out.append((layer, (ix, iy), (path[j][0], path[j][1])))
            i = j          # comparte la celda del giro con el tramo siguiente
        else:
            i += 1
    return out


def main(seed=None, verbose=True):
    board = pcbnew.LoadBoard(PCB)
    nets = {n.GetNetname(): n for n in board.GetNetsByName().values()}

    grid = Grid()

    # obstaculos: todos los pads y las zonas de exclusión de los footprints
    pads_by_net = {}
    pad_cells = set()
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            net = pad.GetNetname()
            pads_by_net.setdefault(net, []).append(pad)
            grid.block_pad(pad, net)
            bb = pad.GetBoundingBox()
            pad_cells.add(to_cell(mm(bb.GetCenter().x), mm(bb.GetCenter().y)))
        for zone in fp.Zones():
            bb = zone.GetBoundingBox()
            grid.block_rect(mm(bb.GetLeft()), mm(bb.GetTop()),
                            mm(bb.GetRight()), mm(bb.GetBottom()), "")
    grid.pad_cells = pad_cells

    # plano de masa en B.Cu
    gnd = nets.get("GND")
    if gnd is not None:
        zone = pcbnew.ZONE(board)
        zone.SetLayer(pcbnew.B_Cu)
        zone.SetNet(gnd)
        outline = zone.Outline()
        outline.NewOutline()
        for x, y in [(EDGE, EDGE), (BOARD_W - EDGE, EDGE),
                     (BOARD_W - EDGE, BOARD_H - EDGE), (EDGE, BOARD_H - EDGE)]:
            outline.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
        board.Add(zone)

    # orden de ruteo
    routable = [n for n in pads_by_net if n and n not in SKIP_NETS]
    priority = {n: i for i, n in enumerate(ORDER_PRIORITY)}

    def key(n):
        return (99 if n == "GND" else priority.get(n, len(ORDER_PRIORITY)), n)

    def pad_nodes(pad):
        c = to_cell(mm(pad.GetPosition().x), mm(pad.GetPosition().y))
        layers = set()
        if pad.IsOnLayer(pcbnew.F_Cu):
            layers.add(0)
        if pad.IsOnLayer(pcbnew.B_Cu):
            layers.add(1)
        return {(c[0], c[1], l) for l in (layers or {0})}

    def nearest_order(pads):
        pts = [to_cell(mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in pads]
        remaining = set(range(1, len(pts)))
        order = [0]
        while remaining:
            lx, ly = pts[order[-1]]
            j = min(remaining, key=lambda k: abs(pts[k][0] - lx) + abs(pts[k][1] - ly))
            order.append(j)
            remaining.remove(j)
        return order

    via_used = set()

    def route_pair(net, starts, goals, width):
        path = astar(grid, starts, goals, net)
        if path is None:
            return False
        for layer, p0, p1 in runs(path):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(p0[0] * GRID),
                                       pcbnew.FromMM(p0[1] * GRID)))
            t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(p1[0] * GRID),
                                     pcbnew.FromMM(p1[1] * GRID)))
            t.SetWidth(pcbnew.FromMM(width))
            t.SetLayer(pcbnew.F_Cu if layer == 0 else pcbnew.B_Cu)
            t.SetNet(nets[net])
            board.Add(t)
            grid.block_track(t.GetStart(), t.GetEnd(), width, layer, net)
        for k in range(len(path) - 1):
            cell = (path[k][0], path[k][1])
            nearby = any(abs(cell[0] - u[0]) <= 1 and abs(cell[1] - u[1]) <= 1
                         for u in via_used)
            if (path[k][2] != path[k + 1][2] and not nearby and
                    grid.via_ok(path[k][0], path[k][1], net)):
                via_used.add(cell)
                via = pcbnew.PCB_VIA(board)
                via.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(path[k][0] * GRID),
                                                pcbnew.FromMM(path[k][1] * GRID)))
                via.SetWidth(pcbnew.F_Cu, pcbnew.FromMM(0.7))
                via.SetDrill(pcbnew.FromMM(0.35))
                via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
                via.SetNet(nets[net])
                board.Add(via)
                grid.block_rect(path[k][0] * GRID - 0.35, path[k][1] * GRID - 0.35,
                                path[k][0] * GRID + 0.35, path[k][1] * GRID + 0.35,
                                net)
        return True

    if seed is not None:
        rng = random.Random(seed)
        critical = sorted([n for n in routable if n in priority], key=key)
        others = [n for n in routable if n not in priority]
        rng.shuffle(others)
        routable = critical + others
    else:
        routable.sort(key=key)
    routed, failed = 0, []
    for net in routable:
        pads = pads_by_net[net]
        if len(pads) < 2:
            continue
        width = WIDTH_POWER if net in ("+5V", "3V3", "GND") else WIDTH_SIGNAL
        order = nearest_order(pads)
        for a, b in zip(order, order[1:]):
            if route_pair(net, pad_nodes(pads[a]), pad_nodes(pads[b]), width):
                routed += 1
            else:
                failed.append((net, pads[a].GetPosition(), pads[b].GetPosition()))

    # GND: árbol de expansión mínima entre pads (el plano es el respaldo)
    if "GND" in pads_by_net:
        gnd_pads = pads_by_net["GND"]
        cells = [to_cell(mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in gnd_pads]
        in_tree = {0}
        while len(in_tree) < len(gnd_pads):
            best = None
            for i in in_tree:
                for j in range(len(gnd_pads)):
                    if j in in_tree:
                        continue
                    d = abs(cells[i][0] - cells[j][0]) + abs(cells[i][1] - cells[j][1])
                    if best is None or d < best[0]:
                        best = (d, i, j)
            _, i, j = best
            if route_pair("GND", pad_nodes(gnd_pads[i]), pad_nodes(gnd_pads[j]),
                          WIDTH_POWER):
                routed += 1
            else:
                failed.append(("GND", gnd_pads[i].GetPosition(),
                               gnd_pads[j].GetPosition()))
            in_tree.add(j)

    # rellena el plano de masa
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())

    # pads SMD de GND en F.Cu: via de cosido al plano de B.Cu
    if gnd is not None:
        for pad in pads_by_net.get("GND", []):
            if (pad.IsOnLayer(pcbnew.F_Cu) and not pad.IsOnLayer(pcbnew.B_Cu)
                    and pad.GetAttribute() == pcbnew.PAD_ATTRIB_SMD):
                via = pcbnew.PCB_VIA(board)
                via.SetPosition(pad.GetPosition())
                via.SetWidth(pcbnew.F_Cu, pcbnew.FromMM(0.7))
                via.SetDrill(pcbnew.FromMM(0.35))
                via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
                via.SetNet(gnd)
                board.Add(via)
        filler.Fill(board.Zones())

    pcbnew.SaveBoard(PCB, board)
    if verbose:
        print("rutas completadas:", routed)
        if failed:
            print("sin ruta:", [f[0] for f in failed])
    return len(failed)


if __name__ == "__main__":
    import sys
    main(seed=int(sys.argv[1]) if len(sys.argv) > 1 else None)
