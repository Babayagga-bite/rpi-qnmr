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

## Lo que este diseño sí logra

- 4 qubits funcionales: GHZ de 4, teletransporte, código de repetición de 5
  qubits (¡el de Shor necesita más!), simulación exacta de modelos de 4 sitios.
- Un QPU DIY «considerable» para aprender: 100 veces más capaz que un kit
  comercial educativo de 2 qubits.

## Lo que ningún diseño casero logra

- Ventaja computacional: se necesitan decenas de qubits *con corrección de
  errores* y fidelidades >99 %. La nube (IBM Quantum) es la vía realista.

## Decisión

| Si tu objetivo es… | Construye… |
|---|---|
| Máximo de qubits en casa | RPi-QNMR4 (imán Halbach + 4 espines) |
| Protocolos con 3 qubits ya | el plan de 3 qubits (`PLAN-3QUBITS.md`) |
| Ver qué hace una máquina grande | la nube |
