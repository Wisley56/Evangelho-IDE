"""Gera o ícone da IDE Evangelho: um livro com uma cruz dourada na capa.

Desenha em 1024x1024 e reduz com filtro LANCZOS (antisserrilhado).
Requer Pillow apenas para gerar o ícone; a IDE só usa os arquivos prontos.

    py ide/assets/gerar_icone.py
"""

import os

from PIL import Image, ImageChops, ImageDraw, ImageFilter

PASTA = os.path.dirname(os.path.abspath(__file__))
T = 1024


def gradiente_vertical(tam, cor_topo, cor_base):
    w, h = tam
    img = Image.new("RGBA", tam)
    d = ImageDraw.Draw(img)
    for y in range(h):
        f = y / max(h - 1, 1)
        cor = tuple(int(a + (b - a) * f) for a, b in zip(cor_topo, cor_base)) + (255,)
        d.line([(0, y), (w, y)], fill=cor)
    return img


def mascara_ret(tam, caixa, raio):
    m = Image.new("L", tam, 0)
    ImageDraw.Draw(m).rounded_rectangle(caixa, raio, fill=255)
    return m


def colar_gradiente(base, caixa, raio, topo, fundo):
    grad = gradiente_vertical(base.size, topo, fundo)
    base.paste(grad, (0, 0), mascara_ret(base.size, caixa, raio))


def cruz(tam, cx, topo, largura, altura, braco, y_braco, raio):
    """Máscara (L) de uma cruz latina."""
    m = Image.new("L", tam, 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle((cx - largura // 2, topo, cx + largura // 2, topo + altura), raio, fill=255)
    if braco:
        d.rounded_rectangle((cx - braco // 2, y_braco, cx + braco // 2, y_braco + largura), raio, fill=255)
    return m


def desenhar():
    img = Image.new("RGBA", (T, T), (0, 0, 0, 0))

    # sombra projetada
    sombra = Image.new("L", (T, T), 0)
    ImageDraw.Draw(sombra).rounded_rectangle((190, 140, 900, 960), 60, fill=150)
    sombra = sombra.filter(ImageFilter.GaussianBlur(28))
    img.paste((10, 5, 15, 255), (0, 0), sombra)

    d = ImageDraw.Draw(img)
    # contracapa
    d.rounded_rectangle((176, 104, 876, 934), 46, fill=(46, 18, 44, 255))
    # bloco de páginas (aparece à direita e embaixo)
    d.rounded_rectangle((168, 96, 852, 906), 30, fill=(240, 228, 196, 255))
    for i in range(7):  # bordas das folhas
        x = 826 + i * 4
        d.line([(x, 130), (x, 880)], fill=(214, 196, 152, 255), width=2)
        y = 878 + i * 4
        d.line([(200, y), (830, y)], fill=(214, 196, 152, 255), width=2)

    # capa: couro bordô em gradiente
    capa = (140, 72, 824, 876)
    colar_gradiente(img, capa, 40, (124, 36, 72), (58, 18, 56))
    d = ImageDraw.Draw(img)

    # lombada (faixa à esquerda) com nervuras douradas
    lomb = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    ImageDraw.Draw(lomb).rectangle((140, 72, 232, 876), fill=(20, 5, 20, 110))
    # recorta a faixa pelos cantos arredondados da capa
    lomb.putalpha(ImageChops.multiply(lomb.getchannel("A"), mascara_ret((T, T), capa, 40)))
    img.alpha_composite(lomb)
    d = ImageDraw.Draw(img)
    d.line([(234, 80), (234, 868)], fill=(150, 70, 100, 255), width=4)
    for y in (170, 196, 752, 778):
        d.line([(152, y), (226, y)], fill=(214, 170, 72, 255), width=8)

    # molduras douradas
    d.rounded_rectangle((280, 128, 776, 820), 26, outline=(232, 195, 90, 255), width=10)
    d.rounded_rectangle((304, 152, 752, 796), 18, outline=(190, 145, 55, 255), width=4)
    for (x, y) in ((280, 128), (776, 128), (280, 820), (776, 820)):  # cantoneiras
        d.ellipse((x - 16, y - 16, x + 16, y + 16), fill=(240, 205, 105, 255))

    # cruz com brilho
    cx = (280 + 776) // 2
    m_cruz = cruz((T, T), cx, 236, 92, 476, 316, 372, 14)
    brilho = m_cruz.filter(ImageFilter.GaussianBlur(34)).point(lambda v: int(v * 0.85))
    img.paste((255, 214, 110, 255), (0, 0), brilho)
    img.paste(gradiente_vertical((T, T), (255, 232, 150), (196, 140, 40)), (0, 0), m_cruz)
    # realce lateral na cruz (volume)
    realce = cruz((T, T), cx - 22, 246, 22, 456, 0, 0, 8)
    img.paste((255, 246, 200, 255), (0, 0), realce.point(lambda v: int(v * 0.45)))

    # fita marcadora vermelha saindo por baixo
    d = ImageDraw.Draw(img)
    fx = 640
    d.polygon([(fx - 26, 880), (fx + 26, 880), (fx + 26, 1000), (fx, 972), (fx - 26, 1000)],
              fill=(196, 38, 52, 255))
    d.line([(fx + 10, 884), (fx + 10, 985)], fill=(230, 80, 90, 255), width=5)
    return img


def main():
    grande = desenhar()
    grande.resize((512, 512), Image.LANCZOS).save(os.path.join(PASTA, "icone.png"))
    grande.resize((256, 256), Image.LANCZOS).save(
        os.path.join(PASTA, "icone.ico"),
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("Ícones gerados em", PASTA)


if __name__ == "__main__":
    main()
