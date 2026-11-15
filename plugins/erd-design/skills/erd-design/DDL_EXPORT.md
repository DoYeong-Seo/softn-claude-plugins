# ERD DDL 생성 (B 모드)

ERD 메타에서 MySQL DDL 추출(테이블·인덱스·FK + DB 오브젝트). **DB에 실행하지 않고 파일로만 저장한다.**

## 사용 시점

자연어에 다음 키워드가 포함되면 발동:
- "DDL 생성/추출", "SQL 스크립트", "CREATE TABLE 만들어줘", "스키마 추출"

## 실행

```bash
# 프로젝트 루트(cwd)에서 실행 — 산출물 temp/erd-export/ 가 현재 프로젝트에 생성된다
python3 "${CLAUDE_PLUGIN_ROOT}/skills/erd-design/ddl_export.py" --diagram-id <DIAGRAM_ID>
# 또는
python3 "${CLAUDE_PLUGIN_ROOT}/skills/erd-design/ddl_export.py" --project-id <PROJECT_ID>
```

옵션:
- `--diagram-id <id>` — 단일 다이어그램만 추출
- `--project-id <id>` — 프로젝트 내 모든 다이어그램 추출
- `-o <path>` — 출력 파일 경로 (기본: `temp/erd-export/<diagramId>/ddl.sql`)
- `--dry-run` — 파일 저장 없이 stdout으로 출력
- `--no-objects` — DB 오브젝트 구역 생략 (테이블만 — 오브젝트 도입 전 출력과 바이트 동일)

## DB 오브젝트 구역 (뷰·프로시저·펑션·트리거)

### 출력 순서

`테이블 → 인덱스 → FK → FUNCTION → PROCEDURE → VIEW → TRIGGER`. 같은 유형 안은 `displayOrder` → `physicalName`(코드 포인트 비교). 각 구역 앞에 `-- Functions` / `-- Procedures` / `-- Views` / `-- Triggers` 헤더, 각 오브젝트 앞에 `-- <TYPE>: <physicalName>` 과 `objectDesc`(있으면 줄마다 `-- ` 접두, 빈 줄은 `--`).

근거: VIEW 가 FUNCTION 을 호출할 수 있고, TRIGGER 는 테이블·FUNCTION·PROCEDURE 를 참조할 수 있으며, PROCEDURE 본문은 호출 시점 해석이라 VIEW 앞이어도 안전.

### 조회 범위

| 옵션 | 오브젝트 조회 | 출력 위치 |
|---|---|---|
| `--diagram-id D` | `GET /project/{P}/dbms-object/list?diagramId=D&includeContents=true` 1회 → **D 소속 트리거 + 프로젝트 전체 VIEW/PROCEDURE/FUNCTION** | 파일 끝. 오브젝트가 있으면 파일 헤더에 "다른 다이어그램 테이블을 참조할 수 있음" 주석 |
| `--project-id P` | `list?includeContents=true` 1회 (필터 없음) | 통합 파일 끝에 **1회만** (다이어그램별 중복 출력 없음) |

- 오브젝트 API 404(운영 미배포 서버) → 오류로 중단하지 않고 stderr 경고 후 오브젝트 없이 진행.
- 오브젝트 0건이면 출력은 **기존과 바이트 동일**.
- 원문이 비었거나(공백뿐) 알 수 없는 유형은 제외. 유형 문자열은 trim·대문자 정규화.

### MySQL 래핑 규칙

- **PROCEDURE·FUNCTION·TRIGGER**: 각각 별도 줄로 `DELIMITER $$` / 원문(끝의 `;`·공백 **반복** 제거) / `$$` / `DELIMITER ;`. 종결 구분자를 별도 줄에 두므로 원문 끝이 `-- 주석` 이어도 안전.
- **VIEW**: 래핑 없음, 끝에 `;` 보장.
- 원문에 줄 시작 `DELIMITER`(`^DELIMITER\b`, 멀티라인·대소문자 무시, 앞 공백이 있으면 미감지)가 이미 있으면 **원문 그대로** (이중 래핑·`;` 보정 없음).
- 원문에 `$$` 가 있으면 구분자를 `//` 로 바꾼다(판정은 꼬리 제거 전 원문 기준). 원문에 `//` 까지 있으면 그대로 `//` 사용 — 사용자 책임.
- 원문은 저장 그대로 보존, 출력 시에만 CRLF → LF, 앞뒤 공백 trim.

### 구현 · 검증

- 렌더러: [`ddl_objects.py`](ddl_objects.py) (`render_mysql_dbms_objects`, 향후 `--include-drop` 용 `render_mysql_dbms_object_drops` — 오브젝트 구역의 완전 역순 `DROP <TYPE> IF EXISTS <name>;`, 헤더 `-- Drop DB Objects`, 테이블 DROP 블록 앞). 참조 구현은 erd-mcp `src/ddl-objects.ts`.
- 공용 골든 fixture: `tests/fixtures/dbms-objects-ddl/` (원본: WorkN `docs/plan/erd/specs/fixtures/dbms-objects-ddl/` — 갱신 시 디렉토리째 다시 복사). erd SPA·erd-mcp·이 스킬이 같은 기대 출력을 공유하며, 규칙 변경은 세 구현을 함께 고친다.
  ```bash
  cd "${CLAUDE_PLUGIN_ROOT}/skills/erd-design" && python3 -m unittest discover -s tests -v
  ```

## 사전 조건

- `BLOGN_PAT_TOKEN` 환경변수 설정
- `pip3 install -r "${CLAUDE_PLUGIN_ROOT}/skills/erd-design/requirements.txt"`

## 컬럼명 규칙

DDL의 물리 컬럼명은 `ERD_COLUMN.columnId`(물리명, 예: `DOC_ID`)에서 산출하고, `columnName`(한글 논리명, 예: `문서 아이디`)은 컬럼 `COMMENT '...'` 로 보존한다. PK·인덱스·FK 컬럼 참조도 모두 `columnId` 기준이다 ([CONVENTIONS.md §4](CONVENTIONS.md)).

## 산출 파일

```
temp/erd-export/{diagramId}/
└── ddl.sql        # CREATE TABLE + INDEX + FK 제약 + FUNCTION/PROCEDURE/VIEW/TRIGGER (모두 SQL 텍스트, 실행 안 됨)
```

`ddl.sql` 상단에는 다음 경고 주석이 자동 삽입된다:

```sql
-- WARNING: This DDL is generated from ERD metadata.
-- Review carefully before applying. The erd-design skill never executes DDL.
-- Apply manually via your DB migration process.
```
