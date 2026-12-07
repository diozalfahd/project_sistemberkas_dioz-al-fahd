// ELEMENT
const compressForm = document.getElementById("compressForm");
const decompressForm = document.getElementById("decompressForm");

const fileInput = document.getElementById("fileInput");
const folderInput = document.getElementById("folderInput");
const decompressInput = document.getElementById("decompressInput");

const jenisDekompresi = document.getElementById("jenisDekompresi");

const compressList = document.getElementById("compressList");
const decompressList = document.getElementById("decompressList");


// FORMAT UKURAN FILE
function formatSize(bytes) {
    if (bytes === 0) return "0 B";

    const units = ["B", "KB", "MB", "GB"];
    const index = Math.min(
        Math.floor(Math.log(bytes) / Math.log(1024)),
        units.length - 1
    );

    return (bytes / Math.pow(1024, index)).toFixed(2)
        + " " + units[index];
}


// IKON
function buatSvg(isi) {
    return `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true">${isi}</svg>`;
}

const IKON = {
    folder: buatSvg('<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>'),
    file: buatSvg('<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/>'),
    arsip: buatSvg('<path d="M21 8 12 3 3 8v8l9 5 9-5z"/><path d="m3 8 9 5 9-5M12 13v8"/>')
};


// IKON BERDASARKAN EKSTENSI
function getFileIcon(name) {
    const ext = name.split(".").pop().toLowerCase();
    const arsip = ["zip", "rar", "7z", "rle", "huff", "kres"];

    return arsip.includes(ext) ? IKON.arsip : IKON.file;
}


// MEMBUAT STRUKTUR FOLDER
function buatPohon(files) {
    const root = {
        folders: {},
        files: []
    };

    Array.from(files).forEach(file => {
        const path = file.webkitRelativePath || file.name;
        const parts = path.split("/").filter(Boolean);

        let current = root;

        parts.forEach((part, index) => {
            if (index === parts.length - 1) {
                current.files.push(file);
            } else {
                if (!current.folders[part]) {
                    current.folders[part] = {
                        folders: {},
                        files: []
                    };
                }

                current = current.folders[part];
            }
        });
    });

    return root;
}


// MENAMPILKAN FILE DAN FOLDER
function tampilkanPohon(node, target, level = 0) {

    Object.values(node.folders).forEach(folder => {

        const folderRow = document.createElement("div");
        folderRow.className = "tree-row folder-row";
        folderRow.style.paddingLeft = (level * 20 + 10) + "px";

        const arrow = document.createElement("span");
        arrow.className = "tree-arrow";
        arrow.textContent = "▼";

        const icon = document.createElement("span");
        icon.className = "tree-icon";
        icon.innerHTML = IKON.folder;

        const name = document.createElement("span");
        name.className = "tree-name";
        name.textContent = Object.keys(node.folders).find(
            key => node.folders[key] === folder
        );

        const info = document.createElement("span");
        info.className = "tree-size";
        info.textContent = "Folder";

        folderRow.append(arrow, icon, name, info);
        target.appendChild(folderRow);

        const children = document.createElement("div");
        children.className = "tree-children";
        target.appendChild(children);

        tampilkanPohon(folder, children, level + 1);

        folderRow.addEventListener("click", () => {
            const closed = children.classList.toggle("tree-closed");
            arrow.textContent = closed ? "▶" : "▼";
            });

    });


    node.files.forEach(file => {

        const row = document.createElement("div");
        row.className = "tree-row file-row";
        row.style.paddingLeft = (level * 20 + 34) + "px";

        const icon = document.createElement("span");
        icon.className = "tree-icon";
        icon.innerHTML = getFileIcon(file.name);

        const name = document.createElement("span");
        name.className = "tree-name";
        name.textContent = file.name;

        const size = document.createElement("span");
        size.className = "tree-size";
        size.textContent = formatSize(file.size);

        row.append(icon, name, size);
        target.appendChild(row);

    });

}


