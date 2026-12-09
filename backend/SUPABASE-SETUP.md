# AL345 — Aktivasi Supabase Free untuk Cari Mabar

Website utama tetap di GitHub Pages. Supabase hanya dipakai sebagai database bersama agar posting Cari Mabar langsung terlihat oleh semua pengunjung.

## Status
- Kode SQL dan integrasi disiapkan di repository.
- Belum aktif sampai proyek Supabase dibuat dan URL + publishable/anon key dimasukkan ke konfigurasi website.
- Gunakan paket Free. Jangan pilih upgrade/Pro dan jangan masukkan kartu pembayaran.
- Jangan pernah menaruh `service_role` / secret key di `index.html`.

## Aktivasi satu kali
1. Buka https://supabase.com/dashboard dan masuk/buat akun Supabase.
2. Buat satu project baru bernama `al345`, pilih Free Plan.
3. Setelah project siap, buka SQL Editor, tempel seluruh isi file `backend/mabar-schema.sql`, lalu tekan Run.
4. Buka Project Settings → API. Salin Project URL dan publishable key (atau legacy anon/public key). Jangan salin service_role/secret key.
5. Masukkan URL dan public key tersebut ke konfigurasi AL345 saat integrasi frontend diselesaikan.
6. Tes posting dari dua browser/perangkat. Posting harus tampil di keduanya dan menghilang setelah 24 jam.

## Keamanan
- Row Level Security aktif.
- Pengunjung hanya dapat membaca posting yang belum kedaluwarsa dan membuat posting baru yang lolos validasi.
- Tidak ada izin publik untuk mengubah atau menghapus posting.
- Hanya public/publishable key yang boleh berada di website; jangan pernah publikasikan secret/service_role key.

Paket Free cukup untuk memulai, tetapi memiliki batas penggunaan dan proyek gratis dapat dijeda setelah tidak aktif. Cek halaman pricing dan status project Supabase sebelum publikasi besar.
