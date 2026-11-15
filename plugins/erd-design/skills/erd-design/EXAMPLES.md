# ERD Skill — 자연어 입력 예시 → 처리 흐름

[SKILL.md](SKILL.md)에서 트리거 룰을 적용한 뒤, 실제 처리 흐름은 본 문서의 예시를 참고한다.

## 단순 호출

### 예 1: "내 ERD 프로젝트 보여줘"
- `GET /api/v1/erd/project/list` → 표 형태로 출력 (projectId, projectName, myRole)

### 예 2: "게시판 ERD 만들어줘 — MySQL 대상"
- 사용자에게 projectName/description 확인 (없으면 "게시판 ERD" / "" 사용)
- `POST /api/v1/erd/project` (body: `{projectName:"게시판 ERD",dbmsType:"mysql"}`)

## 명명 워크플로우 포함 (테이블·컬럼 생성·수정)

상세 절차는 [NAMING.md](NAMING.md) 참조.

### 예 3 (단일 테이블 추가): "프로젝트 abc123의 메인 다이어그램에 공지사항 테이블 추가 — 공지사항ID PK, 제목, 등록일시"
- `GET /api/v1/erd/project/abc123/diagram/list` → 다이어그램 1개면 자동, 여러 개면 사용자 확인
- **명명 워크플로우 진입**: `dictionaryId` 획득 → glossary/domain 목록 fetch
- 누락 용어(예: `공지사항`, `제목`, `등록`, `일시`) 중 사전에 없는 것은 `AskUserQuestion` 으로 등록 동의 → `POST /glossary`
- 사전 매핑으로 컬럼 물리명(→`columnId`)과 한글 논리명(→`columnName`) 동시 조립 (예: `DOC_ID`/`문서 아이디`, `NOTICE_TITLE`/`공지사항 제목`, `REG_DATETIME`/`등록 일시`)
- 각 컬럼별 도메인 후보 제시 → `AskUserQuestion` 으로 `domainId` 선택 (또는 "없음")
- columns 배열 구성 (`columnId`=물리명, `columnName`=한글 논리명, [CONVENTIONS.md §4](CONVENTIONS.md)): `[{columnId:"NOTICE_ID", columnName:"공지사항 아이디", domainId:"<선택값>", primarykeyFlag:1, notnullFlag:1, displayOrder:1}, ...]`
- 최종 요약 동의 후 `POST /api/v1/erd/diagram/{diagramId}/table` 호출 → 생성된 tableId 보고

### 다단계: "게시판 ERD 프로젝트에 공지사항 테이블 추가해줘 — 공지사항ID, 제목, 내용, 등록일시"
1. `GET /api/v1/erd/project/list` → "게시판 ERD" 매칭되는 `projectId` 찾기 (없으면 사용자에게 확인)
2. `GET /api/v1/erd/project/{projectId}/diagram/list` → 대상 다이어그램 결정 (1개면 자동 선택, 여러 개면 사용자 확인)
3. **명명 워크플로우** (필수, [NAMING.md](NAMING.md)):
   - `GET /api/v1/erd/project/{projectId}` → `dictionaryId` 획득
   - `GET /api/v1/erd/glossary/{dictionaryId}/list` + `GET /api/v1/erd/project/{projectId}/domain/list`
   - 논리명 토큰(`공지사항`, `제목`, `내용`, `등록`, `일시`) 사전 조회 → 누락분은 `AskUserQuestion` 으로 사용자 승인 후 `POST /glossary` 등록
   - 사전 매핑으로 컬럼별 물리명(→`columnId`)·한글 논리명(→`columnName`) 동시 조립: `NOTICE`/`공지사항`, `NOTICE_TITLE`/`공지사항 제목`, `NOTICE_CONTENT`/`공지사항 내용`, `NOTICE_REG_DATETIME`/`공지사항 등록 일시` 등
   - 각 컬럼별 도메인 후보 추천 → `AskUserQuestion` 으로 사용자가 `domainId` 선택
4. 최종 요약 → 사용자 동의 → `POST /api/v1/erd/diagram/{diagramId}/table` (body: tableInfo + columns 배열, 각 컬럼에 `columnId`(물리명)·`columnName`(한글 논리명)·`domainId` 포함)
5. 결과 요약 응답

