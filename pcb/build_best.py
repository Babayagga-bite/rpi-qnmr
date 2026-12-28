# Ruta destino: rpi-qnmr/pcb/build_best.py
"""Prueba varios órdenes de ruteo y se queda con el PCB con menos fallos.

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


def main(attempts=6):
    best_failed = None
    for seed in range(attempts):
        generate_pcb.build()
        failed = route_board.main(seed=seed, verbose=False)
        print("intento {:2d}: {} rutas sin completar".format(seed, failed))
        if best_failed is None or failed < best_failed:
            best_failed = failed
            shutil.copyfile(PCB, TMP)
        if failed == 0:
            break
    shutil.copyfile(TMP, PCB)
    print("mejor intento:", best_failed, "rutas sin completar")
    print("DRC:", drc_summary(PCB))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 6)
