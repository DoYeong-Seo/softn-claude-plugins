# 칸반 API v1 엔드포인트 카탈로그

- Base URL: `https://back.softn.kr` · Base Path: `/api/v1/kbn/kanban` · scope `kanban`
- 정본: WorkN 백엔드 `backend/docs/api/kanban.md`. 이 문서와 다르면 정본이 우선이다.
- 아래 경로의 `…` 는 `/api/v1/kbn/kanban/{kanbanId}/task/{taskId}` 를 줄인 것이다.
- `kanban_client.py` 에는 Base Path 이하만 넘긴다 (예: `GET /{kanbanId}/task`).

## 요약 (24개)

| # | 메서드 | 경로 | 최소 역할 | 설명 |
|---|--------|------|-----------|------|
| 1 | GET | `/` | 로그인 | 내 칸반 목록 |
| 2 | GET | `/{kanbanId}` | VIEWER·ORG 비멤버 | 칸반 메타(그룹·레이블·우선순위·멤버·myRole). **할 일 미포함** |
| 3 | GET | `/{kanbanId}/task` | VIEWER·ORG 비멤버 | 할 일 목록·검색(커서) |
| 4 | GET | `/{kanbanId}/task/{taskId}` | VIEWER·ORG 비멤버 | 할 일 상세(본문·체크리스트·댓글·조상/하위·첨부) |
| 5 | POST | `/{kanbanId}/task` | MEMBER | 할 일 생성 (201) |
| 6 | PUT | `…` | MEMBER | 부분 수정 |
| 7 | PUT | `…/move` | MEMBER | 그룹·순서 이동 |
| 8 | PUT | `…/schedule` | MEMBER | 일정 변경 |
| 9 | PUT | `…/assignee` | MEMBER | 담당자 교체 |
| 10 | PUT | `…/parent` | MEMBER | 상위 변경·해제 |
| 11 | DELETE | `…` | MEMBER | 할 일 삭제(소프트) |
| 12 | POST | `…/copy` | MEMBER | 할 일 복사 (201) |
| 13 | POST | `…/checklist` | MEMBER | 체크리스트 추가 (201) |
| 14 | PUT | `…/checklist/{checklistId}` | MEMBER | 체크리스트 내용 수정 |
| 15 | PUT | `…/checklist/{checklistId}/check` | MEMBER | 체크 상태 지정 |
| 16 | DELETE | `…/checklist/{checklistId}` | MEMBER | 체크리스트 삭제 |
| 17 | POST | `…/cmnt` | VIEWER(멤버) | 댓글 등록 (201) |
| 18 | PUT | `…/cmnt/{cmntId}` | 작성자 본인 | 댓글 수정 |
| 19 | DELETE | `…/cmnt/{cmntId}` | 작성자 또는 ADMIN+ | 댓글 삭제 |
| 20 | GET | `…/activity` | VIEWER·ORG 비멤버 | 활동 타임라인(최근 365일, 20건 커서) |
| 21 | GET | `…/attachment` | VIEWER·ORG 비멤버 | 첨부 목록 |
| 22 | GET | `…/attachment/{attachmentId}/download` | VIEWER·ORG 비멤버 | 첨부 내려받기 |
| 23 | POST | `…/attachment` | MEMBER | 첨부 업로드 (201, `multipart/form-data`) |
| 24 | DELETE | `…/attachment/{attachmentId}` | MEMBER | 첨부 삭제 (복원 불가) |

