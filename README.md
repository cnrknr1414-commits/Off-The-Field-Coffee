# Off-The-Field-Coffee
Off The Field Coffee

## Nasıl video yapılır
1. Metni bilgisayarındaki ses programında **terry** sesiyle seslendir (mp3/wav).
2. Dosyanın adını videonun başlığı yap, ör. `49ERS BOMBSHELL QB DECISION.mp3`.
3. Dosyayı GitHub'da reponun **köküne** (veya `content/queue/` klasörüne) yükle.
4. GitHub Actions videoyu kendisi kurar (~15 dk). Bitince:
   - **Releases** sayfasında video indirmeye açılır,
   - **Issues** altında "VIDEO HAZIR" bildirimi açılır.

Aynı anda birden fazla ses dosyası atılabilir, her biri ayrı makinede kurulur.
Aynı adlı dosya ikinci kez video yapılmaz (önce o Release'i sil ya da dosyanın adını değiştir).

## Montajda tekrar yok
- Bir videonun içinde aynı stok klip iki kez kullanılmaz, art arda benzer sahneler gelmez.
- Videolar arasında da tekrar yok: her klibin kaç videoda kullanıldığı
  `broll-kayit` release'inde tutulur ve yeni video önce hiç kullanılmamış kliplerden kurulur.
  Depo bitince en eski kullanılandan başlayarak döner. Bu release'i silme.
