# Cost Monitoring – Fungsi OSF Zona 12 (Streamlit + MySQL)

Kebutuhan: Python 3.9+, MySQL/MariaDB, server/VPS yang bisa menjalankan proses Python terus-menerus.

## Pasang
1. `python -m venv .venv && source .venv/bin/activate` (Windows: `.venv\Scripts\activate`)
2. `pip install -r requirements.txt`
3. Impor `schema.sql` ke MySQL (jika tidak boleh CREATE DATABASE, hapus 2 baris pertama dan impor ke database yang sudah dibuat).
4. Salin `.streamlit/secrets.toml.example` menjadi `.streamlit/secrets.toml`, isi koneksi database.
5. `python buat_admin.py` untuk membuat admin (bisa diulang untuk menambah admin atau mengganti password).
6. Jalankan: `streamlit run app.py --server.port 8501`

## Jalan terus di server (Linux, systemd)
`/etc/systemd/system/costmon.service`:
```
[Unit]
Description=Cost Monitoring Streamlit
After=network.target

[Service]
WorkingDirectory=/opt/cost-monitoring-streamlit
ExecStart=/opt/cost-monitoring-streamlit/.venv/bin/streamlit run app.py --server.port 8501 --server.address 127.0.0.1 --server.headless true
Restart=always
User=www-data

[Install]
WantedBy=multi-user.target
```
Lalu: `sudo systemctl enable --now costmon`

## Nginx + HTTPS (wajib mendukung WebSocket)
```
location / {
    proxy_pass http://127.0.0.1:8501;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_set_header Host $host;
    proxy_read_timeout 86400;
}
```
Pasang sertifikat HTTPS (mis. Let's Encrypt).

## Catatan
- `public_view = false` (default): semua halaman butuh login admin. Ubah ke `true` hanya untuk jaringan internal.
- Login berlaku per sesi browser; memuat ulang halaman memerlukan login lagi.
- File invoice disimpan di `storage/invoices/` (nama acak). Cadangkan folder ini dan database secara rutin.
- Streamlit Community Cloud tidak menyimpan file permanen, jadi tidak cocok untuk unggah invoice kecuali penyimpanan file dipindah ke layanan lain.
- Jangan unggah `.streamlit/secrets.toml` ke GitHub (sudah ada di `.gitignore`).