## FK 관계 (명명 워크플로우 비대상이지만 컬럼 추가는 적용)

### 예 4: "프로젝트 abc123의 USER와 POST를 1:N 관계로 연결" (FK = `ErdTableIndex(indexType=FOREIGN)` 단일 진실원, 2026-05-07~)
- 두 테이블의 ID·PK 컬럼 식별 (`GET /api/v1/erd/diagram/{diagramId}/table/list`)
- 자식 테이블 (POST) 에 FK 컬럼 (`USER_ID`) 추가: `POST /api/v1/erd/table/{postTableId}/column`
  - 이 컬럼 추가는 명명 워크플로우 대상. 다만 부모 PK 컬럼의 물리명을 그대로 차용하는 경우(`USER_ID`) glossary 매핑은 이미 부모 컬럼에서 검증됨. 컬럼 body 는 `{"columnId":"USER_ID","columnName":"사용자 아이디", ...}` 형태(물리명→`columnId`, 한글 논리명→`columnName`).
- `indexColumns[].columnId` / `sourceColumnId` 는 각각 **자식·부모 컬럼의 물리명**(=`columnId`)이다. `POST /api/v1/erd/table/{postTableId}/index` body 예:
  ```json
  {
    "indexType": "FOREIGN",
    "sourceTableId": "{userTableId}",
    "indexName": "FK_POST_1",
    "onDeleteAction": "CASCADE",
    "onUpdateAction": "NO_ACTION",
    "indexColumns": [
      {"columnId": "USER_ID", "sourceColumnId": "USER_ID", "sortType": "ASC", "displayOrder": 1}
    ]
  }
  ```
- 카디널리티 / 식별 변경 시: `PUT /api/v1/erd/table/{postTableId}/foreign-index/{indexId}/cardinality` 또는 `.../identifying` (atomic)

## 테이블 메모 (Table Memo)

`ERD_TABLE_MEMO` 는 테이블별로 자유 텍스트 메모를 부착하는 보조 엔티티다. `memoFixFlag=1` 인 메모가 상단에 고정되어 먼저 표시된다. 메모 본문(`memoContents`)은 명명 워크플로우 비대상 — 자유 텍스트.

### 예 M1: "USER 테이블 메모 보여줘"
- `GET /api/v1/erd/diagram/{diagramId}/table/list/without-columns` 또는 캐시된 결과로 `USER` 의 `tableId` 확정
- `GET /api/v1/erd/table/{tableId}/memo/list` → `memoFixFlag DESC, displayOrder ASC` 순으로 목록 출력
- 표 형태: memoId / memoContents / memoFixFlag / displayOrder

### 예 M2: "USER 테이블에 '관리자만 직접 INSERT 가능' 메모 추가, 고정으로"
- tableId 확정 (위와 동일)
- `POST /api/v1/erd/table/{tableId}/memo` body:
  ```json
  { "memoContents": "관리자만 직접 INSERT 가능", "memoFixFlag": 1 }
  ```
- `memoId`는 서버 자동(UUID), `displayOrder`는 미지정 시 현재 메모 개수로 자동.
- 응답 `data.memoId` 보고. 201 Created.

### 예 M3: "방금 추가한 메모 본문만 수정"
- 메모 본문 부분 갱신은 **부분 갱신 지원**: 보낼 필드만 전달하면 됨 (`memoFixFlag`/`displayOrder` 그대로 유지).
- `GET /api/v1/erd/table/{tableId}/memo/list` → 최신 `lockTimestamp` 확보
- `PUT /api/v1/erd/table/{tableId}/memo/{memoId}` body:
  ```json
  { "memoContents": "수정된 본문", "lockTimestamp": "2026-05-19 16:42:10" }
  ```
- 409 `ERD_TABLE_MEMO_CONFLICT` 시 GET 재호출 → 새 `lockTimestamp` 로 재시도.

### 예 M4: "메모 고정 토글 / 순서 변경"
- 고정/해제: `PUT .../memo/{memoId}` body `{ "memoFixFlag": 1, "lockTimestamp": "..." }` (혹은 0)
- 순서 변경: 동일 PUT 에 `displayOrder` 만 다른 값으로.
- 본문은 그대로 유지하고 싶으면 보내지 않으면 됨.

