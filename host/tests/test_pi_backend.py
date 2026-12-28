"""Prueba de humo de qnmr_pi sin hardware (pigpio y spidev simulados)."""
import sys
import types

import numpy as np

import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

# --- pigpio simulado -------------------------------------------------------
pigpio = types.ModuleType("pigpio")
pigpio.ALT0 = 4
pigpio.OUTPUT = 1
pigpio.connected = True


class FakePi:
    connected = True

    def __init__(self):
        self.modes = {}
        self.values = {}
        self.clock = None
        self.waves = {}

    def set_mode(self, gpio, mode):
        self.modes[gpio] = mode

    def write(self, gpio, value):
        self.values[gpio] = value

    def hardware_clock(self, gpio, freq):
        self.clock = (gpio, freq)

    def wave_add_generic(self, entries):
        wid = len(self.waves) + 1
        self.waves[wid] = list(entries)
        return wid

    def wave_send_once(self, wid):
        self.last_wave = self.waves[wid]

    def wave_tx_busy(self):
        return False

    def wave_delete(self, wid):
        self.waves.pop(wid, None)

    def stop(self):
        pass


pigpio.pi = FakePi
sys.modules["pigpio"] = pigpio

# --- spidev simulado ------------------------------------------------------
spidev = types.ModuleType("spidev")


class FakeSpi:
    max_speed_hz = 0
    mode = 0

    def open(self, bus, dev):
        self.bus, self.dev = bus, dev

    def xfer2(self, data):
        return [0, 0x01, 0xAB]

    def close(self):
        pass


spidev.SpiDev = FakeSpi
sys.modules["spidev"] = spidev

# --- prueba ---------------------------------------------------------------
from qnmr_pi import QNMRPi  # noqa: E402

link = QNMRPi()
fid, fs = link.acquire("F21300000|P0:25|D2400|A32")
assert len(fid) == 32, fid
assert fs > 0
assert link.pi.clock is not None, "no se genero la portadora"
# la puerta debe haberse encendido y apagado en la wave
entries = link.pi.last_wave
gate_bit = 1 << QNMRPi.GATE_GPIO
assert any(e[0] & gate_bit for e in entries), "la puerta TX nunca se activo"
assert any(e[1] & gate_bit for e in entries), "la puerta TX nunca se desactivo"
link.close()
print("TEST OK: primer pulso ejecutado, {} muestras a {:.0f} Hz".format(len(fid), fs))
