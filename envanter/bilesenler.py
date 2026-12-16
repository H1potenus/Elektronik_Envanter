"""Tekrar kullanılan arayüz parçaları: hızlı tablo, butonlar, bildirim, seçici."""
from __future__ import annotations

import tkinter as tk
import weakref
from tkinter import ttk
from typing import Callable

import customtkinter as ctk

from .tema import R, F, olcek_al, tek

TABLOLAR: "weakref.WeakSet[Tablo]" = weakref.WeakSet()
from .veritabani import ara_anahtari, dogal_sira


# ── Butonlar ──────────────────────────────────────────────────────
def buton(parent, text, command=None, tur="ana", **kw):
    renkler = {
        "ana":     (R["ana"], R["ana_koyu"], "#FFFFFF", None),
        "turkuaz": (R["turkuaz"], R["turkuaz_koyu"], "#FFFFFF", None),
        "ikincil": (R["yuzey"], R["ana_acik"], R["metin"], R["kenar"]),
        "hafif":   (R["ana_acik"], R["ana_secili"], R["ana"], None),
        "tehlike": (R["yuzey"], R["kirmizi_acik"], R["kirmizi"], R["kirmizi_kenar"]),
        "seffaf":  ("transparent", R["ana_acik"], R["soluk"], None),
    }
    fg, hover, yazi, cerceve = renkler[tur]
    kw.setdefault("height", 36)
    kw.setdefault("corner_radius", 10)
    kw.setdefault("font", F(12, True))
    if cerceve:
        kw.setdefault("border_width", 1)
        kw.setdefault("border_color", cerceve)
    return ctk.CTkButton(parent, text=text, command=command, fg_color=fg,
                         hover_color=hover, text_color=yazi, **kw)


def kart(parent, **kw):
    kw.setdefault("fg_color", R["yuzey"])
    kw.setdefault("corner_radius", 14)
    kw.setdefault("border_width", 1)
    kw.setdefault("border_color", R["kenar"])
    return ctk.CTkFrame(parent, **kw)


def giris(parent, placeholder="", **kw):
    kw.setdefault("height", 36)
    kw.setdefault("corner_radius", 10)
    kw.setdefault("border_width", 1)
    kw.setdefault("border_color", R["kenar"])
    kw.setdefault("fg_color", R["yuzey2"])
    kw.setdefault("text_color", R["metin"])
    kw.setdefault("font", F(12))
    return ctk.CTkEntry(parent, placeholder_text=placeholder,
                        placeholder_text_color=R["cok_soluk"], **kw)


def secim(parent, values, variable=None, command=None, **kw):
    kw.setdefault("height", 36)
    kw.setdefault("corner_radius", 10)
    kw.setdefault("font", F(12))
    kw.setdefault("dropdown_font", F(12))
    return ctk.CTkOptionMenu(parent, values=values, variable=variable, command=command,
                             fg_color=R["yuzey2"], button_color=R["yuzey2"],
                             button_hover_color=R["ana_acik"], text_color=R["metin"],
                             dropdown_fg_color=R["yuzey"], dropdown_hover_color=R["ana_acik"],
                             dropdown_text_color=R["metin"], **kw)


def kombo(parent, values, variable=None, **kw):
    """Yazılabilir açılır kutu (listede olmayan değer de girilebilir)."""
    kw.setdefault("height", 36)
    kw.setdefault("corner_radius", 10)
    kw.setdefault("font", F(12))
    kw.setdefault("dropdown_font", F(12))
    return ctk.CTkComboBox(parent, values=values, variable=variable,
                           fg_color=R["yuzey2"], border_color=R["kenar"], border_width=1,
                           button_color=R["yuzey2"], button_hover_color=R["ana_acik"],
                           text_color=R["metin"], dropdown_fg_color=R["yuzey"],
                           dropdown_hover_color=R["ana_acik"], dropdown_text_color=R["metin"],
                           **kw)


def etiket(parent, text, boyut=12, kalin=False, renk=None, **kw):
    return ctk.CTkLabel(parent, text=text, font=F(boyut, kalin),
                        text_color=renk or R["metin"], **kw)


def alan_etiketi(parent, text):
    return ctk.CTkLabel(parent, text=text, font=F(11, True), text_color=R["soluk"], anchor="w")


