# QPU-DIY: diseño del máximo de qubits construible en casa

Pregunta: ¿se puede inventar un QPU casero con un número «considerable» de
qubits? Respuesta corta: no existe un diseño que esquive la física, pero sí
se puede maximizar el número dentro de la plataforma NMR. Este documento
define ese diseño y su presupuesto de qubits.

## Presupuesto de qubits por plataforma

| Plataforma | Qubits alcanzables en casa | Por qué |
|---|---|---|
| NMR líquida (este proyecto) | **4–5 realistas, 6 optimistas** | cada qubit = un espín; la señal cae 2⁻ⁿ |
| ESR de radicales (espín electrónico) | 3–4 | señal mucho mayor, pero T₂ de ns–µs exige pulsos de ns |
| Fotónica (2 fotones) | 2–3 | necesidad de detectores y coindicencias |
| Superconductores, iones, átomos | 0 | criostato o láseres de laboratorio |

Para comparar: IBM tiene procesadores de 100+ qubits; un DIY de 4–5 qubits es
el 5 % de ese número, pero es el 100 % de lo que permite un banco de casa.

## Arquitectura propuesta: RPi-QNMR4

```
┌─────────────── imán Halbach N52 (1,0–1,4 T) ───────────────┐
│     [N]        entrehierro 15 mm         [S]                │
│              sonda 4 canales (o banda ancha)                │
└──────────────────────────┬──────────────────────────────────┘
                           │ SMA
                 ┌─────────┴──────────┐
                 │  placa qnmr-probe  │  TX conmuta frecuencia,
                 │  Pi Zero W + MCP   │  RX de banda ancha
                 └─────────┬──────────┘
                           │ WiFi/SSH
                        PC / Jupyter
```

### Componentes clave

1. **Imán Halbach de N52** (en vez de 2 discos): 40–60 bloques en
   configuración cilíndrica → 1,0–1,4 T con buena homogeneidad. Coste
   100–200 €. Es el salto que más qubits habilita (mayor dispersión química).
2. **Muestra de 4 espines**: ¹³C enriquecido con 2–3 protones (consultar
   con un laboratorio de química).
3. **Sonda de banda ancha** con adaptación conmutada (3–4 frecuencias).
4. **PPS de 4 qubits** por promediado temporal (2⁴ experimentos) y
   tomografía (81 bases).
5. **Software**: ya es genérico en N qubits (`qnmr.Config`, `pulse_compiler`,
   `algorithms`).

### Presupuesto de señal (por qué no llega a 10)

| n qubits | Señal relativa | Promedios para igualar SNR de 2 qubits |
|---|---|---|
| 2 | 1 | 1 |
| 3 | 1/2 | 4 |
| 4 | 1/4 | 16 |
| 5 | 1/8 | 64 |
| 6 | 1/16 | 256 |

Con 4 qubits: 16× más promediado (~1 hora por experimento). Con 6: días.

## Escalera de 5 a 6 qubits

Cada qubit extra cuesta el doble de señal y un canal más de RF. Estas son las
palancas, ordenadas por impacto:

| Palanca | Efecto | Coste / esfuerzo |
|---|---|---|
| Imán más fuerte (1,4 T -> 2,35 T) | SNR ∝ B0^1,5: casi el doble por campo | Alto (imán) |
| Muestra enriquecida y concentrada | Más señal y menos líneas espurias | 100–300 € |
| Sonda de más Q / más frecuencias | Más sensibilidad por canal | Medio |
| ADC de más bits (I2S 192 kHz, 24 bit) | Más SNR de recepción | 10–20 € |
| Más promedios y ciclado de fase | ×n señal (lineal en tiempo) | Tiempo |

### Requisitos del escalón de 5 qubits

- Imán Halbach ≥ 1,4 T con shims.
- Muestra de 5 espines enriquecida y concentrada.
- Sonda con 5 frecuencias resueltas (banda ancha o adaptación conmutada).
- ADC I2S de 24 bits a 192 kHz.
- 64 promedios por experimento, PPS por promediado temporal (32 experimentos)
  y tomografía de 243 bases.

### Requisitos del escalón de 6 qubits

- Todo lo anterior y un imán ≥ 2 T (o muchísimo más tiempo).
- 256 promedios, PPS con 64 experimentos y tomografía de 729 bases.
- Semanas de calibración; vigilar la decoherencia con secuencias tan largas.

