import heapq
import io
import math
import os
import struct
import subprocess
import sys
import time
import tkinter as tk
import zipfile
from pathlib import Path
from tkinter import messagebox, ttk

APP_TITLE = "Data Compression Tools"
FOLDER_HASIL = Path(__file__).resolve().parent / "hasil"
EKSTENSI = {
    "RLE": ".rle",
    "Huffman": ".huff",
    "LZ77": ".kres"
}
FOLDER_HASIL.mkdir(exist_ok=True)

FONT = "Segoe UI"
WARNA = {
    "latar": "#090d16",
    "panel": "#111725",
    "kartu": "#1a2233",
    "garis": "#283248",
    "teks": "#eef2f8",
    "teks_lembut": "#c5cee0",
    "redup": "#8591aa",
    "aksen": "#6366f1",
    "aksen_hover": "#7578f5",
    "aksen_teks": "#a5b4fc",
    "pilihan": "#3730a3",
    "hijau": "#0f766e",
    "hijau_hover": "#128c82",
}


# ============================================================
# ALGORITMA RLE (Run Length Encoding)
# ============================================================

def rle_compress(data):
    hasil = bytearray()
    i = 0

    while i < len(data):
        jumlah = 1

        # Hitung byte yang sama dan berurutan (maksimal 255)
        while i + jumlah < len(data) and jumlah < 255:
            if data[i + jumlah] != data[i]:
                break
            jumlah += 1

        hasil.append(jumlah)
        hasil.append(data[i])
        i += jumlah

    return bytes(hasil)


def rle_decompress(data):
    if len(data) % 2 != 0:
        raise ValueError("Data RLE tidak valid")

    hasil = bytearray()
    i = 0

    while i < len(data):
        jumlah = data[i]
        karakter = data[i + 1]

        if jumlah == 0:
            raise ValueError("Data RLE tidak valid")

        for ulang in range(jumlah):
            hasil.append(karakter)

        i += 2

    return bytes(hasil)


# ============================================================
# ALGORITMA HUFFMAN
# ============================================================

class Node:
    """Satu simpul pada pohon Huffman."""

    def __init__(self, frekuensi, urutan, karakter=None, kiri=None, kanan=None):
        self.frekuensi = frekuensi
        self.urutan = urutan
        self.karakter = karakter
        self.kiri = kiri
        self.kanan = kanan

    # Dipakai heapq untuk membandingkan dua node
    def __lt__(self, lain):
        if self.frekuensi == lain.frekuensi:
            return self.urutan < lain.urutan
        return self.frekuensi < lain.frekuensi

    def adalah_daun(self):
        return self.karakter is not None


def hitung_frekuensi(data):
    tabel = [0] * 256
    for byte in data:
        tabel[byte] += 1
    return tabel


def buat_pohon(tabel):
    antrian = []
    urutan = 0

    # Setiap karakter yang muncul menjadi satu daun
    for karakter in range(256):
        if tabel[karakter] > 0:
            daun = Node(tabel[karakter], urutan, karakter)
            heapq.heappush(antrian, daun)
            urutan += 1

    # Gabungkan dua node terkecil sampai tersisa satu (akar)
    while len(antrian) > 1:
        kiri = heapq.heappop(antrian)
        kanan = heapq.heappop(antrian)
        total = kiri.frekuensi + kanan.frekuensi
        induk = Node(total, urutan, kiri=kiri, kanan=kanan)
        heapq.heappush(antrian, induk)
        urutan += 1

    return antrian[0]


def buat_kode(node, awalan, daftar_kode):
    # Telusuri pohon secara rekursif: kiri = 0, kanan = 1
    if node.adalah_daun():
        if awalan == "":
            awalan = "0"
        daftar_kode[node.karakter] = awalan
        return

    buat_kode(node.kiri, awalan + "0", daftar_kode)
    buat_kode(node.kanan, awalan + "1", daftar_kode)


def huffman_compress(data):
    tabel = hitung_frekuensi(data)
    header = struct.pack(">256I", *tabel)

    if len(data) == 0:
        return header

    pohon = buat_pohon(tabel)
    daftar_kode = {}
    buat_kode(pohon, "", daftar_kode)

    potongan = []
    for byte in data:
        potongan.append(daftar_kode[byte])
    bit = "".join(potongan)

    # Tambahkan 0 di akhir supaya panjang bit kelipatan 8
    while len(bit) % 8 != 0:
        bit += "0"

    hasil = bytearray()
    for i in range(0, len(bit), 8):
        hasil.append(int(bit[i:i + 8], 2))

    return header + bytes(hasil)


def huffman_decompress(data, ukuran_asli):
    if len(data) < 1024:
        raise ValueError("Data Huffman tidak valid")

    tabel = struct.unpack(">256I", data[:1024])

    if sum(tabel) != ukuran_asli:
        raise ValueError("Ukuran data Huffman tidak cocok")

    if ukuran_asli == 0:
        return b""

    pohon = buat_pohon(tabel)

    # Kasus khusus: isi file hanya satu jenis karakter
    if pohon.adalah_daun():
        return bytes([pohon.karakter]) * ukuran_asli

    hasil = bytearray()
    node = pohon

    for byte in data[1024:]:
        for bit in format(byte, "08b"):
            if bit == "0":
                node = node.kiri
            else:
                node = node.kanan

            if node.adalah_daun():
                hasil.append(node.karakter)
                node = pohon

                if len(hasil) == ukuran_asli:
                    return bytes(hasil)

    raise ValueError("Data Huffman tidak lengkap")


# ============================================================
# ALGORITMA LZ77
# ============================================================

def lz77_compress(data):
    hasil = bytearray()
    i = 0
    while i < len(data):
        jarak_terbaik = 0
        panjang_terbaik = 0
        awal = max(0, i - 255)
        for j in range(awal, i):
            panjang = 0
            while i + panjang < len(data) and j + panjang < i and panjang < 255:
                if data[j + panjang] != data[i + panjang]:
                    break
                panjang += 1
            if panjang > panjang_terbaik:
                panjang_terbaik = panjang
                jarak_terbaik = i - j
        if panjang_terbaik >= 3:
            hasil.extend([1, jarak_terbaik, panjang_terbaik])
            i += panjang_terbaik
        else:
            hasil.extend([0, data[i]])
            i += 1
    return bytes(hasil)


def lz77_decompress(data):
    hasil = bytearray()
    i = 0
    while i < len(data):
        tipe = data[i]
        i += 1
        if tipe == 0:
            if i >= len(data):
                raise ValueError("Data LZ77 tidak lengkap")
            hasil.append(data[i])
            i += 1
        elif tipe == 1:
            if i + 1 >= len(data):
                raise ValueError("Data LZ77 tidak lengkap")
            jarak = data[i]
            panjang = data[i + 1]
            i += 2
            if jarak == 0 or jarak > len(hasil) or panjang == 0:
                raise ValueError("Data LZ77 tidak valid")
            for _ in range(panjang):
                hasil.append(hasil[-jarak])
        else:
            raise ValueError("Tipe data LZ77 tidak dikenal")
    return bytes(hasil)


# ============================================================
# PROSES FILE DAN FOLDER
# ============================================================

def compress_file(data, algoritma):
    if algoritma == "RLE":
        payload = rle_compress(data)
        kode = b"R"
    elif algoritma == "Huffman":
        payload = huffman_compress(data)
        kode = b"H"
    elif algoritma == "LZ77":
        payload = lz77_compress(data)
        kode = b"L"
    else:
        raise ValueError("Algoritma tidak dikenal")
    header = b"COMP" + kode + struct.pack(">Q", len(data))
    return header + payload


def decompress_file(data):
    if len(data) < 13 or data[:4] != b"COMP":
        raise ValueError("Format file tidak valid")
    kode = data[4:5]
    ukuran_asli = struct.unpack(">Q", data[5:13])[0]
    payload = data[13:]
    if kode == b"R":
        hasil = rle_decompress(payload)
    elif kode == b"H":
        hasil = huffman_decompress(payload, ukuran_asli)
    elif kode == b"L":
        hasil = lz77_decompress(payload)
    else:
        raise ValueError("Algoritma tidak dikenal")
    if len(hasil) != ukuran_asli:
        raise ValueError("Ukuran hasil dekompresi tidak sesuai")
    return hasil


def compress_folder(folder_path, algoritma):
    buffer = io.BytesIO()
    folder_path = Path(folder_path)
    with zipfile.ZipFile(buffer, "w") as arsip:
        for lokasi in folder_path.rglob("*"):
            if not lokasi.is_file():
                continue
            try:
                lokasi.relative_to(FOLDER_HASIL)
                continue
            except ValueError:
                pass
            nama = lokasi.relative_to(folder_path).as_posix()
            with open(lokasi, "rb") as file:
                data = file.read()
            hasil = compress_file(data, algoritma)
            arsip.writestr(nama, hasil, compress_type=zipfile.ZIP_STORED)
    return b"FOLD" + buffer.getvalue()


