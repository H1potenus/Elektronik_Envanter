"""Ana pencere: kenar menüsü, sayfa geçişleri, kısayollar, CSV ve yedek işlemleri."""
from __future__ import annotations

import os
import sys
from datetime import datetime
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image

from . import UYGULAMA_ADI, VERSIYON
from .bilesenler import TABLOLAR, Bildirim, buton, etiket
from .sayfalar import (EnvanterSayfasi, GenelBakisSayfasi, IstekSayfasi, KategorilerSayfasi,
                       ProjelerSayfasi)
from .tema import R, F, koyu_mu, ttk_stili
from .veritabani import Veritabani
from .yollar import ayar_yaz, ayarlar_oku, db_yolu, kaynak

ctk.set_default_color_theme("blue")

MENU = [
    ("genel", "◧   Genel Bakış", GenelBakisSayfasi),
    ("envanter", "☰   Envanter", EnvanterSayfasi),
    ("projeler", "◈   Projeler & BOM", ProjelerSayfasi),
    ("istek", "✚   İstek Listesi", IstekSayfasi),
    ("kategoriler", "▤   Kategoriler", KategorilerSayfasi),
]


class Uygulama(ctk.CTk):
    def __init__(self, db: Veritabani | None = None):
        tema = ayarlar_oku().get("tema", "System")
        ctk.set_appearance_mode(tema if tema in ("Light", "Dark", "System") else "System")
        super().__init__()
        self.withdraw()
        self.title(f"{UYGULAMA_ADI}")
        self.configure(fg_color=R["zemin"])
        self.minsize(1000, 620)
        # ctk geometriyi ekran ölçeğiyle çarptığı için ekran boyutunu ölçeğe böl
        olcek = ctk.ScalingTracker.get_window_scaling(self)
        sx = int(self.winfo_screenwidth() / olcek)
        sy = int(self.winfo_screenheight() / olcek)
        g, y = min(1360, sx - 40), min(840, sy - 90)
        self.geometry(f"{g}x{y}+{(sx - g) // 2}+{max(0, (sy - y) // 2 - 20)}")
        if g < 1200 or y < 720:
            self.after(10, lambda: self.state("zoomed"))

        ikon = kaynak("assets/icon.ico")
        self.ikon_yolu = str(ikon) if ikon.exists() else None
        if self.ikon_yolu:
            try:
                self.iconbitmap(self.ikon_yolu)
            except Exception:
                pass

        ttk_stili(self)
        self.db = db or Veritabani(db_yolu())
        try:
            self.db.gunluk_yedek()
        except Exception:
            pass

        self._kenar_cubugu()
        self.icerik = ctk.CTkFrame(self, fg_color=R["zemin"], corner_radius=0)
        self.icerik.pack(side="left", fill="both", expand=True)
        self.bildirim = Bildirim(self)

        self.sayfalar = {a: sinif(self.icerik, self) for a, _, sinif in MENU}
        self.aktif = None
        self.git("genel")

        self.bind_all("<Control-f>", lambda e: self._ara())
        self.bind_all("<Control-F>", lambda e: self._ara())
        self.bind_all("<Control-n>", lambda e: self.git("envanter", yeni=True))
        self.bind_all("<Control-s>", lambda e: self._kaydet_kisayol())
        for i, (a, *_r) in enumerate(MENU, start=1):
            self.bind_all(f"<Control-Key-{i}>", lambda e, a=a: self.git(a))
        self.protocol("WM_DELETE_WINDOW", self.kapat)
        self.after(0, self.deiconify)

    # ── Kenar çubuğu ──────────────────────────────────────────────
    def _kenar_cubugu(self):
        kenar = ctk.CTkFrame(self, fg_color=R["yuzey"], width=250, corner_radius=0)
        kenar.pack(side="left", fill="y")
        kenar.pack_propagate(False)
        ctk.CTkFrame(self, fg_color=R["kenar"], width=1, corner_radius=0).pack(side="left",
                                                                                fill="y")

        logo = ctk.CTkFrame(kenar, fg_color="transparent")
        logo.pack(fill="x", padx=20, pady=(24, 22))
        png = kaynak("assets/icon.png")
        if png.exists():
            resim = ctk.CTkImage(Image.open(png), size=(42, 42))
            ctk.CTkLabel(logo, image=resim, text="").pack(side="left")
        yazi = ctk.CTkFrame(logo, fg_color="transparent")
        yazi.pack(side="left", padx=12)
        etiket(yazi, "Elektronik", 16, True).pack(anchor="w")
        etiket(yazi, "Envanter", 16, True, renk=R["ana"]).pack(anchor="w")

        etiket(kenar, "MENÜ", 10, True, renk=R["cok_soluk"]).pack(anchor="w", padx=26,
                                                                   pady=(0, 6))
        self.menu_btn = {}
        for anahtar, metin, _ in MENU:
            b = ctk.CTkButton(kenar, text=metin, anchor="w", height=44, corner_radius=10,
                              font=F(13), fg_color="transparent", hover_color=R["yuzey2"],
                              text_color=R["soluk"], command=lambda a=anahtar: self.git(a))
            b.pack(fill="x", padx=14, pady=2)
            self.menu_btn[anahtar] = b

        alt = ctk.CTkFrame(kenar, fg_color="transparent")
        alt.pack(side="bottom", fill="x", padx=14, pady=16)
        self.tema_var = ctk.StringVar(value="koyu" if koyu_mu() else "acik")
        ctk.CTkSwitch(alt, text="☾   Koyu tema", variable=self.tema_var, onvalue="koyu",
                      offvalue="acik", command=self.tema_degistir, font=F(12),
                      text_color=R["soluk"], progress_color=R["ana"],
                      button_color=("#FFFFFF", "#E7EAF3"), fg_color=R["kenar"]).pack(
            anchor="w", padx=14, pady=(0, 14))
        etiket(alt, "VERİ", 10, True, renk=R["cok_soluk"]).pack(anchor="w", padx=12, pady=(0, 6))
        for metin, fn in [("⇩   CSV olarak dışa aktar", lambda: self.csv_aktar()),
                          ("⇧   CSV'den içe aktar", self.csv_ice),
                          ("⛁   Yedek dosyası kaydet", self.yedek_kaydet),
                          ("▸   Veri klasörünü aç", self.klasor_ac)]:
            buton(alt, metin, fn, tur="seffaf", anchor="w", height=34, font=F(12)).pack(fill="x")
        etiket(alt, f"v{VERSIYON}   ·   Ctrl+F ara   ·   Ctrl+N yeni", 10,
               renk=R["cok_soluk"]).pack(anchor="w", padx=12, pady=(12, 0))

    # ── Gezinme ───────────────────────────────────────────────────
    def git(self, anahtar, **kw):
        if self.aktif != anahtar:
            if self.aktif:
                self.sayfalar[self.aktif].pack_forget()
            for a, b in self.menu_btn.items():
                secili = a == anahtar
                b.configure(fg_color=R["ana_acik"] if secili else "transparent",
                            text_color=R["ana"] if secili else R["soluk"],
                            font=F(13, secili), hover_color=R["ana_acik"] if secili else
                            R["yuzey2"])
            self.aktif = anahtar
            self.sayfalar[anahtar].pack(fill="both", expand=True)
        self.sayfalar[anahtar].goster(**kw)

    def tema_degistir(self):
        mod = "Dark" if self.tema_var.get() == "koyu" else "Light"
        ctk.set_appearance_mode(mod)
        ttk_stili(self)
        for t in list(TABLOLAR):
            t.tema_uygula()
        ayar_yaz("tema", mod)

    def veri_degisti(self, haric=None):
        """Bir sayfada veri değişince diğer sayfalar bir sonraki açılışta yenilenir."""
        for s in self.sayfalar.values():
            if s is not haric:
                s.kirli = True

    def _ara(self):
        self.git("envanter")
        self.sayfalar["envanter"].odaklan_arama()
        return "break"

    def _kaydet_kisayol(self):
        if self.aktif == "envanter":
            self.sayfalar["envanter"].kaydet()
        return "break"

    # ── Veri işlemleri ────────────────────────────────────────────
    def csv_aktar(self, satirlar=None):
        dosya = filedialog.asksaveasfilename(
            parent=self, title="CSV olarak kaydet", defaultextension=".csv",
            filetypes=[("CSV dosyası", "*.csv")],
            initialfile=f"envanter_{datetime.now():%Y-%m-%d}.csv")
        if dosya:
            n = self.db.csv_aktar(dosya, satirlar)
            self.bildirim.goster(f"{n} komponent dışa aktarıldı", "basari")

    def csv_ice(self):
        dosya = filedialog.askopenfilename(parent=self, title="CSV dosyası seç",
                                           filetypes=[("CSV dosyası", "*.csv"), ("Tümü", "*.*")])
        if not dosya:
            return
        try:
            eklenen, atlanan = self.db.csv_ice_aktar(dosya)
        except Exception as e:
            messagebox.showerror("İçe aktarılamadı", str(e), parent=self)
            return
        self.veri_degisti()
        self.sayfalar[self.aktif].goster()
        self.bildirim.goster(f"{eklenen} komponent eklendi"
                             + (f", {atlanan} zaten vardı" if atlanan else ""), "basari")

    def yedek_kaydet(self):
        dosya = filedialog.asksaveasfilename(
            parent=self, title="Yedeği kaydet", defaultextension=".db",
            filetypes=[("Veritabanı", "*.db")],
            initialfile=f"envanter_yedek_{datetime.now():%Y-%m-%d}.db")
        if dosya:
            self.db.yedegi_kopyala(dosya)
            self.bildirim.goster("Yedek kaydedildi", "basari")

    def klasor_ac(self):
        klasor = str(self.db.yol.parent)
        if sys.platform == "win32":
            os.startfile(klasor)
        else:
            self.bildirim.goster(klasor)

    def kapat(self):
        try:
            self.db.kapat()
        finally:
            self.destroy()


def calistir():
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "ElektronikEnvanter.App.2")
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            pass
    Uygulama().mainloop()
