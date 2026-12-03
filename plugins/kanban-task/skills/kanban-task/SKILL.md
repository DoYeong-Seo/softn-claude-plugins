---
name: kanban-task
description: WorkN 칸반 REST API(`/api/v1/kbn/kanban`, PAT `kanban` scope)를 자연어로 호출하여 칸반의 할 일을 조회·검색·생성·수정·이동·삭제·복사하고, 일정·담당자·상위 할 일을 바꾸며, 체크리스트 추가·수정·체크·삭제, 댓글 등록·수정·삭제(멘션 포함), 활동 타임라인 조회, 첨부 목록 조회·내려받기·업로드·삭제를 처리합니다. "내 할 일 보여줘", "이번 주 마감", "할 일 만들어줘", "완료로 옮겨줘", "마감일 미뤄줘", "담당자 바꿔", "체크리스트 체크해줘", "댓글 남겨줘", "최근에 무슨 일 있었어", "이 파일 첨부해줘", "첨부 받아줘", "첨부 지워줘", "칸반 목록", "WorkN 칸반", "kanban task" 요청에 사용합니다. 칸반 자체·멤버·그룹·레이블 관리는 지원하지 않습니다.
allowed-tools: Read, Bash, Write, Grep
---

# Kanban Task

WorkN 칸반의 **할 일(task)** 과 그 하위 리소스(체크리스트·댓글·활동·첨부)를 PAT 로 다루는 스킬입니다.
엔드포인트 상세는 [ENDPOINTS.md](ENDPOINTS.md), 호출은 [`kanban_client.py`](kanban_client.py) 로 합니다.

## 핵심 원칙 — 절대 위반 금지

1. **토큰 값은 응답·로그·명령어 예시에 평문으로 남기지 않는다.** 마스킹(`softn_pat_...xxxx`)만 쓴다.
   `https://back.softn.kr` 외 다른 곳으로 토큰을 보내지 않는다.