def decompress_folder(data):
    if not data.startswith(b"FOLD"):
        raise ValueError("Format kompresi folder tidak valid")
    buffer_masuk = io.BytesIO(data[4:])
    buffer_keluar = io.BytesIO()
    with zipfile.ZipFile(buffer_masuk, "r") as arsip_masuk:
        with zipfile.ZipFile(buffer_keluar, "w") as arsip_keluar:
            for item in arsip_masuk.infolist():
                if item.is_dir():
                    continue
                nama = item.filename.replace("\\", "/")
                bagian = nama.split("/")
                if (
                    not nama
                    or nama.startswith("/")
                    or ".." in bagian
                    or (bagian and bagian[0].endswith(":"))
                ):
                    raise ValueError("Nama file dalam folder tidak aman")
                isi_kompres = arsip_masuk.read(item.filename)
                isi_asli = decompress_file(isi_kompres)
                arsip_keluar.writestr(nama, isi_asli)
    return buffer_keluar.getvalue()


# ============================================================
# FUNGSI BANTUAN
# ============================================================

def format_ukuran(ukuran):
    ukuran = float(ukuran)
    for satuan in ["B", "KB", "MB", "GB", "TB"]:
        if ukuran < 1024 or satuan == "TB":
            return f"{ukuran:.2f} {satuan}"
        ukuran /= 1024
    return f"{ukuran:.2f} TB"


def daftar_drive():
    """Mengambil daftar drive Windows yang tersedia."""
    if os.name != "nt":
        return ["/"]

    drive = []
    for huruf in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        lokasi = huruf + ":\\"
        if os.path.exists(lokasi):
            drive.append(lokasi)
    return drive


def urutan_item(item):
    """Folder ditampilkan dulu, lalu file, sesuai abjad."""
    return (not item.is_dir(follow_symlinks=False), item.name.lower())


def nama_aman(nama):
    """Tambahkan angka jika nama sudah dipakai, agar file lama tidak tertimpa."""
    tujuan = FOLDER_HASIL / nama
    nomor = 1

    while tujuan.exists():
        # Angka ditaruh di depan agar ekstensi file tidak rusak
        tujuan = FOLDER_HASIL / f"{nomor}_{nama}"
        nomor += 1

    return tujuan


def hitung_entropy(data):
    """Entropy Shannon: rata-rata bit informasi per byte (0 sampai 8)."""
    if len(data) == 0:
        return 0.0

    entropy = 0.0
    for jumlah in hitung_frekuensi(data):
        if jumlah > 0:
            peluang = jumlah / len(data)
            entropy -= peluang * math.log2(peluang)

    return entropy


def bandingkan_algoritma(data):
    """Menjalankan ketiga algoritma pada data yang sama."""
    daftar_hasil = []

    for algoritma in EKSTENSI:
        mulai = time.perf_counter()
        hasil = compress_file(data, algoritma)
        waktu = time.perf_counter() - mulai
        daftar_hasil.append((algoritma, len(hasil), waktu))

    return daftar_hasil


# ============================================================
# TAMPILAN APLIKASI
# ============================================================

def buat_logo():
    """Logo 64x64: dua panah yang menekan satu garis (simbol kompresi)."""
    logo = tk.PhotoImage(width=64, height=64)

    for y in range(64):
        for x in range(64):
            # Sudut kotak dibuat membulat dengan rumus jarak lingkaran
            dx = max(16 - x, x - 47, 0)
            dy = max(16 - y, y - 47, 0)
            if dx * dx + dy * dy > 16 * 16:
                continue

            jarak = abs(x - 31.5)
            panah_atas = jarak <= 13 and abs(y - (24 - jarak * 0.65)) <= 2.8
            panah_bawah = jarak <= 13 and abs(y - (39 + jarak * 0.65)) <= 2.8
            garis = jarak <= 17 and 29 <= y <= 34

            if panah_atas or panah_bawah or garis:
                warna = "#ffffff"
            elif y < 32:
                warna = "#6366f1"
            else:
                warna = "#5457e5"

            logo.put(warna, (x, y))

    return logo


