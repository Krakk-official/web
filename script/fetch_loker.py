import json, os
from datetime import datetime, timedelta

LOKER_FILE = "loker.json"
today = datetime.now()
expire_date = (today + timedelta(days=14)).strftime("%Y-%m-%d")

def load_existing():
    if os.path.exists(LOKER_FILE):
        try:
            with open(LOKER_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return []
    return []

existing = load_existing()
aktif = []
for item in existing:
    if item.get("status") != "buka":
        continue
    if item.get("expire"):
        try:
            if datetime.strptime(item["expire"], "%Y-%m-%d") < today:
                continue
        except:
            pass
    aktif.append(item)

if len(aktif) == 0:
    aktif = [
        {"judul": "Crew Mie Gacoan Nganjuk", "perusahaan": "Mie Gacoan", "lokasi": "Nganjuk Kota", "gaji": "Rp 1,2 - 2,4 Juta", "pendidikan": "SMA/SMK", "deskripsi": "Pria/Wanita, maks 25 thn, siap shift.", "wa": "6281234567890", "status": "buka", "expire": expire_date},
        {"judul": "Part Time Store Crew Nganjuk", "perusahaan": "NINETYNINE", "lokasi": "Jl. Yos Sudarso, Nganjuk", "gaji": "Part Time 6 Jam", "pendidikan": "SMA/SMK", "deskripsi": "Cewek 20-27 thn, berhijab, tidak kuliah.", "wa": "6281234567890", "status": "buka", "expire": expire_date}
    ]

with open(LOKER_FILE, 'w', encoding='utf-8') as f:
    json.dump(aktif, f, indent=2, ensure_ascii=False)
print(f"Berhasil, total {len(aktif)} loker")
