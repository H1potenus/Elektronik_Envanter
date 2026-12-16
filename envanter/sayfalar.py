"""Uygulama sayfaları: Genel Bakış, Envanter, Projeler, İstek Listesi, Kategoriler."""
from __future__ import annotations

import re
from tkinter import messagebox

import customtkinter as ctk

from .bilesenler import (Tablo, KomponentSecici, MetinSor, alan_etiketi, buton, etiket,
                         giris, kart, kombo, secim)
from .tema import R, F, KUTU_RENKLERI
from .veritabani import ara_anahtari


def sayfa_basligi(parent, baslik, alt=""):
    ust = ctk.CTkFrame(parent, fg_color="transparent")
    ust.pack(fill="x", padx=28, pady=(24, 14))
    sol = ctk.CTkFrame(ust, fg_color="transparent")
    sol.pack(side="left")
    etiket(sol, baslik, 24, True).pack(anchor="w")
    alt_lbl = etiket(sol, alt, 12, renk=R["soluk"])
    alt_lbl.pack(anchor="w")
    sag = ctk.CTkFrame(ust, fg_color="transparent")
    sag.pack(side="right")
    return sag, alt_lbl


def kutu_rengi(konum: str):
    m = re.search(r"\d+", konum or "")
    i = (int(m.group()) - 1) if m else len(konum or "")
    return KUTU_RENKLERI[i % len(KUTU_RENKLERI)]


def bin_ayir(n: int) -> str:
    return f"{n:,}".replace(",", ".")


class Sayfa(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color=R["zemin"], corner_radius=0)
        self.app = app
        self.db = app.db
        self.kirli = True

    def goster(self, **kw):
        if self.kirli:
            self.yenile()
            self.kirli = False

    def yenile(self):
        pass


