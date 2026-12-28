# Ruta destino: rpi-qnmr/pcb/generate_pcb.py
"""Genera qnmr-probe.kicad_pcb: contorno, taladros, footprints colocados
(con optimizacion de colocacion por recocido simulado) y nets asignadas.

Requiere KiCad con Python (pcbnew) y kiutils. Uso:
    python3 generate_pcb.py
"""
import math
import os
import random

import pcbnew

import generate_kicad as g

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "qnmr-probe.kicad_pcb")
FPLIB = "/usr/share/kicad/footprints"

BOARD_W, BOARD_H = 120.0, 80.0
EDGE_MARGIN = 1.0
COURTYARD_MARGIN = 0.6

FP_BY_TYPE = {
    "PICO": ("Module", "RaspberryPi_Pico_Common_THT"),
    "74HC86": ("Package_DIP", "DIP-14_W7.62mm"),
    "MAR6": ("Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical"),
    "SA612": ("Package_DIP", "DIP-8_W7.62mm"),
    "BF998": ("Package_TO_SOT_SMD", "SOT-143"),
    "SMA": ("Connector_Coaxial", "SMA_Amphenol_132134_Vertical"),
    "PI_ZERO": ("Connector_PinSocket_2.54mm", "PinSocket_2x20_P2.54mm_Vertical"),
    "MCP3008": ("Package_DIP", "DIP-16_W7.62mm"),
    "R": ("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal"),
    "C": ("Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P5.00mm"),
    "L": ("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal"),
    "D": ("Diode_THT", "D_DO-35_SOD27_P7.62mm_Horizontal"),
}

# componentes no movibles: (x, y, rotacion)
FIXED = {
    "U1": (32, 12, 90),
    "U2": (85, 14, 0),
    "U5": (72, 32, 0),
    "U4": (102, 14, 0),
    "U6": (45, 32, 0),
    "J1": (65, 6, 0),
}

# huecos libres para pasivos
SLOTS = [(7.0 + col * 12.0, 46.0 + row * 8.0)
         for row in range(4) for col in range(9)]


def load_fp(lib, name):
    fp = pcbnew.FootprintLoad(os.path.join(FPLIB, lib + ".pretty"), name)
    if fp is None:
        raise RuntimeError("no se encuentra el footprint {}:{}".format(lib, name))
    return fp


def footprint_geometry(fp):
    """Devuelve (semi_ancho, semi_alto) y {numero_pad: (dx, dy)} en mm."""
    origin = fp.GetPosition()
    bb = fp.GetBoundingBox(False, False)
    half = (pcbnew.ToMM(bb.GetWidth()) / 2, pcbnew.ToMM(bb.GetHeight()) / 2)
    pads = {}
    for pad in fp.Pads():
        pos = pad.GetPosition()
        pads[pad.GetNumber()] = (pcbnew.ToMM(pos.x - origin.x),
                                pcbnew.ToMM(pos.y - origin.y))
    return half, pads


def rotate(dx, dy, rot):
    if rot == 0:
        return dx, dy
    return -dy, dx          # 90 grados


def place(fp, x, y, rot=0):
    """Coloca el footprint centrando su caja delimitadora en (x, y)."""
    fp.SetOrientationDegrees(rot)
    fp.SetPosition(pcbnew.VECTOR2I(0, 0))
    center = fp.GetBoundingBox(False, False).GetCenter()
    fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x) - center.x,
                                  pcbnew.FromMM(y) - center.y))


def optimize(parts, net_pads, fixed, slots, iterations=8000, seed=7):
    """Recocido simulado: minimiza HPWL + solapes + salida del contorno.

    parts: {ref: (half_w, half_h, {pad: (dx, dy)})}
    net_pads: {net: [(ref, pad), ...]}
    fixed: {ref: (x, y, rot)}
    slots: [(x, y)] libres para los movibles
    Devuelve {ref: (x, y, rot)}.
    """
    rng = random.Random(seed)
    movable = [r for r in parts if r not in fixed]
    pos = {}
    for ref, (x, y, rot) in fixed.items():
        pos[ref] = (x, y, rot)
    for ref, slot in zip(movable, slots):
        pos[ref] = (slot[0], slot[1], 0)

    def pad_xy(ref, pad):
        x, y, rot = pos[ref]
        dx, dy = rotate(*parts[ref][2][pad], rot)
        return x + dx, y + dy

    def cost():
        total = 0.0
        for endpoints in net_pads.values():
            xs, ys = [], []
            for ref, pad in endpoints:
                if ref not in pos or pad not in parts[ref][2]:
                    continue
                px, py = pad_xy(ref, pad)
                xs.append(px)
                ys.append(py)
            if len(xs) > 1:
                total += (max(xs) - min(xs)) + (max(ys) - min(ys))
        refs = list(pos)
        for i, a in enumerate(refs):
            xa, ya, ra = pos[a]
            ha = parts[a][0] if ra == 0 else parts[a][1]
            va = parts[a][1] if ra == 0 else parts[a][0]
            for b in refs[i + 1:]:
                xb, yb, rb = pos[b]
                hb = parts[b][0] if rb == 0 else parts[b][1]
                vb = parts[b][1] if rb == 0 else parts[b][0]
                if (abs(xa - xb) < ha + hb + COURTYARD_MARGIN and
                        abs(ya - yb) < va + vb + COURTYARD_MARGIN):
                    total += 5000.0
        for ref in refs:
            x, y, rot = pos[ref]
            hw = parts[ref][0] if rot == 0 else parts[ref][1]
            hh = parts[ref][1] if rot == 0 else parts[ref][0]
            if (x - hw < EDGE_MARGIN or x + hw > BOARD_W - EDGE_MARGIN or
                    y - hh < EDGE_MARGIN or y + hh > BOARD_H - EDGE_MARGIN):
                total += 200.0
        return total

    current = cost()
    initial_cost = current
    best = dict(pos)
    best_cost = current
    t0, t1 = 30.0, 0.05
    for it in range(iterations):
        temp = t0 * (t1 / t0) ** (it / iterations)
        if rng.random() < 0.8:
            ref, other = rng.sample(movable, 2)
            old_ref, old_other = pos[ref], pos[other]
            pos[ref], pos[other] = old_other, old_ref
            new = cost()
            accept = new <= current or rng.random() < math.exp(-(new - current) / temp)
            if accept:
                current = new
            else:
                pos[ref], pos[other] = old_ref, old_other
        else:
            ref = rng.choice(movable)
            old = pos[ref]
            pos[ref] = (old[0], old[1], 90 if old[2] == 0 else 0)
            new = cost()
            accept = new <= current or rng.random() < math.exp(-(new - current) / temp)
            if accept:
                current = new
            else:
                pos[ref] = old
        if accept and new < best_cost:
            best_cost = new
            best = dict(pos)
    return best, best_cost, initial_cost


