"""
ERD Design — DB 오브젝트(FUNCTION / PROCEDURE / VIEW / TRIGGER) MySQL DDL 구역 렌더러 (순수 함수).

참조 구현: erd-mcp `src/ddl-objects.ts`. 규칙의 정본은 공용 골든 fixture
`tests/fixtures/dbms-objects-ddl/README.md`(원본: WorkN `docs/plan/erd/specs/fixtures/dbms-objects-ddl/`)이며,
erd SPA·erd-mcp·이 스킬이 같은 fixture 로 출력 일치를 검증한다. 규칙을 바꾸면 fixture 와 세 구현을 함께 고친다.

objectContents(SQL 원문)는 실행·검증하지 않는 불투명 텍스트다 — 이 모듈은 문자열만 조립한다.
"""

import re
from typing import Any, Dict, List, Optional

DBMS_OBJECT_TYPE_ORDER = ("FUNCTION", "PROCEDURE", "VIEW", "TRIGGER")

SECTION_MARKER = {
    "FUNCTION": "-- Functions",
    "PROCEDURE": "-- Procedures",
    "VIEW": "-- Views",
    "TRIGGER": "-- Triggers",
}

DROP_SECTION_MARKER = "-- Drop DB Objects"

# 줄 시작 DELIMITER (멀티라인·대소문자 무시, 앞 공백이 있으면 미감지)
_HAS_DELIMITER = re.compile(r"^DELIMITER\b", re.IGNORECASE | re.MULTILINE)
_NON_SPACE = re.compile(r"\S")
_TRAILING_STRIP_CHARS = frozenset(";  \t\n\r\f\v")


def _normalize_type(t: Any) -> Optional[str]:
    u = str(t or "").strip().upper()
    return u if u in DBMS_OBJECT_TYPE_ORDER else None


def _to_lf(s: str) -> str:
    return s.replace("\r\n", "\n").replace("\r", "\n")


def _strip_trailing_semicolons(s: str) -> str:
    """끝의 `;`·공백을 반복 제거. 정규식 `[;\\s]+$` 는 최대 200,000자 원문에서 이차 시간이 될 수 있어 뒤에서부터 루프."""
    end = len(s)
    while end > 0 and s[end - 1] in _TRAILING_STRIP_CHARS:
        end -= 1
    return s[:end]


def _trim_newlines(s: str) -> str:
    """앞뒤 `\\n` 만 제거 (정규식 대신 인덱스 — 위와 같은 이유)."""
    start, end = 0, len(s)
    while start < end and s[start] == "\n":
        start += 1
    while end > start and s[end - 1] == "\n":
        end -= 1
    return s[start:end]


def _desc_lines(desc: Any) -> List[str]:
    if not desc:
        return []
    d = _trim_newlines(_to_lf(str(desc)))
    if d.strip() == "":
        return []
    return ["--" if line.strip() == "" else f"-- {line}" for line in d.split("\n")]


def sort_dbms_objects(objects: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """출력 대상만 남겨 정렬한다.

    - 원문이 null·빈 문자열·공백뿐이거나 알 수 없는 유형이면 CREATE·DROP 양쪽에서 제외.
    - objectType 은 trim + 대문자 정규화.
    - 정렬: 유형 순서 → displayOrder → physicalName(코드 포인트 비교).
    """
    picked: List[Dict[str, Any]] = []
    for o in objects or []:
        contents = o.get("objectContents")
        if contents is None or not _NON_SPACE.search(str(contents)):
            continue
        t = _normalize_type(o.get("objectType"))
        if t is None:
            continue
        picked.append({**o, "objectType": t})
    picked.sort(
        key=lambda o: (
            DBMS_OBJECT_TYPE_ORDER.index(o["objectType"]),
            o.get("displayOrder") or 0,
            o.get("physicalName") or "",
        )
    )
    return picked


def _wrap_mysql(obj_type: str, body: str) -> str:
    """MySQL 래핑. body 는 LF 정규화·trim 된 원문."""
    if _HAS_DELIMITER.search(body):
        return body  # 이미 DELIMITER 를 쓰는 원문은 그대로 (이중 래핑·`;` 보정 없음)
    if obj_type == "VIEW":
        return body if body.endswith(";") else f"{body};"
    # `$$` 판정은 꼬리 제거 전 원문 기준
    delimiter = "//" if "$$" in body else "$$"
    return "\n".join([f"DELIMITER {delimiter}", _strip_trailing_semicolons(body), delimiter, "DELIMITER ;"])


def render_mysql_dbms_objects(objects: List[Dict[str, Any]]) -> str:
    """오브젝트 구역(MySQL). 대상이 없으면 빈 문자열, 있으면 개행 1개로 끝난다."""
    sorted_objs = sort_dbms_objects(objects)
    out: List[str] = []
    for obj_type in DBMS_OBJECT_TYPE_ORDER:
        items = [o for o in sorted_objs if o["objectType"] == obj_type]
        if not items:
            continue
        if out:
            out.append("")
        out.append(SECTION_MARKER[obj_type])
        for o in items:
            out.append("")
            out.append(f"-- {obj_type}: {o.get('physicalName')}")
            out.extend(_desc_lines(o.get("objectDesc")))
            out.append(_wrap_mysql(obj_type, _to_lf(str(o.get("objectContents") or "")).strip()))
    return "\n".join(out) + "\n" if out else ""


def render_mysql_dbms_object_drops(objects: List[Dict[str, Any]]) -> str:
    """오브젝트 DROP 구역(MySQL) — 오브젝트 구역 출력 순서의 완전 역순. 대상이 없으면 빈 문자열.

    스킬 CLI 에는 아직 `--include-drop` 이 없다. 옵션을 추가할 때 기존 테이블 DROP 블록 **앞**에 이 구역을 둔다.
    """
    sorted_objs = sort_dbms_objects(objects)
    if not sorted_objs:
        return ""
    lines = [DROP_SECTION_MARKER]
    lines.extend(f"DROP {o['objectType']} IF EXISTS {o.get('physicalName')};" for o in reversed(sorted_objs))
    return "\n".join(lines) + "\n"
