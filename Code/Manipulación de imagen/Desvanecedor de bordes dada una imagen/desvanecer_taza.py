#!/usr/bin/env python3
"""Desvanece los bordes de un diseno para tazas magicas / sublimacion.

Uso:
    python desvanecer_taza.py diseno.png
    python desvanecer_taza.py diseno.png salida.png --lados todos --ancho 12 --alto 15
    python desvanecer_taza.py diseno.png --lados arriba-abajo --alto 20 --fondo transparente

Opciones:
    --lados   que bordes se desvanecen:
              ambos (izquierda y derecha, por defecto), izquierda, derecha,
              arriba, abajo, arriba-abajo, todos (los cuatro lados)
    --ancho   % del ANCHO que se desvanece en cada lado horizontal (por defecto 15)
    --alto    % del ALTO que se desvanece en cada lado vertical (por defecto = --ancho)
    --fondo   blanco (recomendado para sublimacion: blanco = sin tinta) o transparente
    --curva   suave (smoothstep, mas natural) o lineal

Si se desvanecen varios lados, las esquinas se desvanecen en los dos sentidos.

Requiere: pip install pillow numpy
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

LADOS = {
    "ambos": {"izquierda", "derecha"},
    "izquierda": {"izquierda"},
    "derecha": {"derecha"},
    "arriba": {"arriba"},
    "abajo": {"abajo"},
    "arriba-abajo": {"arriba", "abajo"},
    "todos": {"izquierda", "derecha", "arriba", "abajo"},
}


def rampa(n, curva):
    r = np.linspace(0.0, 1.0, n)
    return r * r * (3 - 2 * r) if curva == "suave" else r


def construir_mascara_1d(largo, porcentaje, inicio, fin, curva):
    """Vector 1D (0 a 1): opacidad por columna/fila. inicio/fin = desvanecer ese extremo."""
    n = max(1, int(largo * porcentaje / 100))
    r = rampa(n, curva)
    m = np.ones(largo, dtype=np.float32)
    if inicio:
        m[:n] = np.minimum(m[:n], r)
    if fin:
        m[-n:] = np.minimum(m[-n:], r[::-1])
    return m


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("entrada")
    p.add_argument("salida", nargs="?")
    p.add_argument("--lados", choices=list(LADOS), default="ambos")
    p.add_argument("--ancho", type=float, default=15, help="%% del ancho que se desvanece por lado horizontal")
    p.add_argument("--alto", type=float, default=None, help="%% del alto que se desvanece por lado vertical (por defecto = --ancho)")
    p.add_argument("--fondo", choices=["blanco", "transparente"], default="blanco")
    p.add_argument("--curva", choices=["suave", "lineal"], default="suave")
    a = p.parse_args()
    alto_pct = a.alto if a.alto is not None else a.ancho

    entrada = Path(a.entrada)
    salida = Path(a.salida) if a.salida else entrada.with_name(entrada.stem + "_difuminado.png")

    img = Image.open(entrada).convert("RGBA")
    arr = np.asarray(img, dtype=np.float32)
    h, w = arr.shape[:2]

    L = LADOS[a.lados]
    mx = construir_mascara_1d(w, a.ancho, "izquierda" in L, "derecha" in L, a.curva)[None, :]
    my = construir_mascara_1d(h, alto_pct, "arriba" in L, "abajo" in L, a.curva)[:, None]
    m = my * mx  # (h, w); las esquinas se desvanecen en ambos sentidos
    alfa = arr[:, :, 3] / 255.0 * m  # respeta la transparencia original

    if a.fondo == "transparente":
        arr[:, :, 3] = alfa * 255
        resultado = Image.fromarray(arr.astype(np.uint8), "RGBA")
    else:
        rgb = arr[:, :, :3] * alfa[:, :, None] + 255.0 * (1 - alfa[:, :, None])
        resultado = Image.fromarray(rgb.astype(np.uint8), "RGB")

    resultado.save(salida, dpi=(300, 300))
    print(f"Listo: {salida}  (lados: {a.lados}, ancho {a.ancho}%, alto {alto_pct}%)")


if __name__ == "__main__":
    main()