def add_outline(board):
    corners = [(0, 0), (BOARD_W, 0), (BOARD_W, BOARD_H), (0, BOARD_H)]
    for a, b in zip(corners, corners[1:] + corners[:1]):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(a[0]), pcbnew.FromMM(a[1])))
        seg.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(b[0]), pcbnew.FromMM(b[1])))
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetWidth(pcbnew.FromMM(0.1))
        board.Add(seg)


def add_mounting_holes(board):
    for x, y in [(5, 5), (115, 5), (5, 76), (115, 76)]:
        fp = load_fp("MountingHole", "MountingHole_3.2mm_M3")
        fp.SetReference("H{}".format(int(x * 100 + y)))
        fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
        board.Add(fp)


def build():
    defs = g.symbol_definitions()
    parts = {}
    net_pads = {}
    specs = {}
    pending = []

    for ref, typ, value, _fp, _x, _y, pin_nets in g.COMPONENTS:
        fp_spec = FP_BY_TYPE.get(typ)
        if fp_spec is None:
            pending.append(ref)
        else:
            fp = load_fp(*fp_spec)
            half, pads = footprint_geometry(fp)
            parts[ref] = (half[0], half[1], pads)
            specs[ref] = (typ, value, fp_spec)
        name_to_num = {p.name: p.number for p in defs[typ].units[1].pins}
        for name, net in pin_nets.items():
            net_pads.setdefault(net, []).append((ref, name_to_num[name]))

    random.seed(7)
    fixed = dict(FIXED)
    for i, (hx, hy) in enumerate([(5, 5), (115, 5), (5, 76), (115, 76)]):
        parts["H{}".format(i)] = (3.2, 3.2, {})
        fixed["H{}".format(i)] = (hx, hy, 0)
    placements, final_cost, initial_cost = None, None, None
    for seed in (7, 11, 23):
        candidate, cost, start = optimize(parts, net_pads, fixed, SLOTS,
                                          iterations=12000, seed=seed)
        if final_cost is None or cost < final_cost:
            placements, final_cost, initial_cost = candidate, cost, start

    board = pcbnew.BOARD()
    board.SetCopperLayerCount(2)
    add_outline(board)
    add_mounting_holes(board)

    nets = {}

    def net(name):
        if name not in nets:
            item = pcbnew.NETINFO_ITEM(board, name)
            board.Add(item)
            nets[name] = item
        return nets[name]

    for ref, typ, value, _fp, _x, _y, pin_nets in g.COMPONENTS:
        if ref not in specs:
            continue
        _typ, _value, fp_spec = specs[ref]
        fp = load_fp(*fp_spec)
        fp.SetReference(ref)
        fp.SetValue(value)
        x, y, rot = placements[ref]
        place(fp, x, y, rot)

        name_to_num = {p.name: p.number for p in defs[typ].units[1].pins}
        pad_nets = {name_to_num[n]: v for n, v in pin_nets.items()}
        for pad in fp.Pads():
            wanted = pad_nets.get(pad.GetNumber())
            if wanted:
                pad.SetNet(net(wanted))
        board.Add(fp)

    pcbnew.SaveBoard(OUT, board)
    if pending:
        print("pendiente de footprint (verificar encapsulado):", ", ".join(pending))
    print("coste de colocacion: inicial {:.1f} -> final {:.1f} mm (menor es mejor)".format(
        initial_cost, final_cost))
    return OUT


if __name__ == "__main__":
    print("escrito:", build())
