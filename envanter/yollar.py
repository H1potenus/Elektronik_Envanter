"""Dosya yolları: veri klasörü ve paketlenmiş kaynaklar."""
import os
import sys
from pathlib import Path

DB_ADI = "inventory.db"


def program_klasoru() -> Path:
    """.exe'nin (ya da betiğin) bulunduğu klasör."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def kaynak(goreli: str) -> Path:
    """PyInstaller paketinin içindeki (veya kaynak koddaki) bir dosya."""
    taban = Path(getattr(sys, "_MEIPASS", program_klasoru()))
    return taban / goreli


def veri_klasoru() -> Path:
    """
    Veritabanının tutulacağı klasör.

    - Programın yanında inventory.db varsa (ya da 'portable' adlı bir dosya)
      taşınabilir mod: veriler programla aynı klasörde durur.
    - Aksi halde: %LOCALAPPDATA%/ElektronikEnvanter
    """
    yer = program_klasoru()
    if (yer / DB_ADI).exists() or (yer / "portable").exists():
        return yer
    taban = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "share")
    klasor = Path(taban) / "ElektronikEnvanter"
    klasor.mkdir(parents=True, exist_ok=True)
    return klasor


def db_yolu() -> Path:
    return veri_klasoru() / DB_ADI


def ayarlar_oku() -> dict:
    import json
    try:
        return json.loads((veri_klasoru() / "ayarlar.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def ayar_yaz(anahtar: str, deger):
    import json
    ayarlar = ayarlar_oku()
    ayarlar[anahtar] = deger
    try:
        (veri_klasoru() / "ayarlar.json").write_text(
            json.dumps(ayarlar, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass
