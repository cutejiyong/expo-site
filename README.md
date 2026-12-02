# 전국 전시·박람회 일정

대한민국 전시회·박람회 일정을 정기 / 비정기로 나눠 보여주는 정적 웹사이트입니다.
서버 없이 HTML 한 장과 JSON 데이터 파일로 돌아가서, 무료 호스팅에 그대로 올릴 수 있습니다.

## 폴더 구조

```
index.html          페이지 (디자인 + 필터 + 타임라인)
data/events.json    행사 데이터 (여기만 고치면 사이트 내용이 바뀜)
data/popups.json    팝업스토어 데이터
data/candidates.json 자동 갱신이 찾은 새 행사 후보 (사이트에는 안 보임)
scripts/            자동 갱신 스크립트
CLAUDE.md           Claude Code용 프로젝트 설명
```

## 내 컴퓨터에서 미리 보기

`fetch()`로 JSON을 읽기 때문에 파일을 더블클릭하면 데이터가 안 뜹니다. 폴더에서 아래 명령을 실행하세요.

```
python3 -m http.server 8000
```

그다음 브라우저에서 http://localhost:8000 을 엽니다.

## 모두가 볼 수 있게 배포하기 (무료)

### 방법 A. GitHub Pages
1. GitHub에 새 저장소(public)를 만들고 이 폴더 내용을 올립니다.
2. 저장소의 Settings → Pages → Branch를 `main` / `/ (root)`로 지정합니다.
3. 몇 분 뒤 `https://<아이디>.github.io/<저장소이름>/` 주소로 열립니다.

### 방법 B. Cloudflare Pages 또는 Netlify
1. 계정을 만들고 GitHub 저장소를 연결합니다 (빌드 명령 없음, 출력 폴더 `/`).
2. `프로젝트이름.pages.dev` 또는 `프로젝트이름.netlify.app` 주소가 바로 생깁니다.

### 자체 도메인 연결 (선택)
도메인 업체에서 산 주소를 호스팅 설정의 Custom domain에 등록하고, 안내하는 DNS 값을 넣으면 됩니다.

## 행사 추가·수정

`data/events.json`에 아래 형식으로 한 줄을 추가합니다.

```json
{"name":"행사명","start":"2027-03-10","end":"2027-03-12","venue":"코엑스 A홀","region":"서울",
 "category":"IT·전자","type":"정기","cycle":"매년","status":"확정","source":"https://출처주소","note":"선택"}
```

- `homepage`: 전시회 공식 홈페이지 (있으면 카드의 "공식 홈페이지" 버튼이 여기로 감)
- `venue_page`: 공식 홈페이지가 없을 때, 전시장 사이트의 해당 행사 상세 페이지 ("전시장 행사 안내" 버튼)
- `source`: 날짜를 확인한 근거. 위 두 개가 모두 없을 때만 "출처 보기" 버튼으로 보임
- `ticket`: 입장권 정보. `{"need":true,"price":"15,000원","vary":true,"detail":"얼리버드 12,000원"}`
  - `need`: `false`면 "무료 입장", `true`면 입장권 필요, 없거나 `null`이면 "입장권 정보 미확인"
  - `price`: 정가(현장가). 모르면 생략하면 "금액 미공개"로 보임
  - `vary`: 얼리버드·사전등록 할인처럼 가격이 바뀌면 `true` → "(변동)"이 붙음
- `type`: `정기` 또는 `비정기`
- `status`: `확정` 또는 `예정` (예정은 점선으로 표시되고 "날짜 재확인 필요"가 붙음)
- `index.html` 상단의 "기준" 날짜(`id="upd"`)도 같이 바꿔 주세요.

