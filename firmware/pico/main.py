# Ruta destino: rpi-qnmr/firmware/pico/main.py
#
# Firmware del secuenciador NMR para Raspberry Pi Pico (MicroPython).
#
# Protocolo USB serie (una linea de texto por comando):
#   IDN                     -> "QNMR-PICO 0.1"
#   TXF <hz>                -> fija la portadora
#   SEQ <paso>|<paso>|...   -> ejecuta la secuencia y devuelve muestras
#       pasos: F<hz>          fija frecuencia de la portadora
#              P<fase>:<us>   pulso RF (fase en grados: 0/90/180/270)
#              D<us>          espera
#              A<n>           adquiere n muestras (lo mas rapido posible)
#   Respuesta a SEQ: linea "L<n> T<us>" seguida de b"S" + n*2 bytes + b"E"

import sys
import time
import array

import micropython
from machine import Pin, PWM, ADC

TX_PIN, PHASE_PIN, ADC_PIN = 6, 7, 26
MAX_SAMPLES = 16384

tx = PWM(Pin(TX_PIN))
tx.freq(21_000_000)
tx.duty_u16(0)                    # portadora apagada en reposo

phase_pin = Pin(PHASE_PIN, Pin.OUT)  # XOR con la salida TX: 0/180 grados
adc = ADC(Pin(ADC_PIN))


@micropython.native
def _capture(buf, n):
    """Muestreo rapido del ADC a un array de enteros sin signo de 16 bits."""
    for i in range(n):
        buf[i] = adc.read_u16()


def _wait_us(us):
    t0 = time.ticks_us()
    while time.ticks_diff(time.ticks_us(), t0) < us:
        pass


def _execute(seq):
    buf = array.array("H", bytes(2 * MAX_SAMPLES))
    k = 0
    capture_us = 0
    for step in seq.split("|"):
        cmd, arg = step[0], step[1:]
        if cmd == "F":
            tx.freq(int(arg))
        elif cmd == "P":
            phase, us = arg.split(":")
            phase = int(phase) % 360
            # v1: solo 0/180 con el pin de fase (puerta XOR externa).
            # 90/270 requieren una linea de retardo conmutada por RF.
            phase_pin.value(1 if phase in (90, 180) else 0)
            tx.duty_u16(32768)     # 50 % -> onda cuadrada
            _wait_us(float(us))
            tx.duty_u16(0)
        elif cmd == "D":
            _wait_us(float(arg))
        elif cmd == "A":
            n = min(int(arg), MAX_SAMPLES - k)
            t0 = time.ticks_us()
            _capture(buf, n)
            capture_us += time.ticks_diff(time.ticks_us(), t0)
            k += n
    return buf, k, capture_us


def main():
    out = sys.stdout
    while True:
        line = sys.stdin.readline()
        if not line:
            continue
        line = line.strip()
        if line == "IDN":
            print("QNMR-PICO 0.1")
        elif line.startswith("TXF "):
            tx.freq(int(line[4:]))
            print("OK")
        elif line.startswith("SEQ "):
            buf, k, capture_us = _execute(line[4:])
            print("L{} T{}".format(k, capture_us))
            w = out.buffer
            w.write(b"S")
            w.write(buf[:k].tobytes())
            w.write(b"E")
        else:
            print("ERR")


main()
