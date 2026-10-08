#!/usr/bin/env bash
# Repoyu klonladıktan sonra her üye bir kez çalıştırır.
# GitHub hesabını algılar, kişisel branch'i ayarlar ve push korumasını etkinleştirir.
set -e

cd "$(git rev-parse --show-toplevel)"

hesap=""
if command -v gh >/dev/null 2>&1; then
    hesap=$(gh api user --jq .login 2>/dev/null || true)
fi

case "$hesap" in
    ozanardaozcelik) branch=ozan-dev ;;
    Eralpakyuz)      branch=eralp-dev ;;
    YAQE)            branch=yakup-dev ;;
    *)
        echo "GitHub hesabı algılanamadı (gh CLI ile giriş yapılmamış olabilir)."
        echo "Kimsin?  1) Ozan   2) Eralp   3) Yakup"
        read -r secim
        case "$secim" in
            1) branch=ozan-dev ;;
            2) branch=eralp-dev ;;
            3) branch=yakup-dev ;;
            *) echo "Geçersiz seçim."; exit 1 ;;
        esac
        ;;
esac

git config kkd.branch "$branch"
git config core.hooksPath .githooks
git config push.default upstream

git fetch origin
git switch "$branch" 2>/dev/null || git switch -c "$branch" --track "origin/$branch"
git branch --set-upstream-to="origin/$branch" "$branch"

echo "✅ Kurulum tamam. Branch'in: $branch"
echo "   Artık 'git push' otomatik olarak origin/$branch branch'ine gider."
echo "   Kurallar: mds/githubpush.md"