### 예 M5: "메모 삭제"
- 사용자 확인 후 `DELETE /api/v1/erd/table/{tableId}/memo/{memoId}` body `{ "lockTimestamp": "..." }`
- 200 OK, "메모가 삭제되었습니다." 안내.

## DB 오브젝트 (뷰·프로시저·펑션·트리거)

원문(`objectContents`)은 **저장·표시만** 하고 어떤 DB 에도 실행하지 않는다 ([SKILL.md](SKILL.md) 원칙 6~11). 엔드포인트는 [ENDPOINTS.md §12](ENDPOINTS.md).

### 예 O1: "USERS 테이블에 등록 전 트리거 추가 — (SQL 원문 제공)"
- `GET /api/v1/erd/project/{projectId}/table/list` → `USERS` 의 `tableId` 확정 (모호하면 사용자 확인)
- `GET .../dbms-object/list?objectType=TRIGGER&tableId={tableId}` → 기존 트리거·같은 이름 존재 여부 확인 (404 면 서버 미배포 안내 후 중단)
- 물리명 `trg_users_bi` 가 `^[A-Za-z_][A-Za-z0-9_$]*$` 128자 이하인지 확인, 원문 길이(200,000자) 확인
- 저장할 원문을 사용자에게 보여주고 동의 → `POST /api/v1/erd/project/{projectId}/dbms-object`
  ```json
  { "objectType": "TRIGGER", "physicalName": "trg_users_bi", "tableId": "{tableId}",
    "objectDesc": "등록 전 기본값 보정",
    "objectContents": "CREATE TRIGGER trg_users_bi BEFORE INSERT ON USERS FOR EACH ROW BEGIN SET NEW.USE_YN = 'Y'; END" }
  ```
- 201 응답의 `objectId`, 서버가 계산한 `triggerTiming`/`triggerEvent`(`BEFORE`/`INSERT`) 보고
- 409 `ERD_DBMS_OBJECT_DUPLICATE` → 재시도하지 않고 이름 변경 안내

### 예 O2: "v_user_summary 뷰에 탈퇴 사용자 제외 조건 넣어줘"
- `GET .../dbms-object/list?physicalName=v_user_summary&includeContents=true` → `objectId`·`lockTimestamp`·현재 원문 확보 (VIEW 외 같은 이름이 있으면 사용자 확인)
- 변경안 작성 → **현재 원문 대비 diff 요약**을 보여주고 동의
- `PUT /api/v1/erd/dbms-object/{objectId}` body `{ "lockTimestamp": "...", "objectContents": "CREATE OR REPLACE VIEW v_user_summary AS ... WHERE WITHDRAW_YN = 'N'" }`
- 409 `ERD_DBMS_OBJECT_CONFLICT` → `GET /dbms-object/{objectId}` 로 최신 lockTimestamp 받아 **1회** 재시도
- 원문은 DB 에 실행하지 않는다 — 적용은 DDL export 후 사용자가 마이그레이션으로 처리

## DDL & 삭제

### 예 5: "프로젝트 abc123의 ERD에서 DDL 뽑아줘"
- `python3 "${CLAUDE_PLUGIN_ROOT}/skills/erd-design/ddl_export.py" --project-id abc123` ([DDL_EXPORT.md](DDL_EXPORT.md))
- 테이블·인덱스·FK 뒤에 FUNCTION → PROCEDURE → VIEW → TRIGGER 구역이 붙는다 (테이블만 원하면 `--no-objects`)
- 결과 파일 경로 안내

### 예 6: "이 테이블 삭제해줘 — tableId xyz789"
- `GET /api/v1/erd/table/{xyz789}` 등으로 영향 범위 확인 + `GET .../dbms-object/list?tableId=xyz789` 로 **동반 삭제될 트리거** 조회
- 사용자에게 cascade 대상(컬럼/인덱스/관계/메모/트리거) 보고
- 사용자 확인 후 `DELETE /api/v1/erd/table/{xyz789}` (body에 lockTimestamp 포함)
