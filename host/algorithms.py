# Ruta destino: rpi-qnmr/host/algorithms.py
"""Circuitos de algoritmos cuanticos de 2 qubits listos para ejecutar.

Uso:
    python algorithms.py --port /dev/ttyACM0 grover
"""
import argparse

import numpy as np

from qnmr import QNMR, CONFIG
from pulse_compiler import compile_circuit
from experiments import average_fid, spectrum, peaks

# --- Circuitos -------------------------------------------------------------

BELL = [("H", 0), ("CNOT", 0, 1)]

# GHZ de 3 qubits: (|000> + |111>)/sqrt(2)
GHZ_3 = [("H", 0), ("CNOT", 0, 1), ("CNOT", 1, 2)]


def _cz(c=0, t=1):
    """CZ entre c y t usando CNOT y Hadamards."""
    return [("H", t), ("CNOT", c, t), ("H", t)]


# Deutsch-Jozsa para f(x) = x (funcion balanceada): resultado esperado |1>.
DEUTSCH_JOZSA = [("X", 1), ("H", 0), ("H", 1), ("CNOT", 0, 1), ("H", 0)]

# Grover de 2 qubits buscando |11>: H H - oraculo CZ - difusion - H H.
GROVER = (
    [("H", 0), ("H", 1)]
    + _cz()
    + [("H", 0), ("H", 1), ("X", 0), ("X", 1)]
    + _cz()
    + [("X", 0), ("X", 1), ("H", 0), ("H", 1)]
)

CIRCUITS = {"bell": BELL, "ghz": GHZ_3, "deutsch": DEUTSCH_JOZSA, "grover": GROVER}


# --- Ejecucion -------------------------------------------------------------

def run(circuit, n_avg=16, cfg=CONFIG):
    """Ejecuta un circuito y devuelve el espectro con los picos detectados."""
    link = QNMR(cfg)
    steps = compile_circuit(circuit, cfg, readout=0)
    fid, fs = average_fid(link, steps[:-1], n_avg, cfg=cfg)  # readout lo anade average_fid
    link.close()
    freqs, spec = spectrum(fid, fs)
    return freqs, spec, peaks(freqs, spec, n=2)


def main():
    ap = argparse.ArgumentParser(description="Algoritmos cuanticos de 2 qubits")
    ap.add_argument("circuit", choices=sorted(CIRCUITS))
    ap.add_argument("--port", default=CONFIG.port)
    ap.add_argument("--avg", type=int, default=16)
    args = ap.parse_args()
    CONFIG.port = args.port

    freqs, spec, pks = run(CIRCUITS[args.circuit], n_avg=args.avg)
    print("picos del doblete:", ["{:+.0f} Hz".format(p) for p in pks])


if __name__ == "__main__":
    main()