class DataCompressionApp:
    def __init__(self, root):
        self.root = root
        self.skala = max(1.0, root.winfo_fpixels("1i") / 96)
        self.root.title(APP_TITLE)
        self.root.geometry(f"{int(1280 * self.skala)}x{int(760 * self.skala)}")
        self.root.minsize(int(1000 * self.skala), int(620 * self.skala))
        self.root.configure(bg=WARNA["latar"])
        self.logo = buat_logo()
        self.root.iconphoto(True, self.logo)
        self.folder_aktif = None
        self.file_terpilih = None
        self.buat_style()
        self.buat_tampilan()
        self.muat_drive()

    def buat_style(self):
        style = ttk.Style()
        style.theme_use("clam")

        # Tabel dan pohon folder
        style.configure(
            "Treeview",
            background=WARNA["panel"],
            foreground=WARNA["teks_lembut"],
            fieldbackground=WARNA["panel"],
            rowheight=int(34 * self.skala),
            borderwidth=0,
            font=(FONT, 10)
        )
        style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        style.map(
            "Treeview",
            background=[("selected", WARNA["pilihan"])],
            foreground=[("selected", "#ffffff")]
        )
        style.configure(
            "Treeview.Heading",
            background=WARNA["kartu"],
            foreground=WARNA["redup"],
            font=(FONT, 9, "bold"),
            relief="flat",
            borderwidth=0,
            padding=(10, 9)
        )
        style.map("Treeview.Heading", background=[("active", WARNA["kartu"])])

        # Dropdown algoritma
        style.configure(
            "TCombobox",
            fieldbackground=WARNA["kartu"],
            background=WARNA["kartu"],
            foreground=WARNA["teks"],
            arrowcolor=WARNA["teks"],
            bordercolor=WARNA["garis"],
            lightcolor=WARNA["kartu"],
            darkcolor=WARNA["kartu"],
            padding=(10, 6)
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", WARNA["kartu"])],
            foreground=[("readonly", WARNA["teks"])],
            selectbackground=[("readonly", WARNA["kartu"])],
            selectforeground=[("readonly", WARNA["teks"])]
        )
        self.root.option_add("*TCombobox*Listbox.background", WARNA["kartu"])
        self.root.option_add("*TCombobox*Listbox.foreground", WARNA["teks"])
        self.root.option_add("*TCombobox*Listbox.selectBackground", WARNA["aksen"])
        self.root.option_add("*TCombobox*Listbox.font", (FONT, 10))

        # Scrollbar tipis tanpa tombol panah
        style.layout("Vertical.TScrollbar", [(
            "Vertical.Scrollbar.trough", {
                "sticky": "ns",
                "children": [(
                    "Vertical.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"}
                )]
            }
        )])
        style.configure(
            "Vertical.TScrollbar",
            background=WARNA["garis"],
            troughcolor=WARNA["panel"],
            bordercolor=WARNA["panel"],
            lightcolor=WARNA["garis"],
            darkcolor=WARNA["garis"],
            width=10
        )

    # ---------- Komponen ----------

    def label(self, parent, teks="", warna="teks", ukuran=10, tebal=False, **opsi):
        font = (FONT, ukuran, "bold") if tebal else (FONT, ukuran)
        return tk.Label(
            parent, text=teks, bg=parent["bg"], fg=WARNA[warna],
            font=font, **opsi
        )

    def kartu(self, parent, **opsi):
        return tk.Frame(
            parent,
            bg=WARNA["panel"],
            highlightbackground=WARNA["garis"],
            highlightcolor=WARNA["garis"],
            highlightthickness=1,
            **opsi
        )

    def tombol(self, parent, teks, perintah, warna, warna_hover):
        tombol = tk.Button(
            parent,
            text=teks,
            command=perintah,
            bg=warna,
            fg="#ffffff",
            activebackground=warna_hover,
            activeforeground="#ffffff",
            relief="flat",
            borderwidth=0,
            cursor="hand2",
            font=(FONT, 10, "bold"),
            pady=9
        )
        tombol.bind("<Enter>", lambda event: tombol.config(bg=warna_hover))
        tombol.bind("<Leave>", lambda event: tombol.config(bg=warna))
        return tombol

    # ---------- Tata letak ----------

    def buat_tampilan(self):
        self.buat_header()
        # Panel hasil dipasang lebih dulu agar tidak terpotong saat jendela kecil
        self.buat_panel_hasil()

        utama = tk.Frame(self.root, bg=WARNA["latar"])
        utama.pack(fill="both", expand=True, padx=20, pady=(0, 14))

        self.buat_panel_folder(utama)
        # Panel kanan dipasang sebelum panel tengah agar lebarnya tetap
        self.buat_panel_pengaturan(utama)
        self.buat_panel_file(utama)

    def buat_header(self):
        header = tk.Frame(self.root, bg=WARNA["latar"])
        header.pack(fill="x", padx=20, pady=(16, 14))

        self.logo_kecil = self.logo
        if self.skala < 1.5:
            self.logo_kecil = self.logo.subsample(4, 4).zoom(3, 3)
        tk.Label(header, image=self.logo_kecil, bg=WARNA["latar"]).pack(
            side="left", padx=(0, 12)
        )

        judul = tk.Frame(header, bg=WARNA["latar"])
        judul.pack(side="left")
        self.label(judul, "Data Compression Tools", ukuran=18, tebal=True).pack(anchor="w")
        self.label(
            judul, "Kompresi dan dekompresi file & folder", "redup"
        ).pack(anchor="w")

        tk.Label(
            header,
            text="RLE  •  HUFFMAN  •  LZ77",
            bg=WARNA["pilihan"],
            fg="#ffffff",
            font=(FONT, 9, "bold"),
            padx=14,
            pady=6
        ).pack(side="right")

    def buat_panel_folder(self, parent):
        panel = self.kartu(parent, width=int(245 * self.skala))
        panel.pack(side="left", fill="y", padx=(0, 12))
        panel.pack_propagate(False)

        self.label(panel, "Lokasi Penyimpanan", ukuran=11, tebal=True).pack(
            anchor="w", padx=16, pady=(16, 10)
        )

        self.tree_folder = ttk.Treeview(panel, show="tree", selectmode="browse")
        self.tree_folder.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.tree_folder.bind("<<TreeviewOpen>>", self.buka_node_folder)
        self.tree_folder.bind("<<TreeviewSelect>>", self.pilih_folder)

    def buat_panel_file(self, parent):
        panel = self.kartu(parent)
        panel.pack(side="left", fill="both", expand=True, padx=(0, 12))

        self.label(panel, "File Lokal", ukuran=11, tebal=True).pack(
            anchor="w", padx=16, pady=(16, 2)
        )
        self.label_lokasi = self.label(
            panel, "Pilih drive atau folder di sebelah kiri",
            "aksen_teks", 9, anchor="w"
        )
        self.label_lokasi.pack(fill="x", padx=16, pady=(0, 12))

        wadah = tk.Frame(panel, bg=WARNA["panel"])
        wadah.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self.tabel_file = ttk.Treeview(
            wadah,
            columns=("nama", "jenis", "ukuran", "lokasi"),
            show="headings",
            selectmode="extended"
        )
        pengaturan_kolom = (
            ("nama", "Nama", 220, "w"),
            ("jenis", "Jenis", 80, "center"),
            ("ukuran", "Ukuran", 100, "e"),
            ("lokasi", "Lokasi", 260, "w"),
        )
        for kolom, judul, lebar, posisi in pengaturan_kolom:
            self.tabel_file.heading(kolom, text=judul, anchor=posisi)
            self.tabel_file.column(
                kolom, width=int(lebar * self.skala), anchor=posisi
            )

        scroll_y = ttk.Scrollbar(
            wadah, orient="vertical", command=self.tabel_file.yview
        )
        self.tabel_file.configure(yscrollcommand=scroll_y.set)
        scroll_y.pack(side="right", fill="y")
        self.tabel_file.pack(side="left", fill="both", expand=True)

        self.tabel_file.bind("<<TreeviewSelect>>", self.pilih_file)
        self.tabel_file.bind("<Double-1>", self.buka_file_atau_folder)

    def buat_panel_pengaturan(self, parent):
        panel = self.kartu(parent, width=int(265 * self.skala))
        panel.pack(side="right", fill="y")
        panel.pack_propagate(False)

        self.label(panel, "Pengaturan", ukuran=11, tebal=True).pack(
            anchor="w", padx=16, pady=(16, 14)
        )
        self.label(panel, "Algoritma kompresi", "redup", 9).pack(
            anchor="w", padx=16
        )

        self.pilihan_algoritma = tk.StringVar(value="Huffman")
        self.combo_algoritma = ttk.Combobox(
            panel,
            textvariable=self.pilihan_algoritma,
            values=["RLE", "Huffman", "LZ77"],
            state="readonly",
            font=(FONT, 10)
        )
        self.combo_algoritma.pack(fill="x", padx=16, pady=(6, 16))

        self.tombol(
            panel, "Kompres File Terpilih", self.kompres_file_terpilih,
            WARNA["aksen"], WARNA["aksen_hover"]
        ).pack(fill="x", padx=16, pady=3)
        self.tombol(
            panel, "Kompres Folder Terpilih", self.kompres_folder_terpilih,
            WARNA["kartu"], WARNA["garis"]
        ).pack(fill="x", padx=16, pady=3)
        self.tombol(
            panel, "Dekompres File Terpilih", self.dekompres_file_terpilih,
            WARNA["hijau"], WARNA["hijau_hover"]
        ).pack(fill="x", padx=16, pady=3)
        self.tombol(
            panel, "Bandingkan Algoritma", self.jendela_perbandingan,
            WARNA["kartu"], WARNA["garis"]
        ).pack(fill="x", padx=16, pady=3)
        self.tombol(
            panel, "Analisis File", self.analisis_file,
            WARNA["kartu"], WARNA["garis"]
        ).pack(fill="x", padx=16, pady=3)
        self.tombol(
            panel, "Buka Folder Hasil", self.buka_folder_hasil,
            WARNA["kartu"], WARNA["garis"]
        ).pack(fill="x", padx=16, pady=3)

        tk.Frame(panel, bg=WARNA["garis"], height=1).pack(
            fill="x", padx=16, pady=14
        )
        petunjuk = (
            "Pilih folder di kiri, pilih file di tengah, "
            "lalu klik tombol proses."
        )
        self.label(
            panel, petunjuk, "redup", 9, justify="left", anchor="nw",
            wraplength=int(225 * self.skala)
        ).pack(fill="x", padx=16)

    def buat_panel_hasil(self):
        panel = self.kartu(self.root)
        panel.pack(side="bottom", fill="x", padx=20, pady=(0, 18))

        self.label(panel, "Hasil Proses", ukuran=10, tebal=True).pack(
            anchor="w", padx=16, pady=(12, 4)
        )
        self.label_status = self.label(
            panel, "Belum ada proses yang dijalankan.",
            "teks_lembut", 9, anchor="w"
        )
        self.label_status.pack(fill="x", padx=16)
        self.label_detail = self.label(
            panel, "", "aksen_teks", 9, anchor="w", justify="left"
        )
        self.label_detail.pack(fill="x", padx=16, pady=(2, 12))

    # ---------- Aksi dan proses ----------

    def muat_drive(self):
        for drive in daftar_drive():
            node = self.tree_folder.insert(
                "", "end", text=drive, values=(drive,), open=False
            )
            self.tree_folder.insert(node, "end", text="Memuat...")

    def buka_node_folder(self, event=None):
        node = self.tree_folder.focus()
        if not node:
            return
        anak = self.tree_folder.get_children(node)
        if len(anak) == 1 and self.tree_folder.item(anak[0], "text") == "Memuat...":
            self.tree_folder.delete(anak[0])
            lokasi = self.path_dari_node(node)
            if not lokasi:
                return
            try:
                daftar = sorted(
                    os.scandir(lokasi),
                    key=urutan_item
                )
                for item in daftar:
                    try:
                        if item.is_dir(follow_symlinks=False):
                            child = self.tree_folder.insert(
                                node, "end", text="📁 " + item.name,
                                values=(item.path,)
                            )
                            self.tree_folder.insert(child, "end", text="Memuat...")
                    except (PermissionError, OSError):
                        continue
            except (PermissionError, OSError):
                self.label_status.config(
                    text="Folder tidak dapat dibuka karena izin akses."
                )

    def path_dari_node(self, node):
        nilai = self.tree_folder.item(node, "values")
        if nilai:
            return nilai[0]
        teks = self.tree_folder.item(node, "text")
        if teks.endswith(":\\"):
            return teks
        return None

    def pilih_folder(self, event=None):
        node = self.tree_folder.focus()
        lokasi = self.path_dari_node(node)
        if lokasi and os.path.isdir(lokasi):
            self.folder_aktif = Path(lokasi)
            self.tampilkan_isi_folder(self.folder_aktif)

    def tampilkan_isi_folder(self, folder):
        self.tabel_file.delete(*self.tabel_file.get_children())
        self.label_lokasi.config(text=str(folder))
        try:
            daftar = sorted(
                os.scandir(folder),
                key=urutan_item
            )
            for item in daftar:
                try:
                    if item.is_dir(follow_symlinks=False):
                        self.tabel_file.insert(
                            "", "end",
                            values=(item.name, "Folder", "-", item.path)
                        )
                    elif item.is_file(follow_symlinks=False):
                        ukuran = format_ukuran(item.stat().st_size)
                        self.tabel_file.insert(
                            "", "end",
                            values=(item.name, "File", ukuran, item.path)
                        )
                except (PermissionError, OSError):
                    continue
            self.label_status.config(
                text=f"Folder dibuka: {folder} | {len(self.tabel_file.get_children())} item"
            )
        except (PermissionError, OSError) as error:
            messagebox.showerror("Tidak bisa membuka folder", str(error))

    def pilih_file(self, event=None):
        pilihan = self.tabel_file.selection()
        if not pilihan:
            self.file_terpilih = None
            return
        nilai = self.tabel_file.item(pilihan[0], "values")
        if nilai and nilai[1] == "File":
            self.file_terpilih = Path(nilai[3])
        else:
            self.file_terpilih = None

    def buka_file_atau_folder(self, event=None):
        pilihan = self.tabel_file.selection()
        if not pilihan:
            return
        nilai = self.tabel_file.item(pilihan[0], "values")
        if not nilai:
            return
        if nilai[1] == "Folder":
            self.folder_aktif = Path(nilai[3])
            self.tampilkan_isi_folder(self.folder_aktif)

    def kompres_file_terpilih(self):
        pilihan = self.tabel_file.selection()
        file_list = []
        for item in pilihan:
            nilai = self.tabel_file.item(item, "values")
            if nilai and nilai[1] == "File":
                file_list.append(Path(nilai[3]))
        if not file_list:
            messagebox.showwarning(
                "Pilih file",
                "Pilih satu atau beberapa file terlebih dahulu."
            )
            return
        algoritma = self.pilihan_algoritma.get()
        try:
            total_awal = 0
            total_akhir = 0
            mulai = time.perf_counter()
            for lokasi in file_list:
                with open(lokasi, "rb") as file:
                    data = file.read()
                hasil = compress_file(data, algoritma)

                # Verifikasi: hasil dekompresi harus sama dengan data asli
                if decompress_file(hasil) != data:
                    raise ValueError(f"Verifikasi gagal: {lokasi.name}")

                tujuan = nama_aman(lokasi.name + EKSTENSI[algoritma])
                tujuan.write_bytes(hasil)
                total_awal += len(data)
                total_akhir += len(hasil)
            waktu = time.perf_counter() - mulai
            rasio = (
                ((total_awal - total_akhir) / total_awal) * 100
                if total_awal else 0
            )
            self.tampilkan_hasil(
                "Kompresi berhasil",
                total_awal,
                total_akhir,
                waktu,
                rasio,
                algoritma,
                len(file_list)
            )
        except Exception as error:
            messagebox.showerror("Gagal kompresi", str(error))

    def kompres_folder_terpilih(self):
        if not self.folder_aktif or not self.folder_aktif.is_dir():
            messagebox.showwarning(
                "Pilih folder",
                "Pilih folder pada panel kiri atau buka folder yang ingin dikompres."
            )
            return
        algoritma = self.pilihan_algoritma.get()
        try:
            file_list = [
                p for p in self.folder_aktif.rglob("*")
                if p.is_file()
            ]
            if not file_list:
                messagebox.showwarning("Folder kosong", "Folder ini tidak memiliki file.")
                return
            total_awal = sum(p.stat().st_size for p in file_list)
            mulai = time.perf_counter()
            hasil = compress_folder(self.folder_aktif, algoritma)
            waktu = time.perf_counter() - mulai
            total_akhir = len(hasil)
            rasio = (
                ((total_awal - total_akhir) / total_awal) * 100
                if total_awal else 0
            )
            nama_hasil = self.folder_aktif.name + EKSTENSI[algoritma]
            tujuan = nama_aman(nama_hasil)
            tujuan.write_bytes(hasil)
            self.tampilkan_hasil(
                "Kompresi folder berhasil",
                total_awal,
                total_akhir,
                waktu,
                rasio,
                algoritma,
                len(file_list)
            )
        except Exception as error:
            messagebox.showerror("Gagal kompres folder", str(error))

    def dekompres_file_terpilih(self):
        pilihan = self.tabel_file.selection()
        file_list = []
        for item in pilihan:
            nilai = self.tabel_file.item(item, "values")
            if nilai and nilai[1] == "File":
                file_list.append(Path(nilai[3]))
        if not file_list:
            messagebox.showwarning(
                "Pilih file",
                "Pilih file hasil kompresi terlebih dahulu."
            )
            return
        try:
            mulai = time.perf_counter()
            total_awal = 0
            total_akhir = 0
            jumlah_file = 0
            for lokasi in file_list:
                data = lokasi.read_bytes()
                total_awal += len(data)
                if data.startswith(b"FOLD"):
                    hasil_zip = decompress_folder(data)
                    tujuan = nama_aman(lokasi.stem + ".zip")
                    tujuan.write_bytes(hasil_zip)
                    total_akhir += len(hasil_zip)
                else:
                    hasil = decompress_file(data)
                    # Contoh: "tugas.txt.huff" kembali menjadi "tugas.txt"
                    tujuan = nama_aman(lokasi.stem)
                    tujuan.write_bytes(hasil)
                    total_akhir += len(hasil)
                jumlah_file += 1
            waktu = time.perf_counter() - mulai
            rasio = (
                ((total_awal - total_akhir) / total_awal) * 100
                if total_awal else 0
            )
            self.tampilkan_hasil(
                "Dekompresi berhasil",
                total_awal,
                total_akhir,
                waktu,
                rasio,
                "Otomatis",
                jumlah_file
            )
        except Exception as error:
            messagebox.showerror("Gagal dekompresi", str(error))

    # ---------- Fitur tambahan ----------

    def ambil_file_terpilih(self):
        if self.file_terpilih is None:
            messagebox.showwarning("Pilih file", "Pilih satu file terlebih dahulu.")
        return self.file_terpilih

    def jendela_perbandingan(self):
        lokasi = self.ambil_file_terpilih()
        if lokasi is None:
            return

        try:
            # LZ77 versi sederhana lambat untuk file besar, jadi dibatasi
            if lokasi.stat().st_size > 1024 * 1024:
                messagebox.showwarning("File terlalu besar", "Maksimal 1 MB.")
                return

            data = lokasi.read_bytes()
            daftar_hasil = bandingkan_algoritma(data)
        except Exception as error:
            messagebox.showerror("Gagal membandingkan", str(error))
            return

        jendela = tk.Toplevel(self.root, bg=WARNA["panel"])
        jendela.title("Perbandingan Algoritma")
        jendela.transient(self.root)

        self.label(
            jendela, f"{lokasi.name} ({format_ukuran(len(data))})",
            ukuran=11, tebal=True
        ).pack(anchor="w", padx=16, pady=(14, 10))

        kolom = ("algoritma", "ukuran", "rasio", "waktu")
        tabel = ttk.Treeview(jendela, columns=kolom, show="headings", height=3)
        for nama in kolom:
            tabel.heading(nama, text=nama.title())
            tabel.column(nama, width=int(130 * self.skala), anchor="center")
        tabel.pack(padx=16)

        terbaik = daftar_hasil[0]
        for algoritma, ukuran, waktu in daftar_hasil:
            rasio = 0.0
            if len(data) > 0:
                rasio = (len(data) - ukuran) / len(data) * 100

            tabel.insert("", "end", values=(
                algoritma, format_ukuran(ukuran),
                f"{rasio:.2f}%", f"{waktu:.4f} detik"
            ))

            if ukuran < terbaik[1]:
                terbaik = (algoritma, ukuran, waktu)

        if terbaik[1] < len(data):
            kesimpulan = f"Hasil terkecil: {terbaik[0]}"
        else:
            kesimpulan = "Tidak ada algoritma yang memperkecil file ini."

        self.label(jendela, kesimpulan, "aksen_teks", 10, True).pack(
            anchor="w", padx=16, pady=14
        )

    def analisis_file(self):
        lokasi = self.ambil_file_terpilih()
        if lokasi is None:
            return

        try:
            data = lokasi.read_bytes()
        except OSError as error:
            messagebox.showerror("Gagal membaca file", str(error))
            return

        tabel = hitung_frekuensi(data)
        jenis_byte = 0
        for jumlah in tabel:
            if jumlah > 0:
                jenis_byte += 1

        messagebox.showinfo("Analisis File", (
            f"Nama: {lokasi.name}\n"
            f"Ukuran: {format_ukuran(len(data))}\n"
            f"Jenis byte berbeda: {jenis_byte} dari 256\n"
            f"Entropy: {hitung_entropy(data):.3f} bit/byte\n\n"
            "Semakin dekat ke 8, byte semakin merata sehingga "
            "Huffman makin sulit memperkecil file."
        ))

    def buka_folder_hasil(self):
        try:
            if os.name == "nt":
                os.startfile(FOLDER_HASIL)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(FOLDER_HASIL)])
            else:
                subprocess.Popen(["xdg-open", str(FOLDER_HASIL)])
        except OSError as error:
            messagebox.showerror("Gagal membuka folder", str(error))

    # ---------- Hasil proses ----------

    def tampilkan_hasil(
        self, status, ukuran_awal, ukuran_akhir,
        waktu, rasio, algoritma, jumlah
    ):
        self.label_status.config(
            text=f"{status} | Algoritma: {algoritma} | Jumlah file: {jumlah}"
        )
        self.label_detail.config(
            text=(
                f"Ukuran awal: {format_ukuran(ukuran_awal)}    "
                f"Ukuran hasil: {format_ukuran(ukuran_akhir)}    "
                f"Rasio: {rasio:.2f}%    "
                f"Waktu: {waktu:.6f} detik\n"
                f"Lokasi hasil: {FOLDER_HASIL}"
            )
        )
        messagebox.showinfo(
            "Proses selesai",
            f"{status}.\n\nHasil disimpan di:\n{FOLDER_HASIL}"
        )


def aktifkan_dpi_windows():
    """Agar teks tidak buram di layar Windows dengan scaling."""
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass


if __name__ == "__main__":
    aktifkan_dpi_windows()
    root = tk.Tk()
    aplikasi = DataCompressionApp(root)
    root.mainloop()
