# Ruta destino: rpi-qnmr/host/control.py
"""Consola interactiva para la Pico (firmware QNMR-PICO).

Uso:
    python control.py                 # abre CONFIG.port
    python control.py --port /dev/ttyUSB0

Comandos:
    idn                       identificacion del firmware
    txf <hz>                  fija la portadora
    p <fase> <us>             pulso (fase en grados, duracion en us)
    d <us>                    espera
    a <n>                     adquiere n muestras (muestra FID en audio)
    seq <paso>|<paso>|...     secuencia completa (F/P/D/A)
    q                         salir

Ejemplo de secuencia:  F21300000|P0:25|D2400|A4096
"""
import argparse

import numpy as np

from qnmr import QNMR, CONFIG


def main():
    ap = argparse.ArgumentParser(description="Consola de control de la Pico")
    ap.add_argument("--port", default=CONFIG.port)
    args = ap.parse_args()
    CONFIG.port = args.port

    link = QNMR()
    print("QNMR-PICO:", link.command("IDN"), "(q para salir)")

    while True:
        try:
            line = input("qnmr> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not line or line == "q":
            break

        parts = line.split()
        cmd = parts[0].lower()
        try:
            if cmd == "idn":
                print(link.command("IDN"))
            elif cmd == "txf":
                print(link.command("TXF {}".format(int(parts[1]))))
            elif cmd == "p":
                print(link.command("SEQ F{}|P{}:{}".format(
                    CONFIG.freqs_hz[0], int(parts[1]), parts[2])))
            elif cmd == "d":
                print(link.command("SEQ D{}".format(parts[1])))
            elif cmd == "a":
                fid, fs = link.acquire("A{}".format(int(parts[1])))
                print("{} muestras a {:.0f} Hz  |  RMS {:.0f}".format(
                    len(fid), fs, np.sqrt(np.mean((fid - fid.mean()) ** 2))))
            elif cmd == "seq":
                fid, fs = link.acquire(line[4:].strip())
                spec = np.abs(np.fft.rfft(fid - fid.mean()))
                f = np.fft.rfftfreq(len(fid), 1 / fs)
                top = f[np.argsort(spec)[-3:][::-1]]
                print("{} muestras a {:.0f} Hz  |  picos: {}".format(
                    len(fid), fs, ", ".join("{:+.0f} Hz".format(x) for x in top)))
            else:
                print(link.command(line))
        except (IndexError, ValueError):
            print("uso: idn | txf <hz> | p <fase> <us> | d <us> | a <n> | seq <pasos>")
        except IOError as exc:
            print("error de comunicacion:", exc)

    link.close()


if __name__ == "__main__":
    main()