## 팝업 자동 수집
- **월~토 오후 10시 + 일요일 20시 (GitHub Actions)**: `.github/workflows/update-popups.yml`이 (일요일은 Claude 작업 `expo-ig-collect`가 직접 실행) `scripts/update_popups.py`를 돌려 `data/popups.json`을 새로 만든다.
  - 신세계백화점 지점별 쇼핑정보의 '팝업 스토어'·'OPEN STAGE' 항목, 더현대 서울 WEEKLY POP-UP 글, 롯데백화점 지점별 쇼핑정보의 [Pop-Up] 구역만 읽는다. 모두 robots.txt가 허용하는 경로다.
  - 이름·기간·위치 같은 사실 정보만 가져오고 소개 문구·이미지는 가져오지 않는다. 문화센터·학기·중고 같은 항목은 거른다.
  - 백화점 밖 팝업은 공식 출처(브랜드 공식 계정 등)를 확인해 `data/popups_manual.json`에 손으로 넣는다.
  - 한 곳이 실패하면 그 백화점의 지난 데이터를 유지한다.
  - 소개글은 `data/popup_notes.json`(키: 팝업 이름|시작일)에 공지의 사실만 뽑아 새로 쓴 문장을 넣는다. 없는 팝업은 이름·장소·기간으로 만든 기본 문장(`summaryAuto: true`)이 붙고, 월간 점검 때 제대로 된 소개글로 바꾼다.

## 즐겨찾기
- 박람회·팝업 목록의 ☆을 누르면 즐겨찾기 탭(`#favorites`)에 모입니다.
- 로그인 없이 브라우저 localStorage(`expoFav`)에 저장돼서 기기마다 따로예요.
- 즐겨찾기 탭의 "캘린더에 넣기"는 하루 종일 일정이 담긴 .ics 파일을 만들어요. 아이폰은 바로 캘린더 추가 화면이 뜨고, 그 밖의 기기는 `favorites.ics`를 내려받습니다.
- 즐겨찾기 키는 `e|행사명|시작일`(박람회), `p|팝업명|시작일`(팝업) 형식이라, 이름이나 시작일을 고치면 그 행사의 기존 즐겨찾기는 풀려요.

## 자동 갱신
- **매주 일요일 20시 (GitHub Actions, 무료)**: 관리자 PC의 Claude 예약 작업 `expo-ig-collect`가 `gh workflow run`으로 `.github/workflows/update-dates.yml`을 실행해 `scripts/update_dates.py`를 돌린다. (GitHub 자체 예약은 몇 시간씩 늦어서 쓰지 않는다.)
  - 코엑스·킨텍스·세텍 행사 목록에서 `events.json` 행사의 날짜를 확인해 바뀌었으면 고친다. 60일 넘게 차이 나면 다른 회차로 보고 건드리지 않는다.
  - `예정` 행사가 전시장 목록에 올라오면 `확정`으로 바꾸고 `source`를 전시장 상세 페이지로 바꾼다.
  - 전시장 목록에만 있는 전시는 `data/candidates.json`에 쌓아 둔다 (사이트에는 안 보임).
  - 바뀐 게 있을 때만 커밋하고, 커밋 메시지에 바뀐 내용이 적힌다. Actions 탭에서 손으로 돌릴 수도 있다.
- **매주 일요일 20시 → 22시 (Claude 예약 작업, 관리자 PC)**: 20시 `expo-ig-collect`가 `candidates.json`의 새 박람회와 인스타(@popup.in.seoul, @enjoyexhibition, @thehyundai_seoul) 팝업 후보를 공식 출처로 확인해 관리자에게 검토를 요청하고, 22시 `expo-ig-apply`가 승인된 것을 `events.json`·`popups_manual.json`에 넣는다(제외한 후보는 `"skip": true`). 22시 10분 `expo-usage-report`가 결과와 사용량을 보고한다.
- **매월 마지막 일요일 20시 (Claude 월간 점검 `expo-monthly-review`)**: `예정` 행사 확인, 홈페이지·입장권 점검, 소개글 쓰기, 지난 행사 정리.
- 수집 대상 사이트는 robots.txt에서 허용된 곳만 쓴다. 벡스코 목록은 막혀 있어서 자동 갱신하지 않는다.

## 다음에 할 수 있는 것
- 주최측이 직접 일정을 제보하는 폼
