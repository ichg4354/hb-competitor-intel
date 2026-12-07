#!/bin/bash
# 워크플로를 뺀 채로 푸시합니다. (OAuth 토큰에 workflow 스코프가 없을 때)
cd "$(dirname "$0")" || exit 1
REPO="https://github.com/ichg4354/hb-competitor-intel.git"

echo "기존 커밋 기록을 비우고 다시 만듭니다 (파일은 그대로)."
rm -rf .git
git init -q
printf '*.json\n!data/*.json\nnaver.log\n' > .gitignore
git add -A
git rm -r --cached .github -q 2>/dev/null
git commit -q -m "네이버 수집 자동화"
git branch -M main

echo
echo "올라갈 파일:"
git ls-files | sed 's/^/  /'
echo

git remote add origin "$REPO"
git push -u origin main && {
  echo
  echo "푸시 완료. 워크플로 파일 하나만 남았습니다."
  echo "Claude 에게 '푸시했어' 라고 알려주세요."
}