# ── Hızlı tablo (ttk.Treeview) ────────────────────────────────────
class Tablo(ctk.CTkFrame):
    """
    Yüzlerce satırı anında çizen tablo. Her satır için widget oluşturmak
    yerine tek bir Treeview kullanır; arama sırasında takılma olmaz.

    sutunlar: [(anahtar, başlık, genişlik, hizalama, esnek), ...]
    """

    def __init__(self, parent, sutunlar, on_secim: Callable | None = None,
                 on_cift: Callable | None = None, siralanabilir=True, **kw):
        kw.setdefault("fg_color", R["yuzey"])
        super().__init__(parent, corner_radius=0, **kw)
        self.sutunlar = sutunlar
        self.on_secim = on_secim
        self.on_cift = on_cift
        self._sira = (None, False)
        self._veriler: dict[str, dict] = {}

        self.tree = ttk.Treeview(self, columns=[s[0] for s in sutunlar], show="headings",
                                 selectmode="browse")
        olcek = olcek_al(parent)
        for anahtar, baslik, gen, hiza, esnek in sutunlar:
            self.tree.heading(anahtar, text=baslik, anchor=hiza,
                              command=(lambda a=anahtar: self.sirala(a)) if siralanabilir else "")
            self.tree.column(anahtar, width=gen, minwidth=int(40 * olcek), anchor=hiza, stretch=esnek)

        self.tema_uygula()
        TABLOLAR.add(self)

        cubuk = ctk.CTkScrollbar(self, command=self.tree.yview, button_color=R["kenar"],
                                 button_hover_color=R["cok_soluk"], fg_color="transparent")
        self.tree.configure(yscrollcommand=cubuk.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        cubuk.grid(row=0, column=1, sticky="ns", padx=(2, 2), pady=2)
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        self.bos_etiket = ctk.CTkLabel(self, text="", font=F(13), text_color=R["cok_soluk"],
                                       fg_color=R["yuzey"])

        self.tree.bind("<<TreeviewSelect>>", self._secildi)
        self.tree.bind("<Double-1>", self._cift_tik)
        self.tree.bind("<Return>", self._cift_tik)

    def tema_uygula(self):
        """Satır renklerini geçerli temaya göre ayarlar (tema değişince çağrılır)."""
        self.tree.tag_configure("cift", background=tek("yuzey2"))
        self.tree.tag_configure("bitti", foreground=tek("kirmizi"))
        self.tree.tag_configure("az", foreground=tek("sari"))
        self.tree.tag_configure("tamam", foreground=tek("yesil"))
        self.tree.tag_configure("soluk", foreground=tek("cok_soluk"))

    def doldur(self, kayitlar: list[dict], satir: Callable[[dict], tuple],
               etiketler: Callable[[dict], tuple] | None = None, bos_mesaj="Kayıt yok",
               anahtar="id"):
        secili = self.secili()
        self.tree.delete(*self.tree.get_children())
        self._veriler = {}
        if self._sira[0]:
            kayitlar = self._sirali(kayitlar)
        ekle = self.tree.insert
        for i, k in enumerate(kayitlar):
            iid = str(k[anahtar])
            tags = ("cift",) if i % 2 else ()
            if etiketler:
                tags = tags + tuple(etiketler(k))
            ekle("", "end", iid=iid, values=satir(k), tags=tags)
            self._veriler[iid] = k
        self._satir_fn, self._etiket_fn = satir, etiketler
        if secili is not None and str(secili) in self._veriler:
            self.tree.selection_set(str(secili))
            self.tree.see(str(secili))
        if kayitlar:
            self.bos_etiket.place_forget()
        else:
            self.bos_etiket.configure(text=bos_mesaj)
            self.bos_etiket.place(relx=0.5, rely=0.45, anchor="center")

    def satiri_guncelle(self, kayit: dict, anahtar="id"):
        iid = str(kayit[anahtar])
        if self.tree.exists(iid):
            eski = [t for t in self.tree.item(iid, "tags") if t == "cift"]
            tags = tuple(eski) + (tuple(self._etiket_fn(kayit)) if self._etiket_fn else ())
            self.tree.item(iid, values=self._satir_fn(kayit), tags=tags)
            self._veriler[iid] = kayit

    def secili(self) -> int | None:
        sec = self.tree.selection()
        return int(sec[0]) if sec else None

    def secili_kayit(self) -> dict | None:
        sec = self.tree.selection()
        return self._veriler.get(sec[0]) if sec else None

    def sec(self, iid):
        iid = str(iid)
        if self.tree.exists(iid):
            self.tree.selection_set(iid)
            self.tree.see(iid)
            self.tree.focus(iid)

    def secimi_kaldir(self):
        self.tree.selection_remove(*self.tree.selection())

    def _secildi(self, _e=None):
        if self.on_secim:
            self.on_secim(self.secili_kayit())

    def _cift_tik(self, e=None):
        if e is not None and getattr(e, "y", None) is not None and e.type == tk.EventType.ButtonPress:
            if self.tree.identify_region(e.x, e.y) == "heading":
                return
        if self.on_cift and self.secili_kayit():
            self.on_cift(self.secili_kayit())

    # Sıralama
    def sirala(self, anahtar):
        onceki, ters = self._sira
        self._sira = (anahtar, not ters if onceki == anahtar else False)
        for a, baslik, *_ in self.sutunlar:
            ok = ""
            if a == self._sira[0]:
                ok = "  ▼" if self._sira[1] else "  ▲"
            self.tree.heading(a, text=baslik + ok)
        kayitlar = list(self._veriler.values())
        self.doldur(kayitlar, self._satir_fn, self._etiket_fn)

    def _sirali(self, kayitlar):
        anahtar, ters = self._sira

        def k(kayit):
            v = kayit.get(anahtar, "")
            if isinstance(v, (int, float)):
                return (0, v)
            return (1, dogal_sira(str(v or "")))
        return sorted(kayitlar, key=k, reverse=ters)


# ── Bildirim (toast) ──────────────────────────────────────────────
class Bildirim:
    """Pencerenin sağ altında beliren, kendiliğinden kaybolan kısa mesaj."""

    def __init__(self, root):
        self.root = root
        self._is = None
        self.kutu = ctk.CTkFrame(root, fg_color=R["bildirim"], corner_radius=12)
        self.yazi = ctk.CTkLabel(self.kutu, text="", font=F(12, True), text_color="#FFFFFF")
        self.yazi.pack(padx=18, pady=10)

    def goster(self, mesaj: str, tur="bilgi", sure=2600):
        renk = {"bilgi": R["bildirim"], "basari": ("#16A34A", "#15803D"),
                "uyari": ("#D97706", "#B45309"), "hata": ("#E5484D", "#DC2626")}[tur]
        simge = {"bilgi": "ℹ", "basari": "✓", "uyari": "!", "hata": "✕"}[tur]
        self.kutu.configure(fg_color=renk)
        self.yazi.configure(text=f"{simge}   {mesaj}")
        self.kutu.place(relx=1.0, rely=1.0, x=-24, y=-24, anchor="se")
        self.kutu.lift()
        if self._is:
            self.root.after_cancel(self._is)
        self._is = self.root.after(sure, self.kutu.place_forget)


# ── Modal pencere tabanı ──────────────────────────────────────────
class Modal(ctk.CTkToplevel):
    def __init__(self, parent, baslik, genislik=560, yukseklik=520):
        super().__init__(parent)
        self.withdraw()
        self.title(baslik)
        self.configure(fg_color=R["zemin"])
        self.resizable(True, True)
        self.transient(parent.winfo_toplevel())
        ust = parent.winfo_toplevel()
        x = ust.winfo_rootx() + (ust.winfo_width() - genislik) // 2
        y = ust.winfo_rooty() + (ust.winfo_height() - yukseklik) // 3
        self.geometry(f"{genislik}x{yukseklik}+{max(x, 0)}+{max(y, 0)}")
        self.sonuc = None
        self.bind("<Escape>", lambda e: self.destroy())
        ikon = getattr(ust, "ikon_yolu", None)
        if ikon:
            # CTkToplevel kendi ikonunu 200 ms sonra koyar; ardından bizimkini uygula
            self.after(250, lambda: self._ikon(ikon))

    def _ikon(self, ikon):
        try:
            self.iconbitmap(ikon)
        except tk.TclError:
            pass

    def ac(self):
        self.deiconify()
        self.after(10, self._yakala)
        self.wait_window()
        return self.sonuc

    def _yakala(self):
        try:
            self.grab_set()
            self.focus_force()
        except tk.TclError:
            pass


class KomponentSecici(Modal):
    """Aranabilir komponent seçme penceresi. Sonuç: (komponent_id, adet)"""

    def __init__(self, parent, komponentler: list[dict], baslik="Komponent Seç", adet_sor=True):
        super().__init__(parent, baslik, 720, 560)
        self.liste = komponentler
        self.adet_sor = adet_sor

        ust = ctk.CTkFrame(self, fg_color="transparent")
        ust.pack(fill="x", padx=18, pady=(18, 8))
        self.arama = giris(ust, "🔍  İsim, değer, kutu ara…  (ör. 10k, nano, kutu 2)")
        self.arama.pack(fill="x")
        self.arama.bind("<KeyRelease>", lambda e: self._filtrele())
        self.arama.bind("<Down>", lambda e: self._ilk_sec())
        self.arama.bind("<Return>", lambda e: self._tamam())

        govde = kart(self)
        govde.pack(fill="both", expand=True, padx=18, pady=4)
        self.tablo = Tablo(govde, [
            ("isim", "İsim", 220, "w", True),
            ("deger", "Değer / Model", 160, "w", True),
            ("konum", "Kutu", 80, "w", False),
            ("miktar", "Stok", 70, "e", False),
        ], on_cift=lambda k: self._tamam())
        self.tablo.pack(fill="both", expand=True, padx=2, pady=2)

        alt = ctk.CTkFrame(self, fg_color="transparent")
        alt.pack(fill="x", padx=18, pady=(8, 18))
        if adet_sor:
            alan_etiketi(alt, "Adet").pack(side="left", padx=(0, 8))
            self.adet = giris(alt, width=80)
            self.adet.insert(0, "1")
            self.adet.pack(side="left")
            self.adet.bind("<Return>", lambda e: self._tamam())
        buton(alt, "Ekle", self._tamam, width=120).pack(side="right")
        buton(alt, "Vazgeç", self.destroy, tur="ikincil", width=100).pack(side="right", padx=8)

        self._filtrele()
        self.after(120, self.arama.focus_set)

    def _filtrele(self):
        kelimeler = ara_anahtari(self.arama.get()).split()
        sonuc = [k for k in self.liste if all(w in k["arama"] for w in kelimeler)]
        self.tablo.doldur(sonuc, lambda k: (k["isim"], k["deger"], k["konum"], k["miktar"]),
                          lambda k: ("bitti",) if k["miktar"] == 0 else (),
                          bos_mesaj="Eşleşen komponent yok")

    def _ilk_sec(self):
        cocuklar = self.tablo.tree.get_children()
        if cocuklar:
            self.tablo.sec(cocuklar[0])
            self.tablo.tree.focus_set()

    def _tamam(self):
        kid = self.tablo.secili()
        if kid is None:
            cocuklar = self.tablo.tree.get_children()
            if len(cocuklar) == 1:
                kid = int(cocuklar[0])
            else:
                return
        adet = 1
        if self.adet_sor:
            try:
                adet = int(self.adet.get())
                if adet <= 0:
                    raise ValueError
            except ValueError:
                self.adet.configure(border_color=R["kirmizi"])
                return
        self.sonuc = (kid, adet)
        self.destroy()


class MetinSor(Modal):
    """Tek satırlık metin isteyen sade pencere."""

    def __init__(self, parent, baslik, soru, varsayilan=""):
        super().__init__(parent, baslik, 420, 190)
        self.resizable(False, False)
        etiket(self, soru, 12).pack(anchor="w", padx=20, pady=(20, 6))
        self.g = giris(self)
        self.g.insert(0, varsayilan)
        self.g.pack(fill="x", padx=20)
        self.g.bind("<Return>", lambda e: self._tamam())
        alt = ctk.CTkFrame(self, fg_color="transparent")
        alt.pack(fill="x", padx=20, pady=16)
        buton(alt, "Kaydet", self._tamam, width=110).pack(side="right")
        buton(alt, "Vazgeç", self.destroy, tur="ikincil", width=100).pack(side="right", padx=8)
        self.after(120, lambda: (self.g.focus_set(), self.g.select_range(0, "end")))

    def _tamam(self):
        self.sonuc = self.g.get().strip()
        self.destroy()
