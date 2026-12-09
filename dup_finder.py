"""Inti dup-finder: cari file duplikat pakai isi (hash), bukan nama.

Dua tahap biar cepat di folder gede:
  1. kelompokkan per UKURAN (file yang ukurannya beda mustahil kembar) -> hash nol perlu
  2. cuma kelompok yang ukurannya sama yang di-hash penuh, baru dibandingkan
Hasilnya sama akuratnya dengan hash semua file, tapi jauh lebih cepat kalau
sebagian besar file ukurannya unik.
"""
from __future__ import annotations

import hashlib
import os
from collections import defaultdict
from pathlib import Path

POTONGAN = 1024 * 1024          # 1 MiB per baca
SAMPEL = 64 * 1024              # 64 KiB buat sidik cepat


def hash_penuh(path, algo: str = "sha256") -> str:
    h = hashlib.new(algo)
    with open(path, "rb") as f:
        while True:
            b = f.read(POTONGAN)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def sidik_cepat(path, algo: str = "blake2b") -> str:
    """Hash ukuran + potongan kepala & ekor. Cepat, tebakannya kuat."""
    ukuran = os.path.getsize(path)
    h = hashlib.new(algo)
    h.update(str(ukuran).encode())
    with open(path, "rb") as f:
        h.update(f.read(SAMPEL))
        # cukup > SAMPEL: kalau ukuran cuma sedikit di atas SAMPEL, head & ekor
        # boleh tumpang tindih — hasilnya tetap deterministik dan tetap menangkap ekor
        if ukuran > SAMPEL:
            f.seek(-SAMPEL, os.SEEK_END)
            h.update(f.read(SAMPEL))
    return h.hexdigest()


def telusuri(folder, minimal: int = 1, pola=None, ikut_tersembunyi: bool = True):
    """Hasilkan file di bawah folder (rekursif). `pola` = glob nama, mis. '*.jpg'."""
    folder = Path(folder)
    for akar, dirs, files in os.walk(folder):
        if not ikut_tersembunyi:
            dirs[:] = [d for d in dirs if not d.startswith(".")]
        for n in files:
            if not ikut_tersembunyi and n.startswith("."):
                continue
            p = Path(akar) / n
            if pola is not None and not p.match(pola):
                continue
            try:
                if p.is_file() and p.stat().st_size >= minimal:
                    yield p
            except OSError:
                continue


def duplikat(folder, algo: str = "sha256", minimal: int = 1, pola=None,
             ikut_tersembunyi: bool = True) -> list:
    """Kembalikan daftar grup file kembar; tiap grup list berisi >= 2 Path."""
    # tahap 1: per ukuran
    per_ukuran = defaultdict(list)
    for p in telusuri(folder, minimal, pola, ikut_tersembunyi):
        try:
            per_ukuran[p.stat().st_size].append(p)
        except OSError:
            continue

    # tahap 2: cuma kelompok yang lebih dari 1 file
    grup = []
    for ukuran, kandidat in per_ukuran.items():
        if len(kandidat) < 2:
            continue
        per_hash = defaultdict(list)
        for p in kandidat:
            try:
                per_hash[hash_penuh(p, algo)].append(p)
            except OSError:
                continue
        for _, isi in per_hash.items():
            if len(isi) >= 2:
                grup.append(sorted(isi))
    grup.sort(key=lambda g: (-len(g), str(g[0])))
    return grup


def hemat_byte(grup) -> int:
    """Perkiraan ruang yang bisa dihemat: semua salinan kecuali satu."""
    total = 0
    for g in grup:
        try:
            total += g[0].stat().st_size * (len(g) - 1)
        except OSError:
            continue
    return total


def ringkas(grup) -> dict:
    jml_file = sum(len(g) for g in grup)
    return {
        "grup": len(grup),
        "file_kembar": jml_file,
        "salinan_berlebih": jml_file - len(grup) if grup else 0,
        "hemat_byte": hemat_byte(grup),
    }


def ukuran_manusia(n: int) -> str:
    satuan = ["B", "KB", "MB", "GB", "TB"]
    x = float(n)
    for s in satuan:
        if x < 1024 or s == satuan[-1]:
            return f"{x:.1f} {s}" if s != "B" else f"{int(x)} B"
        x /= 1024
    return f"{n} B"
