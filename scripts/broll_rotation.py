#!/usr/bin/env python3
"""
broll_rotation.py — videolar arasinda ayni stok klip denk gelmesin.

Her video 946 kliplik depodan 420 tanesini indiriyor. Eskiden bu secim
tamamen rastgeleydi (shuf), yani iki video stoklarinin neredeyse yarisini
paylasiyordu ve ayni sahneler kanalda tekrar tekrar gorunuyordu.

Artik her klibin kac videoda kullanildigi bir kayitta tutuluyor
("broll-kayit" release'indeki broll_usage.json). Secim:
  1. en az kullanilan klipler once (hic kullanilmamislar en basta),
  2. esitlikte en uzun suredir kullanilmayan once,
  3. o da esitse videoya ozel bir tohumla karistirilmis sira.
Boylece depo bitene kadar hicbir klip ikinci bir videoya girmez; depo
bitince en eskiden baslayarak doner.

Kullanim:
  broll_rotation.py pick KAYIT.json ADET TOHUM < liste.tsv > secilen.tsv
      liste.tsv satirlari: "<etiket>\t<dosya adi>"
  broll_rotation.py update KAYIT.json KULLANILAN.txt VIDEO_ADI
      KULLANILAN.txt: her satirda bir dosya adi (assemble.py yazar)
"""
import hashlib, json, os, sys, time


def load(path):
    try:
        with open(path) as f:
            data = json.load(f)
        if isinstance(data, dict) and isinstance(data.get("clips"), dict):
            return data
    except Exception:
        pass
    return {"clips": {}, "videos": []}


def pick(reg_path, n, seed):
    reg = load(reg_path)["clips"]
    rows = [l.rstrip("\n") for l in sys.stdin if l.strip()]

    def key(row):
        name = row.split("\t", 1)[-1]
        rec = reg.get(name) or {}
        h = hashlib.sha1((seed + "|" + name).encode()).hexdigest()
        return (int(rec.get("count", 0)), rec.get("last", ""), h)

    rows.sort(key=key)
    # Ayni anda calisan isler (JOB_INDEX 0, 1, 2...) listenin farkli
    # dilimlerinden baslar; yoksa hepsi ayni "en az kullanilan" klipleri alirdi.
    n = max(0, int(n))
    try:
        job = int(os.environ.get("JOB_INDEX", "0") or 0)
    except ValueError:
        job = 0
    if rows and job > 0 and n < len(rows):
        start = (job * n) % len(rows)
        rows = rows[start:] + rows[:start]
    chosen = rows[:n]
    fresh = sum(1 for r in chosen if not reg.get(r.split("\t", 1)[-1]))
    print(f"[rotation] {len(chosen)} klip secildi: {fresh} tanesi daha once "
          f"hic kullanilmamis, {len(chosen) - fresh} tanesi en eski kullanilanlar",
          file=sys.stderr)
    sys.stdout.write("".join(r + "\n" for r in chosen))


def update(reg_path, used_path, title):
    data = load(reg_path)
    try:
        used = [l.strip() for l in open(used_path) if l.strip()]
    except FileNotFoundError:
        used = []
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    for name in used:
        rec = data["clips"].setdefault(name, {"count": 0, "last": ""})
        rec["count"] = int(rec.get("count", 0)) + 1
        rec["last"] = now
    data["videos"] = (data.get("videos") or [])[-200:] + [
        {"title": title, "at": now, "clips": len(used)}]
    with open(reg_path, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=0)
    total = len(data["clips"])
    print(f"[rotation] kayit guncellendi: bu video {len(used)} klip kullandi, "
          f"simdiye kadar toplam {total} farkli klip kullanildi")


if __name__ == "__main__":
    if len(sys.argv) >= 5 and sys.argv[1] == "pick":
        pick(sys.argv[2], sys.argv[3], sys.argv[4])
    elif len(sys.argv) >= 5 and sys.argv[1] == "update":
        update(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        sys.exit(__doc__)
