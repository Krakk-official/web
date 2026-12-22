# AL345 — Gaming Tools

**Website:** https://krakk-official.github.io/web/  
**Repository:** https://github.com/krakk-official/web

AL345 adalah website statis berbasis GitHub Pages. Fitur Cari Mabar menggunakan Supabase sebagai database publik dengan Row Level Security.

## Pembaruan otomatis

- GitHub Actions berjalan setiap 6 jam.
- Pembaruan dapat dijalankan manual melalui **GitHub → Actions → AL345 Auto Update → Run workflow**.
- Tes parser dijalankan sebelum data disimpan.
- Data yang diperbarui mencakup berita game, status kode redeem, tren Roblox, dan daftar pantauan lima pengalaman Roblox.
- Feed berita mencari publikasi 30 hari terakhir dari domain penerbit resmi; pengumuman resmi yang dikurasi manual dipertahankan saat refresh otomatis.
- Sorotan versi, karakter, dan event Genshin serta jadwal versi Honkai: Star Rail dikurasi dari pengumuman resmi dan diperbarui terpisah dari feed berita.

## Aplikasi dan akses offline

- AL345 menyediakan manifest PWA agar browser yang mendukung dapat memasangnya sebagai aplikasi.
- Service worker menyimpan halaman utama, Gaming Hub, Panduan, tujuh artikel evergreen, halaman informasi, ikon, dan salinan data publik terakhir yang berhasil dimuat.
- Saat offline, data yang tersedia adalah salinan terakhir di perangkat dan mungkin tidak mencerminkan pembaruan terbaru. Sambungkan kembali ke internet untuk mengambil data baru.

## Aturan kode redeem

- Halaman publik hanya menampilkan kode yang berstatus aktif dan memiliki verifikasi; kandidat yang belum terverifikasi tetap disimpan untuk pemeriksaan berikutnya, tetapi tidak ditampilkan sebagai kode aktif.
- Kandidat baru harus melewati aturan sumber dan pemeriksaan masa berlaku. Kode tidak otomatis diberi status AKTIF hanya karena tercantum di situs lain.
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

- Posting Cari Mabar disimpan di tabel `public.mabar_posts` pada Supabase dan disinkronkan ke pengunjung lain melalui pemuatan ulang otomatis setiap 15 detik.
- Posting berakhir otomatis setelah 24 jam; database menetapkan waktu pembuatan dan kedaluwarsa melalui trigger.
- Kebijakan RLS mengizinkan publik membaca posting aktif dan membuat posting, tetapi tidak mengizinkan publik mengubah atau menghapus posting.
- Skema, trigger, dan kebijakan RLS sudah terpasang di database yang digunakan situs. File `supabase/mabar.sql` diselaraskan dengan skema live sebagai referensi/pemulihan; jangan membuat proyek Supabase baru tanpa memperbarui konfigurasi situs.

## Panel pengelolaan

- `admin.html` menyediakan login Supabase dan dashboard baca-saja untuk statistik kunjungan serta posting Mabar aktif. Akses statistik agregat dibatasi ke akun yang terdaftar di `admin_users`; pengunjung umum hanya dapat mengirim catatan kunjungan.
- Tautan STATUS AUTO UPDATE membuka GitHub Actions. Perubahan global pada data statis tetap disimpan melalui commit ke repository.

## Statistik kunjungan

- `visitor.js` mencatat satu kunjungan setiap halaman utama, Gaming Hub, atau Panduan dibuka.
- Perpindahan tab di dalam Gaming Hub tidak menambah hitungan kedua kali.
- Identitas pengunjung disimpan sebagai token acak lokal yang di-hash; AL345 tidak mencatat alamat IP melalui penghitung ini.

## Struktur data

- data/game-updates.json — berita dan pembaruan game.
- data/game-spotlight.json — ringkasan versi, karakter, dan event Genshin yang dikurasi.
- data/roblox-trending.json — daftar Roblox populer.
- data/roblox-watchlist.json — statistik lima pengalaman Roblox.
- data/redeem-codes.json — kode redeem dan bukti sumber.
- scripts/ — pembaruan data otomatis.
- tests/ — tes parser dan aturan penyaringan.
