#!/usr/bin/env python3
"""WorkN 칸반 API v1(/api/v1/kbn/kanban) 호출 헬퍼 — 표준 라이브러리만 사용.

스킬(kanban-task)이 curl 대신 이 스크립트로 호출하면 다음을 자동 처리한다.
  - PAT 토큰 탐색(환경변수 → secrets.json), 토큰 값은 절대 출력하지 않음
  - 쿼리스트링 URL 인코딩(DELETE 의 lockTimestamp 공백 포함)
  - 오류 본문 두 형식(인터셉터 / ApiResponseVO envelope) 정규화
  - 429 는 Retry-After 만큼 1회 대기 후 재시도(서버가 서비스를 호출하지 않았으므로 안전)
  - 5xx 는 절대 재시도하지 않음(쓰기는 이미 커밋됐을 수 있음)
  - 첨부 내려받기는 --out 경로(cwd 기준)로 저장
  - 첨부 업로드는 --file 로 multipart/form-data(파트 이름 file, Content-Length 포함) 전송

사용 예:
  kanban_client.py GET /
  kanban_client.py GET /KBN_0001/task -q assigneeUserId=me -q done=false
  kanban_client.py POST /KBN_0001/task --json '{"groupId":"GRP_1","taskTitle":"배포 점검"}'
  kanban_client.py DELETE /KBN_0001/task/TSK_1 -q "lockTimestamp=2026-11-23 10:00:00.000001"
  kanban_client.py GET /KBN_0001/task/TSK_1/attachment/ATT_1/download --out ./error.png
  kanban_client.py POST /KBN_0001/task/TSK_1/attachment --file ./회의록.pdf
  kanban_client.py DELETE /KBN_0001/task/TSK_1/attachment/ATT_1

경로는 `/api/v1/kbn/kanban` 이하 상대 경로로 준다. `/api/` 로 시작하면 그대로 쓴다
(첨부 목록의 downloadPath 를 그대로 넘길 수 있음).

종료 코드: 0 성공 · 1 API 오류(HTTP 4xx/5xx) · 2 사용법·환경 오류
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

BASE_URL = "https://back.softn.kr"
BASE_PATH = "/api/v1/kbn/kanban"
SKILL_NAME = "kanban-task"
TOKEN_ENV_VARS = ("KANBAN_PAT_TOKEN", "BLOGN_PAT_TOKEN")
TIMEOUT = 60
MAX_RETRY_AFTER = 60
UPLOAD_TIMEOUT = 300
MAX_UPLOAD_BYTES = 50 * 1024 * 1024  # 서버 한도(파일 50MB). 초과는 보내기 전에 거절
MAX_FILENAME_CHARS = 200

# 5xx 이후 재시도하면 중복 생성되는 엔드포인트 (POST: 생성·복사·체크리스트 추가·댓글 등록)
NON_IDEMPOTENT_HINT = (
    "쓰기 요청이 5xx 로 끝났습니다. 변경이 이미 저장됐을 수 있으니 같은 요청을 재전송하지 말고 "
    "할 일 상세(GET …/task/{taskId})나 목록으로 결과를 먼저 확인하세요."
)
# 업로드는 서버가 중복을 합쳐 주지 않으므로 재전송하면 같은 파일이 두 번 첨부된다
UPLOAD_5XX_HINT = (
    "업로드가 5xx 로 끝났습니다. 첨부가 이미 등록됐을 수 있습니다. 재전송하기 전에 "
    "GET …/task/{taskId}/attachment 로 같은 fileName·fileSize 항목이 있는지 확인하고, 있으면 다시 보내지 마세요."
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
            if "User token required" in str(body.get("message", "")):
                out["hint"] = "사용자 없는 토큰입니다. 개인 PAT 로 교체하세요."
            else:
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


def build_multipart(file_path: Path) -> tuple[bytes, str]:
    """파트 이름 'file' 하나만 담은 multipart 본문과 Content-Type 을 만든다.

    본문을 메모리에 확정해 보내므로 urllib 이 Content-Length 를 붙인다(청크 전송이면 서버가 411).
    """
    boundary = "----kanbantask" + uuid.uuid4().hex
    name = file_path.name.replace("\\", "_").replace('"', "%22").replace("\r", "").replace("\n", "")
    ctype = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    head = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{name}"\r\n'
        f"Content-Type: {ctype}\r\n\r\n"
    ).encode("utf-8")
    tail = f"\r\n--{boundary}--\r\n".encode("ascii")
    return head + file_path.read_bytes() + tail, f"multipart/form-data; boundary={boundary}"


def check_upload_file(raw: str) -> Path:
    """보내기 전에 서버가 확실히 거절할 입력을 걸러 한도(업로드 10/분·쓰기)를 아낀다."""
    p = Path(raw).expanduser()
    if not p.is_file():
        eprint(f"[kanban-task] 업로드할 파일이 없습니다: {raw}")
        raise SystemExit(2)
    size = p.stat().st_size
    if size == 0:
        eprint(f"[kanban-task] 빈 파일은 첨부할 수 없습니다: {p.name}")
        raise SystemExit(2)
    if size > MAX_UPLOAD_BYTES:
        eprint(f"[kanban-task] 첨부 한도 50MB 를 넘습니다: {p.name} ({size} bytes)")
        raise SystemExit(2)
    if len(p.name) > MAX_FILENAME_CHARS or p.name.startswith(".") or "." not in p.name:
        eprint(f"[kanban-task] 서버가 거절할 파일명입니다(선행 점·확장자 없음·200자 초과): {p.name!r} — 이름을 바꿔 다시 시도하세요.")
        raise SystemExit(2)
    return p


def request(method: str, url: str, token: str, body: bytes | None, out: str | None, wait_429: bool,
            content_type: str | None = None) -> int:
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = content_type or "application/json; charset=utf-8"
        headers["Content-Length"] = str(len(body))
    is_upload = content_type is not None and content_type.startswith("multipart/")

    attempt = 0
    while True:
        attempt += 1
        req = urllib.request.Request(url, data=body, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=UPLOAD_TIMEOUT if is_upload else TIMEOUT) as resp:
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
                info["hint"] = UPLOAD_5XX_HINT if is_upload else NON_IDEMPOTENT_HINT
            print(json.dumps(info, ensure_ascii=False, indent=2))
            return 1
        except urllib.error.URLError as err:
            eprint(f"[kanban-task] 연결 실패: {err.reason}")
            if method != "GET":
                eprint("[kanban-task] " + (UPLOAD_5XX_HINT if is_upload else NON_IDEMPOTENT_HINT))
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
    body_group.add_argument("--file", dest="upload_file",
                            help="첨부 업로드할 파일 경로(POST …/task/{taskId}/attachment 전용, 최대 50MB)")
    ap.add_argument("--out", help="첨부 내려받기 저장 경로(파일 또는 디렉토리, cwd 기준)")
    ap.add_argument("--no-wait", action="store_true", help="429 를 받아도 대기·재시도하지 않음")
    ap.add_argument("--whoami", action="store_true", help="사용할 토큰의 출처와 마스킹 값만 출력하고 종료")
    args = ap.parse_args(argv)

    token, source = find_token()
    if args.whoami:
        print(json.dumps({"tokenSource": source, "token": mask(token)}, ensure_ascii=False))
        return 0

    body: bytes | None = None
    content_type: str | None = None
    if args.upload_file:
        if args.method != "POST" or not re.search(r"/task/[^/]+/attachment/?$", args.path):
            eprint("[kanban-task] --file 은 POST …/task/{taskId}/attachment 에만 씁니다.")
            return 2
        body, content_type = build_multipart(check_upload_file(args.upload_file))
    elif args.json_body is not None or args.json_file:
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
    return request(args.method, url, token, body, args.out, wait_429=not args.no_wait, content_type=content_type)


if __name__ == "__main__":
    sys.exit(main())
