# Ruta destino: rpi-qnmr/probe/holder.py
"""Genera el soporte impreso en 3D para la sonda: probe-holder.stl (ASCII).

Diseño de caja pura (sin booleanos), imprimible sin soportes:
- base que apoya en la barra inferior del yugo
- poste trasero
- pinza en U de 5,2 mm para el tubo de muestra (entra desde arriba)
- plataforma para el trimmer
- canal para el cable coaxial

Uso:  python3 holder.py
"""
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "probe-holder.stl")

# cajas (x0, y0, z0, x1, y1, z1) en mm
BOXES = [
    # base sobre la barra inferior del yugo
    (-30, -25, 0, 30, 5, 5),
    # poste trasero
    (-5, -20, 5, 5, -10, 78),
    # brazo: pinza en U (hueco de 5,2 mm para el tubo en x=0)
    (-7, -10, 78, -2.6, 5, 86),
    (2.6, -10, 78, 8, 5, 86),
    # bloque exterior y canal de cable (hueco 8-12 mm)
    (12, -10, 78, 17, 5, 86),
    # plataforma del trimmer
    (5, -20, 30, 15, -10, 32),
    # torreta para atar el cable
    (5, -6, 86, 7, -4, 92),
]

DIMENSIONS = {
    "altura total": 92,
    "anchura": 60,
    "profundidad": 30,
    "hueco del tubo": 5.2,
    "canal del coaxial": 4,
    "plataforma del trimmer": "10 x 10",
}


def box_facets(b):
    x0, y0, z0, x1, y1, z1 = b
    c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    lo = (x0, y0, z0)
    hi = (x1, y1, z1)
    facets = []
    for axis in range(3):
        for sign in (-1, 1):
            # cara perpendicular a `axis` en el extremo correspondiente
            coord = lo[axis] if sign < 0 else hi[axis]
            u, v = [a for a in range(3) if a != axis]
            quad = []
            for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                p = [0, 0, 0]
                p[axis] = coord
                p[u] = lo[u] if du == 0 else hi[u]
                p[v] = lo[v] if dv == 0 else hi[v]
                quad.append(tuple(p))
            # normal kelvin-stokes y orientacion hacia fuera
            a, b_, d = quad[0], quad[1], quad[2]
            e1 = [b_[i] - a[i] for i in range(3)]
            e2 = [d[i] - a[i] for i in range(3)]
            n = (e1[1] * e2[2] - e1[2] * e2[1],
                 e1[2] * e2[0] - e1[0] * e2[2],
                 e1[0] * e2[1] - e1[1] * e2[0])
            fc = tuple(sum(p[i] for p in quad) / 4 for i in range(3))
            outward = [fc[i] - c[i] for i in range(3)]
            if sum(n[i] * outward[i] for i in range(3)) < 0:
                quad = quad[::-1]
                n = tuple(-x for x in n)
            norm = sum(x * x for x in n) ** 0.5 or 1.0
            n = tuple(x / norm for x in n)
            facets.append((n, quad[0], quad[1], quad[2]))
            facets.append((n, quad[0], quad[2], quad[3]))
    return facets


def build_stl(path=OUT):
    facets = []
    for b in BOXES:
        facets.extend(box_facets(b))
    with open(path, "w") as f:
        f.write("solid probe_holder\n")
        for n, a, b, c in facets:
            f.write("  facet normal {} {} {}\n".format(*n))
            f.write("    outer loop\n")
            for v in (a, b, c):
                f.write("      vertex {} {} {}\n".format(*v))
            f.write("    endloop\n")
            f.write("  endfacet\n")
        f.write("endsolid probe_holder\n")
    return path, len(facets)


if __name__ == "__main__":
    path, n = build_stl()
    print("escrito:", path, "({} triangulos)".format(n))
    for k, v in DIMENSIONS.items():
        print("  {:22s} {}".format(k, v))
