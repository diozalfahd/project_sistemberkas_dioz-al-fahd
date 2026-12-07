# Data Compression Tools

Aplikasi kompresi dan dekompresi **file & folder** menggunakan tiga algoritma yang diimplementasikan sendiri dari nol (tanpa library kompresi bawaan): **RLE**, **Huffman**, dan **LZ77**.

## Fitur

- Kompresi dan dekompresi file (bisa banyak file sekaligus)
- Kompresi folder beserta seluruh isinya; dekompresi folder menghasilkan file `.zip`
- Tiga algoritma yang bisa dipilih: RLE, Huffman, LZ77
- Verifikasi otomatis saat kompresi file: hasil didekompresi lagi dan dicocokkan dengan data asli
- Perbandingan ketiga algoritma pada satu file (ukuran, rasio, waktu)
- Analisis file (jumlah jenis byte dan entropy Shannon)
- Nama file hasil tidak menimpa file lama (otomatis diberi awalan angka, misalnya `1_tugas.txt.huff`)
- Tampilan antarmuka gelap (dark mode)

## Algoritma

| Algoritma | Ekstensi | Cara kerja singkat |
|-----------|----------|--------------------|
| RLE | `.rle` | Mengganti byte yang berulang dengan pasangan (jumlah, byte), maksimal 255 per pasangan. Cocok untuk data dengan banyak pengulangan. |
| Huffman | `.huff` | Memberi kode biner pendek untuk byte yang sering muncul dan kode panjang untuk yang jarang. |
| LZ77 | `.kres` | Mencari rangkaian data yang pernah muncul sebelumnya dan menggantinya dengan referensi (jarak, panjang). |

## Format File Hasil

- **File**: header `COMP` + 1 byte kode algoritma (`R` / `H` / `L`) + ukuran asli (8 byte) + data terkompresi.
- **Folder**: header `FOLD` + arsip ZIP (tanpa kompresi ZIP) berisi file-file yang masing-masing sudah dikompresi dengan algoritma pilihan.

## Struktur Folder

```
apk/
├── app.py          # Program utama (algoritma + aplikasi)
├── static/         # File tampilan web
│   ├── code.js
│   └── style.css
├── templates/      # Halaman HTML (tampilan web)
├── uploads/        # Penyimpanan file unggahan (tampilan web)
└── hasil/          # Hasil kompresi dan dekompresi (dibuat otomatis)
```

## Persyaratan

- Python 3.8 atau lebih baru
- Tkinter (sudah termasuk pada instalasi Python standar di Windows)
- Tidak ada library tambahan yang perlu dipasang

## Cara Menjalankan

```bash
python app.py
```

## Cara Pakai

1. Pilih drive atau folder pada panel kiri.
2. Pilih satu atau beberapa file pada panel tengah.
3. Pilih algoritma pada panel Pengaturan.
4. Klik tombol proses:
   - **Kompres File Terpilih**: mengompres file yang dipilih
   - **Kompres Folder Terpilih**: mengompres folder yang sedang dibuka
   - **Dekompres File Terpilih**: mengembalikan file hasil kompresi (hasil kompresi folder dikembalikan sebagai `.zip`)
   - **Bandingkan Algoritma**: membandingkan RLE, Huffman, dan LZ77 (file maksimal 1 MB)
   - **Analisis File**: melihat entropy dan jumlah jenis byte
5. Klik **Buka Folder Hasil** untuk melihat file keluaran.

Contoh: `tugas.txt` dikompres dengan Huffman menjadi `tugas.txt.huff`, lalu didekompresi kembali menjadi `tugas.txt`. Semua hasil disimpan di folder `hasil/`.

## Catatan

- Implementasi LZ77 bersifat sederhana (jendela pencarian 255 byte) sehingga lambat untuk file besar.
- Hasil kompresi bisa lebih besar dari file asli, terutama untuk data yang sudah terkompresi (JPG, MP4, ZIP) atau berentropy tinggi. RLE pada data tanpa pengulangan bisa menjadi hingga dua kali lipat.
- Saat mengompres folder, file yang berada di dalam folder `hasil/` dilewati.

## Lisensi

Belum ditentukan.
