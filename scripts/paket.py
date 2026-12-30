#!/usr/bin/env python3
"""
paket.py — her videonun teslimat paketini hazirlar (work/paket/).

  anlatim.txt   : seslendirilen Ingilizce metin (content/queue/_metin/<baslik>.txt)
  aciklama.txt  : YouTube aciklamasi. <baslik>.aciklama.txt varsa o kullanilir
                  (senaryoyu yazan Claude hazirlar), yoksa metinden uretilir.
  kaynaklar.txt : <baslik>.kaynaklar.txt varsa o; yoksa uyari.
  rapor.txt     : teknik ve icerik kontrol raporu (sure, ses seviyesi,
                  kurgu dagilimi, akilli b-roll, uyarilar).

Kullanim: paket.py <ses_dosyasi_yolu> "<baslik>"
Hicbir adimi basarisiz olsa bile videonun yayinlanmasini engellemez.
"""
import json, os, re, subprocess, sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "work", "paket")


def read(path):
    try:
        with open(path, encoding="utf-8-sig", errors="replace") as f:
            return f.read().strip()
    except OSError:
        return ""


def probe(path, entry):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", entry,
                        "-of", "default=nw=1:nk=1", path],
                       capture_output=True, text=True)
    return r.stdout.strip().splitlines()


def loudness(path):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-vn", "-af",
                        "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    p = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r.stderr)
    return (float(i[-1]) if i else None), (float(p[-1]) if p else None)


def main():
    audio, title = sys.argv[1], sys.argv[2]
    stem = os.path.splitext(os.path.basename(audio))[0]
    qdir = os.path.join(BASE, "content", "queue", "_metin")
    os.makedirs(OUT, exist_ok=True)
    warn = []

    script = read(os.path.join(qdir, stem + ".txt"))
    if script:
        open(os.path.join(OUT, "anlatim.txt"), "w", encoding="utf-8").write(script + "\n")
    else:
        warn.append("Anlatim metni bulunamadi (_metin klasorunde yok).")

    desc = read(os.path.join(qdir, stem + ".aciklama.txt"))
    if not desc:
        try:
            ch = json.load(open(os.path.join(BASE, "channel.json"), encoding="utf-8"))
        except Exception:
            ch = {}
        sents = re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", script))[:3]
        desc = (f"{title}\n\n" + " ".join(sents) +
                f"\n\nSubscribe to {ch.get('name', 'the channel').title()} for daily "
                f"{ch.get('nickname', '')} news and analysis.\n\n{ch.get('hashtags', '')}")
        warn.append("YouTube aciklamasi otomatik uretildi (ozel aciklama dosyasi yok).")
    open(os.path.join(OUT, "aciklama.txt"), "w", encoding="utf-8").write(desc.strip() + "\n")

    src = read(os.path.join(qdir, stem + ".kaynaklar.txt"))
    if not src:
        src = "Bu video icin kaynak listesi eklenmedi."
        warn.append("Kaynak listesi yok: gercek alintilar dogrulanmadan yayinlanmamali.")
    rp = read(os.path.join(BASE, "work", "roportajlar.txt"))
    if rp:
        src += "\n\nRÖPORTAJ BOLUMLERI (video saniyesi <- kaynak klip ve zaman kodu):\n" + rp
        warn.append("Videoda gercek roportaj var: kullanim hakkini yayindan once kontrol et.")
    open(os.path.join(OUT, "kaynaklar.txt"), "w", encoding="utf-8").write(src.strip() + "\n")

    # ---- teknik rapor
    final = os.path.join(BASE, "work", "final.mp4")
    lines = [f"TEKNIK VE ICERIK KONTROL RAPORU", f"Baslik: {title}", ""]
    try:
        dur = float(probe(final, "format=duration")[0])
        size = os.path.getsize(final) / 1e6
        w, h = probe(final, "stream=width,height")[:2]
        lines += [f"Sure: {int(dur // 60)} dk {int(dur % 60)} sn",
                  f"Boyut: {size:.0f} MB   Cozunurluk: {w}x{h}"]
        if dur < 9 * 60:
            warn.append(f"Video {dur / 60:.1f} dk: hedef 12-15 dk'nin altinda.")
        lufs, peak = loudness(final)
        if lufs is not None:
            lines.append(f"Ses seviyesi: {lufs:.1f} LUFS (hedef -14), tepe {peak} dBFS")
            if abs(lufs + 14) > 2:
                warn.append(f"Ses seviyesi hedeften uzak ({lufs:.1f} LUFS).")
    except Exception as e:
        warn.append(f"Final video olculemedi: {e}")

    log = read(os.path.join(BASE, "work", "assemble.log"))
    for pat in (r"kurgu karisimi:.*", r"akilli b-roll:.*", r"music bed:.*",
                r"no music library.*", r"b-roll: \d+ clips.*"):
        m = re.findall(pat, log)
        if m:
            lines.append(m[-1].strip())
    if "no music library" in log:
        warn.append("Muzik kutuphanesi yok: video muziksiz.")
    if script:
        words = len(script.split())
        lines.append(f"Metin: {words} kelime")
    lines += ["", "UYARILAR:" if warn else "UYARI YOK."] + [f"- {w}" for w in warn]
    open(os.path.join(OUT, "rapor.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:      # paket hicbir zaman videoyu durdurmasin
        print(f"[paket] atlandi: {e}")
