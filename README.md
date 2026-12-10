# AL345 — Gaming Tools

**Website:** https://krakk-official.github.io/web/  
**Repository:** https://github.com/krakk-official/web

AL345 adalah website statis berbasis GitHub Pages. Tidak menggunakan Supabase atau database eksternal.

## Pembaruan otomatis

- GitHub Actions berjalan setiap 6 jam.
- Pembaruan dapat dijalankan manual melalui **GitHub → Actions → AL345 Auto Update → Run workflow**.
- Tes parser dijalankan sebelum data disimpan.
- Data yang diperbarui mencakup berita game, status kode redeem, tren Roblox, dan daftar pantauan lima pengalaman Roblox.
- Ringkasan versi/banner/event Genshin pada game-spotlight.json masih dikurasi dari pengumuman resmi; kartu spotlight ini belum sepenuhnya otomatis. Berita Genshin di feed GAME UPDATE tetap diperbarui otomatis.

## Aplikasi dan akses offline

- AL345 menyediakan manifest PWA agar browser yang mendukung dapat memasangnya sebagai aplikasi.
- Service worker menyimpan halaman utama, halaman informasi, ikon, dan salinan data publik terakhir yang berhasil dimuat.
- Saat offline, data yang tersedia adalah salinan terakhir di perangkat dan mungkin tidak mencerminkan pembaruan terbaru. Sambungkan kembali ke internet untuk mengambil data baru.

## Aturan kode redeem

- Kode dari daftar komunitas/media ditampilkan sebagai **DIRAGUKAN / BELUM TERVERIFIKASI**.
- Sebagian besar kandidat baru harus ditemukan pada minimal dua sumber. Dua pemantau tunggal yang masih segar hanya boleh menambahkan kandidat dengan status diragukan.
- Kode tidak otomatis diberi status AKTIF hanya karena tercantum di situs lain.
- Kode ditandai kedaluwarsa bila ada tenggat yang dapat diperiksa atau bukti sumber yang cukup.
- AL345 tidak masuk ke akun game dan tidak mengirim kode untuk diuji. Keberhasilan penukaran tetap bergantung pada akun, server, kuota, dan masa berlaku.

## Data Roblox

Daftar pantauan: Blox Fruits, Grow a Garden, Blade Ball, Brookhaven RP, dan Pet Simulator 99.

Data publik yang diambil meliputi jumlah pemain, kunjungan, deskripsi, dan waktu pembaruan pengalaman. Data ini **bukan** feed event dalam game secara langsung. API event untuk pengalaman milik developer lain dapat memerlukan izin atau kunci API dari pemiliknya.

## Batasan sumber

- Sumber yang memerlukan login, API berizin, atau akses privat seperti sebagian grup Facebook, Discord, dan TikTok tidak dianggap otomatis terhubung.
- Kode yang belum bisa dikonfirmasi melalui sumber yang layak tetap diberi label diragukan.
- Tidak ada jaminan semua kode yang beredar dapat ditemukan atau berhasil ditukar.

## Cari Mabar

- Kartu squad dibuat dan disimpan secara lokal di browser pembuat.
- Pengguna dapat membagikan tautan kartu agar teman dapat membukanya; tautan berbagi berlaku 24 jam.
- Tidak ada papan posting publik bersama atau sinkronisasi antarperangkat karena situs ini tidak memakai layanan database/backend.
- Data lokal dapat dihapus melalui pengaturan penyimpanan browser.

## Panel pengelolaan

Tidak ada panel admin web yang mengubah data publik. Tautan STATUS AUTO UPDATE membuka GitHub Actions. Perubahan global disimpan melalui commit ke repository, dan workflow otomatis memperbarui file data.

## Struktur data

- data/game-updates.json — berita dan pembaruan game.
- data/game-spotlight.json — ringkasan versi, karakter, dan event Genshin yang dikurasi.
- data/roblox-trending.json — daftar Roblox populer.
- data/roblox-watchlist.json — statistik lima pengalaman Roblox.
- data/redeem-codes.json — kode redeem dan bukti sumber.
- scripts/ — pembaruan data otomatis.
- tests/ — tes parser dan aturan penyaringan.
