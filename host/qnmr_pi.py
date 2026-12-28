# Ruta destino: rpi-qnmr/host/qnmr_pi.py
"""Backend local para Raspberry Pi Zero W: sustituye a la Raspberry Pi Pico.

Arquitectura:
- Portadora TX: GPCLK0 en GPIO4 (pin 7) mediante pigpio (hardware_clock).
- Fase 0/180: GPIO23 (pin 16) -> puerta XOR 74HC86.
- ADC: MCP3008 por SPI0 (CE0, canal 0).

Los retardos y las duraciones de pulso se ejecutan con pigpio waves, que van
por DMA y por tanto tienen resolución de microsegundo aunque Linux no sea de
tiempo real. Los flancos de la portadora siguen siendo software salvo que se
conecte la línea de puerta TX (GATE_GPIO): entonces toda la secuencia de
pulsos se ejecuta en hardware de una vez.

Instalación en la Pi:
    sudo apt install pigpio python3-pigpio
    sudo pigpiod
    pip install pigpio spidev numpy

Uso:
    from qnmr_pi import QNMRPi
    link = QNMRPi()
    fid, fs = link.acquire("F21300000|P0:25|D2400|A4096")
    link.close()

La interfaz acquire(seq) es idéntica a la de qnmr.QNMR (por USB), así que
experiments.py y algorithms.py funcionan sin cambios con cualquiera de las dos.
"""
import time

import numpy as np


class QNMRPi:
    TX_GPIO = 4          # GPCLK0 (pin 7 de la Pi)
    PHASE_GPIO = 23      # pin 16
    GATE_GPIO = 27      # pin 13: puerta TX (XOR 74HC86, segunda compuerta)
    SPI_BUS = 0
    SPI_DEV = 0
    SPI_HZ = 1_350_000
    ADC_CHANNEL = 0

    def __init__(self):
        import pigpio
        import spidev

        self.pi = pigpio.pi()
        if not self.pi.connected:
            raise RuntimeError("pigpiod no está en marcha: sudo pigpiod")
        self.pi.set_mode(self.TX_GPIO, pigpio.ALT0)   # GPCLK0
        self.pi.set_mode(self.PHASE_GPIO, pigpio.OUTPUT)
        self.pi.write(self.PHASE_GPIO, 0)
        if self.GATE_GPIO is not None:
            self.pi.set_mode(self.GATE_GPIO, pigpio.OUTPUT)
            self.pi.write(self.GATE_GPIO, 0)

        self.spi = spidev.SpiDev()
        self.spi.open(self.SPI_BUS, self.SPI_DEV)
        self.spi.max_speed_hz = self.SPI_HZ
        self.spi.mode = 0

        self.freq = 21_300_000
        self._pigpio = pigpio

    def close(self):
        self.pi.hardware_clock(self.TX_GPIO, 0)
        self.spi.close()
        self.pi.stop()

    # --- primitivas ---------------------------------------------------
    def set_frequency(self, hz):
        self.freq = int(hz)

    def _run_wave(self, entries):
        """Ejecuta una secuencia de pulsos de pigpio (temporizada por DMA)."""
        wid = self.pi.wave_add_generic(entries)
        self.pi.wave_send_once(wid)
        while self.pi.wave_tx_busy():
            pass
        self.pi.wave_delete(wid)

    def _phase_value(self, phase_deg):
        return 1 if int(round(phase_deg)) % 360 in (90, 180) else 0

    def pulse(self, phase_deg, us):
        phase_deg = int(round(phase_deg)) % 360
        if phase_deg not in (0, 180):
            raise ValueError(
                "fase {} no disponible: el hardware v1 solo genera 0/180 grados "
                "(la XOR). Para 90/270 hace falta la linea de retardo conmutada "
                "o compilar con Z virtual.".format(phase_deg))
        self.pi.write(self.PHASE_GPIO, 1 if phase_deg == 180 else 0)
        self.pi.hardware_clock(self.TX_GPIO, self.freq)
        self._run_wave([(0, 0, max(int(round(us)), 1))])
        self.pi.hardware_clock(self.TX_GPIO, 0)

    def wait_us(self, us):
        self._run_wave([(0, 0, max(int(round(us)), 1))])

    def _read_adc(self):
        r = self.spi.xfer2([0x01, 0x80 | (self.ADC_CHANNEL << 4), 0x00])
        return ((r[1] & 0x03) << 8) | r[2]

    def _acquire_samples(self, n):
        buf = np.empty(n, dtype=np.uint16)
        t0 = time.perf_counter()
        for i in range(n):
            buf[i] = self._read_adc()
        dt = time.perf_counter() - t0
        return buf.astype(np.float64), n / dt if dt else 0.0

    # --- interfaz de firmware ----------------------------------------
    @staticmethod
    def _parse(seq):
        steps = []
        for step in seq.split("|"):
            cmd, arg = step[:1], step[1:]
            if cmd == "F":
                steps.append(("F", int(arg)))
            elif cmd == "P":
                phase, us = arg.split(":")
                steps.append(("P", float(phase), float(us)))
            elif cmd == "D":
                steps.append(("D", float(arg)))
            elif cmd == "A":
                steps.append(("A", int(arg)))
        return steps

    def _full_wave(self, steps):
        """Toda la secuencia en una sola wave con la puerta TX en hardware."""
        phase_bit = 1 << self.PHASE_GPIO
        gate_bit = 1 << self.GATE_GPIO
        entries = []
        n_samples = 0
        for s in steps:
            if s[0] == "F":
                self.freq = s[1]
            elif s[0] == "P":
                if int(round(s[1])) % 360 not in (0, 180):
                    raise ValueError(
                        "fase {} no disponible: solo 0/180 grados en v1".format(s[1]))
                on, off = ((phase_bit, 0) if self._phase_value(s[1])
                           else (0, phase_bit))
                entries.append((on | gate_bit, off, max(int(round(s[2])), 1)))
                entries.append((0, gate_bit, 1))
            elif s[0] == "D":
                entries.append((0, 0, max(int(round(s[1])), 1)))
            elif s[0] == "A":
                n_samples = s[1]
        return entries, n_samples

    def acquire(self, seq):
        """Ejecuta 'F...|P...|D...|A...' y devuelve (fid, fs_hz)."""
        steps = self._parse(seq)
        if self.GATE_GPIO is not None:
            entries, n = self._full_wave(steps)
            self.pi.hardware_clock(self.TX_GPIO, self.freq)
            self._run_wave(entries)
            self.pi.hardware_clock(self.TX_GPIO, 0)
            return self._acquire_samples(n) if n else (np.zeros(0), 0.0)

        chunks, fs = [], 0.0
        for s in steps:
            if s[0] == "F":
                self.freq = s[1]
            elif s[0] == "P":
                self.pulse(s[1], s[2])
            elif s[0] == "D":
                self.wait_us(s[1])
            elif s[0] == "A":
                fid, fs = self._acquire_samples(s[1])
                chunks.append(fid)
        fid = np.concatenate(chunks) if chunks else np.zeros(0)
        return fid, fs


if __name__ == "__main__":
    link = QNMRPi()
    fid, fs = link.acquire("F21300000|P0:25|D2400|A1024")
    link.close()
    print("{} muestras a {:.0f} Hz  |  RMS {:.0f}".format(
        len(fid), fs, np.sqrt(np.mean((fid - fid.mean()) ** 2))))