### Regla de decisión

1. Construye y mide 4 qubits.
2. Mide la SNR tras 1 hora de promediado.
3. Si la SNR > 10, sube a 5. Si no, invierte primero en imán o muestra.
4. Por encima de 6, cambia de plataforma o usa la nube.

## RPi-QNMR8: vía avanzada con imán de laboratorio

Para superar 6 qubits hace falta un imán mucho más fuerte: la única vía
práctica es un imán superconductor de NMR de segunda mano.

| Elemento | Diseño | Detalle |
|---|---|---|
| Imán | Superconductor de 200–400 MHz usado | 4,7–9,4 T |
| Criogenia | Dewar con N₂ y He líquido | Recargas periódicas |
| Control | La placa actual + Pi Zero o PC | El software ya es genérico en N qubits |
| Sonda | Multicanal (4–8 frecuencias) | La pieza más artesanal |
| Muestra | Molécula de 8 espines ¹³C/¹H enriquecida | La parte más cara |
| Qubits | **8–12** (el récord histórico en NMR fue 12) | Señal 2⁻⁸ = 1/128 |

Con 8 qubits: ~128 promedios (horas por experimento), tomografía de 6561
bases (se mide solo lo necesario) y acceso al código de Steane de 7 qubits,
el primer código completo de corrección de errores.

### Alternativas descartadas

| Idea | Qubits | Por qué no |
|---|---|---|
| NV en diamante (láser verde + microondas) | 3–5 | Óptica de precisión; no supera 6 |
| ESR de radicales con núcleos acoplados | 3–4 | T₂ de ns–µs exige pulsos imposibles con SDR barato |
| Vapor alcalino óptico | pocos | Ensemble sin direccionabilidad individual |
| Fotónica multi-fotón | 2–4 | Detectores caros |
| Cristales moleculares (V15, Cr7Ni) | varios | T₂ corto, compuertas no demostradas |

### Coste y riesgos

- Imán usado: 2.000–10.000 € según modelo, cientos de kg.
- Helio líquido: 10–20 €/L con recargas periódicas.
- Riesgos reales: **quench** del imán, asfixia por helio, campo permanente
  (marcapasos y objetos metálicos a metros de distancia) y quemaduras por
  criogénicos.
- Sigue sin ventaja computacional: 8–12 qubits es lo que hacían los grupos
  de investigación hace 20 años.

### Decisión

| Objetivo | Elección |
|---|---|
| Aprender y hacer protocolos de verdad | 3 qubits |
| Máximo DIY razonable | RPi-QNMR4 |
| Entusiasta con garaje y presupuesto | RPi-QNMR8 (imán usado) |

## Lo que este diseño sí logra

- 4 qubits funcionales: GHZ de 4, teletransporte, código de repetición de 5
  qubits (¡el de Shor necesita más!), simulación exacta de modelos de 4 sitios.
- Un QPU DIY «considerable» para aprender: 100 veces más capaz que un kit
  comercial educativo de 2 qubits.

## Lo que ningún diseño casero logra

- Ventaja computacional: se necesitan decenas de qubits *con corrección de
  errores* y fidelidades >99 %. La nube (IBM Quantum) es la vía realista.

## Estabilidad del campo magnético

Un imán de NdFeB deriva ~0,1 % por °C: a 21,3 MHz eso son ~21 kHz/°C, miles de
veces mayor que un J de 10 Hz. Consecuencias y mitigaciones:

| Problema | Mitigación |
|---|---|
| Deriva térmica del imán | carcasa térmica, termostato, estabilizar 30 min antes de medir |
| Desfase de la evolución J | lock de campo con una muestra de referencia, ciclado de fase |
| J pequeño (10 Hz) muy sensible | preferir pares con J grande (p. ej. ³¹P–¹⁹F ~ 900 Hz) |
| Variación entre promedios | promediar corto y referenciar cada FID |

## Decisión

| Si tu objetivo es… | Construye… |
|---|---|
| Máximo de qubits en casa | RPi-QNMR4 (imán Halbach + 4 espines) |
| Protocolos con 3 qubits ya | el plan de 3 qubits (`PLAN-3QUBITS.md`) |
| Ver qué hace una máquina grande | la nube |
