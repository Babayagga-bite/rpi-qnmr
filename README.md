# RPi-QNMR: espectrómetro NMR casero en construcción

Objetivo: computador cuántico de 2 qubits a temperatura ambiente.
Estado: hardware diseñado y PCB ruteado; **aún no hay señal medida**.

Procesador cuántico NMR de líquido: los qubits son los espines nucleares
¹H y ³¹P de una molécula; la radiofrecuencia los controla; la Raspberry Pi
Zero W genera los pulsos por GPIO y muestrea el FID con un ADC MCP3008 por
SPI; el PC (o SSH a la propia Pi) compila circuitos y analiza los datos.

## Arquitectura

```
PC ──(SSH/WiFi)── Raspberry Pi Zero W (host + controlador)
                     │ GPIO4: portadora TX (GPCLK0)
                     │ GPIO23: fase (XOR)
                     │ SPI0: MCP3008 (ADC de recepción)
                     ▼
              electrónica RF ──► sonda ◄── muestra (qubits) en imán
```

## Mapa de hitos

| Fase | Objetivo | Criterio de éxito | Dónde |
|---|---|---|---|
| 1 | Espectro ¹H | pico del agua a su frecuencia | `host/experiments.py` |
| 2 | Rabi | la amplitud oscila con el ancho de pulso | `rabi()` |
| 3 | Ramsey / eco | T₂* y T₂ medidos | `ramsey()`, `echo()` |
| 4 | Segundo qubit | doblete por J en el espectro de ³¹P | `spectrum()` |
| 5 | Estado pseudo-puro | espectro con un pico dominante | TODO |
| 6 | CNOT | estado de Bell y correlaciones | `host/pulse_compiler.py` |
| 7 | Algoritmos | Grover de 2 qubits | `host/algorithms.py` |
| 8 | Tomografía | matriz de densidad reconstruida | `host/tomography.py` |

## Puesta en marcha

1. En la Pi Zero W:

```bash
sudo apt install pigpio python3-pigpio && sudo pigpiod
```

2. En el host (Pi o PC):

```bash
cd rpi-qnmr/host
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python experiments.py spectrum        # usa qnmr.QNMR (USB) por defecto
```

3. Para usar la Pi Zero como controlador local: `from qnmr_pi import QNMRPi`
   (misma interfaz `acquire(seq)` que el enlace USB).
4. Calibra en orden: espectro → Rabi (t90) → Ramsey (T₂*) → eco → CNOT.
   (El antiguo firmware de la Pico es legado: ver `legacy/`.)

## Pruebas

```bash
cd host
python3 tests/test_pi_backend.py    # backend de la Pi sin hardware (simulado)
```

## Configuración

Todos los parámetros (frecuencias, t90, J) están en `host/qnmr.py`
(`CONFIG`). Actualízalos con los valores medidos en tu imán: las frecuencias
dependen del campo B₀.

## Límites honestos

- Es un demostrador de 2 qubits con estados pseudo-puros: ejecuta algoritmos
  cuánticos reales, pero la señal no escala a muchas decenas de qubits.
- La Pico muestrea a decenas de kSps; suficiente para el FID en audio, no
  para MHz.

## Escalar a 3 qubits

La explicación completa está en `docs/3-QUBITS.md` y el plan de construcción
en `docs/PLAN-3QUBITS.md`. Para el máximo de qubits construible en casa
(RPi-QNMR4, 4–5 qubits) ver `docs/QPU-DIY.md`. Resumen: el software ya es
genérico en N qubits.

- `qnmr.Config`: `freqs_hz`, `t90_us` por qubit y `j_hz` por par (`coupling(i, j)`).
- `pulse_compiler.cnot(c, t)`: CNOT entre cualquier par usando su J.
- Circuitos de 3 qubits en `algorithms.py`: `GHZ_3`, `teleportation()`,
  `repetition_encode()/repetition_error()/repetition_decode()`.
  Se ejecutan con `python algorithms.py ghz|teleport|repcode`.

Hardware necesario:

| Parte | Cambio |
|---|---|
| Placa | Ninguno: la TX conmuta frecuencia entre pulsos y la RX es de banda ancha |
| Sonda | Sintonía triple (bobina de banda ancha + red de adaptación) o tres bobinas |
| Muestra | Molécula con 3 espines acoplados y separados en frecuencia |

La señal pseudo-pura cae a la mitad que con 2 qubits: prepara los promedios
x4. Secuencia recomendada: calibrar el tercer canal (espectro, Rabi), preparar
el PPS de 3 qubits, ejecutar GHZ y hacer tomografía de 3 qubits (27 bases).

Cuidado con la muestra: muchos compuestos P-F-H son tóxicos; consulta con
un laboratorio de química antes de comprar. Los límites de un 3 qubits son
los mismos que los de 2, con más promediado y secuencias más largas.

## Seguridad

- **Imán**: peligro real para marcapasos, tarjetas y objetos de hierro.
- **Muestra (fosfito/fosfato)**: guantes y ventilación.
- **RF**: potencias de mW; no toques la sonda con el TX encendido.
