# Ruta destino: rpi-qnmr/host/experiments.py
"""Experimentos de calibracion y utilidades de lectura espectral.

Uso:
    python experiments.py --port /dev/ttyACM0 spectrum
    python experiments.py --port /dev/ttyACM0 rabi --qubit 0 --avg 16
"""
import argparse

import numpy as np

from qnmr import QNMR, CONFIG
from pulse_compiler import pulse, wait, to_firmware


def average_fid(link, steps, n_avg=8, n_samples=4096,
                readout_qubit=0, readout_phase=0.0, cfg=CONFIG):
    """Promedia FIDs con ciclado de fase del pulso de lectura (+x/-x).

    El ciclado resta la linea base termica: solo queda la senal coherente.
    """
    acc = np.zeros(n_samples)
    for i in range(n_avg):
        phase = (readout_phase + (0.0 if i % 2 == 0 else 180.0)) % 360
        seq = to_firmware(steps + [pulse(readout_qubit, 90, phase)], cfg)
        fid, fs = link.acquire(seq + "|A{}".format(n_samples))
        acc += fid if i % 2 == 0 else -fid
    return acc / n_avg, fs


def spectrum(fid, fs, zero_fill=4):
    """FFT con relleno de ceros y ventana de Hann. Devuelve (frecuencias, magnitud).

    FID real (un canal): rfft -> solo frecuencias positivas, sin pico espejo.
    FID complejo (cuadratura I/Q): fft completo con signo.
    """
    complex_data = np.iscomplexobj(fid)
    y = np.asarray(fid, dtype=complex if complex_data else float)
    y = y - (np.mean(fid) if not complex_data else 0)
    y = y * np.hanning(len(y))
    y = np.concatenate([y, np.zeros(len(y) * (zero_fill - 1),
                                   dtype=complex if complex_data else float)])
    if complex_data:
        return (np.fft.fftshift(np.fft.fftfreq(len(y), 1 / fs)),
                np.fft.fftshift(np.abs(np.fft.fft(y))))
    return np.fft.rfftfreq(len(y), 1 / fs), np.abs(np.fft.rfft(y))


def peaks(freqs, spec, n=4, min_sep_hz=50.0):
    """Frecuencias de los n picos mas intensos, separados al menos min_sep_hz."""
    chosen = []
    for i in np.argsort(spec)[::-1]:
        if all(abs(freqs[i] - f) > min_sep_hz for f in chosen):
            chosen.append(freqs[i])
        if len(chosen) == n:
            break
    return chosen


def fid_amplitude(fid):
    """Amplitud RMS del FID: metrica del valor esperado de la magnetizacion."""
    return float(np.sqrt(np.mean((fid - fid.mean()) ** 2)))


def rabi(q=0, widths_us=None, n_avg=8, cfg=CONFIG):
    """Barrido del ancho de pulso: la amplitud oscila con periodo 4*t90."""
    link = QNMR(cfg)
    if widths_us is None:
        widths_us = np.linspace(0, 2 * cfg.t90_us[q], 21)
    amps = []
    for w in widths_us:
        fid, _ = average_fid(link, [pulse(q, 90 * w / cfg.t90_us[q])], n_avg, cfg=cfg)
        amps.append(fid_amplitude(fid))
    link.close()
    return np.asarray(widths_us), np.asarray(amps)


def ramsey(q=0, delays_us=None, n_avg=8, cfg=CONFIG):
    """Dos pulsos de 90 grados separados por un retardo: mide T2*."""
    link = QNMR(cfg)
    if delays_us is None:
        delays_us = np.linspace(100, 5000, 21)
    amps = []
    for d in delays_us:
        steps = [pulse(q, 90), wait(d), pulse(q, 90)]
        fid, _ = average_fid(link, steps, n_avg, cfg=cfg)
        amps.append(fid_amplitude(fid))
    link.close()
    return np.asarray(delays_us), np.asarray(amps)


def echo(q=0, delays_us=None, n_avg=8, cfg=CONFIG):
    """Secuencia eco de espin (90 - d - 180 - d - 90): mide T2."""
    link = QNMR(cfg)
    if delays_us is None:
        delays_us = np.linspace(100, 5000, 21)
    amps = []
    for d in delays_us:
        steps = [pulse(q, 90), wait(d), pulse(q, 180), wait(d), pulse(q, 90)]
        fid, _ = average_fid(link, steps, n_avg, cfg=cfg)
        amps.append(fid_amplitude(fid))
    link.close()
    return np.asarray(delays_us), np.asarray(amps)


def main():
    ap = argparse.ArgumentParser(description="Experimentos de calibracion RPi-QNMR")
    ap.add_argument("exp", choices=["spectrum", "rabi", "ramsey", "echo"])
    ap.add_argument("--port", default=CONFIG.port)
    ap.add_argument("--qubit", type=int, default=0)
    ap.add_argument("--avg", type=int, default=8)
    args = ap.parse_args()
    CONFIG.port = args.port

    if args.exp == "spectrum":
        link = QNMR()
        fid, fs = average_fid(link, [], args.avg)
        link.close()
        freqs, spec = spectrum(fid, fs)
        for f in peaks(freqs, spec):
            print("pico: {:+.0f} Hz".format(f))
        return

    fn = {"rabi": rabi, "ramsey": ramsey, "echo": echo}[args.exp]
    x, y = fn(args.qubit, n_avg=args.avg)
    for xi, yi in zip(x, y):
        print("{:10.2f}  {:12.1f}".format(xi, yi))


if __name__ == "__main__":
    main()
