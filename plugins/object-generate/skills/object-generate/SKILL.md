---
name: object-generate
description: MySQL 테이블로부터 기본 Java 객체(VO, EVO, DAO, Service, MyBatis SQL 매핑)를 자동 생성합니다. 테이블 기반 코드 생성, CRUD 보일러플레이트 자동화 시 사용합니다. 전자정부프레임워크(eGov) + MyBatis 구조를 따르며, 베이스 패키지·DB 접속은 프로젝트별 설정 파일에서 읽습니다.
allowed-tools: Read, Bash, Write
---

# Object Generate

MySQL 테이블로부터 기본 Java 객체(VO, EVO, DAO, Service)와 MyBatis SQL 매핑을 자동 생성하는 스킬입니다. `generate_code.py` 스크립트를 실행해 처리합니다.

> 이 스킬은 플러그인으로 배포됩니다. 스크립트(`generate_code.py`)는 설치 시 캐시 경로로 복사되며, `${CLAUDE_PLUGIN_ROOT}/skills/object-generate/` 로 참조합니다. 생성 산출물은 명령을 실행한 **프로젝트 cwd 기준** `temp/`(또는 `--output-dir`)에 만들어집니다.

## 핵심 원칙

1. **베이스 패키지·DB 접속 정보를 스킬/스크립트에 하드코딩하지 않는다.** 프로젝트별 설정 파일(`project.json`)에서 읽어 `--package` 인자와 환경변수로 전달한다.
2. **DB 비밀번호는 환경변수(`MYSQL_PASSWORD`)로만 주입한다.** 설정 파일·코드·로그에 평문으로 남기지 않는다.
3. **출력 디렉토리는 기본적으로 실행 직전 비워진다.** 보존이 필요하면 `--no-clean`.
4. **생성 코드는 기본 템플릿이다.** 비즈니스 로직은 사용자가 검토·수정해야 한다.

## 프로젝트/사용자 설정 — `project.json`

베이스 패키지와 DB 접속(비밀번호 제외)은 **설정 파일**에서 읽는다. **프로젝트마다·사용자마다 다른 패키지/DB**를 쓸 수 있다. 다음 **순서**로 찾아 첫 번째 발견값을 사용한다:

1. `<현재 작업 디렉토리>/.claude/skills/object-generate/project.json` — **프로젝트별 설정** (최우선)
2. `~/.claude/skills/object-generate/project.json` — **사용자 전역 설정** (fallback)

설정 파일은 플러그인에 번들되지 않으며 사용자가 직접 생성한다. 형식·예시는 플러그인의 [`project.example.json`](project.example.json) 참고.

```json
{
  "basePackage": "com.softn.blogn",
  "mysql": {
    "host": "<MySQL 호스트>",
    "user": "<MySQL 사용자>",
    "database": "<데이터베이스명>"
  },
  "outputDir": "temp"
}
```

| 필드 | 필수 | 설명 |
|------|------|------|
| `basePackage` | ✅ | 생성 코드의 베이스 패키지 (예: `com.softn.blogn`). 이 값으로 패키지 전체가 바뀐다. |
| `mysql.host` / `mysql.user` / `mysql.database` | ✅ | DB 접속 정보 (비밀번호 제외) |
| `outputDir` | ⬜ | 출력 디렉토리 (기본 `temp`) |

**비밀번호**는 설정 파일에 넣지 않고 환경변수로 둔다:
```bash
export MYSQL_PASSWORD="********"
```

## 실행 절차

### 1) 의존성 설치 (1회)

```bash
pip3 install -r "${CLAUDE_PLUGIN_ROOT}/skills/object-generate/requirements.txt"
```

### 2) 설정 로드 → 환경변수·인자 구성

`project.json`(프로젝트 → 전역 순)에서 `basePackage`, `mysql.*`, `outputDir`를 읽는다. DB 접속 정보를 환경변수로 전달한다 (비밀번호는 사용자 env에서 그대로 사용):

