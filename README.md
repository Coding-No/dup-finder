# dup-finder

Nyari file duplikat di folder gede — yang namanya beda tapi isinya sama persis.
Biasa ketemu kasus begini: `laporan.pdf`, `laporan (copy).pdf`, dan
`laporan backup.pdf` di folder beda-beda, isinya satu file yang sama. Folder
foto pun sama, sekali copy dari HP langsung jadi dua.

Murni Python 3 standard library. Nol install, nol dependency.

## Cara kerjanya

Ngebandingin file pakai isinya (hash SHA-256), bukan namanya. Biar nol lambat
di folder gede, ada dua tahap:

1. Kelompokkan per **ukuran**. Dua file yang ukurannya beda mustahil kembar,
   jadi mereka nol perlu di-hash.
2. Cuma kelompok yang ukurannya sama yang di-hash penuh dan dibandingkan.

Hasilnya sama akuratnya dengan nge-hash semua file, tapi kalau sebagian besar
file ukurannya unik (kasus umum), kerjanya jauh lebih ringan.

## Pakai

```bash
python3 main.py --demo                      # lihat cara kerjanya pakai data sungguhan
python3 main.py ~/Download                  # cek satu folder
python3 main.py /media/foto --minimal 1048576   # lewati file < 1 MB
python3 main.py /data --pola "*.jpg"        # cuma file jpg
python3 main.py /data --tanpa-tersembunyi   # lewati file berawalan titik
python3 main.py /data --json                # output JSON, enak buat skrip
python3 main.py /data --daftar-hapus hapus.txt  # tulis kandidat, JANGAN hapus
```

## Soal hapus file

Tool ini **nol menghapus apa pun**. Nol ada flag `--hapus`, dan memang sengaja:
auto-hapus file itu urusan penting, jangan diserahkan ke tool yang jawabannya
cuma "mirip". `--daftar-hapus` cuma nulis daftar salinan berlebih (semuanya
kecuali yang pertama di tiap grup) ke file teks — lu yang periksa, lu yang
putuskan.

## Tes

```bash
python3 -m pytest -q     # 15 passed
```

Tesnya termasuk kasus yang sengaja nipu: dua file ukurannya persis sama tapi
isinya beda (nol boleh dilaporkan), file kosong, symlink rusak, dan file
tersembunyi.

## Lisensi

MIT — bebas dipakai, diubah, dijual.
