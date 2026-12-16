"""
Uygulama ikonunu üretir: assets/icon.png ve assets/icon.ico

Tasarım: indigo → turkuaz geçişli yuvarlak kare zemin, üzerinde bacaklı
beyaz bir entegre (IC) ve ortasında sarı bir şimşek.

Çalıştırma: python tools/ikon_olustur.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

KOK = Path(__file__).resolve().parent.parent
S = 1024  # çalışma çözünürlüğü (sonra küçültülür)


def gecis(boyut, renk1, renk2):
    """Sol üstten sağ alta doğrusal renk geçişi."""
    # 2x2 köşe değerleri çift doğrusal büyütülünce (x+y)/2 çapraz geçişi verir
    kose = Image.new("L", (2, 2))
    kose.putdata([0, 128, 128, 255])
    capraz = kose.resize(boyut, Image.BILINEAR, box=(0.5, 0.5, 1.5, 1.5))
    a = Image.new("RGB", boyut, renk1)
    b = Image.new("RGB", boyut, renk2)
    return Image.composite(b, a, capraz)


def ciz() -> Image.Image:
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    # Zemin: yuvarlak kare + geçiş
    maske = Image.new("L", (S, S), 0)
    m = 40
    ImageDraw.Draw(maske).rounded_rectangle((m, m, S - m, S - m), radius=220, fill=255)
    zemin = gecis((S, S), (99, 102, 241), (20, 184, 166))  # indigo → turkuaz
    img.paste(zemin, (0, 0), maske)

    # Hafif parlama (üst yarı)
    parla = Image.new("L", (S, S), 0)
    ImageDraw.Draw(parla).ellipse((-200, -620, S + 200, 470), fill=40)
    parla = parla.filter(ImageFilter.GaussianBlur(30))
    beyaz = Image.new("RGBA", (S, S), (255, 255, 255, 255))
    img = Image.composite(beyaz, img, Image.composite(parla, Image.new("L", (S, S), 0), maske))

    d = ImageDraw.Draw(img)

    # Gölge
    golge = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(golge)
    gd.rounded_rectangle((300, 300, 724, 744), radius=70, fill=(15, 23, 42, 110))
    golge = golge.filter(ImageFilter.GaussianBlur(26))
    img.alpha_composite(golge)
    d = ImageDraw.Draw(img)

    # Entegre bacakları (sol ve sağ)
    beyaz_r = (255, 255, 255, 255)
    for i in range(4):
        y = 345 + i * 100
        d.rounded_rectangle((205, y, 310, y + 46), radius=14, fill=beyaz_r)
        d.rounded_rectangle((714, y, 819, y + 46), radius=14, fill=beyaz_r)

    # Entegre gövdesi
    d.rounded_rectangle((280, 270, 744, 754), radius=70, fill=beyaz_r)
    # Pin-1 noktası
    d.ellipse((330, 320, 380, 370), fill=(199, 210, 254, 255))

    # Şimşek
    simsek = [(560, 330), (400, 540), (505, 540), (455, 700), (630, 470), (522, 470), (585, 330)]
    d.polygon(simsek, fill=(250, 204, 21, 255))
    # Şimşeğe ince koyu kontur (küçük boyutlarda okunurluk için)
    d.line(simsek + [simsek[0]], fill=(202, 138, 4, 255), width=10, joint="curve")

    return img


def main():
    assets = KOK / "assets"
    assets.mkdir(exist_ok=True)
    img = ciz()
    img.resize((512, 512), Image.LANCZOS).save(assets / "icon.png")
    boyutlar = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    img.resize((256, 256), Image.LANCZOS).save(assets / "icon.ico", sizes=boyutlar)
    print("İkon üretildi:", assets / "icon.ico")


if __name__ == "__main__":
    main()
