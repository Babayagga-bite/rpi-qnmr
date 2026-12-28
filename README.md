# RPi-QNMR: computador cuántico de 2 qubits a temperatura ambiente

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
   (El firmware antiguo de la Pico sigue en `firmware/pico/main.py` como
   opción legada.)

## Configuración

Todos los parámetros (frecuencias, t90, J) están en `host/qnmr.py`
(`CONFIG`). Actualízalos con los valores medidos en tu imán: las frecuencias
dependen del campo B₀.

## Límites honestos

- Es un demostrador de 2 qubits con estados pseudo-puros: ejecuta algoritmos
  cuánticos reales, pero la señal no escala a muchas decenas de qubits.
- La Pico muestrea a decenas de kSps; suficiente para el FID en audio, no
  para MHz.

## Seguridad

- **Imán**: peligro real para marcapasos, tarjetas y objetos de hierro.
- **Muestra (fosfito/fosfato)**: guantes y ventilación.
- **RF**: potencias de mW; no toques la sonda con el TX encendido.
