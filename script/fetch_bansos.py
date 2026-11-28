import json, os
from datetime import datetime, timedelta

FILE = "bansos.json"
today = datetime.now()
expire_date = (today + timedelta(days=14)).strftime("%Y-%m-%d")

def load_existing():
    if os.path.exists(FILE):
        try:
            with open(FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return []
    return []

data = load_existing()
aktif = [x for x in data if x.get("expire", "9999") >= today.strftime("%Y-%m-%d")]
if len(aktif) == 0:
    aktif = [{"judul": "Cek Bansos PKH / BPNT Nganjuk", "isi": "Cek via aplikasi Cek Bansos Kemensos, bawa KTP & KK ke kelurahan.", "expire": expire_date, "status": "buka"}]

with open(FILE, 'w', encoding='utf-8') as f:
    json.dump(aktif, f, indent=2, ensure_ascii=False)
print(f"Bansos ok, total {len(aktif)}")
