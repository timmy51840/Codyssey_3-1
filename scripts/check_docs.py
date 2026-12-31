"""제출 문서에서 비밀값, 가리지 않은 내 IP, 식별자 불일치, 빈칸을 찾습니다.

python3 scripts/check_docs.py          비밀값과 불일치만 실패로 처리
python3 scripts/check_docs.py --final  빈칸이 남아 있어도 실패로 처리 (제출 직전)
"""

import ipaddress
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUN_LOG = "docs/run-log.md"
CHECKLIST = "docs/cleanup-checklist.md"
DOCS = (RUN_LOG, CHECKLIST, "docs/troubleshooting.md")
BLANK = re.compile(r"(?<!`)⏳")  # 안내 문장의 `⏳`는 세지 않습니다

SECRETS = {
    "개인키": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "AWS 액세스 키": re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    "Google API 키": re.compile(r"\bAIza[\w-]{35}|\bAQ\.[\w-]{20,}"),
    "GitHub 토큰": re.compile(r"\b(?:gh[pousr]_\w{30,}|github_pat_\w{30,})"),
}
RESOURCE_ID = re.compile(r"\b(?:i|vol|sg|key)-[0-9a-f]{17}\b")
# 내 IP가 찍히는 자리: 보안 그룹의 허용 출처(/32)와 SSH 접속 안내(Last login ... from)
MY_IP = re.compile(r"\b(\d{1,3}(?:\.\d{1,3}){3})/32\b|\bfrom (\d{1,3}(?:\.\d{1,3}){3})\b")


def is_public(address: str) -> bool:
    try:
        return ipaddress.ip_address(address).is_global
    except ValueError:
        return False


def find_leaks(name: str, text: str, key: str = "") -> list[str]:
    problems = []
    for number, line in enumerate(text.splitlines(), 1):
        for label, pattern in SECRETS.items():
            if pattern.search(line):
                problems.append(f"{name}:{number} {label}처럼 보이는 값")
        if key and key in line:
            problems.append(f"{name}:{number} 현재 AI_API_KEY 값")
        if any(is_public(a or b) for a, b in MY_IP.findall(line)):
            problems.append(f"{name}:{number} 가리지 않은 내 공인 IP")
    return problems


def compare_ids(run_log: str, checklist: str) -> list[str]:
    """체크리스트의 식별자는 모두 실행 기록에도 있어야 합니다."""
    missing = sorted(set(RESOURCE_ID.findall(checklist)) - set(RESOURCE_ID.findall(run_log)))
    return [f"{CHECKLIST}의 {item} 이(가) {RUN_LOG}에 없음" for item in missing]


def tracked_files() -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT, capture_output=True, check=True,
    )
    return [name for name in result.stdout.decode("utf-8").split("\0") if name and (ROOT / name).is_file()]


def main() -> int:
    final = "--final" in sys.argv[1:]
    names = tracked_files()
    problems = [f"{name} 파일이 없음" for name in DOCS if name not in names]
    problems += [f"{name} 키 파일이 저장소에 있음" for name in names if name.endswith((".pem", ".ppk", ".env"))]
    texts = {name: (ROOT / name).read_text("utf-8", "replace") for name in names}

    key = os.environ.get("AI_API_KEY", "").strip()
    for name, text in texts.items():
        if not name.startswith("tests/"):
            problems += find_leaks(name, text, key)
    problems += compare_ids(texts.get(RUN_LOG, ""), texts.get(CHECKLIST, ""))

    blanks = {name: count for name in DOCS if (count := len(BLANK.findall(texts.get(name, ""))))}
    for name, count in blanks.items():
        print(f"[빈칸] {name} {count}곳")
    if final and blanks:
        problems.append("실습 결과를 적지 않은 곳이 남아 있음")
    for problem in problems:
        print(f"[문제] {problem}")
    print(f"검사한 파일 {len(names)}개, 문제 {len(problems)}건, 빈칸 {sum(blanks.values())}곳")
    return 1 if problems else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
