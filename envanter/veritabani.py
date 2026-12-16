"""
SQLite veri katmanı.

Komponent listesi bellekte önbelleklenir; arama ve filtreleme veritabanına
gitmeden, önceden hesaplanmış küçük harfli/aksansız anahtarlar üzerinde
yapılır. Bu sayede her tuş vuruşunda arayüz takılmaz.
"""
from __future__ import annotations

import csv
import re
import sqlite3
from datetime import datetime
from pathlib import Path

VARSAYILAN_KATEGORILER = [
    "Dirençler", "Kapasitörler", "Bobinler", "Diyotlar", "Transistörler",
    "Entegreler", "Mikrokontrolcüler", "Sensörler", "Modüller",
    "Konnektörler", "Mekanik", "Diğer",
]

_TR = str.maketrans("İIıŞşĞğÜüÖöÇçÂâÎîÛû", "iiissgguuoocca" "aiiuu")


def ara_anahtari(metin: str) -> str:
    """Türkçe karakterleri sadeleştirip küçük harfe çevirir (sensor == Sensör)."""
    return (metin or "").translate(_TR).casefold()


def dogal_sira(metin: str):
    """'Kutu 10' değerinin 'Kutu 2'den sonra gelmesi için sıralama anahtarı."""
    return [int(p) if p.isdigit() else p.casefold() for p in re.split(r"(\d+)", metin or "")]


def konum_duzelt(konum: str) -> str:
    """'kutu 1', 'KUTU1', 'Kutu  1' → 'Kutu 1'."""
    konum = " ".join((konum or "").split())
    m = re.fullmatch(r"(?i)kutu\s*(\d+)", konum)
    return f"Kutu {int(m.group(1))}" if m else konum


