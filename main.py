"""dup-finder - cari file duplikat di folder, pakai isi bukan nama.

Contoh:
  python3 main.py --demo
  python3 main.py ~/Download
  python3 main.py /media/foto --minimal 1048576 --json
  python3 main.py /data --pola "*.jpg" --daftar-hapus hapus.txt
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

import dup_finder as df


def demo() -> int:
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        (d / "sub").mkdir()
        # dua file isinya beda tapi ukurannya KEMBAR -> nol boleh dilaporkan
        (d / "a.bin").write_bytes(b"A" * 4096)
        (d / "b.bin").write_bytes(b"B" * 4096)
        # tiga salinan isi sama, nama beda-beda -> harus ketangkep
        for nama in ("laporan.pdf", "sub/laporan (copy).pdf", "sub/laporan backup.pdf"):
            (d / nama).write_bytes(b"ISI LAPORAN SAMA\n" * 500)
        (d / "satu.txt").write_text("unik, nol ada kembarannya")

        grup = df.duplikat(d)
        print(f"folder uji : {td}")
        print(f"file diuji : {sum(1 for _ in df.telusuri(d))}")
        print(f"grup kembar: {len(grup)}")
        for i, g in enumerate(grup, 1):
            ukuran = df.ukuran_manusia(g[0].stat().st_size)
            print(f"  grup {i} ({len(g)} file, {ukuran}/file):")
            for p in g:
                print(f"    {p.relative_to(d)}")
        r = df.ringkas(grup)
        print("ringkasan  :", json.dumps(r))
        print("\ncatatan: a.bin & b.bin ukurannya sama (4096 B) tapi isinya beda,")
        print("         dan memang NOL dilaporkan. Pembandingan pakai hash penuh.")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="dup-finder", description="Cari file duplikat pakai hash.")
    ap.add_argument("folder", nargs="?", help="folder yang mau diperiksa")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--minimal", type=int, default=1, help="abaikan file lebih kecil dari ini (byte)")
    ap.add_argument("--pola", help='filter nama, mis. "*.jpg"')
    ap.add_argument("--hash", default="sha256", choices=["sha256", "sha1", "md5", "blake2b"])
    ap.add_argument("--tanpa-tersembunyi", action="store_true", help="lewati file/folder berawalan titik")
    ap.add_argument("--daftar-hapus", metavar="FILE", help="tulis daftar salinan berlebih ke file (NOL menghapus apa pun)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    if a.demo:
        return demo()
    if not a.folder:
        ap.print_help()
        return 0

    akar = Path(a.folder).expanduser()
    if not akar.is_dir():
        print(f"salah: {akar} bukan folder", file=sys.stderr)
        return 2

    grup = df.duplikat(akar, algo=a.hash, minimal=a.minimal, pola=a.pola,
                       ikut_tersembunyi=not a.tanpa_tersembunyi)
    r = df.ringkas(grup)

    if a.json:
        print(json.dumps({
            "folder": str(akar),
            "hash": a.hash,
            **r,
            "hemat_manusia": df.ukuran_manusia(r["hemat_byte"]),
            "grup_file": [[str(p) for p in g] for g in grup],
        }, indent=2, ensure_ascii=False))
    else:
        print(f"folder      : {akar}")
        print(f"grup kembar : {r['grup']}")
        print(f"file kembar : {r['file_kembar']} (salinan berlebih: {r['salinan_berlebih']})")
        print(f"bisa hemat  : {df.ukuran_manusia(r['hemat_byte'])}")
        for i, g in enumerate(grup, 1):
            print(f"  grup {i} - {len(g)} file, {df.ukuran_manusia(g[0].stat().st_size)}/file")
            for p in g:
                print(f"    {p}")

    if a.daftar_hapus and grup:
        # tulis semua KECUALI yang pertama di tiap grup (yang disimpan)
        baris = [str(p) for g in grup for p in g[1:]]
        Path(a.daftar_hapus).write_text("\n".join(baris) + "\n", encoding="utf-8")
        print(f"\ndaftar {len(baris)} salinan berlebih ditulis ke {a.daftar_hapus}")
        print("cek dulu isinya; tool ini NOL menghapus apa pun.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
