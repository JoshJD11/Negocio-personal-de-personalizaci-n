#!/usr/bin/env python3
"""Prepara una imagen para sublimar una taza de 15 oz con vuelta completa (huecos del asa).

Script APARTE del de 11 oz (preparar_taza.py). Hace todo en un paso:
  1. Escala la imagen al tamano exacto de la plantilla de 15 oz.
  2. Corta los 4 huecos del asa (medios circulos), en BLANCO PURO.
  3. La invierte en modo espejo (la sublimacion se imprime al reves).
  4. Guarda un PNG a 300 DPI y un PDF en hoja horizontal (A4 por defecto, o Carta) con
     la imagen centrada a TAMANO REAL. Imprime el PDF al 100 % (no "ajustar a la pagina").

Uso:
    python preparar_taza_15oz.py mi_diseno.png
    python preparar_taza_15oz.py mi_diseno.png --modo sin-asa      # sin vuelta completa, sin huecos
    python preparar_taza_15oz.py mi_diseno.png salida.png --papel carta
    python preparar_taza_15oz.py mi_diseno.png --sin-espejo --guia

MEDIDAS (plantilla oficial de 15 oz, tira superior del PNG "mug_templates_under_handle",
300 DPI; medidas tomadas sobre los pixeles del archivo, no estimadas):
    tamano de la vuelta completa ....... 10.75 x 4.25 in = 273.05 x 107.95 mm = 3225 x 1275 px
    radio de cada medio circulo ........ 0.5 in = 12.70 mm
    centro del hueco de ARRIBA ......... 0.879 in = 22.33 mm del borde superior
    centro del hueco de ABAJO .......... 0.786 in = 19.97 mm del borde inferior
    distancia entre ambos centros ...... 2.584 in = 65.63 mm
    centros sobre el borde izquierdo y derecho de la imagen (x = 0 y x = ancho).
Como en la de 11 oz, la plantilla es ASIMETRICA: el hueco de arriba queda ~2.4 mm mas lejos
del borde que el de abajo. Los huecos quedan en blanco (sin tinta). El archivo de impresion
no lleva lineas de color; el contorno rojo solo existe en el archivo --guia.

MODO sin-asa (prensa de calor normal, sin horno): 8.5 x 4 in = 215.9 x 101.6 mm = 2550 x 1200 px,
sin huecos, centrado. Deja 1.125 in a cada lado del asa respecto a la vuelta completa de 10.75 in.
OJO: esa medida es la mas repetida por vendedores, NO sale de una plantilla oficial; si tu
proveedor da otra, usa --ancho-mm y --alto-mm.

Opciones: --ajuste (cubrir/estirar/contener), --papel (a4/carta), --dpi, --sin-pdf,
--sin-espejo, --guia, --ancho-mm / --alto-mm / --asa-radio / --asa-sup / --asa-sep.

Requiere: pip install pillow
"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

PX_IN = 96.0          # pixeles por pulgada de Canva
MM_IN = 25.4
SS = 4                # supermuestreo para que el borde de los huecos quede suave


def px_mm(px, ppi=PX_IN):
    return px / ppi * MM_IN


# Medidas medidas sobre la plantilla (300 px por pulgada) y convertidas a mm.
MODOS = {
    "completa": {
        "mm": (10.75 * MM_IN, 4.25 * MM_IN),     # 10.75 x 4.25 in
        "radio": 0.5 * MM_IN,                    # 12.70 mm
        "sup": px_mm(263.8, 300.0),              # 22.33 mm
        "sep": px_mm(1039.1 - 263.8, 300.0),     # 65.63 mm
        "huecos": True,
    },
    "sin-asa": {
        # ATENCION: medida recomendada por vendedores (no de una plantilla oficial).
        "mm": (8.5 * MM_IN, 4.0 * MM_IN),        # 8.5 x 4 in = 215.9 x 101.6 mm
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
    return m.resize((W, H), Image.BOX)  # BOX: promedio exacto, sin halos en el borde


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

    sufijo = "_TAZA15_listo" if huecos else "_TAZA15_sin_asa_listo"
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
