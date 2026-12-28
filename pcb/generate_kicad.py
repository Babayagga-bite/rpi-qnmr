# Ruta destino: rpi-qnmr/pcb/generate_kicad.py
"""Genera qnmr-probe.kicad_sch a partir de la netlist de docs/SCHEMATIC.md.

Cada pin de cada componente lleva un pequeño tramo de cable y una etiqueta
local con el nombre de su net: la conectividad la resuelve KiCad por nombre.

Requiere: pip install kiutils
Uso:      python generate_kicad.py
"""
import os
import uuid

from kiutils.schematic import Schematic
from kiutils.symbol import Symbol, SymbolPin, SyRect
from kiutils.items.schitems import SchematicSymbol, LocalLabel, Connection, Text
from kiutils.items.common import (Position, Property, Effects, Font, Stroke,
                                  Fill, TitleBlock, PageSettings, Justify)

LIB = "QNMR"
OUT = os.path.join(os.path.dirname(__file__), "qnmr-probe.kicad_sch")


def _uuid():
    return str(uuid.uuid4())


def _effects(size=1.27, justify=None, hide=False):
    j = Justify(horizontally=justify) if justify else Justify()
    return Effects(font=Font(height=size, width=size), justify=j, hide=hide)


# --- definicion de simbolos -------------------------------------------------
# pin: (nombre, dx, dy, angulo)  angulo: 0=tronco a la derecha, 180=izquierda,
# 270=abajo, 90=arriba (desde el punto de conexion hacia el cuerpo)

def _pin(name, dx, dy, angle, number=None, length=2.54):
    return SymbolPin(electricalType="passive", graphicalStyle="line",
                     position=Position(dx, dy, angle), length=length,
                     name=name, number=number or name,
                     nameEffects=_effects(1.0), numberEffects=_effects(1.0))


def make_symbol(name, pins, half_w, half_h, ref_prefix):
    sym = Symbol(libraryNickname=LIB, entryName=name, unitId=0, styleId=1,
                 hidePinNumbers=True, inBom=True, onBoard=True)
    sym.properties = [
        Property(key="Reference", value=ref_prefix, id=0,
                 position=Position(0, half_h + 2.54, 0), effects=_effects()),
        Property(key="Value", value=name, id=1,
                 position=Position(0, -half_h - 2.54, 0), effects=_effects()),
        Property(key="Footprint", value="", id=2,
                 position=Position(0, 0, 0), effects=_effects(hide=True)),
        Property(key="Datasheet", value="", id=3,
                 position=Position(0, 0, 0), effects=_effects(hide=True)),
    ]
    gfx = Symbol(entryName=name, unitId=0, styleId=1)
    gfx.graphicItems = [SyRect(start=Position(-half_w, -half_h),
                               end=Position(half_w, half_h),
                               stroke=Stroke(width=0.254, type="default"),
                               fill=Fill(type="none"))]
    body = Symbol(entryName=name, unitId=1, styleId=1)
    body.pins = [_pin(*p) for p in pins]
    sym.units = [gfx, body]
    return sym


