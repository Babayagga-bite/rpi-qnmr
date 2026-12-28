# Ruta destino: rpi-qnmr/host/quantum_math.py
"""Motor de algebra cuantica exacta en numpy.

Dos usos:
1. Verificar circuitos antes de mandarlos al hardware NMR.
2. Procesar matematicas cuanticas reales sin necesidad del banco montado:
   estados, compuertas, matrices de densidad, entrelazamiento, CHSH, etc.

Ejemplo:
    python quantum_math.py
"""
import numpy as np

I2 = np.eye(2, dtype=complex)

GATES_1Q = {
    "I": I2,
    "X": np.array([[0, 1], [1, 0]], dtype=complex),
    "Y": np.array([[0, -1j], [1j, 0]], dtype=complex),
    "Z": np.diag([1, -1]).astype(complex),
    "H": np.array([[1, 1], [1, -1]], dtype=complex) / np.sqrt(2),
    "S": np.diag([1, 1j]).astype(complex),
    "T": np.diag([1, np.exp(1j * np.pi / 4)]).astype(complex),
}

CNOT = np.array([[1, 0, 0, 0],
                 [0, 1, 0, 0],
                 [0, 0, 0, 1],
                 [0, 0, 1, 0]], dtype=complex)


def rx(angle):
    c, s = np.cos(angle / 2), np.sin(angle / 2)
    return np.array([[c, -1j * s], [-1j * s, c]], dtype=complex)


def ry(angle):
    c, s = np.cos(angle / 2), np.sin(angle / 2)
    return np.array([[c, -s], [s, c]], dtype=complex)


def rz(angle):
    return np.diag([np.exp(-1j * angle / 2), np.exp(1j * angle / 2)]).astype(complex)


ROT = {"RX": rx, "RY": ry, "RZ": rz}


def embed(op, targets, n):
    """Incluye un operador de k qubits en un espacio de n qubits.

    `targets` fija el orden: op actua sobre esos qubits en ese orden.
    """
    op = np.asarray(op, dtype=complex)
    k = len(targets)
    dim = 2 ** n
    out = np.zeros((dim, dim), dtype=complex)
    for i in range(dim):
        bits = [(i >> (n - 1 - q)) & 1 for q in range(n)]
        sub_in = 0
        for q in targets:
            sub_in = (sub_in << 1) | bits[q]
        for sub_out in range(2 ** k):
            amp = op[sub_out, sub_in]
            if amp == 0:
                continue
            new_bits = bits[:]
            for idx, q in enumerate(targets):
                new_bits[q] = (sub_out >> (k - 1 - idx)) & 1
            j = 0
            for b in new_bits:
                j = (j << 1) | b
            out[j, i] += amp
    return out


def basis_state(label):
    vec = np.zeros(2 ** len(label), dtype=complex)
    vec[int(label, 2)] = 1
    return vec


def apply_circuit(circuit, n=2):
    """circuit: [('H', 0), ('CNOT', 0, 1), ('RY', 45, 0), ...] -> vector de estado."""
    state = basis_state("0" * n)
    for gate in circuit:
        name, *rest = gate
        if name == "CNOT":
            state = embed(CNOT, rest, n) @ state
        elif name in ROT:
            angle_deg, qubit = rest
            state = embed(ROT[name](np.deg2rad(angle_deg)), [qubit], n) @ state
        else:
            state = embed(GATES_1Q[name], rest, n) @ state
    return state


def density(state):
    return np.outer(state, state.conj())


def as_density(x):
    x = np.asarray(x)
    return np.outer(x, x.conj()) if x.ndim == 1 else x


def partial_trace(rho, keep, n):
    """Traza sobre todos los qubits salvo `keep`."""
    keep = sorted(keep)
    rest = [q for q in range(n) if q not in keep]
    rho_t = rho.reshape([2] * n + [2] * n)
    m = n
    for q in sorted(rest, reverse=True):
        rho_t = np.trace(rho_t, axis1=q, axis2=q + m)
        m -= 1
    d = 2 ** len(keep)
    return rho_t.reshape(d, d)


def vn_entropy(rho):
    """Entropia de von Neumann en bits."""
    ev = np.linalg.eigvalsh((rho + rho.conj().T) / 2)
    ev = ev[ev > 1e-12]
    return float(-np.sum(ev * np.log2(ev)))


def fidelity(a, b):
    """"F(estado puro, rho) = <psi|rho|psi>; en general, la fidelidad de Uhlmann."""
    ra, rb = as_density(a), as_density(b)
    if np.linalg.matrix_rank(ra, tol=1e-9) == 1:
        psi = np.linalg.eigh(ra)[1][:, -1]
        return float(np.real(psi.conj() @ rb @ psi))
    sq = np.linalg.sqrtm(ra)
    m = sq @ rb @ sq
    ev = np.linalg.eigvalsh((m + m.conj().T) / 2)
    return float(np.sum(np.sqrt(np.clip(ev, 0, None))))


def expectation(op, x):
    rho = as_density(x)
    return float(np.real(np.trace(op @ rho)))


def correlation_matrix(rho):
    """T[i,j] = <sigma_i x sigma_j> con sigma en (X, Y, Z)."""
    sig = [GATES_1Q["X"], GATES_1Q["Y"], GATES_1Q["Z"]]
    return np.array([[expectation(np.kron(a, b), rho) for b in sig] for a in sig])


def chsh_max(rho):
    """Maximo de CHSH (formula de Horodecki): 2*sqrt(l1 + l2).

    Para un estado de Bell da 2*sqrt(2) ~ 2.828 > 2 (violacion clasica).
    """
    t = correlation_matrix(rho)
    ev = np.linalg.eigvalsh(t.T @ t)
    return float(2 * np.sqrt(max(ev[-1], 0) + max(ev[-2], 0)))


def no_cloning_demo(alpha, beta):
    """Intenta clonar (alpha|0> + beta|1>) con el clonador de puerta CNOT.

    Devuelve la fidelidad de cada copia con el original: 1 si se clonara
    perfecto, pero el teorema de no clonado garantiza que < 1 salvo que el
    estado sea |0> o |1>.
    """
    psi = np.array([alpha, beta], dtype=complex)
    psi = psi / np.linalg.norm(psi)
    out = embed(CNOT, [0, 1], 2) @ np.kron(psi, basis_state("0"))
    rho = density(out)
    f0 = fidelity(psi, partial_trace(rho, [0], 2))
    f1 = fidelity(psi, partial_trace(rho, [1], 2))
    return f0, f1


if __name__ == "__main__":
    bell = apply_circuit([("H", 0), ("CNOT", 0, 1)])
    rho = density(bell)
    print("amplitudes de Bell:", np.round(bell, 3))
    print("entropia de entrelazamiento (1 qubit):", round(vn_entropy(partial_trace(rho, [0], 2)), 3), "bits")
    print("CHSH maximo:", round(chsh_max(rho), 3), "(clasico <= 2)")
    print("H == (X+Z)/sqrt(2):", np.allclose(GATES_1Q["H"], (GATES_1Q["X"] + GATES_1Q["Z"]) / np.sqrt(2)))
    for label, amp in [("|0>", (1, 0)), ("|+>", (1, 1))]:
        f0, f1 = no_cloning_demo(*amp)
        print("clonar {}: fidelidad copia1={:.3f} copia2={:.3f}".format(label, f0, f1))
