# DB 오브젝트 DDL 공용 골든 fixture

PRD `docs/plan/erd/prd/2026-11-15-dbms-objects.md` FR-1653(T-15). 같은 파일로 세 구현의 출력을 검증해 드리프트를 막는다.

| 소비자 | 사용 케이스 | 방식 |
|--------|------------|------|
| `erd/src/utils/ddl.ts` (vitest) | 전부 (mysql·postgres·mssql) | 이 디렉터리를 직접 읽음 |
| `erd-mcp/src/ddl.ts` (node --test) | `*.mysql.sql` 만 | 이 디렉터리를 직접 읽음 |
| erd-design 스킬 `ddl_export.py` (Python) | `*.mysql.sql` 만 | 이 디렉터리를 `tests/fixtures/` 로 **복사** |

fixture 를 바꾸면 세 소비자를 함께 갱신한다. 스킬 저장소는 복사본이므로 갱신 시 다시 복사한다.

## 파일 구성

- `<case>.input.json` — 입력(아래 스키마).
- `<case>.<dbms>.sql` — 기대 출력. `<dbms>` ∈ `mysql` | `postgres` | `mssql`. 케이스에 의미 있는 dbms 만 존재한다. **dbms 는 파일명에서 결정**하며 입력 JSON 에는 두지 않는다(한 입력으로 여러 dbms 를 검증하기 위함. 스킬 전달 문서 §6.4 예시의 `dbms` 키는 무시하고 `mysql` 파일만 쓰면 된다).
- 인코딩 UTF-8, 줄바꿈 LF, 파일 끝은 개행 1개(출력이 비면 0바이트 파일).

| 케이스 | dbms | 검증 내용 (FR) |
|--------|------|----------------|
| `all-types-order` | 3종 | 유형 순서·displayOrder→physicalName 정렬·설명 주석·CRLF·MySQL DELIMITER 래핑(BEGIN…END)·VIEW `;` 보장·PG 원문·MSSQL GO (1630, 1631) |
| `mysql-existing-delimiter` | mysql | 원문에 DELIMITER 가 있으면(대소문자 무시) 원문 그대로 (1631-AC2) |
| `mysql-dollar-in-body` | mysql | 원문에 `$$` 가 있으면 구분자 `//` (1631) |
| `mssql-go` | mssql | 각 오브젝트 뒤 `GO` 1회, 이미 GO 로 끝나면 추가 안 함 (1631-AC3) |
| `postgres-raw` | postgres | 원문 그대로 + 끝 `;` 보장 (1631-AC4) |
| `drop-reverse` | 3종 | includeDrop 역순 DROP + 방언별 DROP 문 (1632-AC1) |
| `postgres-drop-trigger-no-table` | postgres | includeDrop + 소속 테이블을 모르는 TRIGGER → 경고 주석만 남기고 그 DROP 생략 (1632) |
| `normalize-type-and-desc` | mysql | objectType 대소문자 정규화·알 수 없는 유형 제외, 공백뿐인 desc 줄 → `--`, `$$` 판정은 원문 기준 (1630, 1631) |
| `blank-contents-excluded` | mysql | 원문이 null·빈 문자열·공백뿐인 오브젝트는 CREATE·DROP 양쪽에서 제외 (1630) |
| `no-objects` | 3종 | 0건 → 빈 출력 = 기존 출력과 바이트 동일 (1630-AC2) |
| `no-objects-drop` | 3종 | 0건 + includeDrop → 오브젝트 DROP 구역 없음 (1630-AC2) |

## 입력 스키마 (`*.input.json`)

```jsonc
{
  "description": "케이스 설명(비교 대상 아님)",
  "includeDrop": false,                       // generateDDL 의 includeDrop 옵션
  "tables": [ { "tableId": "t1", "physicalName": "USERS" } ],   // TRIGGER 의 소속 테이블 이름 해석용(PG DROP TRIGGER … ON <테이블>)
  "objects": [
    {
      "objectType": "PROCEDURE",              // FUNCTION | PROCEDURE | VIEW | TRIGGER
      "physicalName": "sp_close",
      "objectName": "",                       // 논리명 — DDL 출력에 쓰지 않음
      "objectDesc": "",                       // 있으면 줄마다 `-- ` 접두 주석
      "objectContents": "CREATE PROCEDURE ...",   // SQL 원문(실행·검증하지 않는 불투명 텍스트)
      "displayOrder": 0,
      "tableId": null                         // TRIGGER 만 필수
    }
  ]
}
```

