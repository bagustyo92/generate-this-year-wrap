# generate-this-year-wrap

Label: PUBLIC

Skill untuk AI agent yang bikin **year wrap** dari riwayat obrolan AI kamu sendiri: isinya ala Spotify Wrapped, formatnya Instagram Story. Buat seru-seruan, sekalian lihat apa saja yang kamu kerjakan setahun ini. Bukan KPI: tidak ada skor, tidak dibandingkan dengan orang lain.

| Demo personal | Demo kerja |
|---|---|
| ![Halaman terakhir wrap personal](demo/screenshots/personal-phone-grid.png) | ![Halaman terakhir wrap kerja](demo/screenshots/work-phone-grid.png) |

Semua data di demo karangan. Buka [demo/wrap-personal.html](demo/wrap-personal.html) atau [demo/wrap-work.html](demo/wrap-work.html) di browser.

## Yang kamu dapat

- `wrap-personal.html`: tiap story punya tombol bagikan. Story yang terbuka dirender jadi PNG 1080x1920, lalu masuk ke share sheet HP kalau browsernya mendukung. Kalau tidak, PNG-nya diunduh. Skill ini tidak posting langsung ke Instagram.
- `wrap-work.html`: versi kerja, hanya tema besar seperti "payroll". Tidak ada tombol bagikan sama sekali. Baca dulu sebelum dikirim ke siapa pun.
- Satu file HTML per wrap, tanpa koneksi jaringan. Ketuk kanan/kiri, tahan untuk jeda, panah di keyboard. Halaman terakhir menampilkan semua story sekaligus.
- Desainnya dibuat ulang oleh model tiap kali jalan, jadi dua wrap tidak akan mirip.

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

Lalu ketik: **"bikin year wrap 2026 dari riwayat chat aku"**, atau `/generate-this-year-wrap` di tool yang mendukung perintah garis miring. Tahun bawaannya tahun ini, atau tahun lalu kalau dijalankan di bulan Januari.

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

Tampilan, navigasi, dan PNG diuji di Chrome (macOS). Safari, Firefox, dan share sheet di HP sungguhan belum diuji. Di HP, buka file-nya di browser, bukan di pratinjau file.

## Dari mana angkanya

Semua angka dihitung skrip dari log. Model hanya menulis cerita dan desain, dan builder menolak angka yang diketik manual (angka yang ditulis dengan kata-kata tidak bisa dideteksi). Tanpa log, wrap tetap bisa dibuat, tapi tanpa angka dan diberi label "dari ingatan AI".

- Obrolan manusia dan sesi agent dihitung terpisah. Kalau asalnya tidak jelas, tidak dihitung sebagai obrolan kamu.
- Pesan yang tercatat di dua tempat dihitung sekali.
- Commit dihitung dari repo git lokal, hanya yang kamu tulis, tanpa mengubah apa pun.
- Claude Code menghapus transkrip lama secara berkala, jadi bulan-bulan awal bisa terlihat lebih sepi dari aslinya.

## Privasi

- Skrip hanya membaca riwayat dan tidak mengirim apa pun ke mana-mana. Tapi yang dibaca model tetap masuk ke penyedia AI yang kamu pakai, sama seperti obrolan biasa.
- Yang boleh dibaca model: angka, judul sesi, dan potongan pendek prompt setelah kredensial dan data pribadi disamarkan. Kode, isi file, dan jawaban AI tidak diikutkan.
- **Penyamaran bisa meleset**, terutama untuk nama orang dan rahasia yang ditulis dengan gaya bebas. Minta mode "angka saja" kalau tidak mau ada potongan prompt.
- Pembagian kerja/personal ditunjukkan ke kamu dulu. Yang tidak jelas masuk ke personal, jadi periksa bagian ini.
- Hasilnya ada di `~/year-wrap/<tahun>/`, di luar repo. Folder itu juga menyimpan `never-mention.json`, daftar nama repo dan rekan kerja untuk pemeriksaan. Jangan dibagikan, dan hapus kalau sudah selesai.

## Pengembangan

```sh
python3 -m unittest discover -s tests     # pembaca riwayat, penyamaran, pembagian, builder
node tests/browser_check.mjs              # demo di Chrome sungguhan (Node 22+)
python3 demo/make_demo.py                 # bangun ulang demo dari data karangan
python3 tests/make_web_prompt.py          # perbarui prompt chat web setelah engine berubah
```

## English

An agent skill that turns your own AI chat history into a "year wrap": Spotify Wrapped content in an Instagram Story format, as two offline HTML files. The personal one can share each story as a 1080x1920 PNG. The work one is high level and has no share button.

Install by linking `skills/generate-this-year-wrap` into your tool's skills folder (see the commands above), then ask: "make my 2026 year wrap". Needs Python 3.8+ and git.

Every number comes from a bundled read-only script. Human chats and agent runs are counted separately, and anything of unclear origin is not counted as yours. The model sees only aggregates, session titles and short masked prompt excerpts. Masking can miss things, so a numbers-only mode exists. Built-in readers for Claude Code, Cursor and VS Code Copilot are tested on real data on macOS. Linux and Windows paths, other tools, exports, web chats, Safari, Firefox and real phones are untested.
