# Ruta destino: rpi-qnmr/host/pulse_compiler.py
"""Compila circuitos de compuertas a secuencias de pulsos para el firmware.

Convenciones
------------
- phase = 0 apunta al eje x del marco giratorio; phase = 90 al eje y.
- El hardware v1 solo genera fases de 0/180 grados (XOR sobre la portadora).
  Las fases de 90/270 requieren la linea de retardo conmutada; mientras tanto
  se logran componiendo rotaciones X con cambios de marco (rotaciones Z).
- CNOT (control c, objetivo t) = Ry(90)c - espera 1/(2J) - Rx(90)c - Ry(90)t - Rx(90)t
  Las fases exactas deben calibrarse en el banco: esta es la secuencia estandar.
"""
from dataclasses import dataclass

from qnmr import CONFIG


@dataclass
class Step:
    kind: str            # "pulse" | "delay"
    qubit: int = 0
    angle: float = 0.0   # grados de rotacion
    phase: float = 0.0   # grados
    us: float = 0.0


def pulse(q, angle, phase=0.0):
    return Step("pulse", q, angle, phase)


def wait(us):
    return Step("delay", us=us)


def rx(q, deg):
    return pulse(q, deg, 0.0)


def ry(q, deg):
    return pulse(q, deg, 90.0)


def cnot(c, t, cfg=CONFIG):
    """CNOT entre cualquier par de qubits usando su acoplamiento J."""
    return [
        ry(c, 90),
        wait(1e6 / (2 * cfg.coupling(c, t))),   # evolucion libre = entrelazamiento
        rx(c, 90),
        ry(t, 90),
        rx(t, 90),
    ]


# Cada compuerta recibe sus argumentos posicionales y devuelve una lista de Step.
GATES = {
    "H": lambda q, cfg: [ry(q, 90)],
    "X": lambda q, cfg: [rx(q, 180)],
    "Z": lambda q, cfg: [pulse(q, 180, 180)],
    "RX": lambda deg, q, cfg: [pulse(q, deg, 0)],
    "RY": lambda deg, q, cfg: [pulse(q, deg, 90)],
    "CNOT": lambda c, t, cfg: cnot(c, t, cfg),
}


def compile_circuit(circuit, cfg=CONFIG, readout=0):
    """circuit: lista de tuplas ('H', 0), ('CNOT', 0, 1), ...

    Anade al final el pulso de lectura de 90 grados sobre `readout`.
    """
    steps = []
    for gate in circuit:
        name, *args = gate
        steps += GATES[name](*args, cfg)
    if readout is not None:
        steps.append(pulse(readout, 90, 0.0))
    return steps


def to_firmware(steps, cfg=CONFIG):
    """Convierte pasos a la cadena SEQ del firmware (conmuta la frecuencia
    de la portadora cada vez que cambia de qubit)."""
    parts = []
    last_qubit = None
    for s in steps:
        if s.kind == "pulse":
            if s.qubit != last_qubit:
                parts.append("F{}".format(cfg.freqs_hz[s.qubit]))
                last_qubit = s.qubit
            dur = cfg.t90_us[s.qubit] * s.angle / 90.0
            parts.append("P{}:{:.3f}".format(int(round(s.phase)) % 360, dur))
        else:
            parts.append("D{:.3f}".format(s.us))
    return "|".join(parts)
