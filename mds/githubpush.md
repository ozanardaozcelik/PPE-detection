# GitHub Push Kuralları

Bu dosya hem ekip üyeleri hem de AI asistanları (Claude Code vb.) içindir.
**AI ile push yapılırken bu kurallara harfiyen uyulmalıdır.**

## Branch Yapısı

```
main            ← sadece kararlı, sunuma hazır sürüm
 └── dev        ← herkesin işinin birleştiği ortak branch
      ├── ozan-dev    ← Ozan Arda Özçelik
      ├── eralp-dev   ← Eralp Akyüz
      └── yakup-dev   ← Yakup Aydın
```

## Hesap → Branch Eşlemesi

| GitHub hesabı | Kişi | Varsayılan push branch'i |
|---|---|---|
| `ozanardaozcelik` | Ozan Arda Özçelik | `ozan-dev` |
| `Eralpakyuz` | Eralp Akyüz | `eralp-dev` |
| `YAQE` | Yakup Aydın | `yakup-dev` |

## Kurallar

1. **Varsayılan:** Push, push'u yapan hesabın kendi `*-dev` branch'ine gider.
   Kullanıcı başka bir şey söylemediği sürece "pushla", "gönder", "commit at ve pushla" gibi her istek **kendi branch'ine** push demektir.
2. **`dev`'e push:** Sadece kullanıcı açıkça "dev'e pushla" / "dev'e merge et" derse.
3. **`main`'e push:** Sadece kullanıcı açıkça "main'e pushla" / "main'e merge et" derse.
4. **Başkasının branch'i:** Bir üye başka bir üyenin `*-dev` branch'ine **asla** push yapmaz.
5. **Force push** (`--force`, `--force-with-lease`) sadece kendi branch'inde ve kullanıcı açıkça isterse yapılır. `main` ve `dev`'de asla yapılmaz.
6. Push'tan önce `git pull --rebase origin <kendi-branch>` ile güncel olunur.

## AI İçin Push Prosedürü

Push yapmadan önce sırayla:

1. **Hesabı tespit et:**
   ```bash
   gh api user --jq .login
   ```
   `gh` yoksa veya giriş yapılmamışsa `git config kkd.branch` değerine bak. O da yoksa kullanıcıya kim olduğunu sor. **Tahmin etme.**
2. **Hedef branch'i belirle:** Yukarıdaki tablodan. Hesap tabloda yoksa push yapma, kullanıcıya sor.
3. **Kullanıcı mesajını kontrol et:** Açıkça "dev" veya "main" dendiyse hedef odur. Aksi halde hedef kendi branch'idir.
4. **Kendi branch'ine push:**
   ```bash
   git switch <kendi-branch>          # gerekiyorsa
   git pull --rebase origin <kendi-branch>
   git push origin <kendi-branch>
   ```
5. **dev'e push (açıkça istendiyse):**
   ```bash
   git switch dev && git pull origin dev
   git merge --no-ff <kendi-branch>
   KKD_IZIN=dev git push origin dev
   git switch <kendi-branch>
   ```
6. **main'e push (açıkça istendiyse):** `main`'e sadece `dev` merge edilir.
   ```bash
   git switch main && git pull origin main
   git merge --no-ff dev
   KKD_IZIN=main git push origin main
   git switch <kendi-branch>
   ```
7. Push sonrası kullanıcıya **hangi branch'e** push edildiğini açıkça söyle.

Merge sırasında çakışma (conflict) çıkarsa otomatik çözme. Çakışan dosyaları kullanıcıya göster ve nasıl çözüleceğini sor.

## Koruma Mekanizması (git hook)

`.githooks/pre-push` hook'u şunları engeller:
- `KKD_IZIN=dev` olmadan `dev`'e push
- `KKD_IZIN=main` olmadan `main`'e push
- Başka bir üyenin `*-dev` branch'ine push

Her üye repoyu klonladıktan sonra **bir kez** şunu çalıştırır:

```bash
bash scripts/kurulum.sh
```

Bu script hesabı algılar, kendi branch'ine geçer, düz `git push` komutunun o branch'e gitmesini sağlar ve hook'u etkinleştirir.

## Commit Mesajları

- Türkçe, kısa ve emir kipinde: `Dataset sınıf eşlemesini ekle`, `İhlal tablosunu düzelt`
- İlk satır en fazla ~60 karakter
