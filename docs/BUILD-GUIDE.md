# Guía de construcción del computador cuántico NMR

Objetivo: un procesador cuántico de 2 qubits que funciona a temperatura
ambiente y ejecuta circuitos reales (H, CNOT, algoritmos). «Como los otros»
significa: mismo modelo de circuito, mismas compuertas, mismos algoritmos;
lo que cambia es la escala (2 qubits, no 100).

## 0. Herramientas mínimas

- Soldador y estaño
- Multímetro
- Osciloscopio (opcional pero muy recomendable)
- Generador de funciones (opcional: la Pico hace de generador)
- Taladro, lima, guantes (para el imán)

## 1. Imán y sonda (el «chip» cuántico)

### Imán
- 2 discos NdFeB de 50×10 mm enfrentados con un hueco de 1–2 cm,
  unidos por un yugo de hierro dulce (tornillos gruesos o tubo de acero).
- Campo esperado: 0,3–0,5 T en el hueco.
- **Frecuencia de Larmor:** f = 42,58 MHz/T × B.
  - B = 0,5 T → ¹H: 21,3 MHz · ³¹P: 8,6 MHz
  - B = 0,3 T → ¹H: 12,8 MHz · ³¹P: 5,2 MHz
- Mide B con una brújula de campo o calculándolo a partir de la primera señal
  de ¹H que encuentres (ver paso 5).

### Sonda (bobina de RF)
- Tubo de muestra: jeringa de 5 mm sin aguja, con la muestra dentro.
- Bobina: 10 vueltas de cobre esmaltado de 0,5 mm sobre el tubo, 1 cm de largo.
  L ≈ 0,25 µH.
- Condensador de sintonía en paralelo: C = 1 / (2πf)² L.
  - 21,3 MHz → ~220 pF  (usa 150 pF + trimmer de 10–60 pF)
  - 12,8 MHz → ~620 pF
- Sintoniza con el trimmer hasta que el voltaje en la bobina sea máximo.

## 2. Transmisión (TX)

```
Pico GP6 ──► XOR (74HC86, pin de fase GP7) ──► filtro pasa-bajos ──► buffer MMIC (MAR-6) ──► diodos T/R ──► sonda
```

- Filtro pasa-bajos: 100 nH en serie + 47 pF a masa (armónicos fuera).
- Diodos T/R: 4× 1N5711 en antiparalelo cruzado (protegen la RX durante el pulso).
- Potencia necesaria: ~10–100 mW (B1 ≈ 2 G con t90 ≈ 25 µs).

## 3. Recepción (RX)

```
sonda ──► LNA BF998 ──► mixer SA612 ──► filtro audio (RC 20 kHz) ──► ADC Pico GP26
                          ▲
                    LO: derivada del TX (splitter + atenuador 6 dB)
```

- Es un espectrómetro **homodino**: la misma portadora excita y sirve de LO.
  El FID aparece en audio a la frecuencia de desfase (TX − Larmor).
- Polariza la entrada del ADC a 1,65 V con un divisor y bloquea DC con 10 nF.

## 4. Firmware y software

1. Instala MicroPython en la Pico: https://micropython.org/download/RP2040
2. Copia `firmware/pico/main.py` como `main.py` en la Pico.
3. En el PC:

```bash
cd rpi-qnmr/host
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python experiments.py --port /dev/ttyACM0 spectrum
```

## 5. Primer hito: ver el pico del ¹H

1. Muestra de agua o aceite.
2. Barre la frecuencia TX en pasos de 10 kHz alrededor del valor esperado.
3. El FID es máximo y el espectro muestra un pico cuando estás en resonancia.
4. Ajusta `CONFIG.freqs_hz` con el valor encontrado → ese es tu campo real.

## 6. Calibración (en este orden)

| Paso | Comando | Qué obtienes |
|---|---|---|
| Rabi | `python experiments.py rabi` | t90 exacto (primer mínimo de amplitud = 90°) |
| Ramsey | `python experiments.py ramsey` | T₂* |
| Eco | `python experiments.py echo` | T₂ |
| 2 qubits | `--qubit 1` con la muestra de fósforo | frecuencia y t90 del ³¹P |

Actualiza `CONFIG.t90_us` y `CONFIG.freqs_hz` tras cada paso.

## 7. De espectrómetro a computador

1. **Preparación pseudo-pura** (fase 5, `tomography.py`): promediado de fases.
2. **CNOT** (`pulse_compiler.cnot`): calibra las fases hasta que el estado
   de Bell dé correlaciones máximas.
3. **Algoritmos** (`algorithms.py`): Bell, Deutsch-Jozsa, Grover.
4. **Estados de materia** (`matter_states.preparation_circuit`): prepara el
   estado fundamental del modelo de Ising de 2 sitios.

## Limitaciones de un 2 qubits

- Ejecuta algoritmos reales, pero no factoriza números grandes.
- La señal NMR decae con el número de qubits: no escala.
- El «funciona como los otros» se cumple en el modelo de circuito; la
  potencia de cálculo llega cuando haya decenas de qubits con corrección de
  errores, cosa que la NMR líquida no puede dar.

## Seguridad

- Imán: mantén lejos marcapasos, tarjetas y herramientas de hierro.
- Fósforo orgánico: guantes y ventilación.
- RF: potencias de mW; no toques la bobina con el TX activo.
