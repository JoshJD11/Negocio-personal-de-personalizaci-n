#!/usr/bin/env python3
"""Prepara una imagen para sublimar una taza MUG0201 (plantilla Printglobe / Canva).

Hace todo en un paso:
  1. Escala la imagen al tamano exacto de la plantilla.
  2. (Modo "completa") Corta los 4 huecos del asa, en BLANCO PURO.
  3. La invierte en modo espejo (la sublimacion se imprime al reves).
  4. Guarda un PNG a 300 DPI y un PDF en hoja horizontal (A4 por defecto, o Carta) con
     la imagen centrada a TAMANO REAL. Imprime el PDF al 100 % (no "ajustar a la pagina").

Uso:
    python preparar_taza.py mi_diseno.png                       # vuelta completa (por defecto)
    python preparar_taza.py mi_diseno.png --modo sin-asa        # sin vuelta completa, sin huecos
    python preparar_taza.py mi_diseno.png salida.png --papel carta
    python preparar_taza.py mi_diseno.png --sin-espejo --guia

Modos:
    completa   (por defecto) 10.312 x 3.875 in = 261.92 x 98.43 mm = 3094 x 1162 px a
               300 DPI, con los 4 medios circulos del asa.
    sin-asa    8.444 x 2.997 in = 214.48 x 76.12 mm = 2533 x 899 px a 300 DPI, sin huecos
               (la caja "no full wrap" de la plantilla).

Opciones:
    --ajuste      cubrir (escala y recorta, por defecto), estirar o contener
    --papel       a4 (por defecto) o carta: hoja del PDF, siempre horizontal
    --dpi         resolucion de salida (300 por defecto)
    --sin-pdf     no genera el PDF
    --sin-espejo  no invierte la imagen
    --guia        ademas guarda una vista previa (aparte) con el contorno rojo de los huecos
    --ancho-mm / --alto-mm / --asa-radio / --asa-sup / --asa-sep   medidas propias (mm)

MEDIDAS DE LA PLANTILLA (modo completa), tomadas de la plantilla de Canva
"Mug Full Wrap template" (archivo de 10.312 x 3.875 in, 990 x 372 px a 96 px/in) y
leidas del diseno, no estimadas:
    radio de cada medio circulo ........ 47.3 px = 0.4927 in = 12.51 mm
    centro del hueco de ARRIBA ......... 84.06 px  = 22.24 mm del borde superior
    centro del hueco de ABAJO .......... 296.89 px = 19.87 mm del borde inferior
    distancia entre ambos centros ...... 212.83 px = 56.31 mm
    centros sobre el borde izquierdo y derecho de la imagen (x = 0 y x = ancho).
La plantilla es ASIMETRICA a proposito: el hueco de arriba queda ~2.4 mm mas lejos del
borde que el de abajo. El area de los huecos queda en blanco (sin tinta). Los bordes del
archivo de impresion no llevan lineas de ningun color; el contorno rojo solo existe en el
archivo --guia.

Requiere: pip install pillow
"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

PX_IN = 96.0          # pixeles por pulgada de la plantilla de Canva
MM_IN = 25.4
SS = 4                # supermuestreo para que el borde de los huecos quede suave


def px_mm(px):
    return px / PX_IN * MM_IN


# Todas las medidas de la plantilla nacen en pixeles de Canva y se convierten a mm.
MODOS = {
    "completa": {
        "mm": (10.312 * MM_IN, 3.875 * MM_IN),   # 10.312 x 3.875 in (tamano del archivo en Canva)
        "radio": px_mm(47.3),                    # 12.51 mm
        "sup": px_mm(84.06),                     # 22.24 mm
        "sep": px_mm(296.89 - 84.06),            # 56.31 mm
        "huecos": True,
    },
    "sin-asa": {
        "mm": (8.444 * MM_IN, 2.997 * MM_IN),    # 214.48 x 76.12 mm
        "huecos": False,
    },
}


def escalar(img, tam, modo):
    W, H = tam
    if modo == "estirar":
        return img.resize((W, H), Image.LANCZOS)
    if modo == "contener":
        copia = ImageOps.contain(img, (W, H), Image.LANCZOS)
        fondo = Image.new("RGB", (W, H), (255, 255, 255))
        fondo.paste(copia, ((W - copia.width) // 2, (H - copia.height) // 2))
        return fondo
    return ImageOps.fit(img, (W, H), Image.LANCZOS, centering=(0.5, 0.5))  # cubrir


def centros_asa(H, mm_h, sup_mm, sep_mm):
    """Posicion vertical (px) del centro de cada union del asa."""
    k = H / mm_h
    return [sup_mm * k, (sup_mm + sep_mm) * k]


def mascara_hueco(W, H, mm_w, mm_h, radio_mm, sup_mm, sep_mm):
    """Mascara L: 255 = hay diseno, 0 = hueco. 4 medios circulos (2 por lado)."""
    r = radio_mm * (W / mm_w)
    m = Image.new("L", (W * SS, H * SS), 255)
    d = ImageDraw.Draw(m)
    for cx in (0, W):  # bordes izquierdo y derecho
        for cy in centros_asa(H, mm_h, sup_mm, sep_mm):
            d.ellipse([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS], fill=0)
    return m.resize((W, H), Image.LANCZOS)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("entrada")
    p.add_argument("salida", nargs="?")
    p.add_argument("--modo", choices=list(MODOS), default="completa")
    p.add_argument("--ancho-mm", type=float)
    p.add_argument("--alto-mm", type=float)
    p.add_argument("--dpi", type=int, default=300)
    p.add_argument("--asa-radio", type=float)
    p.add_argument("--asa-sup", type=float)
    p.add_argument("--asa-sep", type=float)
    p.add_argument("--ajuste", choices=["cubrir", "estirar", "contener"], default="cubrir")
    p.add_argument("--papel", choices=["a4", "carta"], default="a4")
    p.add_argument("--sin-pdf", action="store_true")
    p.add_argument("--sin-espejo", action="store_true")
    p.add_argument("--guia", action="store_true")
    a = p.parse_args()

    cfg = MODOS[a.modo]
    mm_w, mm_h = a.ancho_mm or cfg["mm"][0], a.alto_mm or cfg["mm"][1]
    huecos = cfg["huecos"]
    if huecos:
        radio = a.asa_radio if a.asa_radio is not None else cfg["radio"]
        sup = a.asa_sup if a.asa_sup is not None else cfg["sup"]
        sep = a.asa_sep if a.asa_sep is not None else cfg["sep"]
        inf = mm_h - sup - sep  # centro del hueco de abajo al borde inferior
    W = round(mm_w / MM_IN * a.dpi)
    H = round(mm_h / MM_IN * a.dpi)

    entrada = Path(a.entrada)
    img = Image.open(entrada)
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        fondo = Image.new("RGBA", img.size, (255, 255, 255, 255))  # transparente -> blanco
        img = Image.alpha_composite(fondo, img)
    img = img.convert("RGB")

    img = escalar(img, (W, H), a.ajuste)

    if huecos:
        m = mascara_hueco(W, H, mm_w, mm_h, radio, sup, sep)
        blanco = Image.new("RGB", (W, H), (255, 255, 255))
        out = Image.composite(img, blanco, m)
    else:
        out = img

    if not a.sin_espejo:
        out = ImageOps.mirror(out)

    sufijo = "_TAZA_listo" if huecos else "_TAZA_sin_asa_listo"
    salida = Path(a.salida) if a.salida else entrada.with_name(entrada.stem + sufijo + ".png")
    out.save(salida, dpi=(a.dpi, a.dpi))
    print(f"Listo: {salida}  ({W}x{H} px, {mm_w:.2f}x{mm_h:.2f} mm, {a.dpi} DPI, "
          f"{'sin espejo' if a.sin_espejo else 'espejo'}, modo {a.modo})")
    if huecos:
        print(f"Huecos del asa: radio {radio:.2f} mm, centro superior a {sup:.2f} mm del borde de arriba, "
              f"centro inferior a {inf:.2f} mm del borde de abajo, {sep:.2f} mm entre centros")
    else:
        print("Sin huecos del asa (modo sin-asa).")

    if not a.sin_pdf:
        pw_mm, ph_mm = (279.4, 215.9) if a.papel == "carta" else (297.0, 210.0)  # horizontal
        PW, PH = round(pw_mm / MM_IN * a.dpi), round(ph_mm / MM_IN * a.dpi)
        if W > PW or H > PH:
            print(f"AVISO: la imagen ({W}x{H}px) no cabe en la hoja {a.papel} horizontal; no se genero el PDF.")
        else:
            hoja = Image.new("RGB", (PW, PH), (255, 255, 255))
            hoja.paste(out, ((PW - W) // 2, (PH - H) // 2))
            pdf = salida.with_suffix(".pdf")
            hoja.save(pdf, "PDF", resolution=float(a.dpi))
            print(f"PDF: {pdf}  (hoja {a.papel} horizontal, imagen a tamano real "
                  f"{mm_w:.2f}x{mm_h:.2f} mm; imprimelo al 100 %)")

    if a.guia and huecos:
        g = out.copy()
        if not a.sin_espejo:
            g = ImageOps.mirror(g)  # vista previa en orientacion normal
        d = ImageDraw.Draw(g)
        rpx = radio * (W / mm_w)
        for cx in (0, W):
            for cy in centros_asa(H, mm_h, sup, sep):
                d.ellipse([cx - rpx, cy - rpx, cx + rpx, cy + rpx], outline=(255, 0, 0), width=4)
        gp = salida.with_name(salida.stem + "_guia.png")
        g.save(gp)
        print(f"Guia (solo para revisar, NO imprimir): {gp}")


if __name__ == "__main__":
    main()
