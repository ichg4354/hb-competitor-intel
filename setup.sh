#!/bin/bash
# 저장소 생성 + 최초 푸시
cd "$(dirname "$0")" || exit 1
NAME="${1:-hb-naver}"

printf '*.json\n!data/*.json\nnaver.log\n' > .gitignore
git init -q 2>/dev/null || true
git add -A
git commit -q -m "네이버 수집 자동화" 2>/dev/null || echo "커밋할 변경 없음 (이미 되어 있습니다)"
git branch -M main

echo
echo "커밋된 파일:"
git ls-files | sed 's/^/  /'
echo

if command -v gh >/dev/null 2>&1; then
  gh repo create "$NAME" --private --source=. --push
  echo
  echo "다음:  gh secret set NCP_KEY_ID   /   gh secret set NCP_KEY"
  exit 0
fi

echo "gh 가 없습니다. 두 가지 중 하나를 고르세요."
echo
echo "[A] gh 설치 (권장, 시크릿 등록까지 한 번에)"
if command -v brew >/dev/null 2>&1; then
  echo "    brew install gh && gh auth login"
else
  echo "    Homebrew 가 없습니다. 먼저 설치하세요:"
  echo "    /bin/bash -c \"\$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)\""
  echo "    그다음:  brew install gh && gh auth login"
fi
echo "    끝나면 이 스크립트를 다시 실행하세요."
echo
echo "[B] 브라우저로 저장소를 만들고 푸시"
echo "    1) https://github.com/new 에서 비공개 저장소 '$NAME' 를 만듭니다."
echo "       README, .gitignore, license 는 모두 체크하지 마세요."
echo "    2) 아래를 실행합니다:"
echo
echo "       cd ~/Downloads/hb-naver"
echo "       git remote remove origin 2>/dev/null"
echo "       git remote add origin https://github.com/ichg4354/$NAME.git"
echo "       git push -u origin main"
echo
echo "    3) 시크릿은 저장소 Settings > Secrets and variables > Actions 에서"
echo "       NCP_KEY_ID 와 NCP_KEY 를 추가합니다."
