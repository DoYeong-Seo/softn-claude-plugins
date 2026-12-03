# softn-claude-plugins

소프트앤 사내 Claude Code 플러그인 마켓플레이스입니다.
레포 하나에 여러 플러그인을 담고, 팀원이 필요한 것만 골라 설치/업데이트합니다.

계층: **마켓플레이스(이 레포) → 플러그인(여러 개) → 스킬(여러 개)**

## 수록 플러그인

| 플러그인 | 버전 | 설명 |
|----------|------|------|
| `blog-editor` | 1.4.1 | BlogN 블로그/포스트 관리 REST API를 자연어로 호출 — 포스트 CRUD, Editor.js 블록 본문 일괄 저장·블록 단위 증분 편집, 이미지·첨부 업로드, YouTube/Vimeo 임베드, 라벨 CRUD·포스트 라벨 매핑/필터, Markdown 양방향 변환, 프로젝트별 설정(`project.json`) 생성 유도 |
| `erd-design` | 1.4.0 | BlogN ERD 설계 도구 REST API를 자연어로 호출 — ERD 프로젝트/다이어그램/테이블/컬럼/관계/인덱스·DB 오브젝트(뷰·프로시저·펑션·트리거) 메타데이터 관리 및 MySQL DDL 생성, 프로젝트별 설정(`project.json`) 생성 유도 |
| `kanban-task` | 1.1.0 | WorkN 칸반 REST API(`/api/v1/kbn/kanban`)를 자연어로 호출 — 할 일 목록·검색·상세·생성·부분 수정·이동·일정·담당자·상위·삭제·복사, 체크리스트, 댓글(멘션), 활동 타임라인, 첨부 목록·내려받기·업로드·삭제. PAT `kanban` scope, 기본 칸반은 프로젝트별 설정(`project.json`) 생성 유도 |
| `object-generate` | 1.4.3 | MySQL 테이블로부터 Java 객체(VO/EVO/DAO/Service) + MyBatis SQL 매핑 자동 생성 — 전자정부프레임워크(eGov) 구조, 베이스 패키지·DB 접속은 프로젝트별 설정(`project.json`) 생성 유도 |
| `peer-bus` | 0.3.0 | Claude Code 세션 간 자율 협업 버스 — 계약 본문은 BlogN, 버스는 트리거(포인터)만. 개발자 PC마다 localhost 자체완결 설치(허브 자동 보장+PC별 토큰), 프로젝트=버스 단위(PROJECT 포트 분리) 격리, 백엔드↔프론트 세션 연결. mac/linux/WSL2 |
| `quizn-architecture-diagram-creator` | 1.0.0 | QuizN(SoftN) 브랜드 토큰을 입힌 자기완결형 HTML 아키텍처 다이어그램 생성 — 개요·핵심지표 / 서비스 구조(SHOW·BOARD·VIDEO·CLASS) / 데이터 플로·파이프라인 / 시스템 아키텍처 계층의 4개 섹션 고정, SVG 부품 조립, `data-theme` 테마 전환 |
| `quizn-planning-flow` | 1.0.0 | SoftN/QuizN 서비스 기획 전반 — 증거 기반 요구 정리 → SVG 흐름도 → 논리 검증·오류 리포팅·대안 → 요청자 질의·수용 → 버전 확정의 강제 루프. quizn-design-system 토큰 + 다크/라이트, FHD~4K PNG/PDF 내보내기, 프로젝트 단위 폴더·버전 표기 |

## 디렉토리 구조

```
softn-claude-plugins/
├── .claude-plugin/
│   └── marketplace.json          # 플러그인 카탈로그 (진입점)
├── plugins/
│   ├── blog-editor/
│   │   ├── .claude-plugin/plugin.json
│   │   └── skills/blog-editor/   # SKILL.md, BLOCKS.md, ENDPOINTS.md, block_builder.py, README.md, project.example.json
│   ├── erd-design/
│   │   ├── .claude-plugin/plugin.json
│   │   └── skills/erd-design/    # SKILL.md, NAMING.md, CONVENTIONS.md, ENDPOINTS.md, DDL_EXPORT.md, EXAMPLES.md, ddl_export.py, ddl_objects.py, tests/, requirements.txt, README.md, project.example.json
│   ├── kanban-task/
│   │   ├── .claude-plugin/plugin.json
│   │   └── skills/kanban-task/   # SKILL.md, ENDPOINTS.md, kanban_client.py, README.md, project.example.json
│   ├── object-generate/
│   │   ├── .claude-plugin/plugin.json
│   │   └── skills/object-generate/  # SKILL.md, README.md, generate_code.py, requirements.txt, project.example.json
│   ├── peer-bus/
│   │   ├── .claude-plugin/plugin.json
│   │   └── skills/peer-bus/      # SKILL.md, README.md, CLAUDE.protocol.md, install.sh, bin/(hub·node·wrapper), snippets/
│   ├── quizn-architecture-diagram-creator/
│   │   ├── .claude-plugin/plugin.json
│   │   └── skills/quizn-architecture-diagram-creator/  # SKILL.md, assets/templates/(base_template.html, svg_components.html), references/example_architecture.html
│   └── quizn-planning-flow/
│       ├── .claude-plugin/plugin.json
│       └── skills/quizn-planning-flow/  # SKILL.md, README.md, CHANGELOG.md, assets/(scripts/export_flowchart.py, templates/, theme/+fonts/), references/(workflow.md, evidence-based-planning.md, flowchart-svg.md, logic-verification.md, quizn-theming.md)
├── CLAUDE.md                     # 이 레포에서 작업하는 Claude용 규약
└── README.md
```

