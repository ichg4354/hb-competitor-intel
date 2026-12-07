# 네이버 수집 자동화

매주 월요일 오전 8시 41분(KST)에 GitHub Actions가 네이버 뉴스와 키워드를 수집해
`data/` 아래에 날짜별 JSON으로 커밋합니다. 최신본은 `data/latest_*.json` 입니다.

## 설치

1. 비공개 저장소를 만들고 이 폴더를 올립니다.
2. 저장소 Settings > Secrets and variables > Actions 에서 시크릿을 추가합니다.

| 이름 | 값 |
|---|---|
| `NCP_KEY_ID` | NAVER API HUB Client ID |
| `NCP_KEY` | NAVER API HUB Client Secret |

검색광고 키가 생기면 `SEARCHAD_API_KEY`, `SEARCHAD_SECRET`, `CUSTOMER_ID` 를 더 넣습니다.
없으면 절대 검색수만 비고 나머지는 그대로 수집됩니다.

3. Actions 탭에서 "네이버 수집" > Run workflow 로 한 번 수동 실행해 확인합니다.

## 확인할 것

첫 실행의 "네이버 연결 확인" 단계를 보십시오. 응답 코드가 000 이면 러너에서도
네이버에 닿지 못한다는 뜻이고, 그때는 이 방식이 성립하지 않습니다.
코드가 찍히면(401, 404 등 무엇이든) 연결은 된 것입니다.

## 수집 범위

- 뉴스: 최근 21일, 주제 4종, 질의 19개
- 키워드: 최근 13개월 상대지수, 기기·성별·연령 비중, 블로그·카페·뉴스 문서수
- 절대 검색수는 검색광고 시크릿이 있을 때만
