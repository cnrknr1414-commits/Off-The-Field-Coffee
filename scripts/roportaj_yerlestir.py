#!/usr/bin/env python3
"""
roportaj_yerlestir.py — gercek roportaj goruntulerini final videoya yerlestirir.

Ses sistemi metindeki [ROPORTAJ: dosya 0:12-0:31 | Konusmaci] isaretlerini
isleyince roportajin sesini anlatimin icine koyar ve iki sey birakir:
  content/queue/<baslik>.roportaj.json   hangi saniyede hangi klip
  content/queue/_roportaj/<baslik>__N.mp4  o bolumun goruntusu (sessiz)

Bu betik o saniyelerde stok goruntunun yerine roportaj goruntusunu koyar ve
alta konusmacinin adini yazar. Ses zaten anlatimin icinde, dokunulmaz.
Yan dosya yoksa hicbir sey yapmaz.

Kullanim: roportaj_yerlestir.py <ses_dosyasi_yolu>
"""
import json, os, subprocess, sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def probe_wh(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                        "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    w, h = r.stdout.strip().split(",")[:2]
    return int(w), int(h)


def esc(t):
    return (t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\u2019")
             .replace("%", "\\%"))


def main():
    audio = sys.argv[1]
    stem = os.path.splitext(os.path.basename(audio))[0]
    qdir = os.path.join(BASE, "content", "queue")
    side = os.path.join(qdir, f"{stem}.roportaj.json")
    if not os.path.exists(side):
        print("[roportaj] bu videoda roportaj yok")
        return
    wins = json.load(open(side, encoding="utf-8")).get("windows", [])
    wins = [w for w in wins
            if os.path.exists(os.path.join(qdir, "_roportaj", w["clip"]))]
    if not wins:
        print("[roportaj] yan dosya var ama klip bulunamadi, atlandi")
        return

    final = os.path.join(BASE, "work", "final.mp4")
    tmp = os.path.join(BASE, "work", "final_rp.mp4")
    W, H = probe_wh(final)
    font = os.path.join(BASE, "assets", "Oswald-Var.ttf")

    try:
        col = "0x%02X%02X%02X" % tuple(json.load(open(os.path.join(
            BASE, "channel.json"), encoding="utf-8"))["palette"]["primary"])
    except Exception:
        col = "0x202020"
    inputs, chains, last = ["-i", final], [], "0:v"
    for k, w in enumerate(wins, 1):
        inputs += ["-i", os.path.join(qdir, "_roportaj", w["clip"])]
        s, e = float(w["start"]), float(w["end"])
        chains.append(
            f"[{k}:v]scale={W}:{H}:force_original_aspect_ratio=decrease,"
            f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1,"
            f"setpts=PTS-STARTPTS+{s:.3f}/TB[r{k}]")
        nxt = f"o{k}"
        chains.append(f"[{last}][r{k}]overlay=enable='between(t,{s:.3f},{e:.3f})'"
                      f":eof_action=pass[{nxt}]")
        last = nxt
        who = (w.get("who") or "").strip()
        if who and os.path.exists(font):
            nxt = f"t{k}"
            fs = max(28, H // 22)
            chains.append(
                f"[{last}]drawtext=fontfile='{font}':text='{esc(who.upper())}':"
                f"fontsize={fs}:fontcolor=white:box=1:boxcolor={col}@0.85:"
                f"boxborderw={fs // 2}:x={W // 20}:y=h-{H // 6}:"
                f"enable='between(t,{s + 0.3:.3f},{min(e, s + 6):.3f})'[{nxt}]")
            last = nxt
    cmd = ["ffmpeg", "-y", "-v", "error", *inputs,
           "-filter_complex", ";".join(chains), "-map", f"[{last}]", "-map", "0:a?",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
           "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", tmp]
    subprocess.run(cmd, check=True)
    os.replace(tmp, final)
    tot = sum(float(w["end"]) - float(w["start"]) for w in wins)
    print(f"[roportaj] {len(wins)} roportaj bolumu yerlestirildi ({tot:.0f} sn)")
    # pakete kaynak/zaman kodu notu
    os.makedirs(os.path.join(BASE, "work", "paket"), exist_ok=True)
    with open(os.path.join(BASE, "work", "roportajlar.txt"), "w", encoding="utf-8") as f:
        for w in wins:
            f.write(f"{w['start']:>7.1f}-{w['end']:<7.1f} sn  {w.get('who') or '?'}  "
                    f"<- {w['source']} {w['from']}-{w['to']}\n")


if __name__ == "__main__":
    main()