`objects` 배열은 **일부러 정렬되지 않은 상태**로 들어간다. 정렬은 구현이 한다. 구현은 `tables` 에서 오브젝트 렌더링에 필요한 필드(`physicalName`)만 쓰므로, 테스트는 자기 타입의 최소 테이블 객체로 변환해도 된다.

## 비교 범위

비교 대상은 **오브젝트 DROP 구역**과 **오브젝트 구역**뿐이다. 테이블·인덱스·FK 렌더링, 기존 `-- Drop Tables` 블록(`SET FOREIGN_KEY_CHECKS` 포함), 헤더 주석(`-- DDL generated for …`, 생성 시각)은 비교하지 않는다.

기대 파일 = `[DROP 구역]` + 빈 줄 1개 + `[오브젝트 구역]`. 존재하지 않는 구역은 생략하고(그 경우 빈 줄도 없음) 둘 다 없으면 빈 파일이다. 각 구역의 끝 빈 줄은 제거하고 파일 끝은 개행 1개로 맞춘다.

비교 전 양쪽을 `\r\n`→`\n` 으로 정규화하고 **끝 공백/개행만** 정리(`trimEnd() + "\n"`, 빈 값이면 `""`)한다. 줄 내부 공백·빈 줄은 정확히 일치해야 한다.

## 구역 시작 마커 (구현이 반드시 출력해야 하는 정확한 줄)

| 구역 | 마커(줄 전체가 정확히 일치) |
|------|----------------------------|
| 오브젝트 DROP 구역 | `-- Drop DB Objects` |
| FUNCTION 구역 | `-- Functions` |
| PROCEDURE 구역 | `-- Procedures` |
| VIEW 구역 | `-- Views` |
| TRIGGER 구역 | `-- Triggers` |
| 각 오브젝트 | `-- <TYPE>: <physicalName>` (예: `-- VIEW: v_a`) |

(구역 마커 중 `-- Drop DB Objects` 는 PRD 가 이름을 정하지 않아 이 fixture 가 정한 값이다 — 아래 "확정" 절 1번.)

### 전체 DDL 에서 구역 잘라내기

1. **권장: 순수 함수로 비교.** 구현에 오브젝트 구역/DROP 구역만 렌더링하는 함수(예: `renderDbmsObjectDrops(objects, tables, dbms)`, `renderDbmsObjects(objects, dbms)`)를 두고 그 반환값을 직접 비교한다. 테이블 렌더링과 무관해진다.
2. **전체 출력에서 자를 때**:
   - 오브젝트 DROP 구역: 첫 번째 `-- Drop DB Objects` 줄부터 그 구역이 끝나는 줄까지. 구현은 이 구역을 `-- Drop Tables` 블록 **바로 앞**에 두므로, 다음 `-- Drop Tables` 줄 직전까지를 구역으로 본다. (fixture 입력은 항상 테이블이 있어 `-- Drop Tables` 가 존재한다.)
   - 오브젝트 구역: 첫 번째로 나타나는 `-- Functions` / `-- Procedures` / `-- Views` / `-- Triggers` 줄(줄 전체 일치)부터 출력 끝까지. 오브젝트 구역은 FR-1630 순서상 스크립트의 마지막이므로 끝까지가 범위다. "첫 번째" 이므로 오브젝트 원문 안에 같은 문자열 줄이 있어도 영향이 없다(단, 테이블 코멘트 등 앞선 부분에 이 마커와 같은 줄이 없어야 한다).
   - 마커가 없으면 해당 구역은 빈 문자열이다.

## 구역 렌더링 형식

### 오브젝트 구역

유형 순서 FUNCTION → PROCEDURE → VIEW → TRIGGER, 같은 유형 안에서는 `displayOrder` 오름차순 → `physicalName` 오름차순(코드 포인트 비교). 오브젝트가 있는 유형만 구역을 낸다.

```
-- Functions
<빈 줄>
-- FUNCTION: fn_a
-- <objectDesc 줄마다, 빈 줄은 `--`>
<래핑된 본문>
<빈 줄>
-- FUNCTION: fn_z
...
<빈 줄>
-- Procedures
```

공통 전처리: `objectContents` 의 `\r\n`/`\r` → `\n`, 앞뒤 공백·개행 trim. `objectDesc` 도 `\r\n`→`\n` 후 앞뒤 개행 제거, 공백뿐이면 설명 주석 없음.

