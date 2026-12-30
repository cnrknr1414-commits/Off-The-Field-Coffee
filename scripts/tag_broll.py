#!/usr/bin/env python3
"""
tag_broll.py — stok klipleri ne gosterdiklerine gore etiketler (tek seferlik).

Her klipten 3 kare alinir, CLIP (ViT-B-32, ucretsiz, CPU) ile asagidaki
sahne turlerine benzerligi olculur. Sonuc assets/broll_tags.json'a yazilir:

  {"caner.02_043.mp4": {"top": ["crowd", "stadium"], "s": {"crowd": 0.31, ...}}}

assemble.py bu dosyayi okuyup anlatimdaki cumleye uyan klibi one cikarir.
Yeni klip yuklenince is akisi (etiketle.yml) yeniden calistirilir; daha once
etiketlenmis dosyalar atlanir.
"""
import glob, json, os, subprocess, sys, tempfile

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "assets", "broll_tags.json")

# Sahne turu -> CLIP'e verilen tarif. Anahtarlar assemble.py'deki
# kelime haritasiyla ayni olmali.
SCENES = {
    "play":       "american football players running a play on the field",
    "tackle":     "american football players tackling each other",
    "qb":         "a quarterback throwing a football",
    "catch":      "a receiver catching a football",
    "celebrate":  "football players celebrating a touchdown",
    "crowd":      "a cheering crowd of fans in a stadium",
    "fans":       "football fans wearing team jerseys",
    "stadium":    "a wide aerial shot of a football stadium",
    "night":      "stadium lights at night",
    "coach":      "a football coach on the sideline wearing a headset",
    "press":      "a person speaking at a press conference podium with microphones",
    "practice":   "a football team at practice doing training drills",
    "locker":     "football players in a locker room",
    "closeup":    "close up of a football player wearing a helmet",
    "injury":     "an injured football player on the ground with medical staff",
    "kick":       "a kicker kicking a field goal",
    "huddle":     "football players standing in a huddle",
    "referee":    "a referee signaling on a football field",
    "sideline":   "players standing on the sideline bench",
    # Kurguya GIRMEYECEK kareler: baska kanallarin kapanis/baslik kartlari.
    # Bunlardan biri one cikarsa assemble.py klibi havuza almaz.
    "endcard":    "a youtube end screen graphic with the words subscribe now and empty boxes",
    "titlecard":  "a graphic title card with large text on a plain background",
}
VERSION = 2      # sahne listesi degisince artir: butun klipler yeniden etiketlenir


def frames(path, tmp):
    try:
        d = float(subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", path], capture_output=True, text=True).stdout)
    except ValueError:
        return []
    outs = []
    for k, frac in enumerate((0.2, 0.5, 0.8)):
        o = os.path.join(tmp, f"f{k}.jpg")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{d * frac:.2f}",
                        "-i", path, "-frames:v", "1", "-vf", "scale=336:-2", o])
        if os.path.exists(o):
            outs.append(o)
    return outs


def main():
    import torch, open_clip
    from PIL import Image
    torch.set_num_threads(os.cpu_count() or 2)
    model, _, prep = open_clip.create_model_and_transforms(
        "ViT-B-32", pretrained="laion2b_s34b_b79k")
    tok = open_clip.get_tokenizer("ViT-B-32")
    # Takima ozel sahne tarifleri (forma rengi vb.) channel.json'dan
    try:
        ch = json.load(open(os.path.join(BASE, "channel.json"), encoding="utf-8"))
        SCENES.update({k: v for k, v in (ch.get("scene_prompts") or {}).items() if k in SCENES})
    except (OSError, ValueError):
        pass
    keys = list(SCENES)
    with torch.no_grad():
        t = model.encode_text(tok([SCENES[k] if k in ("endcard", "titlecard")
                                   else f"a photo of {SCENES[k]}" for k in keys]))
        t /= t.norm(dim=-1, keepdim=True)

    tags = {}
    if os.path.exists(OUT):
        tags = json.load(open(OUT, encoding="utf-8"))
    files = sorted(glob.glob(os.path.join(BASE, "work", "broll", "**", "*.*"),
                             recursive=True))
    files = [f for f in files if f.lower().endswith((".mp4", ".mov", ".mkv", ".webm", ".m4v"))]
    todo = [f for f in files if tags.get(os.path.basename(f), {}).get("v") != VERSION]
    print(f"[tag] {len(files)} klip, {len(todo)} yeni etiketlenecek", flush=True)

    for n, f in enumerate(todo, 1):
        with tempfile.TemporaryDirectory() as tmp:
            imgs = frames(f, tmp)
            if not imgs:
                continue
            with torch.no_grad():
                x = torch.stack([prep(Image.open(i).convert("RGB")) for i in imgs])
                v = model.encode_image(x)
                v /= v.norm(dim=-1, keepdim=True)
                sim = (100.0 * v.mean(0, keepdim=True) @ t.T).softmax(dim=-1)[0]
                # kart klibin sadece bir bolumunde olabilir: en kotu kareye bak
                per = (100.0 * v @ t.T).softmax(dim=-1)
                card = float(per[:, [keys.index("endcard"), keys.index("titlecard")]].sum(-1).max())
        s = {k: round(float(sim[j]), 3) for j, k in enumerate(keys)}
        top = sorted(s, key=s.get, reverse=True)[:3]
        tags[os.path.basename(f)] = {"top": top, "s": s, "card": round(card, 3), "v": VERSION}
        if n % 50 == 0 or n == len(todo):
            print(f"[tag] {n}/{len(todo)}  {os.path.basename(f)} -> {top}", flush=True)
            json.dump(tags, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)

    json.dump(tags, open(OUT, "w", encoding="utf-8"), ensure_ascii=False,
              indent=0, sort_keys=True)
    hist = {}
    for v in tags.values():
        hist[v["top"][0]] = hist.get(v["top"][0], 0) + 1
    print("[tag] dagilim:", json.dumps(dict(sorted(hist.items(), key=lambda x: -x[1]))))


if __name__ == "__main__":
    sys.exit(main())