2. **삭제는 사용자 확인 후에만 실행한다** — 할 일(#11), 체크리스트(#16), 댓글(#19), 첨부(#24, 복원 불가).
   할 일 삭제는 `deleteSubtasks=false` 가 기본이다(하위 할 일은 삭제되지 않고 승격된다). 하위까지 지우려면 사용자가 명시해야 한다.
3. **ID 는 같은 칸반에서 얻은 값만 쓴다.** `groupId`·`labelIds`·`priorityId`·`assigneeUserIds`·`parentTaskId` 는
   칸반 상세(#2)·목록(#3)·할 일 상세(#4)에서 얻는다. 이름 → ID 해석은 스킬이 한다. **ID 를 지어내지 않는다.**
4. **`lockTimestamp` 는 서버가 준 문자열을 그대로 돌려보낸다.** 연속 쓰기는 직전 응답의 값을 이어 쓰고,
   체크리스트·댓글은 그 항목의 값을 쓴다. `409 KBN_CONFLICT` 면 상세를 재조회해서 **1회만** 재시도한다.
5. **5xx 후에는 재전송하지 않는다.** 쓰기는 이미 커밋됐을 수 있다. 특히 생성(#5)·복사(#12)·체크리스트 추가(#13)·
   댓글 등록(#17)·첨부 업로드(#23)는 다시 보내면 중복 생성된다. 재조회로 결과를 확인한 뒤 사용자에게 보고한다.
   업로드는 첨부 목록(#21)에 같은 `fileName`·`fileSize` 가 있는지 보고, 없을 때만 다시 보낸다.
6. **목록(#3)으로 먼저 답한다.** 할 일마다 상세(#4)를 N번 부르는 전수 조회는 한도(읽기 120/분)를 금방 소진한다.
   목록의 `checklistTotal`·`checklistDone`·`cmntCount`·담당자·레이블로 답할 수 있으면 상세를 부르지 않는다.
7. **업로드는 사용자가 지정한 파일만 올린다.** 경로를 추측하거나 디렉토리를 훑어 고르지 않는다.
   `.env`·`secrets.json`·키 파일처럼 비밀이 든 파일은 사용자가 명시해도 한 번 더 확인한다(칸반 멤버 전원에게 보인다).

## 환경 설정

| 항목 | 값 |
|------|-----|
| Base URL | `https://back.softn.kr` (고정) |
| Base Path | `/api/v1/kbn/kanban` |
| 인증 | `Authorization: Bearer <PAT>` (사용자 PAT, Client Credentials 토큰 불가) |
| scope | `kanban` 하나 (첨부 내려받기·업로드·삭제도 `file` 불필요) |

### 토큰 탐색 순서 (`kanban_client.py` 가 자동 처리)

1. 환경변수 `KANBAN_PAT_TOKEN` — 칸반 전용 PAT 권장
2. 환경변수 `BLOGN_PAT_TOKEN` — 다른 softn 스킬과 같은 PAT 에 `kanban` scope 가 있으면 그대로 사용
3. `./.claude/skills/kanban-task/secrets.json` → `~/.claude/skills/kanban-task/secrets.json` (`{"patToken": "softn_pat_..."}`)

토큰이 없으면 스크립트가 종료 코드 2로 안내한다. 사용자에게 다음을 안내하고 멈춘다.

```
칸반 PAT 토큰이 필요합니다.
- 발급: https://back.softn.kr → 마이페이지 → PAT 발급 → scope 'kanban' 체크
- PAT 이름은 'Claude 칸반 스킬'처럼 용도로 지어 주세요 (활동 기록에 출처로 다른 멤버에게 보입니다)
- 설정: export KANBAN_PAT_TOKEN="softn_pat_..."
```

- **기존 PAT 에는 `kanban` scope 가 없다.** 인터셉터 형식 403(`Insufficient scope. Required: kanban`)이 오면
  "PAT 에 kanban scope 가 없습니다 — 재발급이 필요합니다"로 안내한다. 칸반 권한 문제(`KBN_FORBIDDEN`)와 구분한다.
- 사용 중인 토큰 출처 확인: `python3 "${CLAUDE_PLUGIN_ROOT}/skills/kanban-task/kanban_client.py" GET / --whoami`
- **PAT 이름은 활동 기록에 출처(`viaName`)로 다른 멤버에게 그대로 보인다.** 이메일·개인정보가 든 이름은 피하도록 안내한다.

### 기본 칸반 — `project.json`

`kanbanId` 가 입력에 없으면 다음 순서로 기본 칸반을 찾는다(먼저 찾은 값 사용).

1. `<cwd>/.claude/skills/kanban-task/project.json` — 프로젝트별(우선)
2. `~/.claude/skills/kanban-task/project.json` — 사용자 전역

```json
{ "kanbanId": "<필수>", "kanbanName": "<선택, 안내용>", "myUserId": "<선택, '나'를 담당자로 지정할 때 사용>" }
```

형식은 [`project.example.json`](project.example.json) 참고. 둘 다 없으면 칸반 ID 가 필요한 첫 작업 직전에
**세션당 1회** 다음을 제안한다: `GET /`(내 칸반 목록)로 후보를 보여 주고, 고른 칸반을 `Write` 로
`./.claude/skills/kanban-task/project.json` 에 저장할지 묻는다. 거절하면 이번 작업에만 그 칸반을 쓴다.
목록에 칸반이 하나뿐이면 그 칸반을 쓰고 한 줄로 알린다. 입력에 칸반 이름·ID 가 있으면 설정보다 입력을 우선한다.
조직 공개 칸반은 목록(#1)에 나오지 않으므로 사용자가 ID 를 직접 줘야 한다.

## 호출 방법

```bash
KC="${CLAUDE_PLUGIN_ROOT}/skills/kanban-task/kanban_client.py"

python3 "$KC" GET /                                         # 내 칸반 목록
python3 "$KC" GET /KBN_0001                                 # 칸반 메타(그룹·레이블·멤버)
python3 "$KC" GET /KBN_0001/task -q assigneeUserId=me -q done=false -q dueFrom=2026-11-23 -q dueTo=2026-11-29
python3 "$KC" POST /KBN_0001/task --json '{"groupId":"GRP_0001","taskTitle":"배포 점검","taskContentsText":"체크 항목 확인\n로그 확인"}'
python3 "$KC" PUT  /KBN_0001/task/TSK_0001/move --json '{"groupId":"GRP_0002","lockTimestamp":"2026-11-23 10:00:00.000001"}'
python3 "$KC" DELETE /KBN_0001/task/TSK_0001 -q "lockTimestamp=2026-11-23 10:00:00.000001" -q deleteSubtasks=false
python3 "$KC" GET /api/v1/kbn/kanban/KBN_0001/task/TSK_0001/attachment/ATT_0001/download --out ./downloads/
python3 "$KC" POST /KBN_0001/task/TSK_0001/attachment --file ./docs/회의록.pdf
python3 "$KC" DELETE /KBN_0001/task/TSK_0001/attachment/ATT_0001
```

- 경로는 Base Path 이하만 준다. `/api/` 로 시작하면 그대로 쓴다(첨부의 `downloadPath` 를 그대로 넘길 수 있다).
- `-q` 값은 스크립트가 URL 인코딩한다 — DELETE 의 `lockTimestamp`(공백 포함)를 직접 인코딩하지 않는다.
- 한글·줄바꿈이 많은 본문은 `--json-file` 로 넘긴다. 임시 파일은 cwd 의 `temp/` 아래에 두고 끝나면 지운다.
- 출력은 JSON 이다. 성공은 서버 응답에 `httpStatus` 를 붙여서, 오류는 아래 정규화 형식으로 낸다.
  종료 코드: 0 성공 · 1 API 오류 · 2 사용법·환경 오류.
- 429 는 `Retry-After`(최대 60초)만큼 기다렸다가 1회 재시도한다(429 면 서버가 아무것도 바꾸지 않았으므로 안전). `--no-wait` 로 끌 수 있다.
- 첨부 내려받기 산출물은 **사용자 프로젝트 cwd** 에 저장한다. 플러그인 디렉토리에 쓰지 않는다.
- 업로드는 `--file <경로>` 로 한다(`POST …/attachment` 전용). 스크립트가 multipart(파트 `file`)·`Content-Length` 를 만들고,
  없는 파일·빈 파일·50MB 초과·서버가 거절할 파일명(선행 점·확장자 없음·200자 초과)은 보내기 전에 종료 코드 2로 막는다.
  파일명은 원본 이름 그대로 저장되므로 바꾸려면 사용자 확인 후 cwd 의 `temp/` 에 복사본을 만들어 올리고 지운다.

## 작동 흐름

### 의도 분류

| 의도 | 예시 | 처리 |
|------|------|------|
| 조회 | "내 할 일", "이번 주 마감", "버그 라벨 달린 거" | #3 필터로 조회 → 표로 요약 |
| 상세 | "이 할 일 자세히", "체크리스트 보여줘" | #4 (`taskContentsText` 사용) |
| 생성 | "할 일 만들어줘" | #2 로 그룹·멤버·레이블 확보 → #5 |
| 수정 | "제목/설명/우선순위/레이블 바꿔" | 변경 요약 → #6 |
| 이동 | "완료로 옮겨" | #2 의 `doneFlag=1` 그룹 → #7 |
| 일정·담당자·상위 | "마감 미뤄", "OO 에게 맡겨", "하위로 넣어" | #8 / #9 / #10 |
| 삭제 | "지워줘" | **확인 후** #11·#16·#19 |
| 체크리스트·댓글 | "3번 체크", "댓글 남겨" | #13~#19 |
| 이력 | "무슨 일 있었어" | #20 → `payload` 스냅샷으로 요약 |
| 첨부 | "첨부 받아줘" | #21 → #22 `--out` |
| 첨부 업로드 | "이 파일 첨부해줘" | (#21 로 중복·20개 한도 확인) → #23 `--file` |
| 첨부 삭제 | "첨부 지워" | #21 로 대상 특정 → **확인 후** #24 |

자연어 → 엔드포인트 세부 매핑은 [ENDPOINTS.md](ENDPOINTS.md) 의 "자연어 매핑 힌트" 를 따른다.

### 대표 흐름

**"이번 주 마감인 내 할 일"** — 기본 칸반 결정 → `GET /{kanbanId}/task?assigneeUserId=me&done=false&dueFrom=<월>&dueTo=<일>`
→ `hasNext` 면 `cursor=<nextCursor>` 로 이어 받기. "이번 주"·"내일" 같은 상대 날짜는 **KST 기준** `yyyy-MM-dd` 로 바꾼다.

**"이 이슈를 할 일로, 담당자는 나"** — `GET /{kanbanId}` 로 `groups[]`·`members[]` 확보.
그룹이 명시되지 않으면 `doneFlag=0` 이면서 `displayOrder` 가 가장 작은 그룹을 제안한다(기본 그룹은 없으므로 임의로 정하지 말고 한 줄로 알린다).
"나"(토큰 사용자)의 `userId` 는 #1·#2 응답에 직접 나오지 않는다(`me` 는 목록 필터 #3 에서만 통한다). 다음 순서로 정한다.
1. `project.json` 의 `myUserId` 가 있으면 그 값
2. 없으면 `assigneeUserIds` 없이 생성(#5) → 그 할 일의 활동(#20)에서 `TASK_CREATED` 의 `actorUserId` 가 나다
   → `PUT …/assignee` 로 지정하고, 이 값을 `project.json` 의 `myUserId` 로 저장할지 묻는다.
`members[]` 의 이름으로 추측하지 않는다(동명이인·마스킹).
설명은 평문이면 `taskContentsText` 를 쓴다.

**"완료로 옮겨줘"** — `groups[]` 중 `doneFlag=1` 그룹(여러 개면 사용자에게 선택) → `PUT …/move {groupId, lockTimestamp}`.

**"체크리스트 3번 체크하고 댓글 남겨"** — #4 → `checklist[2]` 의 `checklistId`·`lockTimestamp`
→ `PUT …/check {checkedFlag: 1, lockTimestamp}` → `POST …/cmnt {cmntContents}`.

**"이 스크린샷 로그인 오류 건에 첨부해줘"** — #3 `q` 로 할 일 특정(여러 개면 선택) → #21 로 같은 이름·크기 첨부가 있는지,
20개 한도를 넘지 않는지 확인 → `POST …/attachment --file <경로>` → 응답의 `fileName`·`fileSize` 로 보고.
여러 파일이면 한 개씩 순서대로 보낸다(동시 업로드 2건·분당 10건 한도). 같은 이름이 이미 있으면 올릴지 먼저 묻는다.

**"첨부 지워줘"** — #21 목록에서 이름으로 `attachmentId` 를 찾는다. 같은 이름이 여럿이면 크기·등록 시각을 보여 주고 고르게 한다.
"복원할 수 없다"는 점을 포함해 확인받은 뒤 `DELETE …/attachment/{attachmentId}`.

**"OO 멘션해서 댓글"** — #2 `members[]` 에서 이름 → `userId`. 본문에 `@<응답의 userName 그대로>` 를 넣고
`mentionUserIds` 에 ID 를 넣는다(본문에 `@이름` 이 없으면 알림이 생기지 않는다).

### 부분 수정 규칙 (요점)

- 생략 = 유지, `""` = 지움(`dueDate`·`priorityId`·`taskContents`·`taskContentsText`), `[]` = 모두 해제.
- `labelIds`·`assigneeUserIds` 는 **전체 교체**다. "레이블 추가"는 현재 값에 합쳐 보내고, "하나만 빼"는 현재 값에서 빼고 보낸다.
- `startDate` 는 지울 수 없다. `groupId`·`parentTaskId` 는 #6 에서 무시되므로 `/move`·`/parent` 를 쓴다.
- 변경이 여러 엔드포인트에 걸치면(예: 제목 + 이동) 직전 응답의 `lockTimestamp` 를 이어 쓰며 순서대로 호출한다.

### 사용자 이름

- 토큰 사용자가 ACTIVE 멤버면 현재 멤버 이름은 실명, 그 밖(과거 멤버, 조직 공개 비멤버 읽기)은 `홍*동` 처럼 마스킹된다.
  마스킹된 이름을 추측해 복원하지 않는다.
- 사용자 ID 는 마스킹 없이 오지만 **답변에는 이름을 쓰고 ID 는 필요할 때만** 보인다.

## 오류 처리

`kanban_client.py` 는 오류를 다음 형태로 정규화한다.

```json
{ "httpStatus": 400, "format": "envelope", "errorCode": "KBN_BAD_REQUEST", "message": "…", "data": { "field": "dueTo", "rule": "FORMAT" } }
{ "httpStatus": 403, "format": "interceptor", "error": "forbidden", "message": "Insufficient scope. Required: kanban", "hint": "…" }
```

| 상황 | 대응 |
|------|------|
| `interceptor` 401 | 토큰 만료·무효 → 재발급 안내 후 중단 |
| `interceptor` 403 | `kanban` scope 없음 → PAT 재발급 안내 |
| `KBN_UNAUTHORIZED` | 사용자 없는 토큰 → 개인 PAT 로 교체 |
| `KBN_FORBIDDEN` | "칸반이 없거나 접근 권한이 없습니다" — **둘을 합친 문구**로 안내(존재 여부를 단정하지 않는다) |
| `KBN_BAD_REQUEST` | `field`·`rule` 을 보고 입력을 고쳐 1회 재시도. 고칠 수 없으면 사용자에게 무엇이 문제인지 알린다 |
| `KBN_*_NOT_FOUND` | 다른 칸반 ID 이거나 삭제됨 → 목록·상세를 다시 조회 |
| `KBN_CONFLICT` | 상세 재조회 → 새 `lockTimestamp` 로 1회 재시도. 또 나면 중단하고 보고 |
| `KBN_KANBAN_ARCHIVED` | 보관된 칸반이라 쓸 수 없다고 안내 |
| `KBN_CHECKLIST_LIMIT_EXCEEDED` | 할 일당 체크리스트 100개 한도 |
| `KBN_ATTACHMENT_LIMIT_EXCEEDED` | 할 일당 첨부 20개 한도 — 지울 첨부를 사용자에게 묻는다 |
| `KBN_FILE_TYPE_FORBIDDEN` (415) | 허용되지 않는 확장자이거나 확장자와 내용이 다르다. 확장자를 임의로 바꿔 우회하지 않는다 |
| `KBN_PAYLOAD_TOO_LARGE` (413) · `rule=BYTES` | 50MB 초과 — 압축·분할을 제안 |
| `KBN_LENGTH_REQUIRED` (411) | 스크립트 밖에서 청크 전송한 경우 — `--file` 로 다시 보낸다 |
| 429 | 스크립트가 1회 대기·재시도. 그래도 429 면 `retryAfter` 초 뒤 다시 하자고 안내 |
| 5xx | **재전송 금지.** 재조회로 반영 여부를 확인해 보고(업로드는 #21 로 같은 `fileName`·`fileSize` 확인) |

## 지원하지 않는 작업

칸반 생성·설정·보관·삭제, 멤버 초대·역할 변경, 그룹·레이블·우선순위 관리, 체크리스트 순서 변경,
첨부 이름·순서 변경과 삭제한 첨부 복원, 알림, 템플릿은 이 API 에 없다. 요청받으면 "칸반 화면에서 해야 한다"고 안내한다.

## 체크리스트 (작업 전)

- [ ] 토큰 있음, scope `kanban` 포함 (첫 호출 #1 로 확인)
- [ ] 대상 칸반 결정 (입력 → project.json → 목록 선택)
- [ ] ID 는 같은 칸반의 #2·#3·#4 응답에서 얻음
- [ ] 쓰기 전에 최신 `lockTimestamp` 확보
- [ ] 삭제(첨부 포함)는 사용자 확인
- [ ] 업로드는 사용자가 지정한 파일만, 올리기 전 #21 로 중복·한도 확인
- [ ] 생성·복사·체크리스트 추가·댓글 등록·업로드는 5xx 후 재전송하지 않음