## 설치 (팀원용)

```bash
# 1) 마켓플레이스 추가 (사내 GitLab git URL 사용)
/plugin marketplace add https://gitlab.softn.kr/softn/claude-plugins.git
# 또는 SSH
/plugin marketplace add ssh://git@gitlab.softn.kr/softn/claude-plugins.git

# 2) 필요한 플러그인만 골라 설치
/plugin install blog-editor@softn-tools
/plugin install erd-design@softn-tools
/plugin install quizn-planning-flow@softn-tools
```

설치된 스킬은 네임스페이스가 붙습니다: `/blog-editor:blog-editor`, `/erd-design:erd-design`.

### 온보딩 자동화 (선택)

프로젝트 `.claude/settings.json`에 등록하면 폴더 신뢰 시 자동 설치됩니다.

```json
{
  "extraKnownMarketplaces": {
    "softn-tools": {
      "source": { "source": "git", "url": "https://gitlab.softn.kr/softn/claude-plugins.git" }
    }
  },
  "enabledPlugins": ["blog-editor@softn-tools", "erd-design@softn-tools"]
}
```

## 개발 / 기여

```bash
# 단일 플러그인을 로컬 경로로 직접 로드해 테스트
claude --plugin-dir ./plugins/blog-editor

# 마켓플레이스 전체를 로컬 경로로 등록
/plugin marketplace add ./softn-claude-plugins

# 구조/스키마 유효성 검사 (push 전 필수)
claude plugin validate .
```

새 스킬 추가 시:
1. `plugins/<name>/.claude-plugin/plugin.json` 작성 (`version` 관리 필수)
2. `plugins/<name>/skills/<skill>/SKILL.md` 작성 (frontmatter `description`이 트리거)
3. 플러그인 내부 파일 참조는 `${CLAUDE_PLUGIN_ROOT}` 변수 사용 (설치 시 캐시 경로로 복사됨)
4. `.claude-plugin/marketplace.json`의 `plugins[]`에 상대 경로로 등록
5. 이 README의 **수록 플러그인** 표와 **디렉토리 구조** 트리에 추가 (버전 표기 일치 필수)
6. `claude plugin validate .` 통과 후 GitLab push

> 상세 규약은 [CLAUDE.md](./CLAUDE.md) 참조.

## 업데이트 운영

스킬 개선 시 해당 `plugin.json`의 `version`을 올리고 push합니다. 팀원은 다음으로 최신본을 받습니다.

```bash
/plugin marketplace update softn-tools
```

## 프로젝트별 설정값

스킬은 배포 순간 모든 프로젝트의 공유 자산이 됩니다. 프로젝트마다 다른 값(토큰, 기본 블로그/프로젝트 등)은 스킬에 하드코딩하지 말고 프로젝트 로컬에 두고 런타임에 읽습니다.

- **PAT 토큰**: `BLOGN_PAT_TOKEN` 환경변수 (`blog-editor`는 `blog`/`file`, `erd-design`은 `erd` scope 필요). `kanban-task`는 `KANBAN_PAT_TOKEN`(없으면 `BLOGN_PAT_TOKEN`)에 `kanban` scope 필요. 플러그인에 번들하지 않습니다.
- **기본 칸반**: `kanban-task`는 프로젝트 `.claude/skills/kanban-task/project.json` (`kanbanId`/`kanbanName`/`myUserId`).
- **기본 블로그**: `blog-editor`는 프로젝트 `.claude/skills/blog-editor/project.json`.
- **기본 ERD 프로젝트**: `erd-design`은 프로젝트 `.claude/skills/erd-design/project.json` (`projectId`/`projectName`/`targetDbms`). 특정 프로젝트 ID가 들어가므로 플러그인에 번들하지 않습니다.
- **플러그인 내부 파일 참조**: `ddl_export.py` 등은 `${CLAUDE_PLUGIN_ROOT}/skills/erd-design/...` 로 참조하고, DDL 산출물(`temp/erd-export/`)은 명령을 실행한 프로젝트 cwd에 생성됩니다.
