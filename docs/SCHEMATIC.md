# Esquemático de la sonda y electrónica RF (v1)

```
                              +5V
                               │
                          R4 [36Ω]
                               │
 GP6 ──►[XOR U2]──►[L1 220nH]──┬──►[MAR-6]──┬──[C3 100nF]──┬──►[1N5711 cruzados]──► SMA ──► sonda
 GP7 ──►  1A/1B       LPF      │    U3      │              │                          (L2 ∥ C1 ∥ C2)
                       C4 47pF │            │              │                          │
                              GND           │              └──[C15 10pF]──┬──► LO SA612
                                            │                             C16 22pF
                                            │                               │
 GP26 ◄─[R3 1k]─┬─[C11 10nF]─◄─ LP ─◄─[SA612 U4]◄─[C6 10nF]─◄─[BF998 U5]◄─[C5 10nF]──┘
               │  R10/47k                         ▲              ▲
               │  R11/22k                        GND          [1N5711 cruzados]
              GND   C10 100nF                                  │
                                                              GND
```

## Conexiones de la Raspberry Pi Zero W

| Pin GPIO (header) | Función |
|---|---|
| GPIO4 (pin 7) | Portadora TX (GPCLK0, hardware_clock) |
| GPIO23 (pin 16) | Control de fase (XOR 74HC86, compuerta 1) |
| GPIO27 (pin 13) | Puerta TX_EN (XOR 74HC86, compuerta 2) |
| GPIO10 (pin 19) | SPI MOSI → MCP3008 DIN |
| GPIO9 (pin 21) | SPI MISO ← MCP3008 DOUT |
| GPIO11 (pin 23) | SPI SCLK |
| GPIO8 (pin 24) | SPI CE0 |
| 3V3 (pin 1) | Lógica y VDD/VREF del MCP3008 |
| 5V (pin 2) | Alimentación de RF |
| GND (pin 6) | Masa común |

## MCP3008 (ADC por SPI)

| Pin | Conexión |
|---|---|
| CH0 (1) | Entrada de señal IF (desde R3) |
| CS (10), DIN (11), CLK (13) | SPI de la Pi |
| DOUT (12) | SPI MISO |
| VDD (16), VREF (15) | 3V3 |
| DGND (9), AGND (14) | GND |

## Tabla de nets

| Net | Conexiones |
|---|---|
| +5V | U1.VBUS, R4.1, U4.8, C12.1, C13.1 |
| 3V3 | U1.3V3, U2.VCC, R10.1, C14.1 |
| GND | U1.GND, U2.GND, U3.GND, U4.3, U5.S, C1.2, C2.2, C4.2, C5.2, C7.2, C8.2, C9.2, C10.2, C11.2, C12.2, C13.2, C14.2, R2.2, R6.2, R7.2, R11.2, J1.shield |
| TX_PWM | U1.GP6, U2.1A |
| PHASE | U1.GP7, U2.1B |
| RF0 | U2.1Y, L1.1 |
| RF1 | L1.2, C4.1, U3.IN |
| AMP_OUT | U3.OUT, R4.2, C3.1, C15.1 |
| RF_TX | C3.2, D1.A, D2.K, J1.center |
| PROBE | J1.center, L2.1, C1.1, C2.1, C5.1 |
| RX_IN | C5.2, U5.G1, D3.A, D4.K |
| LNA_OUT | U5.D, R7.1, C6.1 |
| MIX_IN | C6.2, U4.1 |
| LO | C15.2, C16.1, U4.6 |
| MIX_OUT | U4.4, R8.1 |
| MIX_OUTB | U4.5, C7.1 |
| IF1 | R8.2, C8.1, R9.1 |
| IF2 | R9.2, C9.1, C11.1 |
| ADC_NODE | C11.2, R3.1, R10.2, R11.1, C10.1 |
| ADC_PICO | R3.2, U1.GP26 |

## Notas de montaje

- **LPF** (L1+C4): 21 MHz pasa, los armónicos de la cuadrada se atenúan.
- **Puerta TX**: la compuerta 1 del 74HC86 aplica la fase (TX_PWM × PHASE) y la
  compuerta 2 habilita la salida (RF_PHASE × TX_EN). Así la Pico/Pi puede
  encender y apagar la portadora con temporización de hardware.
- **T/R**: los diodos cruzados protegen la RX durante el pulso; con mW bastan 1N5711.
- **Sonda**: L2 de 10 vueltas sobre el tubo; C1 fija y C2 trimmer para sintonizar.
- **LNA**: BF998 montado con G2 con bias por R5/R6 (100k/10k); C7 desacopla IN_B del mixer.
- **Mixer**: SA612 en configuración típica (datasheet): IN_A pin 1, IN_B pin 2 a masa por 10 nF, LO pin 6, LO_B pin 7 a masa, VCC pin 8, OUT pins 4/5.
- **Filtro post-mixer**: dos etapas RC 1k + 10 nF (corte ~16 kHz).
- **Bias ADC**: divisor 47k/22k → 1,65 V; serie 1k para proteger el pin.
- Todos los valores de reactivos RF se ajustan en el banco con el trimmer y el nanoVNA.