| dbms | 규칙 |
|------|------|
| mysql — PROCEDURE·FUNCTION·TRIGGER | 원문 끝의 `;`·공백 반복 제거 후 `DELIMITER $$` / 원문 / `$$` / `DELIMITER ;` (각각 별도 줄) |
| mysql — 원문에 줄 시작 `DELIMITER`(대소문자 무시, 정규식 `^DELIMITER\b` 멀티라인) 있음 | 원문 그대로(래핑·`;` 보정 없음) |
| mysql — 원문에 `$$` 있음 | 구분자를 `//` 로 대체: `DELIMITER //` / 원문 / `//` / `DELIMITER ;` |
| mysql — VIEW | 래핑 없음, 끝 공백 제거 후 `;` 로 끝나지 않으면 `;` 추가 |
| postgres — 전부 | 원문 그대로, 끝이 `;` 가 아니면 `;` 추가 |
| mssql — 전부 | 원문 뒤에 단독 줄 `GO`. 원문의 마지막 줄이 이미 `GO` 면 추가하지 않음. `;` 보정 없음 |

### 오브젝트 DROP 구역 (`includeDrop=true` 이고 오브젝트가 1건 이상일 때만)

```
-- Drop DB Objects
[postgres 이고 FUNCTION/PROCEDURE 가 있으면: -- NOTE: PostgreSQL DROP FUNCTION/PROCEDURE omits the signature; drop overloaded functions manually.]
DROP <TYPE> IF EXISTS <physicalName>;      -- 오브젝트 구역 출력 순서의 완전 역순
```

- 순서: 오브젝트 구역 출력 순서를 통째로 뒤집는다(TRIGGER → VIEW → PROCEDURE → FUNCTION, 각 유형 안에서도 역순).
- postgres TRIGGER: `DROP TRIGGER IF EXISTS <이름> ON <소속 테이블 physicalName>;`
- mysql·mssql: 모든 유형 `DROP <TYPE> IF EXISTS <이름>;` (MSSQL 2016+).
- postgres 경고 주석은 구역 헤더 바로 다음 줄에 **1회**.
- DROP 구역과 오브젝트 구역 사이는 빈 줄 1개(위 "비교 범위" 규칙).
- 오브젝트 0건이면 DROP 구역을 내지 않는다.

## 확정 (PRD 가 모호했던 지점의 채택값 — 2026-11-15 메인 세션 확정)

아래 채택값은 모두 **확정**이다. 바꾸려면 fixture 와 세 구현(erd·erd-mcp·스킬)을 함께 고친다.