def symbol_definitions():
    defs = {}

    defs["R"] = make_symbol("R", [("1", -5.08, 0, 0), ("2", 5.08, 0, 180)],
                            2.54, 1.016, "R")
    defs["C"] = make_symbol("C", [("1", -5.08, 0, 0), ("2", 5.08, 0, 180)],
                            2.54, 1.016, "C")
    defs["L"] = make_symbol("L", [("1", -5.08, 0, 0), ("2", 5.08, 0, 180)],
                            2.54, 1.016, "L")
    defs["D"] = make_symbol("D", [("A", -5.08, 0, 0), ("K", 5.08, 0, 180)],
                            2.54, 1.016, "D")
    defs["BF998"] = make_symbol("BF998",
                                [("G1", -5.08, 2.54, 0, "1"), ("G2", -5.08, -2.54, 0, "3"),
                                 ("D", 5.08, 2.54, 180, "4"), ("S", 5.08, -2.54, 180, "2")],
                                2.54, 5.08, "Q")
    defs["MAR6"] = make_symbol("MAR6",
                               [("IN", -6.35, 0, 0, "1"), ("OUT", 6.35, 0, 180, "3"),
                                ("VCC", 0, 6.35, 270, "4"), ("GND", 0, -6.35, 90, "2")],
                               3.81, 3.81, "U")
    defs["SA612"] = make_symbol("SA612",
                                [("IN_A", -7.62, 5.08, 0, "1"), ("IN_B", -7.62, 2.54, 0, "2"),
                                 ("LO", -7.62, -2.54, 0, "6"), ("LO_B", -7.62, -5.08, 0, "7"),
                                 ("OUT_A", 7.62, 2.54, 180, "4"), ("OUT_B", 7.62, -2.54, 180, "5"),
                                 ("VCC", 0, 10.16, 270, "8"), ("GND", 0, -10.16, 90, "3")],
                                5.08, 7.62, "U")
    defs["74HC86"] = make_symbol("74HC86",
                                 [("1A", -6.35, 7.62, 0, "1"), ("1B", -6.35, 5.08, 0, "2"),
                                  ("1Y", 6.35, 6.35, 180, "3"),
                                  ("2A", -6.35, 2.54, 0, "4"), ("2B", -6.35, 0, 0, "5"),
                                  ("2Y", 6.35, 1.27, 180, "6"),
                                  ("VCC", 0, 12.7, 270, "14"),
                                  ("GND", 0, -12.7, 90, "7")],
                                 3.81, 10.16, "U")
    defs["PICO"] = make_symbol("PICO",
                               [("GP6", -10.16, 5.08, 0, "9"), ("GP7", -10.16, 2.54, 0, "10"),
                                ("GP26", -10.16, 0, 0, "31"),
                                ("VBUS", 10.16, 5.08, 180, "40"), ("3V3", 10.16, 2.54, 180, "36"),
                                ("GND", 10.16, 0, 180, "38")],
                               7.62, 7.62, "U")
    defs["PI_ZERO"] = make_symbol("PI_ZERO",
                                  [("5V", -10.16, 7.62, 0, "2"), ("3V3", -10.16, 5.08, 0, "1"),
                                   ("GND", -10.16, 2.54, 0, "6"), ("GP4", -10.16, 0, 0, "7"),
                                   ("GP23", -10.16, -2.54, 0, "16"),
                                   ("GP27", -10.16, -5.08, 0, "13"),
                                   ("MOSI", 10.16, 5.08, 180, "19"),
                                   ("MISO", 10.16, 2.54, 180, "21"),
                                   ("SCLK", 10.16, 0, 180, "23"),
                                   ("CE0", 10.16, -2.54, 180, "24")],
                                  7.62, 10.16, "U")
    defs["MCP3008"] = make_symbol("MCP3008",
                                  [("CH0", -7.62, 5.08, 0, "1"), ("CS", -7.62, 2.54, 0, "10"),
                                   ("DIN", -7.62, 0, 0, "11"), ("CLK", -7.62, -2.54, 0, "13"),
                                   ("DOUT", 7.62, 5.08, 180, "12"),
                                   ("VREF", 7.62, 2.54, 180, "15"),
                                   ("VDD", 0, 10.16, 270, "16"),
                                   ("DGND", -2.54, -10.16, 90, "9"),
                                   ("AGND", 2.54, -10.16, 90, "14")],
                                  5.08, 7.62, "U")
    defs["SMA"] = make_symbol("SMA", [("CENTER", -5.08, 0, 0, "1"),
                                      ("SHIELD", 0, -5.08, 90, "2")],
                              2.54, 2.54, "J")
    return defs


# --- instancias -------------------------------------------------------------
# (ref, tipo, valor, footprint, x, y, {pin: net})

