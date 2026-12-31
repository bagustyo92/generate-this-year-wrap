# generate-this-year-wrap

Label: PUBLIC

Skill untuk AI agent yang bikin **year wrap** dari riwayat obrolan AI kamu sendiri: isinya ala Spotify Wrapped, formatnya Instagram Story. Buat seru-seruan, sekalian lihat apa saja yang kamu kerjakan setahun ini. Bukan KPI: tidak ada skor, tidak dibandingkan dengan orang lain.

| Elegant (bawaan), personal | Elegant (bawaan), kerja | Playful, personal | Playful, kerja |
|---|---|---|---|
| ![Semua story Nara, personal](demo/screenshots/nara-personal-grid.png) | ![Semua story Nara, kerja](demo/screenshots/nara-work-grid.png) | ![Semua story Bimo, personal](demo/screenshots/bimo-personal-grid.png) | ![Semua story Bimo, kerja](demo/screenshots/bimo-work-grid.png) |

Nara dan Bimo itu orang karangan, semua datanya juga. Keempat wrap ini dibuat agent yang cuma dikasih skill dan data mereka, tanpa contoh. Setelah itu hanya beberapa teks yang dirapikan. Unduh lalu buka di browser: [Nara personal](demo/nara/wrap-personal.html), [Nara kerja](demo/nara/wrap-work.html), [Bimo personal](demo/bimo/wrap-personal.html), [Bimo kerja](demo/bimo/wrap-work.html).

## Yang kamu dapat

- `wrap-personal.html`: tiap story punya tombol bagikan. Story yang terbuka dirender jadi PNG 1080x1920, lalu masuk ke share sheet HP kalau browsernya mendukung. Kalau tidak, PNG-nya diunduh. Skill ini tidak posting langsung ke Instagram.
- `wrap-work.html`: versi kerja, hanya tema besar seperti "payroll". Tidak ada tombol bagikan sama sekali. Baca dulu sebelum dikirim ke siapa pun.
- Satu file HTML per wrap, tanpa koneksi jaringan. Ketuk kanan/kiri, tahan untuk jeda, panah di keyboard. Halaman terakhir menampilkan semua story sekaligus.
- Tiap story itu gambar, bukan kartu angka. Datanya ikut membentuk gambarnya, dan ada yang bereaksi kalau diketuk.
- Dua suasana, ditanyakan di awal:
  - **elegant** (bawaan): sederhana dan tenang. Satu gambar halus per story, sedikit warna, banyak ruang kosong, satu kejutan kecil, humor kering.
  - **playful**: ramai dan lucu. Dunia kartun penuh warna dengan karakter yang dikarang dari tahunmu.
- Idenya dikarang ulang tiap kali jalan. Skill mengocok kartu ide, meminta beberapa sketsa, dan menjauhi konsep wrap kamu sebelumnya.

## Pasang

Butuh Python 3.8+ dan git. Tidak ada paket lain.

```sh
git clone https://github.com/bagustyo92/generate-this-year-wrap.git
cd generate-this-year-wrap
SKILL="$PWD/skills/generate-this-year-wrap"
mkdir -p ~/.claude/skills ~/.agents/skills
ln -s "$SKILL" ~/.claude/skills/generate-this-year-wrap    # Claude Code
ln -s "$SKILL" ~/.agents/skills/generate-this-year-wrap    # Gemini CLI, Antigravity, dan lainnya
```

Beberapa tool membaca lebih dari satu folder. Kalau skill muncul dua kali, hapus salah satu symlink. Di Windows, salin foldernya atau pakai `mklink /D`.

Aplikasi Claude desktop: jalankan `sh tests/make_zip.sh`, lalu unggah `dist/generate-this-year-wrap.zip` lewat menu skill di aplikasinya.

Lalu ketik: **"bikin year wrap 2026 dari riwayat chat aku"**, atau `/generate-this-year-wrap` di tool yang mendukung perintah garis miring. Mau versi ramai? Tambahkan "yang playful". Tahun bawaannya tahun ini, atau tahun lalu kalau dijalankan di bulan Januari.

## Tool yang didukung

| Sumber riwayat | Status |
|---|---|
| Claude Code | Teruji di data asli (macOS) |
| Cursor | Teruji di data asli (macOS). Sesi CLI `cursor-agent` yang tidak ada di database Cursor baru teruji dengan data buatan |
| VS Code Copilot | Teruji di data asli (macOS) |
| Orca, sebagai penanda siapa pengirim prompt Claude Code | Teruji di data asli (macOS). Database internal, bisa berubah kapan saja |
| Path Linux dan Windows | Belum diuji |
| Gemini CLI, Codex CLI, OpenCode, ekspor ChatGPT/Claude, tool lain | Belum diuji. Agent mengubahnya ke [format sederhana](skills/generate-this-year-wrap/references/normalized-format.md) dengan [panduan ini](skills/generate-this-year-wrap/references/other-tools.md) |
| Chat web tanpa akses skrip | Belum diuji. Pakai [prompt salin-tempel](skills/generate-this-year-wrap/references/web-chat-prompt.md), hasilnya tanpa angka |

