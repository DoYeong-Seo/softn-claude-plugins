#!/usr/bin/env python3
"""WorkN 칸반 API v1(/api/v1/kbn/kanban) 호출 헬퍼 — 표준 라이브러리만 사용.

스킬(kanban-task)이 curl 대신 이 스크립트로 호출하면 다음을 자동 처리한다.
  - PAT 토큰 탐색(환경변수 → secrets.json), 토큰 값은 절대 출력하지 않음
  - 쿼리스트링 URL 인코딩(DELETE 의 lockTimestamp 공백 포함)
  - 오류 본문 두 형식(인터셉터 / ApiResponseVO envelope) 정규화
  - 429 는 Retry-After 만큼 1회 대기 후 재시도(서버가 서비스를 호출하지 않았으므로 안전)
  - 5xx 는 절대 재시도하지 않음(쓰기는 이미 커밋됐을 수 있음)
  - 첨부 내려받기는 --out 경로(cwd 기준)로 저장

사용 예:
  kanban_client.py GET /
  kanban_client.py GET /KBN_0001/task -q assigneeUserId=me -q done=false
  kanban_client.py POST /KBN_0001/task --json '{"groupId":"GRP_1","taskTitle":"배포 점검"}'
  kanban_client.py DELETE /KBN_0001/task/TSK_1 -q "lockTimestamp=2026-11-23 10:00:00.000001"
  kanban_client.py GET /KBN_0001/task/TSK_1/attachment/ATT_1/download --out ./error.png

경로는 `/api/v1/kbn/kanban` 이하 상대 경로로 준다. `/api/` 로 시작하면 그대로 쓴다
(첨부 목록의 downloadPath 를 그대로 넘길 수 있음).

종료 코드: 0 성공 · 1 API 오류(HTTP 4xx/5xx) · 2 사용법·환경 오류
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE_URL = "https://back.softn.kr"
BASE_PATH = "/api/v1/kbn/kanban"
SKILL_NAME = "kanban-task"
TOKEN_ENV_VARS = ("KANBAN_PAT_TOKEN", "BLOGN_PAT_TOKEN")
TIMEOUT = 60
MAX_RETRY_AFTER = 60

# 5xx 이후 재시도하면 중복 생성되는 엔드포인트 (POST: 생성·복사·체크리스트 추가·댓글 등록)
NON_IDEMPOTENT_HINT = (
    "쓰기 요청이 5xx 로 끝났습니다. 변경이 이미 저장됐을 수 있으니 같은 요청을 재전송하지 말고 "
    "할 일 상세(GET …/task/{taskId})나 목록으로 결과를 먼저 확인하세요."
)


def eprint(*args: object) -> None:
    print(*args, file=sys.stderr)


def secrets_candidates() -> list[Path]:
    return [
        Path.cwd() / ".claude" / "skills" / SKILL_NAME / "secrets.json",
        Path.home() / ".claude" / "skills" / SKILL_NAME / "secrets.json",
    ]


def find_token() -> tuple[str, str]:
    """(token, source) 반환. 못 찾으면 SystemExit(2)."""
    for name in TOKEN_ENV_VARS:
        val = os.environ.get(name, "").strip()
        if val:
            return val, f"env:{name}"
    for path in secrets_candidates():
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                eprint(f"[kanban-task] secrets.json 을 읽지 못했습니다: {path} ({exc.__class__.__name__})")
                continue
            val = str(data.get("patToken", "")).strip()
            if val:
                return val, f"file:{path}"
    eprint(
        "[kanban-task] PAT 토큰이 없습니다.\n"
        f"  - 환경변수 {' 또는 '.join(TOKEN_ENV_VARS)} 를 설정하거나\n"
        f"  - ./.claude/skills/{SKILL_NAME}/secrets.json 에 {{\"patToken\": \"softn_pat_...\"}} 를 두세요.\n"
        "  - 발급: https://back.softn.kr → 마이페이지 → PAT 발급 (scope 'kanban' 체크)"
    )
    raise SystemExit(2)


def mask(token: str) -> str:
    return f"{token[:10]}...{token[-4:]}" if len(token) > 14 else "<MASKED>"


def build_url(path: str, query: list[str]) -> str:
    if not path.startswith("/"):
        path = "/" + path
    full_path = path if path.startswith("/api/") else BASE_PATH + ("" if path == "/" else path)
    pairs: list[tuple[str, str]] = []
    for item in query:
        if "=" not in item:
            eprint(f"[kanban-task] -q 값은 key=value 형식이어야 합니다: {item!r}")
            raise SystemExit(2)
        key, value = item.split("=", 1)
        pairs.append((key, value))
    qs = urllib.parse.urlencode(pairs, quote_via=urllib.parse.quote)
    return BASE_URL + full_path + (f"?{qs}" if qs else "")


def parse_body(raw: bytes) -> object:
    if not raw:
        return None
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {"raw": raw.decode("utf-8", errors="replace")[:2000]}


def normalize_error(status: int, headers, body: object) -> dict:
    out: dict = {"httpStatus": status}
    if isinstance(body, dict) and "errorCode" in body:
        out["format"] = "envelope"
        out["errorCode"] = body.get("errorCode")
        out["message"] = body.get("message")
        if body.get("data") is not None:
            out["data"] = body.get("data")  # KBN_BAD_REQUEST 의 {field, rule}
    elif isinstance(body, dict) and "error" in body:
        out["format"] = "interceptor"
        out["error"] = body.get("error")
        out["message"] = body.get("message")
        if status == 403:
            out["hint"] = "토큰에 'kanban' scope 가 없습니다. PAT 를 재발급(kanban 체크)하세요."
        elif status == 401:
            out["hint"] = "토큰 누락·만료·무효. PAT 를 확인하거나 재발급하세요."
    else:
        out["format"] = "unknown"
        out["body"] = body
    retry_after = headers.get("Retry-After") if headers else None
    if retry_after:
        out["retryAfter"] = retry_after
    return out


def content_disposition_filename(value: str | None) -> str | None:
    if not value:
        return None
    m = re.search(r"filename\*=UTF-8''([^;]+)", value)
    if m:
        return urllib.parse.unquote(m.group(1))
    m = re.search(r'filename="?([^";]+)"?', value)
    return m.group(1) if m else None


def safe_out_path(out: str, suggested: str | None) -> Path:
    p = Path(out)
    if p.is_dir() or out.endswith(("/", os.sep)):
        name = Path(suggested or "download.bin").name  # 경로 조작 방지
        p = p / name
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def request(method: str, url: str, token: str, body: bytes | None, out: str | None, wait_429: bool) -> int:
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json; charset=utf-8"

    attempt = 0
    while True:
        attempt += 1
        req = urllib.request.Request(url, data=body, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                status = resp.status
                if out is not None and "/download" in urllib.parse.urlparse(url).path:
                    suggested = content_disposition_filename(resp.headers.get("Content-Disposition"))
                    target = safe_out_path(out, suggested)
                    size = 0
                    with open(target, "wb") as fh:
                        while chunk := resp.read(64 * 1024):
                            fh.write(chunk)
                            size += len(chunk)
                    print(json.dumps({
                        "httpStatus": status,
                        "savedTo": str(target),
                        "bytes": size,
                        "contentType": resp.headers.get("Content-Type"),
                    }, ensure_ascii=False, indent=2))
                    return 0
                payload = parse_body(resp.read())
                if isinstance(payload, dict):
                    payload = {"httpStatus": status, **payload}
                print(json.dumps(payload, ensure_ascii=False, indent=2))
                return 0
        except urllib.error.HTTPError as err:
            raw = err.read()
            info = normalize_error(err.code, err.headers, parse_body(raw))
            if err.code == 429 and wait_429 and attempt == 1:
                try:
                    wait = min(int(err.headers.get("Retry-After", "0")), MAX_RETRY_AFTER)
                except ValueError:
                    wait = 0
                if wait > 0:
                    eprint(f"[kanban-task] 429 — Retry-After {wait}초 대기 후 1회 재시도합니다.")
                    time.sleep(wait)
                    continue
            if err.code >= 500 and method != "GET":
                info["hint"] = NON_IDEMPOTENT_HINT
            print(json.dumps(info, ensure_ascii=False, indent=2))
            return 1
        except urllib.error.URLError as err:
            eprint(f"[kanban-task] 연결 실패: {err.reason}")
            if method != "GET":
                eprint("[kanban-task] " + NON_IDEMPOTENT_HINT)
            return 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="kanban_client.py",
        description="WorkN 칸반 API v1(/api/v1/kbn/kanban) 호출 헬퍼 (PAT, scope 'kanban')",
    )
    ap.add_argument("method", choices=["GET", "POST", "PUT", "DELETE"], type=str.upper)
    ap.add_argument("path", help="/api/v1/kbn/kanban 이하 경로(예: /KBN_1/task). '/api/' 로 시작하면 그대로 사용")
    ap.add_argument("-q", "--query", action="append", default=[], metavar="KEY=VALUE",
                    help="쿼리 파라미터(반복 가능). 값은 자동 URL 인코딩")
    body_group = ap.add_mutually_exclusive_group()
    body_group.add_argument("--json", dest="json_body", help="요청 본문 JSON 문자열")
    body_group.add_argument("--json-file", help="요청 본문 JSON 파일 경로")
    ap.add_argument("--out", help="첨부 내려받기 저장 경로(파일 또는 디렉토리, cwd 기준)")
    ap.add_argument("--no-wait", action="store_true", help="429 를 받아도 대기·재시도하지 않음")
    ap.add_argument("--whoami", action="store_true", help="사용할 토큰의 출처와 마스킹 값만 출력하고 종료")
    args = ap.parse_args(argv)

    token, source = find_token()
    if args.whoami:
        print(json.dumps({"tokenSource": source, "token": mask(token)}, ensure_ascii=False))
        return 0

    body: bytes | None = None
    if args.json_body is not None or args.json_file:
        text = args.json_body if args.json_body is not None else Path(args.json_file).read_text(encoding="utf-8")
        try:
            body = json.dumps(json.loads(text), ensure_ascii=False).encode("utf-8")
        except json.JSONDecodeError as exc:
            eprint(f"[kanban-task] 본문 JSON 형식 오류: {exc}")
            return 2
    if args.method in ("GET", "DELETE") and body is not None:
        eprint("[kanban-task] GET/DELETE 는 본문을 보내지 않습니다. DELETE 의 lockTimestamp 는 -q 로 주세요.")
        return 2

    url = build_url(args.path, args.query)
    return request(args.method, url, token, body, args.out, wait_429=not args.no_wait)


if __name__ == "__main__":
    sys.exit(main())