1. **DROP 구역 헤더 문자열** — PRD 는 "맨 앞 DROP 구역" 이라고만 한다. 채택: `-- Drop DB Objects`, 기존 `-- Drop Tables` 블록 바로 앞에 배치(FR-1632-AC1 "오브젝트 DROP 이 테이블 DROP 보다 앞"). 기존 테이블 DROP 의 `SET FOREIGN_KEY_CHECKS`/`session_replication_role` 래핑 안쪽이 아니라 바깥.
2. **MySQL 종결 구분자 위치** — PRD 는 "`원문(끝 세미콜론 제거) $$`" 로 적어 같은 줄 뒤 붙임인지 별도 줄인지 불명확. 채택: **별도 줄**(`$$` 단독 줄). 원문 끝이 `-- 주석` 줄이어도 구분자가 주석에 먹히지 않기 때문. 스킬 전달 문서 §6.2 의 "원문 + `$$`" 도 같은 해석이어야 한다.
3. **"끝 세미콜론 제거"의 범위** — 채택: 끝의 `;` 와 공백을 **반복** 제거(`END;;` → `END`). 원문 중간·`END IF;` 등은 건드리지 않는다.
4. **`DELIMITER` 포함 원문의 `;` 보정** — PRD "원문 그대로". 채택: 아무것도 덧붙이지 않는다(PG 의 `;` 보장과 다름).
5. **`DELIMITER` 감지 범위** — PRD "줄 시작". 채택: `^DELIMITER\b` 멀티라인 대소문자 무시(앞 공백이 있으면 미감지). 줄 중간·주석 안의 `DELIMITER` 문자열은 감지하지 않는다 — 주석 안 줄-시작 `-- DELIMITER` 는 `--` 로 시작하므로 미감지.
6. **`//` 대체 후에도 원문에 `//` 가 있는 경우** — **현재 처리 방식**: 별도 처리 없이 `//` 를 그대로 구분자로 쓴다(원문의 `//` 와 충돌하면 사용자 책임). 이 fixture 는 다루지 않는다.
7. **MSSQL `GO` 감지** — PRD "단독 줄 `GO`". 채택: 마지막 줄이 정확히 `GO` 일 때만(대소문자 구분, 앞뒤 공백 없음). 소문자 `go` 는 fixture 에 없다.
8. **`physicalName` 정렬 비교 방식** — DB 는 general_ci 라 목록 API 순서는 대소문자 무시이고, 이 fixture 는 코드 포인트 비교로 정의했다. fixture 의 동률 케이스는 모두 소문자 이름이라 두 방식이 같은 결과를 낸다. 구현은 입력 순서가 아니라 자체 정렬(코드 포인트 비교)을 한다. 대소문자 섞인 이름의 동률 정렬은 코드 포인트 순으로 확정(대문자가 먼저).
9. **DROP 의 유형 내 순서** — PRD 는 유형 순서(TRIGGER→VIEW→PROCEDURE→FUNCTION)만 명시. 채택: 유형 안에서도 생성 순서의 역순(뷰가 뷰를 참조할 때 안전).
10. **PG FUNCTION/PROCEDURE 경고 주석** — PRD "주석으로 남긴다" 만 있고 문구·위치·횟수는 확정. 채택: 위 영문 한 줄을 구역 헤더 직후 1회(오브젝트 DROP 이 1건이라도 FUNCTION/PROCEDURE 가 있을 때).
11. **PG TRIGGER DROP 에서 소속 테이블을 못 찾는 경우**(`tables` 에 tableId 가 없고 오브젝트의 `tableName` 도 없음 — 정상 경로에선 발생하지 않음) — **확정**: 그 DROP 은 건너뛰고 해당 위치(역순 DROP 목록 안)에 경고 주석 `-- NOTE: PostgreSQL DROP TRIGGER <이름> skipped; its table is unknown. Drop it manually.` 한 줄만 남긴다. 오브젝트 구역(CREATE)은 영향 없다. fixture `postgres-drop-trigger-no-table`. 테이블 물리명 해석 순서: `tables`(tableId) → 오브젝트의 `tableName` 폴백.
12. **MSSQL DROP 뒤 `GO`** — PRD 는 오브젝트 본문 뒤 `GO` 만 규정. 채택: DROP 구문 뒤에는 `GO` 를 붙이지 않는다(`DROP … IF EXISTS` 는 배치 분리가 필요 없음).
13. **`objectDesc` 빈 줄 표현** — PRD "줄마다 `-- ` 접두". 채택: 빈 줄 **또는 공백뿐인 줄**은 줄 끝 공백을 피해 `--` 로 출력(`line.trim() === ''`).
14. **스킬 전달 문서 §6.4 와의 차이** — 문서의 입력 예시는 `dbms` 키를 입력 JSON 에 두지만, 이 fixture 는 파일명(`<case>.<dbms>.sql`)으로 dbms 를 정한다(FR-1653 형식). 또 스킬 문서의 "VIEW `;` 보장·CRLF 입력" 케이스는 `all-types-order` 에 포함했다(별도 파일 아님).
15. **스킬 DROP 옵션** — 스킬은 현재 `--include-drop` 이 없다. `drop-reverse.mysql.sql` 은 스킬이 옵션을 만들 때를 위한 기준이며, 만들기 전에는 스킬 테스트가 이 케이스를 건너뛰어도 된다.

16. **구현 노트(erd)** — `erd/src/utils/ddl.ts` 의 순수 함수 `renderDbmsObjects(objects, dbms)` · `renderDbmsObjectDrops(objects, dbms, tablePhysicalById)` 가 위 구역을 렌더한다. 원문이 비어 있는(공백뿐) 오브젝트는 CREATE·DROP 양쪽에서 제외한다. 동률 정렬은 코드 포인트 비교.

17. **objectType 정규화** — 유형 문자열은 trim 후 대문자로 정규화하고(`function`→`FUNCTION`), FUNCTION/PROCEDURE/VIEW/TRIGGER 가 아니면 CREATE·DROP 양쪽에서 제외한다(fixture `normalize-type-and-desc`).
18. **`$$` 판정 기준** — MySQL 구분자 선택은 끝 `;`·공백 제거 **전** 원문(앞뒤 trim 후) 전체에 `$$` 가 있는지로 판단한다.
19. **꼬리 제거 구현** — 끝의 `;`·공백 반복 제거와 desc 앞뒤 개행 제거는 정규식(`[;\s]+$` 등)이 아니라 뒤에서부터 루프로 한다(원문 200,000자에서 이차 시간 방지). 구현 3종 공통 요구.