```bash
export MYSQL_HOST="<project.json mysql.host>"
export MYSQL_USER="<project.json mysql.user>"
export BLOGN_DATABASE="<project.json mysql.database>"
# MYSQL_PASSWORD 는 사용자가 미리 설정한 값을 사용
```
> `project.json`이 없거나 `basePackage`/`mysql`이 비어 있으면 아래 [프로젝트 설정 부트스트랩](#프로젝트-설정-부트스트랩--파일이-없을-때-생성-유도)으로 진입한다.

#### 프로젝트 설정 부트스트랩 — 파일이 없을 때 생성 유도

프로젝트별 설정(`<현재 작업 디렉토리>/.claude/skills/object-generate/project.json`)이 없거나 `basePackage`/`mysql`이 비어 있으면, **이 프로젝트 폴더에 설정 파일을 만들도록 1회 유도**한다. 같은 머신의 다른 프로젝트와 패키지/DB가 섞이지 않게 하기 위함이다.

**언제 유도하는가 (트리거 시점):**
- **코드 생성을 실행하기 직전에만** 유도한다(이 스킬의 변경 작업은 사실상 코드 생성 1종). `basePackage`/`mysql.*` 가 없으면 스크립트를 돌릴 수 없으므로 생성을 진행하기 전에 처리한다.
- `basePackage`/DB 접속은 list API로 자동 발견할 수 없으므로 **사용자에게서 값을 받아** 채운다. (전역 설정 `~/.claude/skills/object-generate/project.json` 이 있으면 그 값을 fallback 으로 쓰고 유도하지 않는다.)
- **세션당 1회**. 사용자가 거절하면 다시 묻지 않으며, 설정이 없으면 코드 생성은 불가하므로 중단한다.

**유도 절차:**
1. **안내 한 줄** — "이 프로젝트에는 object-generate 설정(`./.claude/skills/object-generate/project.json`)이 없습니다. 베이스 패키지와 DB 접속을 정해 두면 바로 생성할 수 있습니다. 지금 만들까요?"
2. **동의하면 값 수집** — `basePackage`(예: `com.softn.blogn`), `mysql.host` / `mysql.user` / `mysql.database`(필수), `outputDir`(선택, 기본 `temp`)를 사용자에게서 받는다. **비밀번호는 받지 않는다** — 환경변수 `MYSQL_PASSWORD`로만 주입함을 안내(핵심 원칙 #2).
3. **`Write` 도구로 파일 생성** — 경로 `<현재 작업 디렉토리>/.claude/skills/object-generate/project.json`. 상위 디렉토리가 없으면 함께 만든다. 받은 필수값과 선택값만 채우고, 비밀번호는 절대 넣지 않는다.
   ```json
   {
     "basePackage": "<받은 값>",
     "mysql": { "host": "<받은 값>", "user": "<받은 값>", "database": "<받은 값>" },
     "outputDir": "temp"
   }
   ```
4. **생성 보고** — "프로젝트 설정을 저장했습니다: `./.claude/skills/object-generate/project.json`." 안내 후, `MYSQL_PASSWORD` 가 환경변수에 설정돼 있는지 확인하고 원래 요청한 코드 생성을 이어서 진행한다.
5. **거절 시** — 파일을 만들지 않는다. 전역 설정이 있으면 그것을 쓰고, 둘 다 없으면 `basePackage`/`mysql` 없이는 생성이 불가하므로 [`project.example.json`](project.example.json) 복사 안내 후 중단한다.

> 형식·예시 필드는 플러그인의 [`project.example.json`](project.example.json) 참고. 이 파일은 DB 접속 정보를 담으므로(비밀번호 제외) 커밋 대상에서 제외하거나 `.gitignore`에 추가하도록 안내할 수 있다.

### 3) BasicVO · CustomAbstractDAO 위치 확인 (생성 직전, 매번)

생성 코드의 `EVO` 는 `BasicVO` 를, `BasicDAO` 는 `CustomAbstractDAO` 를 상속한다. **이 두 클래스의 패키지는 프로젝트마다 다르므로**, 스크립트를 돌리기 전에 **실제 프로젝트에서 위치를 찾아 FQCN(정규화된 전체 클래스명)으로 넘긴다.** 못 찾으면 스크립트가 관례/베이스 패키지로 자동 유추하지만, 컴파일 오류를 막기 위해 가능한 한 실제 위치를 확인해 명시한다.

프로젝트 소스 루트(예: `src/main/java`)에서 클래스 선언을 검색한다:

```bash
# BasicVO 위치 — 클래스 선언 파일에서 package 선언을 읽어 FQCN 을 만든다
find . -path '*/src/main/java/*' -name 'BasicVO.java'
# CustomAbstractDAO 위치
find . -path '*/src/main/java/*' -name 'CustomAbstractDAO.java'
```

- 찾은 `.java` 파일의 `package ...;` 선언 + 클래스명으로 FQCN 을 구성한다. 예: `package com.softn.blogn.cmmn.vo;` + `BasicVO` → `com.softn.blogn.cmmn.vo.BasicVO`.
- **여러 개**가 나오면 생성 대상 테이블의 베이스 패키지(`basePackage`) 하위에 있는 것을 고른다. 애매하면 사용자에게 확인한다.
- **하나도 못 찾으면** FQCN 인자를 생략한다 → 스크립트가 `--package`(BasicVO 는 감사 관례) 기반으로 자동 유추한다.

### 4) 스크립트 실행

프로젝트 루트(cwd)에서 실행한다 — 산출물이 해당 프로젝트 `temp/`에 생성된다. 앞 단계에서 확인한 위치를 `--basic-vo-fqcn` / `--custom-abstract-dao-fqcn` 로 넘긴다.

```bash
# 단일 테이블 (BasicVO·CustomAbstractDAO 위치를 프로젝트에서 확인해 전달)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/object-generate/generate_code.py" quz_show \
  --package "<basePackage>" \
  --basic-vo-fqcn "<BasicVO FQCN>" \
  --custom-abstract-dao-fqcn "<CustomAbstractDAO FQCN>"

# 여러 테이블 (공백 구분)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/object-generate/generate_code.py" quz_show quz_quiz pbd_board \
  --package "<basePackage>" \
  --basic-vo-fqcn "<BasicVO FQCN>" \
  --custom-abstract-dao-fqcn "<CustomAbstractDAO FQCN>"

# 커스텀 출력 디렉토리
python3 "${CLAUDE_PLUGIN_ROOT}/skills/object-generate/generate_code.py" quz_show \
  --package "<basePackage>" --output-dir <outputDir>

# 기존 산출물 보존하며 누적 생성
python3 "${CLAUDE_PLUGIN_ROOT}/skills/object-generate/generate_code.py" quz_show \
  --package "<basePackage>" --no-clean
```
> `--package`를 생략하면 `BLOGN_BASE_PACKAGE` 환경변수, 그것도 없으면 `com.softn.blogn` 기본값이 쓰인다. 설정 파일을 쓰는 경우 항상 `--package`로 명시하는 것을 권장한다.
> `--basic-vo-fqcn` / `--custom-abstract-dao-fqcn` 를 생략하면 각각 감사 관례(`cmmn.vo`/`cmmn.service`)와 `{base}.cmmn.dao.CustomAbstractDAO` 로 자동 유추한다. 프로젝트에서 실제 위치를 확인했다면 항상 명시하는 것을 권장한다.

### 5) 결과 확인 및 리포트

실행 후 성공 여부 / 생성 파일 수 / 출력 위치 / 오류를 사용자에게 보고한다.

```
✓ 3개 테이블 처리 완료 (quz_show, quz_quiz, pbd_board)
✓ 출력 디렉토리: temp/
다음 단계:
1. 생성된 Java 파일을 src/main/java/<basePackage 경로>/ 아래로 복사
2. 생성된 SQL 파일을 src/main/resources/com/sqlmap/mysql/module/ 아래로 복사
3. mybatis-config-snippet.xml 내용을 mybatis-config.xml <mappers> 섹션에 추가
4. mvn clean compile 로 컴파일 확인
```

## 생성되는 파일

각 테이블마다 다음 파일들이 생성된다 (`{module}_{entity}` 형식 테이블명 기준):

```
temp/
├── {module}/service/
│   ├── {Entity}EVO.java              # Extended VO (테이블 컬럼)
│   ├── {Entity}VO.java               # VO (추가 필드용)
│   ├── {Entity}Service.java          # Service 인터페이스
│   └── impl/
│       ├── {Entity}ServiceImpl.java  # Service 구현
│       ├── {Entity}BasicDAO.java     # 기본 CRUD DAO
│       └── {Entity}GeneratedDAO.java # 확장 쿼리 DAO
├── sqlmap/
│   ├── {Entity}BasicDAO_SQL.xml      # CRUD SQL 매핑
│   └── {Entity}GeneratedDAO_SQL.xml  # 목록/카운트 SQL 매핑
└── resources/com/sqlmap/mysql/config/mybatis-config-snippet.xml
```

## 사용 예시 (자동 활성화 트리거)

- "quz_show 테이블로 Java 객체 만들어줘"
- "pbd_board, pbd_board_comment 테이블 코드 생성해줘"
- "object generate 실행해줘 - quz_quiz 테이블"
- "usr_user 테이블의 VO, DAO, Service 만들어줘"

## 옵션 처리 가이드

| 사용자 요청 키워드 | 스크립트 옵션 |
|---|---|
| "다른 패키지로" / 특정 패키지 지정 | `--package <pkg>` (설정값보다 우선) |
| "temp가 아니라 다른 곳에" | `--output-dir <path>` |
| 여러 테이블 나열 | 공백으로 구분 |
| "기존 파일 보존" / "비우지 말고" | `--no-clean` |
| "BasicVO 하위 패키지만 다름" / 관례 감지만 무시 | `--basic-vo-package <pkg>` (예: `cmmn.service`) |
| BasicVO 실제 위치를 프로젝트에서 확인해 전달 | `--basic-vo-fqcn <FQCN>` (예: `com.softn.blogn.cmmn.vo.BasicVO`) |
| CustomAbstractDAO 실제 위치를 프로젝트에서 확인해 전달 | `--custom-abstract-dao-fqcn <FQCN>` (예: `com.softn.blogn.cmmn.dao.CustomAbstractDAO`) |

## 감사(audit) 필드 / BasicVO 관례

생성되는 EVO 는 감사 필드를 자체 필드로 만들지 않고 `BasicVO` 를 상속한다. 스크립트는 **테이블 컬럼을 보고 두 가지 명명 관례를 자동 감지**한다:

| 관례 | 감사 컬럼 | 상속 BasicVO 위치 | 예시 프로젝트 |
|------|-----------|--------------------|----------------|
| create/modify | `create_*`, `modify_*`, `lock_timestamp` | `{basePackage}.cmmn.vo.BasicVO` | BlogN |
| append/update | `append_*`(+`append_user_device`), `update_*`, `lock_timestamp` | `{basePackage}.cmmn.service.BasicVO` | QuizN |

- 감사 컬럼은 EVO 에서 제외되어 `BasicVO` 상속으로 처리된다. (양쪽 관례 컬럼명이 겹치지 않아 한 DB/여러 테이블이 섞여도 안전)
- INSERT 시 `*_datetime`·`lock_timestamp` 는 현재 시각으로, UPDATE 시 등록(생성) 감사필드(`create_*`/`append_*`)는 SET 에서 제외되고 수정 감사 시각(`modify_datetime`/`update_datetime`)·`lock_timestamp` 는 현재 시각으로 채워진다.
- 현재 시각 식은 **컬럼 정밀도를 따른다** — `COLUMN_TYPE` 이 `datetime(3)`·`timestamp(6)` 처럼 소수 초 정밀도가 있으면 `NOW(3)`·`NOW(6)`, 없으면 `now()`. 밀리초 컬럼(예: 낙관적 잠금 `lock_timestamp` 를 `DATETIME(3)` 으로 둔 프로젝트)에 `now()` 를 쓰면 소수 초가 늘 0 이라 같은 초 안의 수정을 구분하지 못한다. 정밀도 없는 컬럼에는 반올림(최대 +1초) 위험 때문에 `NOW(3)` 을 넣지 않는다.
- `BasicVO` 위치가 위 기본값과 다르면, 실제 위치를 프로젝트에서 찾아 `--basic-vo-fqcn` 으로 넘긴다(권장, [3) 위치 확인](#3-basicvo--customabstractdao-위치-확인-생성-직전-매번) 참고). 베이스 패키지 하위 패키지만 다른 경우엔 `--basic-vo-package` 로 지정해도 된다.
- 마찬가지로 `CustomAbstractDAO`(`BasicDAO` 가 상속) 도 프로젝트마다 위치가 다를 수 있어, 실제 위치를 찾아 `--custom-abstract-dao-fqcn` 으로 넘긴다. 미지정 시 `{basePackage}.cmmn.dao.CustomAbstractDAO` 로 유추한다.

## 오류 처리

1. **MySQL 연결 오류**: `MYSQL_HOST/USER/PASSWORD/BLOGN_DATABASE` 환경변수와 네트워크/서버 상태 확인. 설정 파일의 `mysql.*` 값과 비밀번호 env가 맞는지 점검.
2. **`mysql.connector` 미설치**: `pip3 install -r "${CLAUDE_PLUGIN_ROOT}/skills/object-generate/requirements.txt"` 안내.
3. **테이블을 찾을 수 없음**: 테이블명 철자(소문자), `{module}_{entity}` 형식 확인.
4. **권한 오류**: 출력 디렉토리 쓰기 권한 확인.

## SQL → Java 타입 매핑

| SQL 타입 | Java 타입 |
|----------|-----------|
| `VARCHAR`, `CHAR`, `TEXT`, `LONGTEXT`, `MEDIUMTEXT` | `String` |
| `INT`, `TINYINT`, `SMALLINT`, `NUMERIC` | `Integer` |
| `BIGINT` | `Long` |
| `DATETIME`, `TIMESTAMP`, `DATE` | `Date` |
| `DECIMAL`, `DOUBLE` | `Double` |
| `FLOAT` | `Float` |
| `BIT` | `Boolean` |

- **`BIGINT` 은 `Long`** 으로 선언된다(Integer 아님). 따라서 PK 가 `BIGINT` 인 테이블은 신규 키를 반환하는 `GeneratedDAO.findKey()` 도 `Long` 을 반환하고, 해당 SQL 매핑의 `resultType` 도 `Long` 이 된다. PK 가 `INT` 계열이면 종전처럼 `Integer`.
- `count()`(레코드 수)와 `create/modify/remove`(영향 행 수)는 컬럼 타입과 무관한 카운트이므로 항상 `Integer`/`int` 를 유지한다.

## 주의사항

1. **출력 디렉토리 자동 정리**: 기본 동작은 실행 직전 출력 디렉토리 내부를 모두 삭제한다. 보존하려면 `--no-clean`.
2. **리뷰 필요**: 생성 코드는 기본 템플릿. 비즈니스 로직에 맞게 수정.
3. **Primary Key**: PK 없는 테이블은 첫 번째 컬럼을 PK로 간주.
4. **전자정부프레임워크 5.0.0** (Spring Boot 3.5 / Spring 6.2 / Jakarta EE 10) + MyBatis 3.5+ 구조. ServiceImpl 의 `@Resource` 는 `jakarta.annotation.Resource`.

## 참고

- [README.md](README.md) — 설치/설정/트러블슈팅
- [generate_code.py](generate_code.py) — 코드 생성 스크립트 (`--package` 베이스 패키지, `--basic-vo-fqcn`/`--custom-abstract-dao-fqcn` 상속 클래스 위치 지정)
- [requirements.txt](requirements.txt) — 의존성 (`mysql-connector-python`)
