"""
DB 오브젝트 DDL 구역 — 공용 골든 fixture 검증 (MySQL 만).

실행 (스킬 디렉토리에서):
    python3 -m unittest discover -s tests -v

fixture 는 WorkN `docs/plan/erd/specs/fixtures/dbms-objects-ddl/` 의 복사본이다.
원본이 바뀌면 디렉토리째 다시 복사한다. 비교 규칙은 fixture README "비교 범위" 참조.
"""

import json
import sys
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR))

from ddl_objects import render_mysql_dbms_object_drops, render_mysql_dbms_objects  # noqa: E402

FIXTURE_DIR = Path(__file__).resolve().parent / "fixtures" / "dbms-objects-ddl"


def _normalize(s: str) -> str:
    s = s.replace("\r\n", "\n").rstrip()
    return s + "\n" if s else ""


class GoldenFixtureTest(unittest.TestCase):
    def test_fixture_dir_exists(self):
        self.assertTrue(FIXTURE_DIR.is_dir(), f"fixture 디렉토리 없음: {FIXTURE_DIR}")
        self.assertTrue(list(FIXTURE_DIR.glob("*.mysql.sql")), "mysql fixture 가 없음")

    def test_mysql_fixtures(self):
        for expected_path in sorted(FIXTURE_DIR.glob("*.mysql.sql")):
            case = expected_path.name[: -len(".mysql.sql")]
            spec = json.loads((FIXTURE_DIR / f"{case}.input.json").read_text(encoding="utf-8"))
            with self.subTest(case=case):
                objects = spec.get("objects") or []
                # 기대 파일 = [DROP 구역] + 빈 줄 1개 + [오브젝트 구역] (없는 구역은 빈 줄째 생략)
                sections = [render_mysql_dbms_objects(objects)]
                if spec.get("includeDrop"):
                    sections.insert(0, render_mysql_dbms_object_drops(objects))
                actual = "\n\n".join(s.rstrip("\n") for s in sections if s)
                expected = expected_path.read_text(encoding="utf-8")
                self.assertEqual(_normalize(actual), _normalize(expected))

    def test_no_objects_is_empty(self):
        self.assertEqual(render_mysql_dbms_objects([]), "")

    def test_trailing_strip_is_linear(self):
        # 꼬리 `;`·공백 제거가 정규식 역추적 없이 끝나는지 (200,000자 한도 근처)
        body = "CREATE PROCEDURE p() BEGIN SELECT 1; END" + "; " * 99_000
        out = render_mysql_dbms_objects([{"objectType": "PROCEDURE", "physicalName": "p", "objectContents": body}])
        self.assertIn("\nCREATE PROCEDURE p() BEGIN SELECT 1; END\n$$\n", out)


if __name__ == "__main__":
    unittest.main()