Tampilan, navigasi, gambar yang bisa diketuk, dan PNG diuji di Chrome (macOS). Safari, Firefox, dan share sheet di HP sungguhan belum diuji. Di HP, buka file-nya di browser, bukan di pratinjau file.

## Dari mana angkanya

Semua angka dihitung skrip dari log. Model hanya menulis cerita dan desain, dan builder menolak angka yang diketik manual (angka yang ditulis dengan kata-kata tidak bisa dideteksi). Tanpa log, wrap tetap bisa dibuat, tapi tanpa angka dan diberi label "dari ingatan AI".

- Obrolan manusia dan sesi agent dihitung terpisah. Kalau asalnya tidak jelas, tidak dihitung sebagai obrolan kamu.
- Pesan yang tercatat di dua tempat dihitung sekali.
- Commit dihitung dari repo git lokal, hanya yang kamu tulis, tanpa mengubah apa pun.
- Claude Code menghapus transkrip lama secara berkala, jadi bulan-bulan awal bisa terlihat lebih sepi dari aslinya.

## Bahan gambar

Skill membawa [creative kit](skills/generate-this-year-wrap/references/creative-kit.md): garis kontur, lapisan, dan susunan benda yang bentuk atau jumlahnya diambil dari angka asli, plus bentuk, tekstur, dan gerakan. Untuk playful ada juga wajah, tangan, kaki, dan pola. Ini bahan mentah, bukan template. Lihat isinya dengan `python3 skills/generate-this-year-wrap/scripts/yearwrap.py kit`. Semua gambar di kit dibuat untuk repo ini.

Ada 29 font dari [google/fonts](https://github.com/google/fonts), semuanya SIL Open Font License 1.1, dipotong ke huruf Latin. Teks lisensi tiap font ada di sebelah file font-nya, di `assets/kit/fonts/`. Hanya font yang dipakai yang ikut masuk ke HTML.

## Privasi

- Skrip hanya membaca riwayat dan tidak mengirim apa pun ke mana-mana. Tapi yang dibaca model tetap masuk ke penyedia AI yang kamu pakai, sama seperti obrolan biasa.
- Yang boleh dibaca model: angka, judul sesi, dan potongan pendek prompt setelah kredensial dan data pribadi disamarkan. Kode, isi file, dan jawaban AI tidak diikutkan.
- **Penyamaran bisa meleset**, terutama untuk nama orang dan rahasia yang ditulis dengan gaya bebas. Minta mode "angka saja" kalau tidak mau ada potongan prompt.
- Pembagian kerja/personal ditunjukkan ke kamu dulu. Yang tidak jelas masuk ke personal, jadi periksa bagian ini.
- Hasilnya ada di `~/year-wrap/<tahun>/`, di luar repo. Folder itu juga menyimpan `never-mention.json`, daftar nama repo dan rekan kerja untuk pemeriksaan. Jangan dibagikan, dan hapus kalau sudah selesai.

## Pengembangan

```sh
python3 -m unittest discover -s tests     # pembaca riwayat, penyamaran, pembagian, builder
node tests/browser_check.mjs              # semua demo di Chrome sungguhan (Node 22+)
node tests/browser_check.mjs DIR FILE     # wrap kamu sendiri, gambarnya masuk ke DIR
python3 demo/make_demo.py                 # bangun ulang demo dari data karangan
python3 tests/make_fonts.py               # ambil ulang font dan lisensinya (butuh fonttools dan brotli)
python3 tests/make_web_prompt.py          # perbarui prompt chat web setelah engine berubah
```

## English

An agent skill that turns your own AI chat history into a "year wrap": Spotify Wrapped content in an Instagram Story format, as two offline HTML files. Every story is an illustration shaped by your data, not a stat card. Two moods: **elegant** (default: calm, one fine drawing per story, few colours) and **playful** (loud, a cartoon world with a character invented from your year). The personal one can share each story as a 1080x1920 PNG. The work one is high level and has no share button.

Install by linking `skills/generate-this-year-wrap` into your tool's skills folder (see the commands above), then ask: "make my 2026 year wrap". Needs Python 3.8+ and git.

Every number comes from a bundled read-only script. Human chats and agent runs are counted separately, and anything of unclear origin is not counted as yours. The model sees only aggregates, session titles and short masked prompt excerpts. Masking can miss things, so a numbers-only mode exists. Fonts are SIL OFL 1.1 from google/fonts, each with its licence file. Built-in readers for Claude Code, Cursor and VS Code Copilot are tested on real data on macOS. Linux and Windows paths, other tools, exports, web chats, Safari, Firefox and real phones are untested.
