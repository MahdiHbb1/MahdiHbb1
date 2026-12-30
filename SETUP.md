# Panduan Push & Aktivasi Otomatis (`MahdiHbb1`)

Seluruh desain **V5 Pure Monochrome & Brushed Silver (Typographic Foil)** sudah siap pakai di `d:\HBB\githubprofile\MahdiHbb1`, lengkap dengan font Latin WOFF2 ter-embed (`Instrument Serif`, `Plus Jakarta Sans`, `JetBrains Mono`) dan **0 ketergantungan widget pihak ketiga**.

## 1. Push ke GitHub (`MahdiHbb1/MahdiHbb1`)

Jalankan di PowerShell setelah meninjau isi folder:

```powershell
cd d:\HBB\githubprofile\MahdiHbb1
git init
git branch -M main
git remote add origin https://github.com/MahdiHbb1/MahdiHbb1.git
git add .
git commit -m "feat: brushed silver editorial monochrome profile README"
git push -u origin main --force-with-lease
```

> **Catatan**: Jika kamu ingin menyimpan riwayat commit lama terlebih dahulu, clone dulu repo lama ke folder terpisah atau gunakan `git fetch origin` sebelum `push`.

## 2. Jalankan Sync GraphQL Pertama (Wajib Sekali)

Saat ini file SVG lokal menampilkan `public_repos` dan proporsi bahasa asli dari REST API publik. Untuk mengisi **Commits 12M**, **PRs & Reviews**, **Current / Best Streak**, **3D Skyline asli**, **90-day sparkline asli**, dan **rasio bahasa byte-exact**:

1. Buka `https://github.com/MahdiHbb1/MahdiHbb1/actions`.
2. Klik workflow **Update Profile README**.
3. Klik **Run workflow** -> **Run workflow**.
4. Setelah selesai (~20 detik), Actions otomatis melakukan commit ke `assets/generated/` dan berjalan harian pukul `00:15 UTC`.

### Opsional: Menghitung Kontribusi Repo Privat
1. Buat Fine-grained Personal Access Token (Read-only) di GitHub Settings -> Developer settings -> Personal access tokens.
2. Simpan sebagai Repository Secret dengan nama **`GH_STATS_TOKEN`** di `Settings -> Secrets and variables -> Actions`.

## 3. Quick Wins 5 Menit di Pengaturan GitHub

- **Isi sidebar profil** (`Edit profile`):
  - Bio: `AI & ML Researcher (Intern @ BRIN) · Systems & Security Engineer · Prev. Head of IT Sec @ CODELINES`
  - Company: `BRIN`
  - Location: `Semarang, Indonesia`
  - Website: `https://mahdihabibi.vercel.app`
- **Perbaiki deskripsi `fraud-app-project`**: ganti `"I try to build a fraud detection app"` menjadi `AI fraud detection system running in production at BMT Insan Mandiri.`
- **Pin 6 repo terkuat**: `fraud-app-project`, `vaultmark`, `fabric-cnn`, `signalrewind`, `universal-cryptanalysis-engine`, `JKommerce`.