# ══════════════════════════════════════════════════════════════════
# Genel Bakış — istatistikler ve kutular
# ══════════════════════════════════════════════════════════════════
class GenelBakisSayfasi(Sayfa):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        sag, _ = sayfa_basligi(self, "Genel Bakış", "Kutularındaki her şey tek bakışta")
        buton(sag, "＋  Yeni Komponent", lambda: app.git("envanter", yeni=True)).pack(side="right")

        self.istatistik = ctk.CTkFrame(self, fg_color="transparent")
        self.istatistik.pack(fill="x", padx=28)
        self.kartlar = {}
        for i, (anahtar, ad, renk) in enumerate([
            ("cesit", "Komponent çeşidi", R["ana"]),
            ("adet", "Toplam adet", R["turkuaz"]),
            ("kutu", "Kutu", "#F59E0B"),
            ("bitti", "Stokta yok", R["kirmizi"]),
            ("proje", "Aktif proje", "#EC4899"),
        ]):
            k = kart(self.istatistik)
            k.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 12, 0))
            self.istatistik.columnconfigure(i, weight=1, uniform="ist")
            ctk.CTkFrame(k, fg_color=renk, width=6, height=46, corner_radius=3).pack(
                side="left", padx=(16, 0), pady=18)
            ic = ctk.CTkFrame(k, fg_color="transparent")
            ic.pack(side="left", padx=14, pady=14)
            deger = etiket(ic, "0", 26, True)
            deger.pack(anchor="w")
            etiket(ic, ad, 11, renk=R["soluk"]).pack(anchor="w")
            self.kartlar[anahtar] = deger
            if anahtar == "bitti":
                for w in (k, ic, deger):
                    w.bind("<Button-1>", lambda e: app.git("envanter", stok="Bitti"))
                    w.configure(cursor="hand2")

        baslik = ctk.CTkFrame(self, fg_color="transparent")
        baslik.pack(fill="x", padx=28, pady=(26, 8))
        etiket(baslik, "Kutular", 17, True).pack(side="left")
        etiket(baslik, "Bir kutuya tıkla, içindekileri gör", 11, renk=R["soluk"]).pack(
            side="left", padx=12, pady=(4, 0))

        self.izgara = ctk.CTkScrollableFrame(self, fg_color="transparent",
                                             scrollbar_button_color=R["kenar"])
        self.izgara.pack(fill="both", expand=True, padx=(20, 12), pady=(0, 16))
        self._sutun = 0
        self._kutu_kartlari = []
        self.izgara.bind("<Configure>", self._boyut)

    def _boyut(self, e):
        sutun = max(1, min(5, e.width // 250))
        if sutun != self._sutun:
            self._sutun = sutun
            self._yerlestir()

    def _yerlestir(self):
        if not self._sutun:
            return
        for c in range(6):
            self.izgara.columnconfigure(c, weight=1 if c < self._sutun else 0,
                                        uniform="kutu" if c < self._sutun else "")
        for i, k in enumerate(self._kutu_kartlari):
            k.grid(row=i // self._sutun, column=i % self._sutun, sticky="nsew", padx=8, pady=8)

    def yenile(self):
        o = self.db.ozet()
        for a, lbl in self.kartlar.items():
            lbl.configure(text=bin_ayir(o[a]))
        for k in self._kutu_kartlari:
            k.destroy()
        self._kutu_kartlari = []
        kutular = self.db.kutular()
        en_cok = max((x["cesit"] for x in kutular), default=1)
        for kutu in kutular:
            self._kutu_kartlari.append(self._kutu_karti(kutu, en_cok))
        if not self._kutu_kartlari:
            bos = kart(self.izgara)
            etiket(bos, "Henüz komponent yok. Sağ üstten ilk komponentini ekle!", 13,
                   renk=R["soluk"]).pack(padx=30, pady=40)
            self._kutu_kartlari.append(bos)
        self._yerlestir()

    def _kutu_karti(self, kutu, en_cok):
        koyu, acik = kutu_rengi(kutu["konum"])
        k = kart(self.izgara, height=150)
        ust = ctk.CTkFrame(k, fg_color="transparent")
        ust.pack(fill="x", padx=16, pady=(16, 6))
        no = re.search(r"\d+", kutu["konum"])
        rozet = ctk.CTkLabel(ust, text=no.group() if no else "•", width=44, height=44,
                             corner_radius=12, fg_color=acik, text_color=koyu, font=F(20, True))
        rozet.pack(side="left")
        yazi = ctk.CTkFrame(ust, fg_color="transparent")
        yazi.pack(side="left", padx=12)
        ad = etiket(yazi, kutu["konum"], 15, True)
        ad.pack(anchor="w")
        bilgi = etiket(yazi, f"{kutu['cesit']} çeşit  ·  {bin_ayir(kutu['adet'])} adet", 11,
                       renk=R["soluk"])
        bilgi.pack(anchor="w")
        kats = sorted(kutu["kategoriler"].items(), key=lambda x: -x[1])
        ozet = "  ·  ".join(f"{a} {n}" for a, n in kats[:2]) + ("  …" if len(kats) > 2 else "")
        alt = etiket(k, ozet, 11, renk=R["soluk"], anchor="w", justify="left")
        alt.pack(fill="x", padx=16, pady=(4, 4))
        cubuk = ctk.CTkProgressBar(k, height=6, progress_color=koyu, fg_color=acik,
                                   corner_radius=3)
        cubuk.set(min(1.0, kutu["cesit"] / max(1, en_cok)))
        cubuk.pack(fill="x", padx=16, pady=(6, 16))
        if kutu["bitti"]:
            bilgi.configure(text=bilgi.cget("text") + f"  ·  {kutu['bitti']} bitti")

        hedef = "" if kutu["konum"] == "Konumsuz" else kutu["konum"]

        def tikla(_e=None):
            self.app.git("envanter", kutu=hedef or "Konumsuz")

        def ust_gel(_e=None, r=koyu):
            k.configure(border_color=r)

        def ayril(_e=None):
            k.configure(border_color=R["kenar"])

        for w in [k, ust, rozet, yazi, ad, bilgi, alt, cubuk]:
            w.bind("<Button-1>", tikla)
            w.bind("<Enter>", ust_gel)
            try:
                w.configure(cursor="hand2")
            except Exception:
                pass
        k.bind("<Leave>", ayril)
        return k


# ══════════════════════════════════════════════════════════════════
# Envanter
# ══════════════════════════════════════════════════════════════════
TUM_KAT = "Tüm kategoriler"
TUM_KUTU = "Tüm kutular"


class EnvanterSayfasi(Sayfa):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.secili_id: int | None = None
        self._bekleyen_istek: int | None = None
        self._arama_is = None
        self._gorunen: list[dict] = []

        sag, self.alt_baslik = sayfa_basligi(self, "Envanter", "")
        buton(sag, "＋  Yeni Komponent", self.yeni).pack(side="right")
        buton(sag, "Bu listeyi CSV'ye aktar", self.gorunenleri_aktar, tur="ikincil").pack(
            side="right", padx=10)

        # Filtre çubuğu
        filtre = kart(self)
        filtre.pack(fill="x", padx=28, pady=(0, 14))
        self.arama_var = ctk.StringVar()
        self.arama = giris(filtre, "🔍   Ara: isim, değer, kutu, not…   (Ctrl+F)",
                           textvariable=self.arama_var, height=38)
        self.arama.pack(side="left", fill="x", expand=True, padx=(12, 8), pady=12)
        self.arama_var.trace_add("write", lambda *a: self._arama_planla())
        self.arama.bind("<Escape>", lambda e: self.arama_var.set(""))
        self.arama.bind("<Down>", lambda e: self._tabloya_gec())
        self.arama.bind("<Return>", lambda e: self._tabloya_gec())

        self.kat_var = ctk.StringVar(value=TUM_KAT)
        self.kat_menu = secim(filtre, [TUM_KAT], self.kat_var, lambda v: self.filtrele(), width=170)
        self.kat_menu.pack(side="left", padx=4)
        self.kutu_var = ctk.StringVar(value=TUM_KUTU)
        self.kutu_menu = secim(filtre, [TUM_KUTU], self.kutu_var, lambda v: self.filtrele(),
                               width=130)
        self.kutu_menu.pack(side="left", padx=4)
        self.stok_var = ctk.StringVar(value="Tümü")
        ctk.CTkSegmentedButton(
            filtre, values=["Tümü", "Az", "Bitti"], variable=self.stok_var,
            command=lambda v: self.filtrele(), height=36, font=F(12, True),
            fg_color=R["yuzey2"], selected_color=R["ana"], selected_hover_color=R["ana_koyu"],
            unselected_color=R["yuzey2"], unselected_hover_color=R["ana_acik"],
            text_color=R["metin"], corner_radius=10).pack(side="left", padx=4)
        buton(filtre, "Sıfırla", self.filtreleri_sifirla, tur="seffaf", width=70).pack(
            side="left", padx=(4, 12))

        # Gövde
        govde = ctk.CTkFrame(self, fg_color="transparent")
        govde.pack(fill="both", expand=True, padx=28, pady=(0, 22))
        govde.columnconfigure(0, weight=1)
        govde.rowconfigure(0, weight=1)

        tablo_kart = kart(govde)
        tablo_kart.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        self.tablo = Tablo(tablo_kart, [
            ("isim", "İsim", 210, "w", True),
            ("deger", "Değer / Model", 150, "w", True),
            ("kategori", "Kategori", 130, "w", False),
            ("konum", "Kutu", 80, "w", False),
            ("miktar", "Adet", 70, "e", False),
            ("notlar", "Notlar", 190, "w", True),
        ], on_secim=self._satir_secildi)
        self.tablo.pack(fill="both", expand=True, padx=2, pady=(2, 0))
        self.durum = etiket(tablo_kart, "", 11, renk=R["soluk"])
        self.durum.pack(anchor="w", padx=16, pady=8)
        self.tablo.tree.bind("<Delete>", lambda e: self.sil())
        self.tablo.tree.bind("<plus>", lambda e: self.miktar_oynat(1))
        self.tablo.tree.bind("<KP_Add>", lambda e: self.miktar_oynat(1))
        self.tablo.tree.bind("<minus>", lambda e: self.miktar_oynat(-1))
        self.tablo.tree.bind("<KP_Subtract>", lambda e: self.miktar_oynat(-1))

        self._form(govde)

    # ── Düzenleme paneli ──────────────────────────────────────────
    def _form(self, govde):
        p = kart(govde, width=340)
        p.grid(row=0, column=1, sticky="ns")
        p.grid_propagate(False)
        p.pack_propagate(False)

        ust = ctk.CTkFrame(p, fg_color="transparent")
        ust.pack(fill="x", padx=20, pady=(18, 4))
        self.form_baslik = etiket(ust, "Yeni Komponent", 16, True)
        self.form_baslik.pack(side="left")
        self.form_rozet = etiket(ust, "", 10, True, renk=R["ana"], fg_color=R["ana_acik"],
                                 corner_radius=8)

        ic = ctk.CTkScrollableFrame(p, fg_color="transparent", scrollbar_button_color=R["kenar"])
        ic.pack(fill="both", expand=True, padx=8)

        def alan(baslik, w):
            alan_etiketi(ic, baslik).pack(fill="x", padx=12, pady=(10, 3))
            w.pack(fill="x", padx=12)
            return w

        self.f_isim = alan("İsim *", giris(ic, "ör. Direnç, Arduino Nano"))
        self.f_deger = alan("Değer / Model", giris(ic, "ör. 10k ohm, HC-SR04"))
        self.f_kat = alan("Kategori", kombo(ic, []))
        self.f_kutu = alan("Kutu", kombo(ic, []))

        alan_etiketi(ic, "Adet").pack(fill="x", padx=12, pady=(10, 3))
        satir = ctk.CTkFrame(ic, fg_color="transparent")
        satir.pack(fill="x", padx=12)
        buton(satir, "−", lambda: self.miktar_oynat(-1), tur="ikincil", width=40,
              font=F(16, True)).pack(side="left")
        self.f_miktar = giris(satir, "0", justify="center", font=F(14, True))
        self.f_miktar.pack(side="left", fill="x", expand=True, padx=6)
        buton(satir, "+", lambda: self.miktar_oynat(1), tur="ikincil", width=40,
              font=F(16, True)).pack(side="left")

        self.f_min = alan("Uyarı eşiği (bu adede inince 'Az' say)", giris(ic, "0"))

        alan_etiketi(ic, "Notlar").pack(fill="x", padx=12, pady=(10, 3))
        self.f_not = ctk.CTkTextbox(ic, height=80, corner_radius=10, border_width=1,
                                    border_color=R["kenar"], fg_color=R["yuzey2"],
                                    text_color=R["metin"], font=F(12), wrap="word")
        self.f_not.pack(fill="x", padx=12)

        self.f_tarih = etiket(ic, "", 10, renk=R["cok_soluk"])
        self.f_tarih.pack(anchor="w", padx=12, pady=(8, 0))

        alt = ctk.CTkFrame(p, fg_color="transparent")
        alt.pack(fill="x", padx=20, pady=(8, 18))
        buton(alt, "Kaydet   (Ctrl+S)", self.kaydet, height=40).pack(fill="x")
        iki = ctk.CTkFrame(alt, fg_color="transparent")
        iki.pack(fill="x", pady=(8, 0))
        iki.columnconfigure((0, 1), weight=1)
        buton(iki, "Temizle", self.yeni, tur="ikincil").grid(row=0, column=0, sticky="ew",
                                                              padx=(0, 4))
        self.sil_btn = buton(iki, "Sil", self.sil, tur="tehlike")
        self.sil_btn.grid(row=0, column=1, sticky="ew", padx=(4, 0))

        for w in (self.f_isim, self.f_deger, self.f_miktar, self.f_min):
            w.bind("<Return>", lambda e: self.kaydet())

    # ── Gösterim ──────────────────────────────────────────────────
    def goster(self, kutu=None, yeni=False, stok=None, kategori=None, **kw):
        if self.kirli:
            self.yenile()
            self.kirli = False
        if kutu is not None or stok is not None or kategori is not None:
            self.arama_var.set("")
            self.kutu_var.set(kutu or TUM_KUTU)
            self.kat_var.set(kategori or TUM_KAT)
            self.stok_var.set(stok or "Tümü")
            self.filtrele()
        if yeni:
            self.yeni()
            self.after(50, self.f_isim.focus_set)

    def yenile(self):
        kats = self.db.kategori_isimleri()
        kutular = self.db.konumlar()
        self.kat_menu.configure(values=[TUM_KAT] + kats + ["Kategorisiz"])
        self.kutu_menu.configure(values=[TUM_KUTU] + kutular + ["Konumsuz"])
        self.f_kat.configure(values=kats)
        sonraki = self._sonraki_kutu(kutular)
        self.f_kutu.configure(values=kutular + ([sonraki] if sonraki else []))
        if self.kat_var.get() not in [TUM_KAT, "Kategorisiz"] + kats:
            self.kat_var.set(TUM_KAT)
        self.filtrele()

    @staticmethod
    def _sonraki_kutu(kutular):
        nolar = [int(m.group(1)) for k in kutular if (m := re.fullmatch(r"Kutu (\d+)", k))]
        return f"Kutu {max(nolar) + 1}" if nolar else "Kutu 1"

    def _arama_planla(self):
        if self._arama_is:
            self.after_cancel(self._arama_is)
        self._arama_is = self.after(90, self.filtrele)

    def filtrele(self):
        self._arama_is = None
        kelimeler = ara_anahtari(self.arama_var.get()).split()
        kat = self.kat_var.get()
        kutu = self.kutu_var.get()
        stok = self.stok_var.get()
        sonuc = []
        for k in self.db.komponentler():
            if kat != TUM_KAT and (k["kategori"] or "Kategorisiz") != kat:
                continue
            if kutu != TUM_KUTU and (k["konum"] or "Konumsuz") != kutu:
                continue
            if stok == "Bitti" and k["miktar"] != 0:
                continue
            if stok == "Az" and k["miktar"] > k["min_stok"] and k["miktar"] != 0:
                continue
            if kelimeler and not all(w in k["arama"] for w in kelimeler):
                continue
            sonuc.append(k)
        self._gorunen = sonuc
        self.tablo.doldur(sonuc, self._satir, self._etiketler,
                          bos_mesaj="Aramana uyan komponent bulunamadı")
        toplam = sum(k["miktar"] for k in sonuc)
        tum = len(self.db.komponentler())
        self.durum.configure(text=f"{len(sonuc)} / {tum} komponent gösteriliyor   ·   "
                                  f"{bin_ayir(toplam)} adet")
        o = self.db.ozet()
        self.alt_baslik.configure(
            text=f"{o['cesit']} çeşit, {bin_ayir(o['adet'])} adet parça, {o['kutu']} kutuda")

    @staticmethod
    def _satir(k):
        return (k["isim"], k["deger"], k["kategori"] or "—", k["konum"] or "—", k["miktar"],
                k["notlar"].replace("\n", " "))

    @staticmethod
    def _etiketler(k):
        if k["miktar"] == 0:
            return ("bitti",)
        if k["miktar"] <= k["min_stok"]:
            return ("az",)
        return ()

    def filtreleri_sifirla(self):
        self.arama_var.set("")
        self.kat_var.set(TUM_KAT)
        self.kutu_var.set(TUM_KUTU)
        self.stok_var.set("Tümü")
        self.filtrele()

    def _tabloya_gec(self):
        cocuklar = self.tablo.tree.get_children()
        if cocuklar:
            self.tablo.sec(cocuklar[0])
            self.tablo.tree.focus_set()
        return "break"

    def odaklan_arama(self):
        self.arama.focus_set()
        self.arama.select_range(0, "end")

    # ── Form işlemleri ────────────────────────────────────────────
    def _satir_secildi(self, k):
        if not k:
            return
        self.secili_id = k["id"]
        self._bekleyen_istek = None
        self._formu_doldur(k)

    def _formu_doldur(self, k):
        for w, v in ((self.f_isim, k["isim"]), (self.f_deger, k["deger"]),
                     (self.f_miktar, k["miktar"]), (self.f_min, k["min_stok"] or "")):
            w.delete(0, "end")
            w.insert(0, str(v))
        self.f_kat.set(k["kategori"] or "")
        self.f_kutu.set(k["konum"] or "")
        self.f_not.delete("1.0", "end")
        self.f_not.insert("1.0", k["notlar"])
        self.form_baslik.configure(text="Düzenle")
        self.form_rozet.configure(text=f"  #{k['id']}  ")
        self.form_rozet.pack(side="left", padx=8)
        self.f_tarih.configure(text=f"Eklenme: {(k['ekleme_tarihi'] or '')[:16]}")
        self.sil_btn.configure(state="normal")

    def yeni(self, isim="", miktar="", notlar="", istek_id=None):
        self.secili_id = None
        self._bekleyen_istek = istek_id
        self.tablo.secimi_kaldir()
        for w in (self.f_isim, self.f_deger, self.f_miktar, self.f_min):
            w.delete(0, "end")
        self.f_isim.insert(0, isim)
        if miktar != "":
            self.f_miktar.insert(0, str(miktar))
        self.f_not.delete("1.0", "end")
        self.f_not.insert("1.0", notlar)
        kutu = self.kutu_var.get()
        self.f_kutu.set(kutu if kutu not in (TUM_KUTU, "Konumsuz") else "")
        kat = self.kat_var.get()
        self.f_kat.set(kat if kat not in (TUM_KAT, "Kategorisiz") else "")
        self.form_baslik.configure(text="Yeni Komponent")
        self.form_rozet.pack_forget()
        self.f_tarih.configure(text="")
        self.sil_btn.configure(state="disabled")
        self.f_isim.focus_set()

    def miktar_oynat(self, fark):
        if self.secili_id is not None and self.focus_get() is not self.f_miktar._entry:
            yeni = self.db.miktar_degistir(self.secili_id, fark)
            k = self.db.komponent(self.secili_id)
            self.tablo.satiri_guncelle(k)
            self.f_miktar.delete(0, "end")
            self.f_miktar.insert(0, str(yeni))
            self.app.veri_degisti(haric=self)
            return "break"
        try:
            v = int(self.f_miktar.get() or 0)
        except ValueError:
            v = 0
        self.f_miktar.delete(0, "end")
        self.f_miktar.insert(0, str(max(0, v + fark)))
        return "break"

    def kaydet(self):
        isim = self.f_isim.get().strip()
        if not isim:
            self.f_isim.configure(border_color=R["kirmizi"])
            self.app.bildirim.goster("İsim alanı boş olamaz", "uyari")
            self.f_isim.focus_set()
            return
        self.f_isim.configure(border_color=R["kenar"])
        try:
            miktar = int(self.f_miktar.get().strip() or 0)
            min_stok = int(self.f_min.get().strip() or 0)
            if miktar < 0 or min_stok < 0:
                raise ValueError
        except ValueError:
            self.app.bildirim.goster("Adet ve uyarı eşiği pozitif tam sayı olmalı", "uyari")
            return
        kat_id = self.db.kategori_id(self.f_kat.get(), olustur=True)
        deger = self.f_deger.get().strip()
        konum = self.f_kutu.get().strip()
        notlar = self.f_not.get("1.0", "end").strip()
        if self.secili_id:
            self.db.komponent_guncelle(self.secili_id, isim, deger, kat_id, miktar, konum,
                                       notlar, min_stok)
            kid = self.secili_id
            self.app.bildirim.goster(f"{isim} güncellendi", "basari")
        else:
            kid = self.db.komponent_ekle(isim, deger, kat_id, miktar, konum, notlar, min_stok)
            self.app.bildirim.goster(f"{isim} eklendi", "basari")
            if self._bekleyen_istek:
                self.db.istek_sil(self._bekleyen_istek)
                self._bekleyen_istek = None
        self.app.veri_degisti(haric=self)
        self.yenile()
        self.tablo.sec(kid)
        if self.tablo.secili() is None:
            self.yeni()

    def sil(self):
        if not self.secili_id:
            return
        k = self.db.komponent(self.secili_id)
        if not k:
            return
        if messagebox.askyesno("Komponenti sil",
                               f"“{k['isim']} {k['deger']}” silinsin mi?\n"
                               "Projelerdeki kayıtları da kaldırılır.", parent=self):
            self.db.komponent_sil(self.secili_id)
            self.app.veri_degisti(haric=self)
            self.yeni()
            self.yenile()
            self.app.bildirim.goster("Komponent silindi", "basari")

    def gorunenleri_aktar(self):
        self.app.csv_aktar(self._gorunen)


# ══════════════════════════════════════════════════════════════════
# Projeler & BOM
# ══════════════════════════════════════════════════════════════════
class ProjelerSayfasi(Sayfa):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.pid: int | None = None
        sag, _ = sayfa_basligi(self, "Projeler & BOM",
                               "Projene gereken parçaları listele, stoktan tek tıkla düş")
        buton(sag, "＋  Yeni Proje", self.proje_olustur).pack(side="right")

        govde = ctk.CTkFrame(self, fg_color="transparent")
        govde.pack(fill="both", expand=True, padx=28, pady=(0, 22))
        govde.columnconfigure(1, weight=1)
        govde.rowconfigure(0, weight=1)

        sol = kart(govde, width=330)
        sol.grid(row=0, column=0, sticky="ns", padx=(0, 14))
        sol.pack_propagate(False)
        etiket(sol, "Projeler", 15, True).pack(anchor="w", padx=18, pady=(16, 8))
        self.p_tablo = Tablo(sol, [
            ("isim", "Proje", 160, "w", True),
            ("kalem", "Kalem", 70, "e", False),
            ("durum", "Durum", 90, "w", False),
        ], on_secim=self._proje_secildi, on_cift=lambda k: self.yeniden_adlandir())
        self.p_tablo.pack(fill="both", expand=True, padx=2)
        alt = ctk.CTkFrame(sol, fg_color="transparent")
        alt.pack(fill="x", padx=14, pady=14)
        alt.columnconfigure((0, 1, 2), weight=1)
        self.durum_btn = buton(alt, "Tamamlandı", self.durum_degistir, tur="hafif", height=32,
                               font=F(11, True))
        self.durum_btn.grid(row=0, column=0, sticky="ew", padx=2)
        buton(alt, "Adlandır", self.yeniden_adlandir, tur="ikincil", height=32,
              font=F(11, True)).grid(row=0, column=1, sticky="ew", padx=2)
        buton(alt, "Sil", self.proje_sil, tur="tehlike", height=32,
              font=F(11, True)).grid(row=0, column=2, sticky="ew", padx=2)

        sagk = kart(govde)
        sagk.grid(row=0, column=1, sticky="nsew")
        ust = ctk.CTkFrame(sagk, fg_color="transparent")
        ust.pack(fill="x", padx=18, pady=(16, 8))
        bas = ctk.CTkFrame(ust, fg_color="transparent")
        bas.pack(side="left")
        self.bom_baslik = etiket(bas, "Bir proje seç", 15, True)
        self.bom_baslik.pack(anchor="w")
        self.bom_ozet = etiket(bas, "Soldan bir proje seç ya da yeni proje oluştur", 11,
                               renk=R["soluk"])
        self.bom_ozet.pack(anchor="w")
        buton(ust, "＋  Komponent Ekle", self.komponent_ekle).pack(side="right")

        self.b_tablo = Tablo(sagk, [
            ("isim", "Komponent", 190, "w", True),
            ("deger", "Değer / Model", 140, "w", True),
            ("konum", "Kutu", 75, "w", False),
            ("miktar", "Gerekli", 85, "e", False),
            ("stok", "Stok", 60, "e", False),
            ("durum", "Durum", 130, "w", False),
        ], on_cift=lambda k: self.adet_degistir())
        self.b_tablo.pack(fill="both", expand=True, padx=2)
        self.b_tablo.tree.bind("<Delete>", lambda e: self.kalem_sil())

        islem = ctk.CTkFrame(sagk, fg_color="transparent")
        islem.pack(fill="x", padx=14, pady=14)
        for metin, fn, tur in [("Stoktan Düş", self.dusur, "turkuaz"),
                               ("İade Et", self.iade, "ikincil"),
                               ("Adet", self.adet_degistir, "ikincil"),
                               ("Kaldır", self.kalem_sil, "tehlike")]:
            buton(islem, metin, fn, tur=tur, height=32, width=96, font=F(11, True)).pack(
                side="left", padx=3)
        buton(islem, "Eksikleri İstek Listesine Ekle", self.eksikleri_iste, tur="hafif",
              height=32, font=F(11, True)).pack(side="right", padx=3)
        buton(islem, "Tümünü Düş", self.tumunu_dusur, tur="hafif", height=32,
              font=F(11, True)).pack(side="right", padx=3)

    def yenile(self):
        projeler = self.db.projeler()
        self.p_tablo.doldur(projeler, lambda p: (p["isim"], p["kalem"], p["durum"]),
                            lambda p: ("soluk",) if p["durum"] != "Aktif" else
                            (("az",) if p["eksik"] else ()),
                            bos_mesaj="Henüz proje yok")
        if self.pid and not any(p["id"] == self.pid for p in projeler):
            self.pid = None
        if self.pid:
            self.p_tablo.sec(self.pid)
        self.bom_yenile()

    def _proje(self):
        return next((p for p in self.db.projeler() if p["id"] == self.pid), None)

    def _proje_secildi(self, p):
        if p:
            self.pid = p["id"]
            self.bom_yenile()

    def bom_yenile(self):
        p = self._proje() if self.pid else None
        if not p:
            self.bom_baslik.configure(text="Bir proje seç")
            self.bom_ozet.configure(text="Soldan bir proje seç ya da yeni proje oluştur")
            self.b_tablo.doldur([], lambda k: (), bos_mesaj="Proje seçilmedi")
            return
        self.bom_baslik.configure(text=p["isim"])
        self.durum_btn.configure(text="Aktif yap" if p["durum"] != "Aktif" else "Tamamlandı")
        kalemler = self.db.bom(self.pid)
        eksik = sum(1 for k in kalemler if not k["dusuruldu"] and k["stok"] < k["miktar"])
        dusulen = sum(1 for k in kalemler if k["dusuruldu"])
        self.bom_ozet.configure(text=f"{len(kalemler)} kalem   ·   {dusulen} stoktan düşüldü"
                                     f"   ·   {eksik} eksik" + (f"   ·   {p['aciklama']}"
                                                              if p["aciklama"] else ""))

        def durum(k):
            if k["dusuruldu"]:
                return "✓ Düşüldü"
            if k["stok"] < k["miktar"]:
                return f"✕ {k['miktar'] - k['stok']} eksik"
            return "Hazır"

        def etiketler(k):
            if k["dusuruldu"]:
                return ("tamam",)
            if k["stok"] < k["miktar"]:
                return ("bitti",)
            return ()
        self.b_tablo.doldur(kalemler, lambda k: (k["isim"], k["deger"], k["konum"], k["miktar"],
                                                 k["stok"], durum(k)), etiketler,
                            bos_mesaj="Bu projede henüz parça yok — “Komponent Ekle”")

    def proje_olustur(self):
        isim = MetinSor(self, "Yeni Proje", "Proje adı").ac()
        if isim:
            self.pid = self.db.proje_ekle(isim)
            self.yenile()
            self.app.bildirim.goster(f"“{isim}” oluşturuldu", "basari")
            self.komponent_ekle()

    def yeniden_adlandir(self):
        p = self._proje() if self.pid else None
        if not p:
            return
        isim = MetinSor(self, "Projeyi Adlandır", "Yeni ad", p["isim"]).ac()
        if isim:
            self.db.proje_guncelle(self.pid, isim, p["aciklama"])
            self.yenile()

    def durum_degistir(self):
        p = self._proje() if self.pid else None
        if p:
            self.db.proje_durum(self.pid, "Aktif" if p["durum"] != "Aktif" else "Tamamlandı")
            self.yenile()
            self.app.veri_degisti(haric=self)

    def proje_sil(self):
        p = self._proje() if self.pid else None
        if p and messagebox.askyesno("Projeyi sil", f"“{p['isim']}” ve malzeme listesi silinsin mi?"
                                     "\n(Stoktan düşülen parçalar stoğa geri eklenmez.)",
                                     parent=self):
            self.db.proje_sil(self.pid)
            self.pid = None
            self.yenile()
            self.app.veri_degisti(haric=self)

    def komponent_ekle(self):
        if not self.pid:
            self.app.bildirim.goster("Önce bir proje seç", "uyari")
            return
        sonuc = KomponentSecici(self, self.db.komponentler(), "Projeye Komponent Ekle").ac()
        if sonuc:
            self.db.bom_ekle(self.pid, *sonuc)
            self.yenile()
            self.b_tablo.tree.focus_set()

    def _kalem(self):
        k = self.b_tablo.secili_kayit()
        if not k:
            self.app.bildirim.goster("Listeden bir kalem seç", "uyari")
        return k

    def _sonuc(self, ok, mesaj):
        self.app.bildirim.goster(mesaj, "basari" if ok else "uyari")
        if ok:
            self.app.veri_degisti(haric=self)
        self.yenile()

    def dusur(self):
        k = self._kalem()
        if k:
            self._sonuc(*self.db.stok_dusur(k["id"]))

    def iade(self):
        k = self._kalem()
        if k:
            self._sonuc(*self.db.stoka_iade(k["id"]))

    def tumunu_dusur(self):
        if not self.pid:
            return
        tamam = hata = 0
        for k in self.db.bom(self.pid):
            if not k["dusuruldu"]:
                ok, _ = self.db.stok_dusur(k["id"])
                tamam += ok
                hata += not ok
        msg = f"{tamam} kalem stoktan düşüldü" + (f", {hata} kalemde stok yetersiz" if hata else "")
        self.app.bildirim.goster(msg, "uyari" if hata else "basari")
        self.app.veri_degisti(haric=self)
        self.yenile()

    def adet_degistir(self):
        k = self._kalem()
        if not k:
            return
        if k["dusuruldu"]:
            self.app.bildirim.goster("Düşülmüş kalemin adedi değişmez; önce iade et", "uyari")
            return
        v = MetinSor(self, "Gerekli Adet", f"{k['isim']} {k['deger']} — kaç adet?",
                     str(k["miktar"])).ac()
        if v:
            try:
                n = int(v)
                if n <= 0:
                    raise ValueError
            except ValueError:
                self.app.bildirim.goster("Geçerli bir adet gir", "uyari")
                return
            self.db.bom_miktar(k["id"], n)
            self.yenile()

    def kalem_sil(self):
        k = self._kalem()
        if k and messagebox.askyesno("Kalemi kaldır", f"“{k['isim']} {k['deger']}” projeden "
                                     "kaldırılsın mı?", parent=self):
            self.db.bom_sil(k["id"])
            self.yenile()

    def eksikleri_iste(self):
        if not self.pid:
            return
        p = self._proje()
        n = 0
        for k in self.db.bom(self.pid):
            if not k["dusuruldu"] and k["stok"] < k["miktar"]:
                self.db.istek_ekle(f"{k['isim']} {k['deger']}".strip(),
                                   f"Proje: {p['isim']}", k["miktar"] - k["stok"])
                n += 1
        self.app.veri_degisti(haric=self)
        self.app.bildirim.goster(f"{n} eksik parça istek listesine eklendi" if n
                                 else "Eksik parça yok", "basari" if n else "bilgi")


# ══════════════════════════════════════════════════════════════════
# İstek listesi
# ══════════════════════════════════════════════════════════════════
class IstekSayfasi(Sayfa):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        sayfa_basligi(self, "İstek Listesi", "Alınacak parçalar — gelince tek tıkla envantere ekle")
        govde = ctk.CTkFrame(self, fg_color="transparent")
        govde.pack(fill="both", expand=True, padx=28, pady=(0, 22))
        govde.columnconfigure(1, weight=1)
        govde.rowconfigure(0, weight=1)

        sol = kart(govde, width=320)
        sol.grid(row=0, column=0, sticky="ns", padx=(0, 14))
        sol.pack_propagate(False)
        etiket(sol, "Yeni istek", 15, True).pack(anchor="w", padx=20, pady=(18, 4))
        alan_etiketi(sol, "Parça / ürün adı *").pack(fill="x", padx=20, pady=(10, 3))
        self.isim = giris(sol, "ör. 100nF MLCC 0603")
        self.isim.pack(fill="x", padx=20)
        alan_etiketi(sol, "Adet").pack(fill="x", padx=20, pady=(10, 3))
        self.adet = giris(sol, "1")
        self.adet.pack(fill="x", padx=20)
        alan_etiketi(sol, "Not / link").pack(fill="x", padx=20, pady=(10, 3))
        self.notlar = ctk.CTkTextbox(sol, height=110, corner_radius=10, border_width=1,
                                     border_color=R["kenar"], fg_color=R["yuzey2"],
                                     text_color=R["metin"], font=F(12), wrap="word")
        self.notlar.pack(fill="x", padx=20)
        buton(sol, "＋  Listeye Ekle", self.ekle, height=40).pack(fill="x", padx=20, pady=16)
        self.isim.bind("<Return>", lambda e: self.ekle())
        self.adet.bind("<Return>", lambda e: self.ekle())

        sag = kart(govde)
        sag.grid(row=0, column=1, sticky="nsew")
        self.tablo = Tablo(sag, [
            ("isim", "Parça", 240, "w", True),
            ("adet", "Adet", 60, "e", False),
            ("notlar", "Not / link", 260, "w", True),
            ("tarih", "Eklenme", 100, "w", False),
        ], on_cift=lambda k: self.alindi())
        self.tablo.pack(fill="both", expand=True, padx=2, pady=(2, 0))
        self.tablo.tree.bind("<Delete>", lambda e: self.sil())
        alt = ctk.CTkFrame(sag, fg_color="transparent")
        alt.pack(fill="x", padx=14, pady=14)
        self.durum = etiket(alt, "", 11, renk=R["soluk"])
        self.durum.pack(side="left", padx=4)
        buton(alt, "Sil", self.sil, tur="tehlike", height=32, width=90,
              font=F(11, True)).pack(side="right", padx=3)
        buton(alt, "✓  Alındı → Envantere Ekle", self.alindi, tur="turkuaz", height=32,
              font=F(11, True)).pack(side="right", padx=3)

    def yenile(self):
        liste = self.db.istekler()
        self.tablo.doldur(liste, lambda i: (i["isim"], i["adet"],
                                            (i["notlar"] or "").replace("\n", " "),
                                            (i["tarih"] or "")[:10]),
                          bos_mesaj="İstek listen boş 🎉")
        self.durum.configure(text=f"{len(liste)} parça bekliyor")

    def ekle(self):
        isim = self.isim.get().strip()
        if not isim:
            self.app.bildirim.goster("Parça adı boş olamaz", "uyari")
            return
        try:
            adet = max(1, int(self.adet.get().strip() or 1))
        except ValueError:
            adet = 1
        self.db.istek_ekle(isim, self.notlar.get("1.0", "end").strip(), adet)
        self.isim.delete(0, "end")
        self.adet.delete(0, "end")
        self.notlar.delete("1.0", "end")
        self.yenile()
        self.app.veri_degisti(haric=self)
        self.isim.focus_set()

    def sil(self):
        i = self.tablo.secili_kayit()
        if i:
            self.db.istek_sil(i["id"])
            self.yenile()
            self.app.veri_degisti(haric=self)

    def alindi(self):
        i = self.tablo.secili_kayit()
        if not i:
            self.app.bildirim.goster("Listeden bir parça seç", "uyari")
            return
        self.app.git("envanter")
        self.app.sayfalar["envanter"].yeni(i["isim"], i["adet"], i["notlar"] or "", i["id"])
        self.app.bildirim.goster("Bilgileri tamamla ve Kaydet — istek listeden düşecek")


# ══════════════════════════════════════════════════════════════════
# Kategoriler
# ══════════════════════════════════════════════════════════════════
class KategorilerSayfasi(Sayfa):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        sayfa_basligi(self, "Kategoriler", "Kategorileri düzenle; silinen kategorinin parçaları silinmez")
        k = kart(self)
        k.pack(fill="both", expand=True, padx=28, pady=(0, 22))
        ust = ctk.CTkFrame(k, fg_color="transparent")
        ust.pack(fill="x", padx=14, pady=14)
        self.yeni = giris(ust, "Yeni kategori adı…", width=280)
        self.yeni.pack(side="left")
        self.yeni.bind("<Return>", lambda e: self.ekle())
        buton(ust, "＋  Ekle", self.ekle, width=90).pack(side="left", padx=8)
        buton(ust, "Sil", self.sil, tur="tehlike", width=80).pack(side="right", padx=3)
        buton(ust, "Yeniden Adlandır", self.adlandir, tur="ikincil").pack(side="right", padx=3)
        buton(ust, "Envanterde Göster", self.goster_envanter, tur="hafif").pack(side="right",
                                                                              padx=3)
        self.tablo = Tablo(k, [
            ("isim", "Kategori", 300, "w", True),
            ("cesit", "Çeşit", 100, "e", False),
            ("adet", "Toplam adet", 120, "e", False),
        ], on_cift=lambda x: self.goster_envanter())
        self.tablo.pack(fill="both", expand=True, padx=2, pady=(0, 12))

    def yenile(self):
        self.tablo.doldur(self.db.kategoriler(), lambda c: (c["isim"], c["cesit"], c["adet"]),
                          lambda c: ("soluk",) if not c["cesit"] else ())

    def ekle(self):
        isim = self.yeni.get().strip()
        if not isim:
            return
        if self.db.kategori_ekle(isim):
            self.yeni.delete(0, "end")
            self.yenile()
            self.app.veri_degisti(haric=self)
            self.app.bildirim.goster(f"“{isim}” eklendi", "basari")
        else:
            self.app.bildirim.goster("Bu kategori zaten var", "uyari")

    def adlandir(self):
        c = self.tablo.secili_kayit()
        if not c:
            return
        yeni = MetinSor(self, "Kategoriyi Adlandır", "Yeni ad", c["isim"]).ac()
        if yeni and yeni != c["isim"]:
            if self.db.kategori_guncelle(c["id"], yeni):
                self.yenile()
                self.app.veri_degisti(haric=self)
            else:
                self.app.bildirim.goster("Bu adda bir kategori zaten var", "uyari")

    def sil(self):
        c = self.tablo.secili_kayit()
        if c and messagebox.askyesno("Kategoriyi sil",
                                     f"“{c['isim']}” silinsin mi?\n{c['cesit']} komponent "
                                     "kategorisiz kalacak (silinmeyecek).", parent=self):
            self.db.kategori_sil(c["id"])
            self.yenile()
            self.app.veri_degisti(haric=self)

    def goster_envanter(self):
        c = self.tablo.secili_kayit()
        if c:
            self.app.git("envanter", kategori=c["isim"])


__all__ = ["GenelBakisSayfasi", "EnvanterSayfasi", "ProjelerSayfasi", "IstekSayfasi",
           "KategorilerSayfasi"]
