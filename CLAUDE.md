# CLAUDE.md

이 저장소에서 작업할 때 Claude Code가 따라야 할 규약입니다.

## 이 저장소의 정체

소프트앤 사내 **Claude Code 플러그인 마켓플레이스**입니다. 애플리케이션 코드가 아니라
**배포되는 스킬 자산**을 담습니다. 여기 커밋되는 순간 팀원 전원의 모든 프로젝트에 퍼집니다.

계층: **마켓플레이스(이 레포) → 플러그인(`plugins/*`) → 스킬(`plugins/*/skills/*`)**

- 원격: `https://gitlab.softn.kr/softn/softn-claude-plugins.git` (기본 브랜치 `main`)
- 마켓플레이스 이름: `softn-tools` (설치 시 `<plugin>@softn-tools`)

## 절대 규칙

1. **프로젝트 고유값을 스킬에 하드코딩하지 않는다.**
   토큰·`blogId`·`projectId`·DB 접속·베이스 패키지는 전부 사용자 프로젝트 로컬
   (`.claude/skills/<skill>/project.json`, 환경변수)에서 **런타임에** 읽는다.
   저장소에는 `project.example.json`만 둔다.
2. **시크릿 커밋 금지.** `.gitignore`가 `secrets.json` / `.env*` / `project.json`을 막고 있다.
   이 무시 규칙을 우회하거나 완화하지 않는다.
3. **`claude plugin validate .` 통과 없이 push 하지 않는다.**
4. **버전 없이 스킬을 고치지 않는다.** 내용을 바꿨으면 해당 `plugin.json`의 `version`을 올린다.
   팀원은 `/plugin marketplace update softn-tools`로만 갱신을 받으므로, 버전이 그대로면
   변경이 전파되지 않는다.
5. **플러그인 내부 파일은 `${CLAUDE_PLUGIN_ROOT}`로 참조한다.** 설치 시 캐시 경로로 복사되므로
   저장소 상대경로는 런타임에 깨진다.
   예: `${CLAUDE_PLUGIN_ROOT}/skills/erd-design/ddl_export.py`
6. **산출물은 실행한 프로젝트의 cwd에 만든다.** 플러그인 캐시 디렉토리에 쓰지 않는다.

## 문서 동기화 (자주 깨지는 지점)

플러그인을 추가·수정하면 **네 곳**이 함께 움직여야 한다. 하나라도 빠지면 드리프트가 생긴다.

| 위치 | 무엇을 |
|---|---|
| `plugins/<name>/.claude-plugin/plugin.json` | `version`, `description` |
| `plugins/<name>/skills/<skill>/SKILL.md` | frontmatter `description` (스킬 트리거 문구) |
| `.claude-plugin/marketplace.json` | `plugins[]` 항목 (`name`, `source`, `description`) |
| `README.md` | 수록 플러그인 표(**버전 포함**) + 디렉토리 구조 트리 |

작업을 마치기 전 확인:

```bash
# marketplace 등록 수 vs 실제 플러그인 디렉토리 수
ls -1 plugins | wc -l
python3 -c "import json;print(len(json.load(open('.claude-plugin/marketplace.json'))['plugins']))"

# 실제 버전 일람 (README 표와 대조)
for f in plugins/*/.claude-plugin/plugin.json; do
  python3 -c "import json,sys;d=json.load(open('$f'));print(d['name'],d['version'])"
done
```

## 새 플러그인 추가 절차

1. `plugins/<name>/.claude-plugin/plugin.json` — `name`, `version`(최초 `1.0.0`), `description`, `author`, `keywords`
2. `plugins/<name>/skills/<skill>/SKILL.md` — frontmatter의 `description`이 스킬 발동 트리거다.
   "언제 쓰는가"를 사용자 표현 그대로 담을 것 (짧으면 발동하지 않는다).
   `allowed-tools`로 필요한 도구만 좁힌다.
3. 보조 문서(`ENDPOINTS.md`, `CONVENTIONS.md` 등)와 스크립트는 같은 스킬 디렉토리에 두고
   SKILL.md에서 위임한다. SKILL.md 자체는 원칙과 진입점만 담아 짧게 유지한다.
4. `.claude-plugin/marketplace.json`에 등록
5. `README.md` 표·트리에 반영
6. `claude plugin validate .` → push

## 수정 시 버전 규칙

`plugin.json`의 `version`은 SemVer로 올린다.

- **patch** (1.4.0 → 1.4.1) — 버그 수정, 문구 교정. 동작 계약 변화 없음
- **minor** (1.4.0 → 1.5.0) — 기능·엔드포인트·옵션 추가. 하위 호환 유지
- **major** — 기존 사용법이 깨지는 변경

커밋 메시지 관례 (기존 히스토리와 맞출 것):

```
feat(object-generate): append/update 감사 필드 관례 자동 지원 (v1.2.0)
fix(object-generate): 매퍼 id/refid 네임스페이스 중복 접두어 제거 (v1.4.1)
```

`<type>(<플러그인명>): <한국어 요약> (v<새 버전>)` 형식이며, 마켓플레이스 전반 변경은 스코프를 생략한다.

## 로컬 테스트

```bash
# 단일 플러그인만 로드
claude --plugin-dir ./plugins/<name>

# 마켓플레이스 전체를 로컬 경로로 등록
/plugin marketplace add ./softn-claude-plugins

# 스키마·구조 검증 (push 전 필수)
claude plugin validate .
```

Python 스크립트를 건드렸다면 최소한 구문 검사와 `--help`는 통과시킨다.

```bash
python3 -m py_compile plugins/<name>/skills/<skill>/<script>.py
```

## 언어

문서·커밋 메시지·스킬 설명은 **한국어**로 쓴다. 코드 식별자와 API 경로는 영문 그대로 둔다.
