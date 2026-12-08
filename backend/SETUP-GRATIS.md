# AL345 Squad Finder — backend gratis

Backend ini memakai Cloudflare Workers + D1. GitHub Pages tetap menjadi hosting website. Firebase, Supabase, dan kartu pembayaran tidak diperlukan.

## Setup satu kali (akun Cloudflare Free)

1. Buat akun Cloudflare Free di https://dash.cloudflare.com/sign-up — jangan pilih paket berbayar dan jangan masukkan kartu.
2. Buka Workers & Pages → Create → Worker. Beri nama `al345-mabar-api`.
3. Buka worker tersebut → Edit code. Salin seluruh isi file `backend/mabar-worker.js` dari repository ini, lalu Deploy.
4. Buka Storage & Databases → D1 SQL Database → Create database. Nama: `al345-mabar`.
5. Buka database → Console, jalankan seluruh SQL dari `backend/mabar-schema.sql`.
6. Buka worker → Settings → Bindings → Add → D1 database. Variable name harus `DB`, pilih database `al345-mabar`, lalu Save and deploy.
7. Catat alamat worker yang berakhiran `.workers.dev`.

## Sambungkan ke website

Di file utama `index.html`, ganti nilai `MABAR_API` yang saat ini masih memakai `YOUR-SUBDOMAIN` menjadi alamat worker, tanpa garis miring di akhir. Contoh format: `https://al345-mabar-api.NAMA-AKUN.workers.dev`.

Worker sudah membatasi posting maksimal 3 kali per 10 menit per alamat IP, menolak jadwal tidak valid, dan membuat posting kedaluwarsa setelah 24 jam.

## Tes

Buka `https://ALAMAT-WORKER/health`. Hasil yang benar adalah JSON dengan `ok: true`. Setelah itu buka AL345, buat posting uji, dan cek apakah posting tampil dari perangkat/browser lain.

Catatan: file Worker dan database SQL sudah disiapkan di repository, tetapi layanan Cloudflare tidak bisa dibuat atau diterbitkan dari GitHub Pages. Pembuatan akun, database, dan Deploy pertama harus dilakukan di dashboard Cloudflare. Paket Free cukup untuk memulai; jangan upgrade ke paket berbayar untuk langkah ini.
