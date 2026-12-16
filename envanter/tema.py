"""Renkler, yazı tipleri ve ttk (tablo) stili — açık ve koyu tema."""
from tkinter import ttk

import customtkinter as ctk

ACIK = {
    "zemin":        "#F3F5FA",   # pencere arka planı
    "yuzey":        "#FFFFFF",   # kartlar
    "yuzey2":       "#F8FAFC",   # ikincil yüzey / alternatif satır
    "kenar":        "#E4E7EE",
    "metin":        "#1E293B",
    "soluk":        "#64748B",
    "cok_soluk":    "#94A3B8",
    "ana":          "#5B5BF0",   # indigo
    "ana_koyu":     "#4646D8",
    "ana_acik":     "#EEF0FF",
    "ana_secili":   "#DDE1FF",
    "turkuaz":      "#14B8A6",
    "turkuaz_koyu": "#0F9C8C",
    "yesil":        "#16A34A",
    "yesil_acik":   "#DCFCE7",
    "sari":         "#D97706",
    "sari_acik":    "#FEF3C7",
    "kirmizi":      "#E5484D",
    "kirmizi_koyu": "#C93C40",
    "kirmizi_acik": "#FEE2E2",
    "kirmizi_kenar": "#F5C2C4",
    "bildirim":     "#1E293B",
}

KOYU = {
    "zemin":        "#0E1220",
    "yuzey":        "#171C2C",
    "yuzey2":       "#1D2335",
    "kenar":        "#2A3147",
    "metin":        "#E7EAF3",
    "soluk":        "#9AA3B9",
    "cok_soluk":    "#69728A",
    "ana":          "#7474FF",
    "ana_koyu":     "#6060EE",
    "ana_acik":     "#23284A",
    "ana_secili":   "#2E3563",
    "turkuaz":      "#22C3AE",
    "turkuaz_koyu": "#14A896",
    "yesil":        "#4ADE80",
    "yesil_acik":   "#123222",
    "sari":         "#FBBF24",
    "sari_acik":    "#3A2E10",
    "kirmizi":      "#F87171",
    "kirmizi_koyu": "#E25555",
    "kirmizi_acik": "#3A1C22",
    "kirmizi_kenar": "#5C2A31",
    "bildirim":     "#334155",
}

# customtkinter (açık, koyu) çiftlerini kendisi uygular
R = {k: (ACIK[k], KOYU[k]) for k in ACIK}


def koyu_mu() -> bool:
    return ctk.get_appearance_mode() == "Dark"


def tek(anahtar: str) -> str:
    """Geçerli temadaki tek renk (ttk gibi tuple anlamayan yerler için)."""
    return (KOYU if koyu_mu() else ACIK)[anahtar]


def _karistir(renk: str, zemin: str, oran: float) -> str:
    a = [int(renk[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(zemin[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x * oran + y * (1 - oran)):02X}" for x, y in zip(a, b))


# Kutu kartları için canlı renkler: (vurgu, (açık zemin, koyu zemin))
_KUTU = ["#6366F1", "#14B8A6", "#F59E0B", "#EC4899", "#0EA5E9", "#22C55E",
         "#A855F7", "#F97316", "#06B6D4", "#84CC16"]
KUTU_RENKLERI = [(r, (_karistir(r, "#FFFFFF", 0.12), _karistir(r, KOYU["yuzey"], 0.22)))
                 for r in _KUTU]

AILE = "Segoe UI"


def F(boyut=13, kalin=False):
    return (AILE, boyut, "bold") if kalin else (AILE, boyut)


def olcek_al(widget) -> float:
    """Ekran ölçeği (ör. %150 için 1.5). ttk ölçülerini piksel olarak düzeltmek için."""
    try:
        return ctk.ScalingTracker.get_widget_scaling(widget)
    except Exception:
        return 1.0


def ttk_stili(root):
    """Treeview tablolarını geçerli temaya uydurur (tema değişince tekrar çağrılır)."""
    s = ttk.Style(root)
    s.theme_use("clam")
    olcek = olcek_al(root)
    s.configure("Treeview",
                background=tek("yuzey"), fieldbackground=tek("yuzey"),
                foreground=tek("metin"), rowheight=int(34 * olcek), borderwidth=0,
                font=(AILE, -int(13 * olcek)), relief="flat")
    s.configure("Treeview.Heading",
                background=tek("yuzey2"), foreground=tek("soluk"),
                font=(AILE, -int(12 * olcek), "bold"), relief="flat", borderwidth=0,
                padding=(int(10 * olcek), int(8 * olcek)))
    s.map("Treeview.Heading",
          background=[("active", tek("ana_acik"))],
          foreground=[("active", tek("ana"))])
    s.map("Treeview",
          background=[("selected", tek("ana_secili"))],
          foreground=[("selected", tek("metin"))])
    s.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
    return s