class Veritabani:
    def __init__(self, yol: Path):
        self.yol = Path(yol)
        self.yol.parent.mkdir(parents=True, exist_ok=True)
        self.bag = sqlite3.connect(self.yol)
        self.bag.row_factory = sqlite3.Row
        self.bag.execute("PRAGMA foreign_keys = ON")
        self.bag.execute("PRAGMA journal_mode = WAL")
        self._kurulum()
        self._onbellek: list[dict] | None = None

    # ── Kurulum & göç ─────────────────────────────────────────────
    def _kurulum(self):
        self.bag.executescript("""
            CREATE TABLE IF NOT EXISTS kategoriler (
                id   INTEGER PRIMARY KEY AUTOINCREMENT,
                isim TEXT NOT NULL UNIQUE
            );
            CREATE TABLE IF NOT EXISTS komponentler (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                isim      TEXT NOT NULL,
                deger     TEXT DEFAULT '',
                kategori  INTEGER REFERENCES kategoriler(id) ON DELETE SET NULL,
                miktar    INTEGER NOT NULL DEFAULT 0,
                konum     TEXT DEFAULT '',
                notlar    TEXT DEFAULT '',
                ekleme_tarihi TEXT DEFAULT (datetime('now','localtime'))
            );
            CREATE TABLE IF NOT EXISTS projeler (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                isim     TEXT NOT NULL,
                aciklama TEXT DEFAULT '',
                durum    TEXT DEFAULT 'Aktif',
                tarih    TEXT DEFAULT (datetime('now','localtime'))
            );
            CREATE TABLE IF NOT EXISTS proje_bom (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                proje_id     INTEGER NOT NULL REFERENCES projeler(id) ON DELETE CASCADE,
                komponent_id INTEGER NOT NULL REFERENCES komponentler(id) ON DELETE CASCADE,
                miktar       INTEGER NOT NULL DEFAULT 1,
                dusuruldu    INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS istek_listesi (
                id     INTEGER PRIMARY KEY AUTOINCREMENT,
                isim   TEXT NOT NULL,
                notlar TEXT DEFAULT '',
                tarih  TEXT DEFAULT (datetime('now','localtime'))
            );
        """)
        sutunlar = {r["name"] for r in self.bag.execute("PRAGMA table_info(komponentler)")}
        if "min_stok" not in sutunlar:
            self.bag.execute("ALTER TABLE komponentler ADD COLUMN min_stok INTEGER NOT NULL DEFAULT 0")
        if "guncelleme" not in sutunlar:
            self.bag.execute("ALTER TABLE komponentler ADD COLUMN guncelleme TEXT DEFAULT ''")

        istek_sut = {r["name"] for r in self.bag.execute("PRAGMA table_info(istek_listesi)")}
        if "adet" not in istek_sut:
            self.bag.execute("ALTER TABLE istek_listesi ADD COLUMN adet INTEGER NOT NULL DEFAULT 1")

        self.bag.executescript("""
            CREATE INDEX IF NOT EXISTS ix_komp_kat ON komponentler(kategori);
            CREATE INDEX IF NOT EXISTS ix_bom_proje ON proje_bom(proje_id);
        """)

        # Boş veritabanına varsayılan kategoriler
        if not self.bag.execute("SELECT 1 FROM kategoriler LIMIT 1").fetchone():
            self.bag.executemany("INSERT OR IGNORE INTO kategoriler (isim) VALUES (?)",
                                 [(k,) for k in VARSAYILAN_KATEGORILER])

        # 'kutu 1' / 'KUTU1' gibi yazımları tek biçime getir
        for r in self.bag.execute("SELECT id, konum FROM komponentler").fetchall():
            yeni = konum_duzelt(r["konum"])
            if yeni != (r["konum"] or ""):
                self.bag.execute("UPDATE komponentler SET konum=? WHERE id=?", (yeni, r["id"]))
        self.bag.commit()

    def _degisti(self):
        self.bag.commit()
        self._onbellek = None

    # ── Yedekleme ─────────────────────────────────────────────────
    def gunluk_yedek(self, saklanacak: int = 15) -> Path | None:
        """Günde bir kez veritabanının kopyasını 'yedekler' klasörüne alır."""
        klasor = self.yol.parent / "yedekler"
        klasor.mkdir(exist_ok=True)
        hedef = klasor / f"inventory_{datetime.now():%Y-%m-%d}.db"
        if hedef.exists():
            return None
        yedek = sqlite3.connect(hedef)
        with yedek:
            self.bag.backup(yedek)
        yedek.close()
        eskiler = sorted(klasor.glob("inventory_*.db"))
        for f in eskiler[:-saklanacak]:
            f.unlink(missing_ok=True)
        return hedef

    def yedegi_kopyala(self, hedef: str):
        yedek = sqlite3.connect(hedef)
        with yedek:
            self.bag.backup(yedek)
        yedek.close()

    # ── Kategoriler ───────────────────────────────────────────────
    def kategoriler(self) -> list[dict]:
        rows = self.bag.execute("""
            SELECT kat.id, kat.isim,
                   COUNT(k.id) AS cesit, COALESCE(SUM(k.miktar), 0) AS adet
            FROM kategoriler kat
            LEFT JOIN komponentler k ON k.kategori = kat.id
            GROUP BY kat.id ORDER BY kat.isim COLLATE NOCASE
        """).fetchall()
        return [dict(r) for r in rows]

    def kategori_isimleri(self) -> list[str]:
        return [r["isim"] for r in self.kategoriler()]

    def kategori_id(self, isim: str, olustur: bool = False) -> int | None:
        isim = (isim or "").strip()
        if not isim:
            return None
        r = self.bag.execute("SELECT id FROM kategoriler WHERE isim=?", (isim,)).fetchone()
        if r:
            return r["id"]
        if olustur:
            cur = self.bag.execute("INSERT INTO kategoriler (isim) VALUES (?)", (isim,))
            self._degisti()
            return cur.lastrowid
        return None

    def kategori_ekle(self, isim: str) -> bool:
        try:
            self.bag.execute("INSERT INTO kategoriler (isim) VALUES (?)", (isim.strip(),))
            self._degisti()
            return True
        except sqlite3.IntegrityError:
            return False

    def kategori_guncelle(self, kid: int, isim: str) -> bool:
        try:
            self.bag.execute("UPDATE kategoriler SET isim=? WHERE id=?", (isim.strip(), kid))
            self._degisti()
            return True
        except sqlite3.IntegrityError:
            return False

    def kategori_sil(self, kid: int):
        self.bag.execute("DELETE FROM kategoriler WHERE id=?", (kid,))
        self._degisti()

    # ── Komponentler ──────────────────────────────────────────────
    def komponentler(self) -> list[dict]:
        """Tüm komponentler (önbellekli). Her kayıtta hazır 'arama' anahtarı vardır."""
        if self._onbellek is None:
            rows = self.bag.execute("""
                SELECT k.id, k.isim, k.deger, k.kategori AS kategori_id,
                       COALESCE(kat.isim, '') AS kategori, k.miktar, k.min_stok,
                       k.konum, k.notlar, k.ekleme_tarihi
                FROM komponentler k
                LEFT JOIN kategoriler kat ON k.kategori = kat.id
            """).fetchall()
            liste = []
            for r in rows:
                d = dict(r)
                for a in ("deger", "konum", "notlar"):
                    d[a] = d[a] or ""
                d["arama"] = ara_anahtari(" ".join(
                    (d["isim"], d["deger"], d["kategori"], d["konum"], d["notlar"])))
                liste.append(d)
            liste.sort(key=lambda d: (dogal_sira(d["konum"] or "~"),
                                      d["kategori"].casefold(), d["isim"].casefold(),
                                      dogal_sira(d["deger"])))
            self._onbellek = liste
        return self._onbellek

    def komponent(self, kid: int) -> dict | None:
        for k in self.komponentler():
            if k["id"] == kid:
                return k
        return None

    def komponent_ekle(self, isim, deger, kategori_id, miktar, konum, notlar, min_stok=0) -> int:
        cur = self.bag.execute(
            "INSERT INTO komponentler (isim,deger,kategori,miktar,konum,notlar,min_stok,guncelleme) "
            "VALUES (?,?,?,?,?,?,?,datetime('now','localtime'))",
            (isim, deger, kategori_id, miktar, konum_duzelt(konum), notlar, min_stok))
        self._degisti()
        return cur.lastrowid

    def komponent_guncelle(self, kid, isim, deger, kategori_id, miktar, konum, notlar, min_stok=0):
        self.bag.execute(
            "UPDATE komponentler SET isim=?,deger=?,kategori=?,miktar=?,konum=?,notlar=?,"
            "min_stok=?,guncelleme=datetime('now','localtime') WHERE id=?",
            (isim, deger, kategori_id, miktar, konum_duzelt(konum), notlar, min_stok, kid))
        self._degisti()

    def komponent_sil(self, kid: int):
        self.bag.execute("DELETE FROM komponentler WHERE id=?", (kid,))
        self._degisti()

    def miktar_degistir(self, kid: int, fark: int) -> int:
        self.bag.execute(
            "UPDATE komponentler SET miktar=MAX(0, miktar+?), "
            "guncelleme=datetime('now','localtime') WHERE id=?", (fark, kid))
        self.bag.commit()
        yeni = self.bag.execute("SELECT miktar FROM komponentler WHERE id=?", (kid,)).fetchone()[0]
        # Önbelleği yeniden kurmadan yerinde güncelle (hızlı)
        k = self.komponent(kid) if self._onbellek is not None else None
        if k:
            k["miktar"] = yeni
        return yeni

    def kutular(self) -> list[dict]:
        ozet: dict[str, dict] = {}
        for k in self.komponentler():
            ad = k["konum"] or "Konumsuz"
            o = ozet.setdefault(ad, {"konum": ad, "cesit": 0, "adet": 0, "bitti": 0,
                                     "kategoriler": {}})
            o["cesit"] += 1
            o["adet"] += k["miktar"]
            o["bitti"] += 1 if k["miktar"] == 0 else 0
            kat = k["kategori"] or "Kategorisiz"
            o["kategoriler"][kat] = o["kategoriler"].get(kat, 0) + 1
        return sorted(ozet.values(), key=lambda o: dogal_sira(o["konum"]))

    def konumlar(self) -> list[str]:
        return [o["konum"] for o in self.kutular() if o["konum"] != "Konumsuz"]

    # ── Projeler & BOM ────────────────────────────────────────────
    def projeler(self) -> list[dict]:
        rows = self.bag.execute("""
            SELECT p.*, COUNT(b.id) AS kalem,
                   COALESCE(SUM(CASE WHEN b.dusuruldu=0 AND k.miktar < b.miktar THEN 1 ELSE 0 END),0) AS eksik
            FROM projeler p
            LEFT JOIN proje_bom b ON b.proje_id = p.id
            LEFT JOIN komponentler k ON k.id = b.komponent_id
            GROUP BY p.id ORDER BY p.durum='Tamamlandı', p.tarih DESC
        """).fetchall()
        return [dict(r) for r in rows]

    def proje_ekle(self, isim: str, aciklama: str = "") -> int:
        cur = self.bag.execute("INSERT INTO projeler (isim,aciklama) VALUES (?,?)", (isim, aciklama))
        self.bag.commit()
        return cur.lastrowid

    def proje_guncelle(self, pid: int, isim: str, aciklama: str):
        self.bag.execute("UPDATE projeler SET isim=?, aciklama=? WHERE id=?", (isim, aciklama, pid))
        self.bag.commit()

    def proje_sil(self, pid: int):
        self.bag.execute("DELETE FROM projeler WHERE id=?", (pid,))
        self.bag.commit()

    def proje_durum(self, pid: int, durum: str):
        self.bag.execute("UPDATE projeler SET durum=? WHERE id=?", (durum, pid))
        self.bag.commit()

    def bom(self, pid: int) -> list[dict]:
        rows = self.bag.execute("""
            SELECT b.id, b.komponent_id, b.miktar, b.dusuruldu,
                   k.isim, k.deger, k.konum, k.miktar AS stok,
                   COALESCE(kat.isim,'') AS kategori
            FROM proje_bom b
            JOIN komponentler k ON k.id = b.komponent_id
            LEFT JOIN kategoriler kat ON kat.id = k.kategori
            WHERE b.proje_id = ?
            ORDER BY kat.isim, k.isim
        """, (pid,)).fetchall()
        return [dict(r) for r in rows]

    def bom_ekle(self, pid: int, kid: int, miktar: int):
        mevcut = self.bag.execute(
            "SELECT id FROM proje_bom WHERE proje_id=? AND komponent_id=? AND dusuruldu=0",
            (pid, kid)).fetchone()
        if mevcut:
            self.bag.execute("UPDATE proje_bom SET miktar=miktar+? WHERE id=?", (miktar, mevcut["id"]))
        else:
            self.bag.execute("INSERT INTO proje_bom (proje_id,komponent_id,miktar) VALUES (?,?,?)",
                             (pid, kid, miktar))
        self.bag.commit()

    def bom_miktar(self, bid: int, miktar: int):
        self.bag.execute("UPDATE proje_bom SET miktar=? WHERE id=? AND dusuruldu=0", (miktar, bid))
        self.bag.commit()

    def bom_sil(self, bid: int):
        self.bag.execute("DELETE FROM proje_bom WHERE id=?", (bid,))
        self.bag.commit()

    def stok_dusur(self, bid: int) -> tuple[bool, str]:
        k = self.bag.execute("""
            SELECT b.miktar, b.dusuruldu, b.komponent_id, k.miktar AS stok, k.isim
            FROM proje_bom b JOIN komponentler k ON k.id=b.komponent_id WHERE b.id=?""",
                             (bid,)).fetchone()
        if not k:
            return False, "Kalem bulunamadı."
        if k["dusuruldu"]:
            return False, f"{k['isim']}: zaten stoktan düşülmüş."
        if k["stok"] < k["miktar"]:
            return False, f"{k['isim']}: yetersiz stok ({k['stok']}/{k['miktar']})."
        self.bag.execute("UPDATE komponentler SET miktar=miktar-? WHERE id=?",
                         (k["miktar"], k["komponent_id"]))
        self.bag.execute("UPDATE proje_bom SET dusuruldu=1 WHERE id=?", (bid,))
        self._degisti()
        return True, f"{k['isim']}: {k['miktar']} adet stoktan düşüldü."

    def stoka_iade(self, bid: int) -> tuple[bool, str]:
        k = self.bag.execute("""
            SELECT b.miktar, b.dusuruldu, b.komponent_id, k.isim
            FROM proje_bom b JOIN komponentler k ON k.id=b.komponent_id WHERE b.id=?""",
                             (bid,)).fetchone()
        if not k:
            return False, "Kalem bulunamadı."
        if not k["dusuruldu"]:
            return False, f"{k['isim']}: henüz stoktan düşülmemiş."
        self.bag.execute("UPDATE komponentler SET miktar=miktar+? WHERE id=?",
                         (k["miktar"], k["komponent_id"]))
        self.bag.execute("UPDATE proje_bom SET dusuruldu=0 WHERE id=?", (bid,))
        self._degisti()
        return True, f"{k['isim']}: {k['miktar']} adet stoğa iade edildi."

    # ── İstek listesi ─────────────────────────────────────────────
    def istekler(self) -> list[dict]:
        return [dict(r) for r in self.bag.execute(
            "SELECT * FROM istek_listesi ORDER BY tarih DESC, id DESC")]

    def istek_ekle(self, isim: str, notlar: str = "", adet: int = 1):
        self.bag.execute("INSERT INTO istek_listesi (isim,notlar,adet) VALUES (?,?,?)",
                         (isim, notlar, adet))
        self.bag.commit()

    def istek_sil(self, iid: int):
        self.bag.execute("DELETE FROM istek_listesi WHERE id=?", (iid,))
        self.bag.commit()

    # ── İstatistik ────────────────────────────────────────────────
    def ozet(self) -> dict:
        liste = self.komponentler()
        return {
            "cesit": len(liste),
            "adet": sum(k["miktar"] for k in liste),
            "bitti": sum(1 for k in liste if k["miktar"] == 0),
            "az": sum(1 for k in liste if 0 < k["miktar"] <= k["min_stok"]),
            "kutu": len({k["konum"] for k in liste if k["konum"]}),
            "proje": self.bag.execute("SELECT COUNT(*) FROM projeler WHERE durum='Aktif'").fetchone()[0],
            "istek": self.bag.execute("SELECT COUNT(*) FROM istek_listesi").fetchone()[0],
        }

    # ── CSV ───────────────────────────────────────────────────────
    BASLIKLAR = ["ID", "İsim", "Değer/Model", "Kategori", "Miktar", "Konum",
                 "Notlar", "Min. Stok", "Ekleme Tarihi"]

    def csv_aktar(self, dosya: str, satirlar: list[dict] | None = None) -> int:
        satirlar = self.komponentler() if satirlar is None else satirlar
        with open(dosya, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(self.BASLIKLAR)
            for k in satirlar:
                w.writerow([k["id"], k["isim"], k["deger"], k["kategori"], k["miktar"],
                            k["konum"], k["notlar"], k["min_stok"], k["ekleme_tarihi"]])
        return len(satirlar)

    def csv_ice_aktar(self, dosya: str) -> tuple[int, int]:
        """CSV'den komponent ekler. Birebir aynısı zaten varsa atlar. (eklenen, atlanan)"""
        with open(dosya, encoding="utf-8-sig", newline="") as f:
            ornek = f.read(4096)
            f.seek(0)
            try:
                lehce = csv.Sniffer().sniff(ornek, delimiters=",;\t")
            except csv.Error:
                lehce = csv.excel
            okuyucu = csv.DictReader(f, dialect=lehce)
            satirlar = list(okuyucu)

        def al(s, *adlar):
            for a in adlar:
                for anahtar, deger in s.items():
                    if anahtar and ara_anahtari(anahtar.strip()) == ara_anahtari(a):
                        return (deger or "").strip()
            return ""

        mevcut = {(ara_anahtari(k["isim"]), ara_anahtari(k["deger"]), ara_anahtari(k["konum"]),
                   ara_anahtari(k["notlar"])) for k in self.komponentler()}
        eklenen = atlanan = 0
        for s in satirlar:
            isim = al(s, "İsim", "isim", "name")
            if not isim:
                continue
            deger = al(s, "Değer/Model", "deger", "value")
            konum = konum_duzelt(al(s, "Konum", "konum", "location", "kutu"))
            notlar = al(s, "Notlar", "notlar", "notes")
            anahtar = (ara_anahtari(isim), ara_anahtari(deger), ara_anahtari(konum), ara_anahtari(notlar))
            if anahtar in mevcut:
                atlanan += 1
                continue
            try:
                miktar = max(0, int(float(al(s, "Miktar", "miktar", "qty") or 0)))
            except ValueError:
                miktar = 0
            try:
                min_stok = max(0, int(float(al(s, "Min. Stok", "min_stok") or 0)))
            except ValueError:
                min_stok = 0
            kat_id = self.kategori_id(al(s, "Kategori", "kategori", "category"), olustur=True)
            self.bag.execute(
                "INSERT INTO komponentler (isim,deger,kategori,miktar,konum,notlar,min_stok) "
                "VALUES (?,?,?,?,?,?,?)", (isim, deger, kat_id, miktar, konum, notlar, min_stok))
            mevcut.add(anahtar)
            eklenen += 1
        self._degisti()
        return eklenen, atlanan

    def kapat(self):
        try:
            self.bag.commit()
            self.bag.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        finally:
            self.bag.close()

