"""Fogli di confronto fra le prove: .venv/Scripts/python.exe src/confronto.py

bozze/confronto-stili.jpg      le stesse cinque inquadrature nello stile di oggi, vicino a Flow e pittorico
bozze/confronto-leonardo.jpg   le stesse inquadrature con il Leonardo di oggi e con quello di cinque anni
"""
from PIL import Image, ImageDraw, ImageFont

import tavole as tv
from storyboard_pdf import ROOT, file_immagine

L, H, M, T = 1100, 461, 14, 70


def oggi(n):
    return file_immagine(next(t for t in tv.TAVOLE if t["n"] == n))


def foglio(uscita, colonne, righe):
    im = Image.new("RGB", (len(colonne) * (L + M) + M, T + len(righe) * (H + M)), "#fbf8f2")
    d, font = ImageDraw.Draw(im), ImageFont.truetype("segoeuib.ttf", 36)
    for i, (titolo, dove) in enumerate(colonne):
        x = M + i * (L + M)
        d.text((x + L / 2, T / 2), titolo, "#3a2f28", font, "mm")
        for j, n in enumerate(righe):
            im.paste(Image.open(dove(n)).convert("RGB").resize((L, H), Image.LANCZOS), (x, T + j * (H + M)))
    im.save(f"{ROOT}/bozze/{uscita}", quality=90)
    print(uscita, im.size)


if __name__ == "__main__":
    prova = lambda k: lambda n: f"{ROOT}/bozze/prove/{k}/{n}.jpg"
    foglio("confronto-stili.jpg", [("Oggi", oggi), ("Vicino a Flow", prova("flow")), ("Pittorico", prova("pittorico"))], ("1C", "4B", "5D", "6B", "7C"))
    foglio("confronto-leonardo.jpg", [("Oggi", oggi), ("Cinque anni", prova("cinque-anni"))], ("4B", "5D", "6B", "7C"))
