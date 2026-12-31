# 오류 및 조치 기록

오류 메시지 원문과 조치를 짝으로 적습니다. **어디에서 실행했는지**에 따라 두 부분으로 나눴습니다.

## 1. AWS 실습 중 만난 오류

⏳ 아직 실습하지 않았습니다. 오류가 나면 아래 형식을 복사해 채웁니다.

```text
### 1-1. (무엇을 하다가 멈췄는지)
- 실행한 곳과 명령:
- 오류 메시지 원문:
- 원인을 좁힌 과정: (메시지의 어느 부분을 보고 무엇을 확인했는지)
- 조치와 다시 실행한 결과:
```

## 2. AWS에 가기 전 내 PC에서 재현한 오류

실습에서 만나기 쉬운 오류를 2026년 12월 31일 내 PC의 WSL(Ubuntu 26.04)에서 일부러 일으켜 메시지를 미리 확인했습니다. 인스턴스에서 나온 기록이 아닙니다.

### 2-1. 키 파일 권한이 너무 넓음

- **상황** — Windows 드라이브에 둔 키 파일을 WSL에서 읽었습니다. 시험용으로 만든 키이며 확인한 뒤 삭제했습니다.

```text
$ ls -l /mnt/c/Users/Public/codyssey-3-1-permission-test/test-key.pem
-rwxrwxrwx 1 timmy timmy 387 Dec 31 14:09 /mnt/c/Users/Public/codyssey-3-1-permission-test/test-key.pem
$ ssh-keygen -y -f /mnt/c/Users/Public/codyssey-3-1-permission-test/test-key.pem
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
@         WARNING: UNPROTECTED PRIVATE KEY FILE!          @
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
Permissions 0777 for '/mnt/c/Users/Public/codyssey-3-1-permission-test/test-key.pem' are too open.
It is required that your private key files are NOT accessible by others.
This private key will be ignored.
Load key "/mnt/c/Users/Public/codyssey-3-1-permission-test/test-key.pem": bad permissions
```

- **원인** — `Permissions 0777`이 단서입니다. 다른 사용자도 읽을 수 있는 키라서 프로그램이 사용을 거부했습니다. 그 자리에서 `chmod 400`을 해도 `-r-xr-xr-x`로 표시됐습니다. WSL의 기본 설정에서는 Windows 드라이브에 리눅스 권한이 저장되지 않기 때문입니다.
- **조치** — 키를 리눅스 홈으로 복사한 뒤 권한을 바꾸자 정상적으로 읽혔습니다.

```text
$ ls -l ~/codyssey-test-key.pem
-r-------- 1 timmy timmy 387 Dec 31 14:09 /home/timmy/codyssey-test-key.pem
```

### 2-2. 환경변수 없이 AI API를 호출함

```text
$ python3 scripts/call_once.py
[오류] 환경변수 AI_API_KEY가 없습니다. export 했는지 확인하세요.
```

- **원인** — 요청을 보내기 전에 프로그램이 멈췄습니다. `AI_API_KEY=값`만 입력하면 현재 셸의 변수일 뿐, 새로 실행한 Python에는 전달되지 않습니다.
- **조치** — `export AI_API_KEY`까지 실행하고 `printenv | grep -c '^AI_API_KEY='`가 `1`인지 확인합니다.

### 2-3. 잘못된 API 키

존재하지 않는 키로 실제 Gemini API를 호출한 응답입니다.

```text
$ python3 scripts/call_once.py
[요청] POST https://generativelanguage.googleapis.com/v1beta/interactions
{"model": "gemini-helium", "input": "한 문장으로 자기소개를 써 주세요", "store": false}
[상태 코드] 400 Bad Request
[응답 본문]
[{
  "error": {
    "code": 400,
    "message": "API key not valid. Please pass a valid API key.",
    "status": "INVALID_ARGUMENT",
    "details": [
      {
        "@type": "type.googleapis.com/google.rpc.ErrorInfo",
        "reason": "API_KEY_INVALID",
        "domain": "googleapis.com",
        "metadata": {
          "service": "generativelanguage.googleapis.com"
        }
      },
      {
        "@type": "type.googleapis.com/google.rpc.LocalizedMessage",
        "locale": "en-US",
        "message": "API key not valid. Please pass a valid API key."
      }
    ]
  }
}
]
[힌트] 요청 형식 또는 키를 확인하세요. 이 서비스는 잘못된 키에도 400을 돌려줍니다.
```

- **원인** — 미션 안내에는 키 문제가 401로 나와 있지만 이 서비스는 400을 돌려줬습니다. 숫자만 보면 요청 형식이 틀렸다고 생각하기 쉽습니다. 본문의 `reason`이 `API_KEY_INVALID`라서 키 문제로 좁힐 수 있습니다.
- **조치** — AI Studio에서 키를 다시 복사해 입력합니다. 상태 코드와 본문을 함께 읽습니다.

### 2-4. 웹 서버가 없는 상태에서 접속함

```text
$ curl -sS -I http://localhost
curl: (7) Failed to connect to localhost port 80 after 0 ms: Could not connect to server
```

- **원인** — HTTP 상태 코드가 없습니다. 요청이 웹 서버까지 가지 못했고, 80번 포트에서 듣는 프로그램이 없다는 뜻입니다. 페이지가 없을 때의 `404`나 접근이 막혔을 때의 `403`과 구분됩니다.
- **조치** — `systemctl is-active nginx`로 실행 상태를 보고, 설치하거나 `sudo systemctl start nginx`로 시작합니다.