// MENAMPILKAN FILE YANG DIPILIH
function tampilkanFile(files) {

    compressList.innerHTML = "";

    if (!files || files.length === 0) {
        compressList.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">${IKON.folder}</div>
                <h3>Belum Ada File</h3>
                <p>Pilih file atau folder dari laptop.</p>
            </div>
        `;

        document.getElementById("itemCount").textContent = "0 file";
        document.getElementById("totalItems").textContent = "0 file, 0 folder";
        document.getElementById("totalSize").textContent = "0 B";
        document.getElementById("currentPath").textContent = "Pilih file atau folder";
        return;
    }

    const pohon = buatPohon(files);
    tampilkanPohon(pohon, compressList);

    let total = 0;
    Array.from(files).forEach(file => total += file.size);

    const folderCount = hitungFolder(pohon);

    document.getElementById("itemCount").textContent =
        files.length + " file";

    document.getElementById("totalItems").textContent =
        files.length + " file, " + folderCount + " folder";

    document.getElementById("totalSize").textContent =
        formatSize(total);

    document.getElementById("currentPath").textContent =
        folderInput.files.length > 0 ? "Folder lokal" : "File lokal";
}


// MENGHITUNG SEMUA FOLDER
function hitungFolder(node) {
    let total = 0;

    Object.values(node.folders).forEach(folder => {
        total++;
        total += hitungFolder(folder);
    });

    return total;
}


// PILIH FILE
document.getElementById("chooseFile").addEventListener("click", () => {
    fileInput.disabled = false;
    folderInput.disabled = true;
    folderInput.value = "";
    document.getElementById("folderNameBox").classList.add("hidden");
    compressForm.action = "/compress";
    fileInput.click();
});


// PILIH FOLDER
document.getElementById("chooseFolder").addEventListener("click", () => {
    fileInput.disabled = true;
    folderInput.disabled = false;
    fileInput.value = "";
    document.getElementById("folderNameBox").classList.remove("hidden");
    compressForm.action = "/compress-folder";
    folderInput.click();
});


fileInput.addEventListener("change", () => {
    tampilkanFile(fileInput.files);
});

folderInput.addEventListener("change", () => {
    tampilkanFile(folderInput.files);
});


// VALIDASI KOMPRESI
compressForm.addEventListener("submit", function(event) {

    if (!fileInput.disabled && fileInput.files.length === 0) {
        event.preventDefault();
        alert("Silakan pilih file terlebih dahulu.");
    }

    if (!folderInput.disabled && folderInput.files.length === 0) {
        event.preventDefault();
        alert("Silakan pilih folder terlebih dahulu.");
    }

});


// PILIH FILE DEKOMPRESI
document.getElementById("chooseDecompress").addEventListener("click", () => {
    decompressInput.click();
});


decompressInput.addEventListener("change", function() {

    decompressList.innerHTML = "";

    if (this.files.length === 0) return;

    const file = this.files[0];

    const row = document.createElement("div");
    row.className = "tree-row file-row";

    const icon = document.createElement("span");
    icon.className = "tree-icon";
    icon.innerHTML = getFileIcon(file.name);

    const name = document.createElement("span");
    name.className = "tree-name";
    name.textContent = file.name;

    const size = document.createElement("span");
    size.className = "tree-size";
    size.textContent = formatSize(file.size);

    row.append(icon, name, size);
    decompressList.appendChild(row);

    document.getElementById("decompressSize").textContent =
        formatSize(file.size);

});


// JENIS DEKOMPRESI
jenisDekompresi.addEventListener("change", function() {

    if (this.value === "file") {
        decompressForm.action = "/decompress";
        document.getElementById("decompressHint").textContent =
            "Pilih file hasil kompresi satu file.";
    } else {
        decompressForm.action = "/decompress-folder";
        document.getElementById("decompressHint").textContent =
            "Pilih file hasil kompresi folder.";
    }

});


// CLEAR KOMPRESI
document.getElementById("clearCompress").addEventListener("click", () => {

    fileInput.value = "";
    folderInput.value = "";

    fileInput.disabled = false;
    folderInput.disabled = true;

    compressForm.action = "/compress";

    document.getElementById("folderNameBox").classList.add("hidden");

    tampilkanFile([]);
});


// CLEAR DEKOMPRESI
document.getElementById("clearDecompress").addEventListener("click", () => {

    decompressInput.value = "";

    decompressList.innerHTML = `
        <div class="empty-state">
            <div class="empty-icon">${IKON.arsip}</div>
            <h3>Belum Ada File</h3>
            <p>Pilih file hasil kompresi.</p>
        </div>
    `;

    document.getElementById("decompressSize").textContent = "0 B";
});


// GANTI TAB
function gantiMode(mode) {

    const isCompress = mode === "compress";

    compressForm.classList.toggle("hidden", !isCompress);
    decompressForm.classList.toggle("hidden", isCompress);

    document.getElementById("compressSettings")
        .classList.toggle("hidden", !isCompress);

    document.getElementById("decompressSettings")
        .classList.toggle("hidden", isCompress);

    document.getElementById("tabCompress")
        .classList.toggle("active", isCompress);

    document.getElementById("tabDecompress")
        .classList.toggle("active", !isCompress);
}

document.getElementById("tabCompress")
    .addEventListener("click", () => gantiMode("compress"));

document.getElementById("tabDecompress")
    .addEventListener("click", () => gantiMode("decompress"));


// DESKRIPSI ALGORITMA
document.getElementById("algoritma").addEventListener("change", function() {

    const descriptions = {
        RLE: "Run Length Encoding mengompresi data berdasarkan pengulangan karakter.",
        Huffman: "Huffman Coding menggunakan kode biner berdasarkan frekuensi kemunculan karakter.",
        LZ77: "LZ77 mengompresi data dengan mencari pola atau rangkaian data yang berulang."
    };

    document.getElementById("algorithmTitle").textContent = this.value;

    document.getElementById("algorithmDescription").textContent =
        descriptions[this.value];
});