COMPONENTS = [
    # TX
    ("U1", "PI_ZERO", "Raspberry Pi Zero W",
     "Connector_PinSocket_2.54mm:PinSocket_2x20_P2.54mm_Vertical", 40, 40,
     {"5V": "+5V", "3V3": "3V3", "GND": "GND", "GP4": "TX_PWM", "GP23": "PHASE",
      "GP27": "TX_EN",
      "MOSI": "SPI_MOSI", "MISO": "SPI_MISO", "SCLK": "SPI_SCLK", "CE0": "SPI_CS"}),
    ("U2", "74HC86", "74HC86", "DIP-14", 100, 40,
     {"1A": "TX_PWM", "1B": "PHASE", "1Y": "RF_PHASE",
      "2A": "RF_PHASE", "2B": "TX_EN", "2Y": "RF0",
      "VCC": "3V3", "GND": "GND"}),
    ("L1", "L", "220nH", "L_Axial", 140, 40, {"1": "RF0", "2": "RF1"}),
    ("C4", "C", "47pF", "C_Disc", 180, 40, {"1": "RF1", "2": "GND"}),
    ("U3", "MAR6", "MAR-6", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", 220, 40,
     {"IN": "RF1", "OUT": "AMP_OUT", "VCC": "+5V", "GND": "GND"}),
    ("R4", "R", "36", "R_Axial", 260, 40, {"1": "+5V", "2": "AMP_OUT"}),
    ("C3", "C", "100nF", "C_Disc", 300, 40, {"1": "AMP_OUT", "2": "RF_TX"}),
    ("D1", "D", "1N5711", "DO-35", 340, 40, {"A": "RF_TX", "K": "GND"}),
    ("D2", "D", "1N5711", "DO-35", 380, 40, {"K": "RF_TX", "A": "GND"}),
    # sonda
    ("J1", "SMA", "SMA", "SMAM", 40, 90, {"CENTER": "PROBE", "SHIELD": "GND"}),
    ("L2", "L", "10 vueltas", "hecha a mano", 100, 90, {"1": "PROBE", "2": "GND"}),
    ("C1", "C", "220pF", "C_Disc", 140, 90, {"1": "PROBE", "2": "GND"}),
    ("C2", "C", "10-60pF", "C_Trim", 180, 90, {"1": "PROBE", "2": "GND"}),
    # RX
    ("C5", "C", "10nF", "C_Disc", 40, 140, {"1": "PROBE", "2": "RX_IN"}),
    ("D3", "D", "1N5711", "DO-35", 100, 140, {"A": "RX_IN", "K": "GND"}),
    ("D4", "D", "1N5711", "DO-35", 140, 140, {"K": "RX_IN", "A": "GND"}),
    ("U5", "BF998", "BF998", "SOT-143", 180, 140,
     {"G1": "RX_IN", "G2": "G2", "D": "LNA_OUT", "S": "GND"}),
    ("R5", "R", "100k", "R_Axial", 220, 140, {"1": "3V3", "2": "G2"}),
    ("R6", "R", "10k", "R_Axial", 260, 140, {"1": "G2", "2": "GND"}),
    ("R7", "R", "1k", "R_Axial", 300, 140, {"1": "+5V", "2": "LNA_OUT"}),
    ("C6", "C", "10nF", "C_Disc", 340, 140, {"1": "LNA_OUT", "2": "MIX_IN"}),
    # mixer y LO
    ("U4", "SA612", "SA612AN", "DIP-8", 40, 190,
     {"IN_A": "MIX_IN", "IN_B": "MIX_IN_B", "LO": "LO", "LO_B": "GND",
      "OUT_A": "MIX_OUT", "OUT_B": "GND", "VCC": "+5V", "GND": "GND"}),
    ("C15", "C", "10pF", "C_Disc", 120, 190, {"1": "AMP_OUT", "2": "LO"}),
    ("C16", "C", "22pF", "C_Disc", 160, 190, {"1": "LO", "2": "GND"}),
    ("C7", "C", "10nF", "C_Disc", 200, 190, {"1": "MIX_IN_B", "2": "GND"}),
    ("R8", "R", "1k", "R_Axial", 240, 190, {"1": "MIX_OUT", "2": "IF1"}),
    ("C8", "C", "10nF", "C_Disc", 280, 190, {"1": "IF1", "2": "GND"}),
    ("R9", "R", "1k", "R_Axial", 320, 190, {"1": "IF1", "2": "IF2"}),
    ("C9", "C", "10nF", "C_Disc", 360, 190, {"1": "IF2", "2": "GND"}),
    # ADC
    ("C11", "C", "10nF", "C_Disc", 40, 240, {"1": "IF2", "2": "ADC_NODE"}),
    ("R3", "R", "1k", "R_Axial", 100, 240, {"1": "ADC_NODE", "2": "ADC_IN"}),
    ("R10", "R", "47k", "R_Axial", 140, 240, {"1": "3V3", "2": "ADC_NODE"}),
    ("R11", "R", "22k", "R_Axial", 180, 240, {"1": "ADC_NODE", "2": "GND"}),
    ("C10", "C", "100nF", "C_Disc", 220, 240, {"1": "ADC_NODE", "2": "GND"}),
    ("U6", "MCP3008", "MCP3008", "Package_DIP:DIP-16_W7.62mm", 280, 240,
     {"CH0": "ADC_IN", "CS": "SPI_CS", "DIN": "SPI_MOSI", "CLK": "SPI_SCLK",
      "DOUT": "SPI_MISO", "VDD": "3V3", "VREF": "3V3", "DGND": "GND",
      "AGND": "GND"}),
    # alimentacion
    ("C12", "C", "100nF", "C_Disc", 40, 280, {"1": "+5V", "2": "GND"}),
    ("C13", "C", "100nF", "C_Disc", 100, 280, {"1": "+5V", "2": "GND"}),
    ("C14", "C", "100nF", "C_Disc", 140, 280, {"1": "3V3", "2": "GND"}),
]

