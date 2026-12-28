# Ruta destino: rpi-qnmr/host/matter_states.py
"""Estados de la materia: diagonalizacion exacta de cadenas de espines.

Modelos:
- Ising en campo transversal (TFIM): H = -sum ZZ - h * sum X
- Heisenberg XXZ: H = sum (Sx Sx + Sy Sy + delta Sz Sz)

Calcula el estado fundamental, la energia, la entropia de entrelazamiento
de medio sistema y traduce estados de 2 sitios al circuito de 2 qubits del
hardware NMR.

Ejemplo:
    python matter_states.py
"""
import numpy as np
from scipy.optimize import minimize

from quantum_math import (apply_circuit, density, embed, fidelity,
                          partial_trace, vn_entropy)

X = np.array([[0, 1], [1, 0]], dtype=complex)
Y = np.array([[0, -1j], [1j, 0]], dtype=complex)
Z = np.diag([1, -1]).astype(complex)


def tfim_hamiltonian(n, h, periodic=False):
    dim = 2 ** n
    H = np.zeros((dim, dim), dtype=complex)
    pairs = range(n if periodic else n - 1)
    for i in pairs:
        j = (i + 1) % n
        H -= embed(np.kron(Z, Z), [i, j], n)
    for i in range(n):
        H -= h * embed(X, [i], n)
    return (H + H.conj().T) / 2


def xxz_hamiltonian(n, delta):
    dim = 2 ** n
    H = np.zeros((dim, dim), dtype=complex)
    sx, sy, sz = X / 2, Y / 2, Z / 2
    for i in range(n - 1):
        op = np.kron(sx, sx) + np.kron(sy, sy) + delta * np.kron(sz, sz)
        H += embed(op, [i, i + 1], n)
    return (H + H.conj().T) / 2


def ground_state(H):
    evals, evecs = np.linalg.eigh(H)
    return float(evals[0]), evecs[:, 0]


def entanglement_profile(n, h_values):
    """Entropia de entrelazamiento de medio sistema en funcion de h (TFIM).

    La transicion de fase en h = 1 se ve como un cambio brusco de pendiente
    (en tamano finito no hay maximo: en h = 0 el estado es un gato GHZ con
    S = 1 bit para cualquier corte).
    """
    half = n // 2
    out = []
    for h in h_values:
        _, psi = ground_state(tfim_hamiltonian(n, h))
        out.append(vn_entropy(partial_trace(density(psi), range(half), n)))
    return np.array(out)


def bell_fidelity(h):
    """Fidelidad entre el estado fundamental de 2 sitios y el estado de Bell.

    Es el puente estado-de-materia -> hardware: compara el estado de materia
    con lo que prepara H + CNOT en el computador de 2 qubits.
    """
    _, psi = ground_state(tfim_hamiltonian(2, h))
    bell = apply_circuit([("H", 0), ("CNOT", 0, 1)])
    return fidelity(psi, bell)


def preparation_circuit(psi, n_restarts=8):
    """Descompone un estado real de 2 qubits en [RY, CNOT, RY, RY].

    Devuelve (circuito, fidelidad). El circuito se puede pasar a
    pulse_compiler.compile_circuit() para ejecutarlo en el hardware.
    """
    target = psi / np.linalg.norm(psi)

    def to_circuit(p):
        a, b, c = np.mod(p, 360)
        return [("RY", a, 0), ("CNOT", 0, 1), ("RY", b, 0), ("RY", c, 1)]

    def cost(p):
        return 1 - abs(np.vdot(target, apply_circuit(to_circuit(p), 2))) ** 2

    rng = np.random.default_rng(7)
    best = None
    for _ in range(n_restarts):
        res = minimize(cost, rng.uniform(0, 360, 3), method="Nelder-Mead",
                       options={"maxiter": 4000, "xatol": 1e-6, "fatol": 1e-10})
        if best is None or res.fun < best.fun:
            best = res
    return to_circuit(best.x), 1 - best.fun


if __name__ == "__main__":
    print("TFIM n=8: entropia de medio sistema")
    h_values = np.linspace(0.1, 3.0, 15)
    profile = entanglement_profile(8, h_values)
    for h, s in zip(h_values, profile):
        print("  h={:4.1f}  S={:.3f} bits".format(h, s))
    slope = -np.gradient(profile, h_values)
    print("  h critico (mayor pendiente):", round(float(h_values[np.argmax(slope)]), 2))

    print()
    print("Fidelidad del GS de 2 sitios con Bell:")
    for h in (0.5, 1.0, 2.0):
        print("  h={:4.1f}  F={:.3f}".format(h, bell_fidelity(h)))

    print()
    print("Preparacion en el hardware del GS de 2 sitios (h=1):")
    _, psi = ground_state(tfim_hamiltonian(2, 1.0))
    circuit, fid = preparation_circuit(psi)
    print("  circuito:", [(g[0], round(g[1], 1), g[2]) if g[0] in ("RY", "RX", "RZ") else g for g in circuit])
    print("  fidelidad de la descomposicion: {:.4f}".format(fid))
