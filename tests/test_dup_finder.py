import os
from pathlib import Path

import pytest

import dup_finder as df


def buat(tmp_path, nama, isi):
    p = tmp_path / nama
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(isi)
    return p


def test_ukuran_sama_isi_beda_nol_dilaporkan(tmp_path):
    buat(tmp_path, "a.raw", b"A" * 2048)
    buat(tmp_path, "b.raw", b"B" * 2048)
    assert df.duplikat(tmp_path) == []


def test_isi_sama_nama_beda_dilaporkan(tmp_path):
    buat(tmp_path, "satu.txt", b"isi yang sama\n" * 100)
    buat(tmp_path, "dua.txt", b"isi yang sama\n" * 100)
    g = df.duplikat(tmp_path)
    assert len(g) == 1
    assert [p.name for p in g[0]] == ["dua.txt", "satu.txt"]


def test_rekursif_ikut_subfolder(tmp_path):
    buat(tmp_path, "x/laporan.pdf", b"kontrak\n" * 300)
    buat(tmp_path, "y/z/laporan-copy.pdf", b"kontrak\n" * 300)
    g = df.duplikat(tmp_path)
    assert len(g) == 1 and len(g[0]) == 2


def test_tiga_salinan_jadi_satu_grup(tmp_path):
    for n in ("a.bin", "b.bin", "c.bin"):
        buat(tmp_path, n, b"ZZZ" * 512)
    g = df.duplikat(tmp_path)
    assert len(g) == 1 and len(g[0]) == 3


def test_minimal_menyaring_file_kecil(tmp_path):
    buat(tmp_path, "a.txt", b"kecil")
    buat(tmp_path, "b.txt", b"kecil")
    assert len(df.duplikat(tmp_path)) == 1
    assert df.duplikat(tmp_path, minimal=100) == []


def test_pola_glob(tmp_path):
    buat(tmp_path, "p.jpg", b"gambar" * 200)
    buat(tmp_path, "q.jpg", b"gambar" * 200)
    buat(tmp_path, "r.txt", b"gambar" * 200)
    g = df.duplikat(tmp_path, pola="*.jpg")
    assert len(g) == 1 and all(p.suffix == ".jpg" for p in g[0])


def test_tanpa_tersembunyi(tmp_path):
    buat(tmp_path, ".cache", b"data" * 400)
    buat(tmp_path, "biasa", b"data" * 400)
    assert len(df.duplikat(tmp_path)) == 1
    assert df.duplikat(tmp_path, ikut_tersembunyi=False) == []


def test_hash_penuh_cocok_vektor_bawaan(tmp_path):
    p = buat(tmp_path, "abc.bin", b"abc")
    assert df.hash_penuh(p, "sha256") == (
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
    assert df.hash_penuh(p, "md5") == "900150983cd24fb0d6963f7d28e17f72"


def test_sidik_cepat_beda_kalau_ekor_beda(tmp_path):
    a = buat(tmp_path, "a.bin", b"X" * 70000 + b"AAA")
    b = buat(tmp_path, "b.bin", b"X" * 70000 + b"BBB")
    assert df.sidik_cepat(a) != df.sidik_cepat(b)


def test_sidik_cepat_sama_untuk_isi_identik(tmp_path):
    a = buat(tmp_path, "a.bin", b"Y" * 200000)
    b = buat(tmp_path, "b.bin", b"Y" * 200000)
    assert df.sidik_cepat(a) == df.sidik_cepat(b)


def test_file_kosong_ikut_terdeteksi(tmp_path):
    buat(tmp_path, "e1", b"")
    buat(tmp_path, "e2", b"")
    g = df.duplikat(tmp_path, minimal=0)
    assert len(g) == 1 and len(g[0]) == 2


def test_ringkas_dan_hemat(tmp_path):
    for n in ("a", "b", "c"):
        buat(tmp_path, n, b"P" * 1000)
    buat(tmp_path, "unik", b"Q" * 1000 + b"R")
    g = df.duplikat(tmp_path)
    r = df.ringkas(g)
    assert r["grup"] == 1 and r["file_kembar"] == 3 and r["salinan_berlebih"] == 2
    assert r["hemat_byte"] == 2000


def test_ringkas_kosong():
    assert df.ringkas([])["grup"] == 0 and df.ringkas([])["hemat_byte"] == 0


def test_ukuran_manusia():
    assert df.ukuran_manusia(512) == "512 B"
    assert df.ukuran_manusia(2048) == "2.0 KB"
    assert df.ukuran_manusia(5 * 1024 * 1024) == "5.0 MB"


def test_telusuri_lewati_yang_bukan_file(tmp_path):
    buat(tmp_path, "nyata.txt", b"ada isinya")
    os.symlink(str(tmp_path / "hilang"), str(tmp_path / "nyambung"))
    nama = [p.name for p in df.telusuri(tmp_path)]
    assert "nyata.txt" in nama