GROUPS = [
    ("TX: portadora, fase, amplificador y T/R", 40),
    ("SONDA: bobina + sintonía (los qubits)", 90),
    ("RX: protección, LNA y acoplo", 140),
    ("MIXER + LO y filtro IF", 190),
    ("ADC: filtro y polarización", 240),
    ("Desacoplo de alimentación", 280),
]


def pin_point(comp_x, comp_y, dx, dy):
    # Los simbolos se definen con Y hacia arriba y el esquematico con Y hacia
    # abajo: al colocar el simbolo, KiCad invierte la Y de los pines.
    return comp_x + dx, comp_y - dy


GRID = 2.54


def snap(v):
    """Ajusta a la rejilla de conexión de KiCad (múltiplos de 2,54 mm)."""
    return round(v / GRID) * GRID


def stub_offset(angle):
    """Direccion del tramo de cable desde el pin hacia fuera del simbolo."""
    return {0: (-2.54, 0), 180: (2.54, 0), 270: (0, -2.54), 90: (0, 2.54)}[angle]


def build():
    defs = symbol_definitions()
    sch = Schematic.create_new()
    sch.paper = PageSettings(paperSize="A3")
    sch.titleBlock = TitleBlock(title="RPi-QNMR: sonda y electronica RF",
                                date="2026-12-28", revision="v1",
                                company="RPi-QNMR")
    sch.libSymbols = list(defs.values())

    for comp in COMPONENTS:
        ref, typ, value, footprint, x, y, nets = comp
        x, y = snap(x), snap(y)
        sym_def = defs[typ]
        pins_by_number = {p.number: p for p in sym_def.units[1].pins}
        pins_by_name = {p.name: p for p in sym_def.units[1].pins}
        rect = sym_def.units[0].graphicItems[0]
        half_w, half_h = rect.end.X, rect.end.Y

        inst = SchematicSymbol(libraryNickname=LIB, entryName=typ,
                               libName="{}:{}".format(LIB, typ),
                               position=Position(x, y, 0), unit=1,
                               inBom=True, onBoard=True, uuid=_uuid(),
                               pins={num: _uuid() for num in pins_by_number})
        inst.properties = [
            Property(key="Reference", value=ref, id=0,
                     position=Position(x - half_w - 1.27, y + half_h + 2.54, 0),
                     effects=_effects(1.27, justify="left")),
            Property(key="Value", value=value, id=1,
                     position=Position(x - half_w - 1.27, y + half_h + 5.08, 0),
                     effects=_effects(1.27, justify="left")),
            Property(key="Footprint", value=footprint, id=2,
                     position=Position(x, y, 0), effects=_effects(hide=True)),
            Property(key="Datasheet", value="", id=3,
                     position=Position(x, y, 0), effects=_effects(hide=True)),
        ]
        sch.schematicSymbols.append(inst)

        for pin_name, net in nets.items():
            pin = pins_by_name[pin_name]
            px, py = pin_point(x, y, pin.position.X, pin.position.Y)
            ox, oy = stub_offset(pin.position.angle)
            ex, ey = px + ox, py + oy
            sch.graphicalItems.append(
                Connection(type="wire",
                           points=[Position(px, py, 0), Position(ex, ey, 0)],
                           stroke=Stroke(), uuid=_uuid()))
            justify = "right" if ox < 0 else "left"
            sch.labels.append(LocalLabel(text=net, position=Position(ex, ey, 0),
                                         effects=_effects(1.0, justify),
                                         uuid=_uuid()))

    for title, y in GROUPS:
        sch.texts.append(Text(text=title, position=Position(20, y - 18, 0),
                              effects=_effects(1.8, justify="left"),
                              uuid=_uuid()))

    sch.to_file(OUT)
    return OUT


if __name__ == "__main__":
    path = build()
    print("escrito:", path)
