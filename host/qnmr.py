# Ruta destino: rpi-qnmr/host/qnmr.py
"""Enlace USB con la Pico y configuracion compartida del experimento."""
from dataclasses import dataclass, field

import numpy as np
import serial


@dataclass
class Config:
    port: str = "/dev/ttyACM0"
    baud: int = 115200
    names: tuple = ("H", "P", "F")       # qubit 0, 1, 2 (p. ej. ¹H, ³¹P, ¹⁹F)
    freqs_hz: tuple = (21_300_000, 8_600_000, 20_000_000)  # ajustar al campo B0
    t90_us: tuple = (25.0, 49.0, 27.0)   # duración del pulso de 90 grados
    # acoplamiento J entre pares de qubits, en Hz: clave (i, j) con i < j
    j_hz: dict = field(default_factory=lambda: {(0, 1): 10.0, (0, 2): 72.0, (1, 2): 900.0})

    def coupling(self, a: int, b: int) -> float:
        return self.j_hz[(min(a, b), max(a, b))]


CONFIG = Config()


class QNMR:
    """Cliente del firmware QNMR-PICO."""

    def __init__(self, cfg: Config = CONFIG):
        self.cfg = cfg
        self.ser = serial.Serial(cfg.port, cfg.baud, timeout=5)

    def close(self):
        self.ser.close()

    def command(self, line: str) -> str:
        self.ser.write(line.encode() + b"\n")
        return self.ser.readline().decode().strip()

    def acquire(self, seq: str):
        """Ejecuta una secuencia y devuelve (fid, fs_hz)."""
        self.ser.write(b"SEQ " + seq.encode() + b"\n")
        header = self.ser.readline().decode().strip().split()
        n = int(header[0][1:])          # L<n>
        us = float(header[1][1:])       # T<us>
        payload = self.ser.read(2 * n + 2)
        if payload[:1] != b"S" or payload[-1:] != b"E":
            raise IOError("respuesta corrupta del firmware")
        fid = np.frombuffer(payload[1:-1], dtype="<u2").astype(np.float64)
        fs = n / (us * 1e-6) if us else 0.0
        return fid, fs


if __name__ == "__main__":
    link = QNMR()
    print(link.command("IDN"))
    link.close()