**이 API 에 없는 것**: 칸반 생성·설정·삭제·보관, 멤버 초대·역할 변경, 그룹·레이블·우선순위 관리,
첨부 이름·순서 변경과 복원, 체크리스트 순서 변경, 알림, 템플릿.
체크리스트·댓글 목록은 단독 GET 이 없고 할 일 상세(#4)에 들어 있다.

역할 순서: `OWNER` > `ADMIN` > `MEMBER` > `VIEWER`. 쓰기(#5~#16, #23~#24)는 MEMBER 이상 멤버만, 댓글(#17~#19)은 VIEWER 이상 멤버.
조직 공개(`visibility=ORG`) 칸반의 비멤버는 읽기(#2~#4, #20~#22)만 된다.

---

## 자연어 매핑 힌트

| 사용자 표현 | 호출 |
|-------------|------|
| "내 칸반 목록", "어떤 보드 있어" | #1 |
| "OO 칸반 그룹/레이블/멤버 뭐 있어" | #2 |
| "내 할 일", "이번 주 마감", "버그 라벨 달린 거", "OO 검색" | #3 (필터) |
| "이 할 일 자세히", "체크리스트/댓글 보여줘" | #4 |
| "할 일 만들어줘", "이슈 등록" | #2 → #5 |
| "제목/설명/우선순위/레이블 바꿔" | #4 → #6 |
| "완료로 옮겨", "진행 중으로", "맨 위로" | #2(groups) → #7 |
| "마감일 미뤄줘", "마감 지워" | #8 |
| "OO 에게 맡겨", "담당자 빼" | #2(members) → #9 |
| "하위 할 일로 넣어", "상위에서 빼" | #10 |
| "할 일 지워" | **확인 후** #11 |
| "복사해줘", "같은 걸 하나 더" | #12 |
| "체크리스트 추가/고쳐/체크/지워" | #13 / #14 / #15 / #16(확인 후) |
| "댓글 달아", "OO 멘션해서" | #17 |
| "댓글 고쳐/지워" | #18 / #19(확인 후) |
| "무슨 일 있었어", "누가 옮겼어" | #20 |
| "첨부 뭐 있어", "파일 받아줘" | #21 / #22 |
| "이 파일 첨부해줘", "스크린샷 올려줘" | #23 (`--file`) |
| "첨부 지워", "중복 첨부 하나 빼" | #21 → **확인 후** #24 |

---

## 1. GET `/` — 내 칸반 목록

토큰 사용자가 ACTIVE 멤버인 칸반만 반환(조직 공개 비멤버 칸반은 없음).

| 쿼리 | 설명 |
|------|------|
| `kanbanStatus` | `ACTIVE` \| `ARCHIVED`. 생략하면 둘 다. 그 외 400 `rule=ENUM` |

`data[]`: `kanbanId`, `kanbanName`, `myRole`, `kanbanStatus`, `ownerName`, `taskCount`, `doneCount`, `memberCount` (페이징 없음)

## 2. GET `/{kanbanId}` — 칸반 상세(메타)

`data`:
- `kanban`: `kanbanId`, `kanbanName`, `kanbanDesc`, `color`, `visibility`(`PRIVATE`·`ORG`), `defaultView`(`KANBAN`·`WBS`·`CALENDAR`·`GRAPH`), `kanbanStatus`, `ownerName`
- `groups[]`: `groupId`, `groupName`, `color`, `doneFlag`(1=완료 그룹), `displayOrder`
- `labels[]`: `labelId`, `labelName`, `color`, `displayOrder`
- `priorities[]`: `priorityId`, `priorityName`, `color`, `displayOrder`, `defaultFlag`
- `members[]`: `userId`(마스킹 없음), `userName`(이름 노출 규칙), `memberRole` — ACTIVE 멤버만
- `myRole`: 토큰 사용자 역할(ORG 비멤버 읽기는 `VIEWER`)

## 3. GET `/{kanbanId}/task` — 할 일 목록·검색

| 쿼리 | 설명 |
|------|------|
| `groupId` | 그룹 1개 |
| `assigneeUserId` | 담당자(반복·쉼표, OR, 최대 20). `me` = 토큰 사용자 |
| `labelId` | 레이블(반복·쉼표, OR, 최대 20) |
| `priorityId` | 우선순위 1개 |
| `dueFrom` / `dueTo` | `yyyy-MM-dd`(포함). 하나라도 쓰면 마감일 없는 할 일 제외. `dueTo < dueFrom` 은 400 `RANGE` |
| `done` | `true` 완료 그룹만 / `false` 미완료만 |
| `q` | 1~100자. 제목·설명·레이블명·체크리스트·댓글 부분 일치. **일치 최대 500건**(넘으면 일부만) |
| `limit` | 기본 50, 최대 100 |
| `cursor` | 직전 `nextCursor` 그대로 |

- 서로 다른 필터는 AND. 정렬 고정: 마감일 오름차순(없음은 마지막) → `displayOrder` → `taskId`.
- 커서는 **그 칸반·그 필터 조합에 묶인 불투명 값**. 필터를 바꾸면 `cursor` 없이 처음부터. 재사용 위반은 400 `field=cursor`.
- `data`: `{ items[], hasNext, nextCursor }` (blog API 의 `pagenation` 아님)
- `items[]`: `taskId`, `taskTitle`, `groupId`, `groupName`, `done`, `priority{id,name}|null`, `assignees[{userId,userName}]`,
  `labels[{id,name}]`, `startDate`, `dueDate`, `parentTaskId`, `checklistTotal`, `checklistDone`, `cmntCount`, `lockTimestamp`

## 4. GET `/{kanbanId}/task/{taskId}` — 할 일 상세

`data`: 목록 항목 필드 +
- `taskContents`(sanitize 된 HTML) · `taskContentsText`(평문 — **LLM 에는 이 값을 쓴다**).
  평문은 문단(`<p>`) 사이 줄바꿈이 공백으로 합쳐져 온다. 줄 구분이 중요하면 `taskContents` 의 `<p>` 를 기준으로 나눈다.
- `createUserName`, `createDatetime`, `modifyDatetime`
- `checklist[]`: `checklistId`, `contents`, `checked`(boolean), `displayOrder`, `lockTimestamp`
- `cmnts[]`: `cmntId`, `authorUserId`, `authorName`, `contents`(평문), `createDatetime`, `modifyDatetime`, `lockTimestamp`
- `ancestors[]` / `children[]`: `taskId`, `taskTitle`, `groupId`, `groupName`, `done`, `dueDate`, `lockTimestamp`
- `attachments[]`: `attachmentId`, `fileName`, `fileSize`(바이트), `mimeType`, `downloadPath`(상대 경로)
- `lockTimestamp`

다른 칸반 소속·없음·삭제는 404 `KBN_TASK_NOT_FOUND`.

---

## 할 일 쓰기 공통

- 응답 `data` = 갱신된 **할 일 상세**(#4 모양, 새 `lockTimestamp` 포함). 알 수 없는 본문 필드는 무시.
- #6~#11 은 `lockTimestamp` **필수**(서버가 준 `yyyy-MM-dd HH:mm:ss.SSSSSS` 문자열 그대로).
- 보관 칸반 쓰기 409 `KBN_KANBAN_ARCHIVED`, VIEWER 쓰기 403 `KBN_FORBIDDEN`.

## 5. POST `/{kanbanId}/task` — 생성 (201)

| 필드 | 필수 | 설명 |
|------|------|------|
| `groupId` | Y | **기본 그룹 없음** — #2 의 `groups[]` 에서 고른다 |
| `taskTitle` | Y | 1~80자 |
| `taskContents` | N | 설명 HTML(서버 sanitize). `taskContentsText` 와 동시 불가 |
| `taskContentsText` | N | 설명 평문. 서버가 이스케이프 후 줄마다 `<p>` |
| `priorityId` | N | |
| `startDate` / `dueDate` | N | `yyyy-MM-dd`, 시작 > 마감이면 400 |
| `assigneeUserIds` | N | ACTIVE 멤버만(아니면 400 `KBN_ASSIGNEE_NOT_MEMBER`) |
| `labelIds` | N | |
| `parentTaskId` | N | 깊이 3 초과·다른 칸반·순환은 400 |

본문 한도 HTML 기준 60,000바이트(400 `rule=BYTES`).

## 6. PUT `…` — 부분 수정

| 상황 | 규칙 |
|------|------|
| 필드 생략 | 현재 값 유지 |
| `dueDate`·`priorityId`·`taskContents`·`taskContentsText` 지우기 | `""` |
| `assigneeUserIds`·`labelIds` 지우기 | `[]` (값을 보내면 **전체 교체**) |
| `startDate` | 지울 수 없음(`""` 도 유지) |
| `taskTitle` | 보내면 1~80자 |
| 변경 필드 없음 | 400 `field=body`, `rule=REQUIRED` |
| 공백뿐인 `taskContentsText` | 400 `rule=FORMAT` (지우려면 `""`) |
| `taskContents` + `taskContentsText` 동시 | 400 `rule=MISMATCH` |
| `groupId`·`parentTaskId` | 무시 — #7 `/move`, #10 `/parent` 사용 |

"레이블 추가"는 기존 `labels[].id` 에 새 ID 를 합쳐서 보낸다.

## 7. PUT `…/move` — 이동

| 필드 | 필수 | 설명 |
|------|------|------|
| `groupId` | Y | 대상 그룹 (완료 = `doneFlag=1` 그룹) |
| `beforeTaskId` | N | 이 할 일 앞에 |
| `afterTaskId` | N | 이 할 일 뒤에(`beforeTaskId` 보다 우선) |
| `includeSubtasks` | N | 하위도 함께(기본 false, 자손 50 초과 400 `KBN_SUBTASK_LIMIT_EXCEEDED`) |
| `lockTimestamp` | Y | |

before/after 모두 없으면 그룹 맨 아래.

## 8. PUT `…/schedule` — 일정

| 필드 | 설명 |
|------|------|
| `startDate` | 생략·`""` = 유지. 지울 수 없음 |
| `dueDate` | 생략 = 유지, `""` = 마감일 제거 |
| `lockTimestamp` | 필수 |

둘 다 생략하면 400 `field=startDate`, `rule=REQUIRED`. 병합 후 시작 > 마감이면 400.

## 9. PUT `…/assignee` — 담당자 교체

`{ "assigneeUserIds": [...], "lockTimestamp": "…" }` — 전체 교체, `[]` = 모두 해제, 생략 400. ACTIVE 멤버만.

## 10. PUT `…/parent` — 상위 변경·해제

`{ "parentTaskId": "TSK_…" | null, "lockTimestamp": "…" }` — `null`·빈 값이면 최상위로.
순환·다른 칸반·없음 400 `KBN_PARENT_INVALID`, 깊이 3 초과 400 `KBN_SUBTASK_DEPTH_EXCEEDED`, 자손 50 초과 400 `KBN_SUBTASK_LIMIT_EXCEEDED`.

## 11. DELETE `…` — 삭제(소프트)

쿼리스트링만: `lockTimestamp`(필수, URL 인코딩), `deleteSubtasks`(기본 false — 하위는 직계 승격, true 면 자손 최대 50까지 함께 삭제).
`data: null`.

## 12. POST `…/copy` — 복사 (201)

본문 선택: `groupId`(생략 = 원본 그룹), `includeSubtasks`(기본 false). 응답은 **복사본** 상세(새 `taskId`). 복사 한도 10/분 추가 소모.

---

## 13~16. 체크리스트

할 일당 최대 100개(초과 409 `KBN_CHECKLIST_LIMIT_EXCEEDED`), 내용 1~200자. 응답 `data` = 항목 1건
(`checklistId`, `contents`, `checked`, `displayOrder`, `lockTimestamp`).

| # | 호출 | 본문 |
|---|------|------|
| 13 | `POST …/checklist` | `{ "checklistContents": "배포 승인" }` → 201 |
| 14 | `PUT …/checklist/{checklistId}` | `{ "checklistContents": "…", "lockTimestamp": "…" }` |
| 15 | `PUT …/checklist/{checklistId}/check` | `{ "checkedFlag": 0|1, "lockTimestamp": "…" }` — 토글 아님, 명시 값 |
| 16 | `DELETE …/checklist/{checklistId}?lockTimestamp=…` | 없음 → `data: null` |

`lockTimestamp` 는 **그 항목의 값**. 다른 할 일의 항목은 404 `KBN_CHECKLIST_NOT_FOUND`.

## 17~19. 댓글

평문 1~2,000자, HTML 로 해석하지 않는다. 칸반 멤버(VIEWER 이상)만, ORG 비멤버는 403.

| # | 호출 | 본문 / 권한 |
|---|------|------|
| 17 | `POST …/cmnt` | `{ "cmntContents": "…", "mentionUserIds": ["USR_…"] }` → 201 |
| 18 | `PUT …/cmnt/{cmntId}` | `{ "cmntContents": "…", "lockTimestamp": "…" }` — 작성자 본인만 |
| 19 | `DELETE …/cmnt/{cmntId}?lockTimestamp=…` | 작성자 또는 ADMIN 이상 |

멘션 알림은 ① `mentionUserIds` 가 ACTIVE 멤버이고 ② 본문에 `@이름` 이 실제로 있을 때만 생성(본인 제외, 최대 20명).
조건이 안 맞으면 오류 없이 알림만 생기지 않는다. 멘션 댓글은 멘션 한도 10/분 추가 소모.
응답 `data`: `cmntId`, `authorUserId`, `authorName`, `contents`, `createDatetime`, `modifyDatetime`, `lockTimestamp`.

## 20. GET `…/activity` — 활동 타임라인

시간 역순 20건, 최근 365일. 쿼리 `cursor`(불투명). `data`: `{ items[], hasNext, nextCursor }`.

`items[]`: `activityId`, `activityType`, `actorUserId`, `actorName`, `createDatetime`, `payload`

`activityType`: `TASK_CREATED` · `TASK_COPIED` · `TASK_UPDATED` · `TASK_MOVED` · `TASK_DELETED` · `TASK_REPARENTED` ·
`SUBTASK_ADDED` · `SUBTASK_REMOVED` · `ASSIGNEE_ADDED` · `ASSIGNEE_REMOVED` · `LABEL_ADDED` · `LABEL_REMOVED` ·
`CHECKLIST_ADDED` · `CHECKLIST_REMOVED` · `CHECKLIST_CHECKED` · `CHECKLIST_UNCHECKED` · `COMMENT_ADDED` · `COMMENT_DELETED` ·
`ATTACHMENT_ADDED` · `ATTACHMENT_REMOVED`

요약에 쓸 `payload` 스냅샷 키: `groupName` · `fromGroupName` · `toGroupName` · `childTitle` · `sourceTitle` · `labelName` ·
`priorityName` · `taskTitle` · `text` · `fileName`. 출처 키 `via`(`PAT`·`OAUTH`) · `viaName`(PAT 이름 또는 OAuth 앱 이름) 은 api.v1 쓰기로 생긴 활동에만 서버가 붙인다.
나(토큰 사용자)의 `userId` 가 필요하면 내가 만든 활동의 `actorUserId` 를 쓴다.

## 21. GET `…/attachment` — 첨부 목록

`data[]`: `attachmentId`, `fileName`, `fileSize`(바이트), `createDatetime`, `downloadPath`(상대 경로)

## 22. GET `…/attachment/{attachmentId}/download` — 내려받기

- 쿼리 `inline`(기본 false) — `png`·`jpg`·`jpeg`·`gif`·`webp` 만 적용, 그 외는 항상 `attachment` + `octet-stream`.
- 읽기 + 다운로드 한도(20/분) 동시 소모. 첨부 상한 50MB.
- `kanban_client.py GET <downloadPath> --out <cwd 기준 경로>` 로 저장한다.

## 23. POST `…/attachment` — 업로드 (201)

`multipart/form-data`, 파트 이름 **`file`** 1개. 다른 파트·파일명 변경 입력은 없다(파일명 = 올린 파일 이름).
`kanban_client.py POST /{kanbanId}/task/{taskId}/attachment --file <경로>` 로 보낸다(스크립트가 multipart·`Content-Length` 처리).

응답 `data` = 첨부 1건(#21 항목 모양): `attachmentId`, `fileName`, `fileSize`, `createDatetime`, `downloadPath`.

| 항목 | 규칙 | 위반 시 |
|------|------|---------|
| 개수 | 할 일당 최대 20개 | 409 `KBN_ATTACHMENT_LIMIT_EXCEEDED` |
| 크기 | 파일 최대 50MB(요청 51MB 초과는 본문 읽기 전 거절) | 400 `rule=BYTES` / 413 `KBN_PAYLOAD_TOO_LARGE` |
| `file` 파트 | 필수, 비어 있지 않음 | 400 `field=file`, `rule=REQUIRED` |
| `boundary` | `Content-Type` 에 필수 | 400 `field=file`, `rule=BOUNDARY` |
| `Content-Length` | 필수(청크 전송 불가) | 411 `KBN_LENGTH_REQUIRED` |
| 파일명 | 제어·양방향 문자, `..`, 역슬래시, 선행 점, 200자 초과, 확장자 불일치 금지 | 400 `rule=FORMAT` |
| 확장자·내용 | 허용 확장자 + 매직넘버 일치 필요, 차단 확장자 불가 | 415 `KBN_FILE_TYPE_FORBIDDEN` |
| 칸반·할 일 | 보관 칸반·다른 칸반·삭제된 할 일 | 409 `KBN_KANBAN_ARCHIVED` / 404 `KBN_TASK_NOT_FOUND` |

- **같은 파일을 두 번 올리면 첨부가 2개 생긴다**(토큰 요청은 중복 제거 없음).
- **5xx 후에는 바로 재전송하지 않는다.** #21 로 같은 `fileName`·`fileSize` 가 이미 있는지 확인하고, 있으면 보내지 않는다.
  중복이 생겼으면 #24 로 하나를 지운다. 4xx·429 는 첨부가 만들어지지 않았으므로 고쳐서(429 는 `Retry-After` 후) 다시 보내도 된다.
- 토큰·scope 판정(401·403)은 본문 파싱 전 필터가 하므로 **인터셉터 형식**으로 온다.
  사용자 없는 토큰도 여기서는 인터셉터 형식 401(`User token required`)이다. 413·411 envelope 에는 `data` 키가 없다.
- 활동 `ATTACHMENT_ADDED`(`payload`: `attachmentId`·`fileName`·`fileSize`, `via`·`viaName`)가 남는다.
- 업로드 외 요청에 multipart 본문을 실으면 400 `rule=MULTIPART_NOT_ALLOWED`.

## 24. DELETE `…/attachment/{attachmentId}` — 삭제

- 본문·쿼리 없음(`lockTimestamp` 받지 않음). 응답 `data: null`.
- MEMBER 이상이면 **업로더와 무관하게** 삭제할 수 있다. **복원 불가** — 되돌리려면 다시 업로드해야 한다.
- 이미 삭제·다른 할 일의 `attachmentId` 404 `KBN_ATTACHMENT_NOT_FOUND`, 보관 칸반 409, VIEWER·비멤버 403 `KBN_FORBIDDEN`.
- 활동 `ATTACHMENT_REMOVED` 가 남는다. 쓰기 1회 소모.

---

## 오류 코드

| HTTP | errorCode | 대응 |
|------|-----------|------|
| 401 | (인터셉터) | 토큰 누락·만료·무효 → PAT 재발급 |
| 401 | `KBN_UNAUTHORIZED` | 사용자 없는 토큰 → 사용자 PAT 로 교체 |
| 403 | (인터셉터) | `kanban` scope 없음 → PAT 재발급(kanban 체크) |
| 403 | `KBN_FORBIDDEN` | 칸반 없음/권한 없음(구분 불가), 댓글 본인·ADMIN 위반 |
| 400 | `KBN_BAD_REQUEST` | `data.field` / `data.rule` 보고 입력 보정 |
| 400 | `KBN_ASSIGNEE_NOT_MEMBER` | 담당자가 ACTIVE 멤버 아님 |
| 400 | `KBN_PARENT_INVALID` · `KBN_SUBTASK_DEPTH_EXCEEDED` · `KBN_SUBTASK_LIMIT_EXCEEDED` | 상위·하위 구조 위반 |
| 404 | `KBN_TASK_NOT_FOUND` · `KBN_CHECKLIST_NOT_FOUND` · `KBN_CMNT_NOT_FOUND` · `KBN_ATTACHMENT_NOT_FOUND` | 다른 칸반 ID·삭제됨 → 재조회 |
| 409 | `KBN_CONFLICT` | 재조회 후 새 `lockTimestamp` 로 1회 재시도 |
| 409 | `KBN_KANBAN_ARCHIVED` | 보관 칸반 — 쓰기 불가 |
| 409 | `KBN_CHECKLIST_LIMIT_EXCEEDED` | 체크리스트 100개 초과 |
| 409 | `KBN_ATTACHMENT_LIMIT_EXCEEDED` | 할 일당 첨부 20개 초과 (#23) |
| 411 | `KBN_LENGTH_REQUIRED` | multipart 에 `Content-Length` 없음 — 스크립트로 보내면 생기지 않는다 |
| 413 | `KBN_PAYLOAD_TOO_LARGE` | 업로드 요청 51MB 초과 (#23) |
| 415 | `KBN_FILE_TYPE_FORBIDDEN` | 허용 밖·차단 확장자, 확장자와 내용 불일치 (#23) |
| 429 | `KBN_API_RATE_LIMITED` · `KBN_SEARCH_RATE_LIMITED` | `Retry-After` 초 대기 |
| 500 | `KBN_INTERNAL_ERROR` | **재전송 금지** — 재조회로 결과 확인 (업로드는 #21 로 같은 `fileName`·`fileSize` 확인) |

## 호출 한도 (사용자 단위, 분당 고정 윈도우 KST)

| 버킷 | 기본 | 대상 |
|------|-----:|------|
| 읽기 | 120 | #1~#4, #20~#22 |
| 쓰기 | 60 | #5~#19, #23~#24 |
| 거부(403) | 60 | 403 으로 끝난 호출 |
| 검색 | 60 | #3 의 `q` (읽기에 추가) |
| 복사 | 10 | #12 (쓰기에 추가) |
| 다운로드 | 20 | #22 (읽기에 추가) |
| 멘션 댓글 | 10 | `mentionUserIds` 있는 #17 (쓰기에 추가) |
| 업로드 | 10 | #23 (쓰기에 추가, 본문 파싱 전 판정) |
| 동시 업로드 | 2건 | #23 진행 중 건수. 초과 시 `Retry-After` 5초 |

같은 사용자의 PAT·OAuth 토큰은 예산을 공유한다(스킬 + kanban-mcp 합산).
