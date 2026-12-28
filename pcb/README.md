# Proyecto KiCad

El diseño está especificado en `../docs/SCHEMATIC.md` (esquemático + nets)
y `BOM.csv` (componentes).

## Estado actual

Esquemático y PCB generados, ruteados y verificados con KiCad 9
(diseño con **Raspberry Pi Zero W** como controlador + ADC MCP3008):

- `qnmr-probe.kicad_sch`: esquemático completo. ERC: 0 errores.
- `qnmr-probe.kicad_pcb`: placa de 120×80 mm, 2 capas, header 2×20 para la
  Pi Zero W, MCP3008, contorno, 4 taladros M3, footprints colocados
  (optimizados) y **ruteado completo**: plano de masa en B.Cu, vías y todas
  las nets conectadas. DRC: **0 nets sin conectar, 0 violaciones de margen**
  (solo 1 aviso de thermal en un pin GND del header).
- `qnmr-probe-gerbers.zip`: Gerbers + taladros listos para fabricar.
- `qnmr-probe-pos.csv`: posiciones para el montaje.
- `qnmr-probe-3d.png` y `qnmr-probe-preview.png`: renders.
- `generate_kicad.py`: esquemático (netlist por etiquetas).
- `generate_pcb.py`: PCB (colocación optimizada por recocido simulado).
- `route_board.py`: ruteador A* (2 capas con vías, plano de masa).
- `build_best.py`: prueba varios órdenes de ruteo y se queda con el mejor.

Regenerar todo:

```bash
pip install kiutils
python generate_kicad.py
python generate_pcb.py     # requiere KiCad con Python (pcbnew)
python build_best.py       # ruteo multi-intento
```

Pendiente: verificar el encapsulado del MAR-6 (U3) y elegir el fabricante.

## Ruteo en KiCad

1. Abre `qnmr-probe.kicad_pcb` con KiCad.
2. Rutea primero la ruta RF (sonda → LNA → mixer) con pistas cortas y anchas.
3. Plano de masa en la cara inferior; desacoplos pegados a sus pines.
4. Ejecuta el DRC: deben quedar 0 nets sin conectar.
5. Exporta Gerbers:

```
kicad-cli pcb export gerbers -o gerbers/ qnmr-probe.kicad_pcb
kicad-cli pcb export drill -o gerbers/ qnmr-probe.kicad_pcb
```

6. Sube `gerbers/` a JLCPCB o PCBWay (5 placas ~10-25 €).


## Pasos en KiCad

1. Abre KiCad → *New Project* → `qnmr-probe.kicad_pro`.
2. Dibuja el esquemático con los símbolos:
   - `Device:R`, `Device:C`, `Device:L`, `Device:D_Schottky`
   - `Transistor_FET:BF998` (o `BF998` de la librería de transistores)
   - `RF_Amplifier:MAR-6` si existe; si no, crea un símbolo de 4 pines.
   - `RF_Mixer:SA612` o símbolo de 8 pines.
   - `MCU_RaspberryPi:Pico` (librería oficial de Raspberry Pi para KiCad).
3. Asigna footprints THT (fácil de soldar a mano), salvo el BF998 (SOT-143).
4. PCB: placa de 60×40 mm, 2 capas, con:
   - SMA en el borde para la sonda
   - pin headers 2×20 para la Pico
   - plano de masa continuo en la cara inferior
   - ruta corta y ancha de la sonda al LNA
   - separación física entre la TX y la RX
5. Genera Gerbers:

```
kicad-cli pcb export gerbers -o gerbers/ qnmr-probe.kicad_pcb
kicad-cli pcb export drill -o gerbers/ qnmr-probe.kicad_pcb
```

6. Sube `gerbers/` a JLCPCB o PCBWay (5 placas ~10-25 €).

## Montaje

- Suelda en orden: conector SMA → T/R → sonda → LNA → mixer → filtro → Pico.
- Verifica cada etapa con el multímetro (continuidad, bias de 1,65 V en el ADC).
- La bobina L2 se suelda al final, ya sobre el tubo con la muestra.
