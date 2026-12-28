# Ruta destino: rpi-qnmr/host/tomography.py
"""Tomografia de 2 qubits (esqueleto, fase 8 del proyecto).

La lectura NMR de un ensemble es debil: un espectro da los valores esperados
condicionados, no la matriz de densidad completa. El procedimiento estandar:

1. Elegir las 9 bases de medicion (X/Y/Z por qubit) y preparar el estado.
2. Antes de la lectura, rotar cada qubit para que su eje coincida con Z.
3. Deteccion sensible a fase (I y Q) para obtener <X>, <Y> y <Z>.
4. Inversion lineal: rho = (1/4) * suma_ij <P_i P_j> P_i x P_j
   con 15 valores esperados (se excluye III por traza unidad).

TODO fase 8: el correlador <P_i P_j> necesita una medicion condicional
(eco de diferencia o filtro de coherencia multiple) ademas de las marginales.
"""
import itertools

import numpy as np

from qnmr import QNMR, CONFIG
from pulse_compiler import pulse
from experiments import average_fid, spectrum, peaks

PAULI = {
    "I": np.eye(2),
    "X": np.array([[0, 1], [1, 0]], dtype=complex),
    "Y": np.array([[0, -1j], [1j, 0]]),
    "Z": np.diag([1, -1]).astype(complex),
}

# Rotacion previa a la lectura que lleva cada eje de medida a Z.
BASIS_ROTATION = {
    "Z": lambda q: [],
    "X": lambda q: [pulse(q, 90, 90)],    # Ry(90)
    "Y": lambda q: [pulse(q, -90, 0)],    # Rx(-90)
}

SETTINGS = [s for s in itertools.product("XYZ", repeat=2)]


def measure_setting(link, prep_steps, setting, n_avg=8, cfg=CONFIG):
    """Mide en la base `setting` y devuelve las integrales de los picos del
    doblete (4 valores) del qubit de lectura."""
    steps = list(prep_steps)
    for q, axis in enumerate(setting):
        steps += BASIS_ROTATION[axis](q)
    fid_i, fs = average_fid(link, steps, n_avg, readout_phase=0.0, cfg=cfg)
    fid_q, _ = average_fid(link, steps, n_avg, readout_phase=90.0, cfg=cfg)
    # fid_q queda para deteccion sensible a fase (parte imaginaria del espectro).
    freqs, spec = spectrum(fid_i, fs)
    # TODO: separar el doblete y sumar las integrales de cada linea.
    f = peaks(freqs, spec, n=2)
    areas = [np.trapz(spec[np.abs(freqs - fi) < 10]) for fi in f]
    return areas


def expectations_from_areas(areas):
    """Doblete del 1H (a, b) -> <Z_P> condicionado; el del 31P da <Z_H>.

    Para un doblete con lineas (a, b): la asimetria (a-b)/(a+b) es la
    polarizacion del otro espin. Ambas marginales se obtienen midiendo los
    dos dobletes.
    """
    a, b = areas
    return (a - b) / (a + b)


def reconstruct(exp_vals):
    """Inversion lineal a partir de valores esperados <P_i P_j>.

    exp_vals: dict {(i, j): valor} con i, j en "IXYZ".
    """
    rho = 0.25 * np.kron(PAULI["I"], PAULI["I"]).astype(complex)
    for (i, j), val in exp_vals.items():
        rho += 0.25 * val * np.kron(PAULI[i], PAULI[j])
    return rho


if __name__ == "__main__":
    print("Esqueleto de tomografia. Bases de medicion:", SETTINGS)
    print("Faltan: separacion de doblete y correladores (fase 8).")
