# Ruta destino: rpi-qnmr/probe/scene.py
"""Vista 3D del conjunto terminado: imán, sonda, soporte y placa.

Uso:  python3 scene.py     (requiere matplotlib)
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import holder  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "conjunto-3d.png")


def add_boxes(ax, boxes, color, alpha=1.0):
    tris = []
    for b in boxes:
        tris.extend((a, b_, c) for _n, a, b_, c in holder.box_facets(b))
    ax.add_collection3d(Poly3DCollection(tris, facecolor=color,
                                        edgecolor="#777", linewidths=0.2,
                                        alpha=alpha))


def add_cylinder(ax, axis, c0, c1, radius, center_uv, color, alpha=1.0,
                 n=40, caps=False):
    """Cilindro con eje en `axis` ('x', 'y' o 'z') desde c0 hasta c1."""
    t = np.linspace(0, 2 * np.pi, n)
    aa, bb = np.meshgrid(np.linspace(c0, c1, 2), t)
    uu = center_uv[0] + radius * np.cos(bb)
    vv = center_uv[1] + radius * np.sin(bb)
    if axis == "x":
        X, Y, Z = aa, uu, vv
    elif axis == "y":
        X, Y, Z = uu, aa, vv
    else:
        X, Y, Z = uu, vv, aa
    ax.plot_surface(X, Y, Z, color=color, alpha=alpha, linewidth=0, shade=True)
    if caps:
        rr = np.linspace(0, radius, 12)
        T, R = np.meshgrid(t, rr)
        for c in (c0, c1):
            U = center_uv[0] + R * np.cos(T)
            V = center_uv[1] + R * np.sin(T)
            if axis == "x":
                ax.plot_surface(np.full_like(U, c), U, V, color=color,
                                alpha=alpha, linewidth=0, shade=True)


def main():
    fig = plt.figure(figsize=(10, 9))
    ax = fig.add_subplot(111, projection="3d")

    # yugo de hierro (U en el plano x-z, estrecho en y para ver el interior)
    add_boxes(ax, [
        (-31, -10, -12, 31, 10, 0),      # barra inferior
        (-31, -10, 86, 31, 10, 98),      # barra superior
        (-31, -10, 0, -19, 10, 86),      # brazo izquierdo
        (19, -10, 0, 31, 10, 86),        # brazo derecho
    ], "#c9ccce")

    # imanes (discos con eje x)
    add_cylinder(ax, "x", -19, -9, 25, (0, 40), "#3d4450", caps=True)
    add_cylinder(ax, "x", 9, 19, 25, (0, 40), "#3d4450", caps=True)

    # tubo y muestra
    add_cylinder(ax, "z", 0, 90, 2.5, (0, 0), "#d6ecf7", alpha=0.55)
    add_cylinder(ax, "z", 8, 82, 1.8, (0, 0), "#a8d4ea", alpha=0.9)

    # bobina: 10 anillos de cobre alrededor del tubo
    t = np.linspace(0, 2 * np.pi, 60)
    for k in range(10):
        z = 35.5 + k
        ax.plot(3.5 * np.cos(t), 3.5 * np.sin(t), np.full_like(t, z),
                color="#c9772e", linewidth=2)

    # soporte impreso (STL del holder, sobre la barra inferior)
    add_boxes(ax, holder.BOXES, "#9aa0a6")

    # placa qnmr-probe apoyada en la mesa
    add_boxes(ax, [(50, -45, -12, 150, 25, -10.4)], "#1f6b42")
    ax.text(100, -10, -9.8, "qnmr-probe (PCB)", color="#ffffff", fontsize=8,
            ha="center")

    ax.set_xlim(-40, 155)
    ax.set_ylim(-50, 40)
    ax.set_zlim(-15, 100)
    ax.set_box_aspect((195, 90, 115))
    ax.view_init(elev=14, azim=-72)
    ax.set_axis_off()

    fig.text(0.02, 0.96, "Conjunto terminado: imán + sonda + soporte + placa",
             fontsize=13, weight="bold")
    fig.text(0.02, 0.03,
             "gris claro: yugo   ·   oscuro: imanes   ·   azul: tubo y muestra   "
             "·   naranja: bobina   ·   gris: soporte   ·   verde: placa",
             fontsize=9, color="#555")

    fig.tight_layout()
    fig.savefig(OUT, dpi=130, bbox_inches="tight")
    print("escrito:", OUT)


if __name__ == "__main__":
    main()
