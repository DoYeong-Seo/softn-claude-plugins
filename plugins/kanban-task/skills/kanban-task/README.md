# kanban-task

WorkN 칸반의 할 일·체크리스트·댓글·활동·첨부를 Claude Code 에서 자연어로 다루는 스킬입니다.
`https://back.softn.kr/api/v1/kbn/kanban` 을 PAT 로 호출합니다.

## 준비

1. PAT 발급 — https://back.softn.kr → 마이페이지 → PAT 발급 → scope **`kanban`** 체크
   - 이름은 `Claude 칸반 스킬`처럼 용도로 지으세요. 활동 기록에 출처로 다른 멤버에게 보입니다.
   - 기존 PAT 에는 `kanban` scope 가 없으므로 새로 발급해야 합니다.
2. 토큰 설정 (택1)
   ```bash
   export KANBAN_PAT_TOKEN="softn_pat_..."        # 권장
   # 또는 기존 BLOGN_PAT_TOKEN 에 kanban scope 가 있으면 그대로 사용
   # 또는 ./.claude/skills/kanban-task/secrets.json → {"patToken": "softn_pat_..."}
   ```
3. (선택) 기본 칸반 — `./.claude/skills/kanban-task/project.json`
   ```json
   { "kanbanId": "KBN_…", "kanbanName": "제품 개발", "myUserId": "USER…" }
   ```
   없으면 첫 사용 때 목록에서 골라 저장하도록 안내합니다. `project.json`·`secrets.json` 은 커밋하지 마세요.

## 사용 예

- "내 칸반 목록 보여줘"
- "이번 주 마감인 내 할 일"
- "'배포 점검' 할 일 만들어줘, 마감은 금요일"
- "로그인 오류 수정 건 완료로 옮겨줘"
- "체크리스트 3번 체크하고 '확인 완료' 댓글 남겨줘"
- "이 할 일 최근에 무슨 일 있었어?"
- "첨부파일 받아줘"
- "./회의록.pdf 를 배포 점검 할 일에 첨부해줘"

## 직접 호출

```bash
python3 kanban_client.py --help
python3 kanban_client.py GET /
python3 kanban_client.py GET /KBN_…/task -q assigneeUserId=me -q done=false
python3 kanban_client.py POST /KBN_…/task/TSK_…/attachment --file ./회의록.pdf
```

## 지원하지 않음

칸반·멤버·그룹·레이블·우선순위 관리, 첨부 이름 변경·복원, 체크리스트 순서 변경.
