# Ruta destino: rpi-qnmr/pcb/build_best.py
"""Prueba varios ruteos y se queda con el PCB con menos errores de DRC.

Uso:  python3 build_best.py [n_intentos]
"""
import os
import shutil
import subprocess
import sys

import generate_pcb
import route_board

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = route_board.PCB
TMP = os.path.join(HERE, "qnmr-probe.best.kicad_pcb")

# errores de DRC que cuentan como graves (los avisos cosméticos no)
HARD = {"[unconnected_items]", "[shorting_items]", "[clearance]",
        "[tracks_crossing]", "[hole_to_hole]", "[hole_clearance]",
        "[copper_edge_clearance]", "[items_not_allowed]"}


def drc_summary(path):
    rpt = "/tmp/opencode/drc_best.rpt"
    subprocess.run(["kicad-cli", "pcb", "drc", "-o", rpt, path],
                   capture_output=True)
    counts = {}
    if os.path.exists(rpt):
        for line in open(rpt):
            if line.startswith("["):
                tag = line.split("]")[0] + "]"
                counts[tag] = counts.get(tag, 0) + 1
    return counts


def hard_errors(counts):
    return sum(v for k, v in counts.items() if k in HARD)


def main(attempts=6):
    best_score = None
    for seed in range(attempts):
        generate_pcb.build()
        route_board.main(seed=seed, verbose=False)
        counts = drc_summary(PCB)
        score = hard_errors(counts)
        print("intento {:2d}: {} errores graves  {}".format(seed, score, counts))
        if best_score is None or score < best_score:
            best_score = score
            shutil.copyfile(PCB, TMP)
        if score == 0:
            break
    shutil.copyfile(TMP, PCB)
    print("mejor intento:", best_score, "errores graves")
    print("DRC final:", drc_summary(PCB))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 6)
