# 전국 전시·박람회 일정

대한민국 전시회·박람회 일정을 정기 / 비정기로 나눠 보여주는 정적 웹사이트입니다.
서버 없이 HTML 한 장과 JSON 데이터 파일로 돌아가서, 무료 호스팅에 그대로 올릴 수 있습니다.

## 폴더 구조

```
index.html          페이지 (디자인 + 필터 + 타임라인)
data/events.json    행사 데이터 (여기만 고치면 사이트 내용이 바뀜)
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

- `type`: `정기` 또는 `비정기`
- `status`: `확정` 또는 `예정` (예정은 점선으로 표시되고 "날짜 재확인 필요"가 붙음)
- `index.html` 상단의 "기준" 날짜(`id="upd"`)도 같이 바꿔 주세요.

## 다음에 할 수 있는 것
- GitHub Actions로 매주 일정을 자동 수집해 `events.json` 갱신
- 행사 상세 페이지, 관심 행사 즐겨찾기, 캘린더(.ics) 내보내기
- 주최측이 직접 일정을 제보하는 폼
