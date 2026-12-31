"""AI API를 한 번 호출하고 상태 코드와 응답 본문 원문을 출력합니다.

API 키는 환경변수 AI_API_KEY에서만 읽습니다. Python 3.10 이상, 표준 라이브러리만 사용합니다.
"""

import json
import os
import sys
import urllib.error
import urllib.request

API_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
MODEL = os.environ.get("AI_MODEL", "gemini-helium")
PROMPT = "한 문장으로 자기소개를 써 주세요"
TIMEOUT_SECONDS = 60

HINTS = {
    400: "요청 형식 또는 키를 확인하세요. 이 서비스는 잘못된 키에도 400을 돌려줍니다.",
    401: "API 키가 올바른지 확인하세요.",
    403: "키의 권한과 프로젝트 상태를 확인하세요. 키 헤더가 빠져도 403이 옵니다.",
    404: "모델 이름과 주소를 확인하세요.",
    429: "호출 한도를 넘었습니다. 잠시 기다린 뒤 다시 호출하세요.",
}


def read_key() -> str:
    key = os.environ.get("AI_API_KEY", "").strip()
    if not key:
        raise ValueError("환경변수 AI_API_KEY가 없습니다. export 했는지 확인하세요.")
    if not key.isascii() or not key.isprintable() or " " in key:
        raise ValueError("AI_API_KEY에 공백이나 한글이 섞여 있습니다. 키만 다시 입력하세요.")
    return key


def build_request(key: str) -> urllib.request.Request:
    # store=False: 대화를 이어 갈 일이 없으므로 서비스에 요청을 보관하지 않게 합니다.
    body = {"model": MODEL, "input": PROMPT, "store": False}
    return urllib.request.Request(
        API_URL,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "User-Agent": "codyssey-3-1/1.0",
            "x-goog-api-key": key,
        },
        method="POST",
    )


def send(request: urllib.request.Request) -> tuple[int, str, str]:
    """상태 코드, 상태 문구, 본문을 돌려줍니다. 4xx와 5xx도 본문까지 읽습니다."""
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return response.status, response.reason, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        with error:
            return error.code, error.reason, error.read().decode("utf-8", "replace")


def summarize(body: str) -> list[str]:
    """본문에 모델 이름, 사용량, 답변 글이 있으면 골라냅니다."""
    try:
        data = json.loads(body)
    except json.JSONDecodeError:
        return ["본문이 JSON이 아닙니다."]
    if not isinstance(data, dict):
        return []
    usage = data.get("usage") or {}
    lines = [
        f"모델: {data.get('model', '없음')}",
        f"토큰: 입력 {usage.get('total_input_tokens', '없음')}, "
        f"출력 {usage.get('total_output_tokens', '없음')}, 합계 {usage.get('total_tokens', '없음')}",
    ]
    for step in data.get("steps") or []:
        if step.get("type") == "model_output":
            lines += [f"답변: {part['text']}" for part in step.get("content") or [] if part.get("text")]
    return lines


def main() -> int:
    try:
        key = read_key()
    except ValueError as error:
        print(f"[오류] {error}", file=sys.stderr)
        return 2

    request = build_request(key)
    print(f"[요청] POST {API_URL}")
    print(request.data.decode("utf-8"), flush=True)
    try:
        status, reason, body = send(request)
    except (TimeoutError, urllib.error.URLError) as error:
        print(f"[오류] 응답을 받지 못했습니다: {getattr(error, 'reason', error)}", file=sys.stderr)
        return 1

    print(f"[상태 코드] {status} {reason}")
    print("[응답 본문]")
    print(body.replace(key, "<AI_API_KEY>").rstrip(), flush=True)
    if status != 200:
        print(f"[힌트] {HINTS.get(status, '응답 본문의 message를 먼저 읽으세요.')}", file=sys.stderr)
        return 1
    print("[읽은 값]")
    print("\n".join(summarize(body)).replace(key, "<AI_API_KEY>"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
