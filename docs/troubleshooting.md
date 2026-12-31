# 오류 및 조치 기록

오류 메시지 원문과 해결 조치를 짝으로 기록했습니다. 실제 AWS 실습 중 만난 사례와 사전 재현 사례로 나눴습니다.

## 1. AWS 실습 중 만난 오류

### 1-1. 초기 CLI 자격 증명이 루트 사용자로 확인됨

- **실행한 곳과 명령** — WSL에서 AWS CLI 연동 직후 `aws sts get-caller-identity` 실행

```text
$ aws sts get-caller-identity
{
    "UserId": "092463576496",
    "Account": "092463576496",
    "Arn": "arn:aws:iam::092463576496:root"
}
```

- **원인** — ARN 끝이 `:root`로 표시됐습니다. 루트 계정에서 발급한 액세스 키가 기본 프로파일에 들어 있었기 때문이며, 미션 제약 사항과 `aws-lab.sh`의 `refuse_root` 검사상 루트 사용자는 실습 자원을 만들 수 없습니다.
- **조치와 결과** — `practice-user`(연결 정책: `AmazonEC2FullAccess`, `AWSCloudShellFullAccess`, `AWSCloudTrail_ReadOnlyAccess`) 전용 액세스 키로 기본 프로파일을 전환하고 다시 확인했습니다.

```text
$ aws sts get-caller-identity
{
    "UserId": "AIDARLB2CGWYJGSZ3CWIA",
    "Account": "092463576496",
    "Arn": "arn:aws:iam::092463576496:user/practice-user"
}
```

### 1-2. EC2 첫 접속 직후 저장소 폴더가 없다는 오류

- **실행한 곳과 명령** — 인스턴스 부팅 직후 SSH 원격 명령으로 `cd ~/Codyssey_3-1` 실행

```text
bash: line 3: cd: /home/ubuntu/Codyssey_3-1: No such file or directory
```

- **원인** — 직전 배치 명령에서 `ssh`가 표준 입력을 먼저 소모해 `git clone` 단계가 건너뛰어졌고, 저장소가 없는 상태에서 `cd ~/Codyssey_3-1`이 실행됐습니다.
- **조치와 결과** — `ssh -n`으로 입력 스트림을 분리하고 `git clone https://github.com/timmy51840/Codyssey_3-1.git ~/Codyssey_3-1`을 먼저 완료한 뒤 `server-lab.sh where`와 `web`을 실행해 정상 동작을 확인했습니다.

### 1-3. 자원 종료 직후 CloudTrail 이벤트가 바로 조회되지 않음

- **실행한 곳과 명령** — `aws-lab.sh cleanup` 직후 `aws cloudtrail lookup-events` 실행
- **상황** — 인스턴스 종료 직후 처음 3회(30초 간격) 조회에서는 `TerminateInstances` 이벤트가 아직 색인되지 않아 두 이벤트가 모두 나오지 않았습니다.
- **원인** — CloudTrail 이벤트 기록은 실제 API 호출 이후 색인 반영까지 몇 분의 지연이 발생합니다.
- **조치와 결과** — 약 2분 뒤(4회차 조회, 15:04:27 KST) 다시 `bash scripts/aws-lab.sh events`를 실행하자 `RunInstances`(14:56:43 KST)와 `TerminateInstances`(15:02:09 KST) 두 이벤트가 모두 `practice-user`와 `i-0dad1214d591ab950`으로 조회됐습니다.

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
- **조치** — 키를 리눅스 홈(`~/.ssh/`)으로 옮긴 뒤 `chmod 400`을 적용하자 `-r--------`로 정상 인식됐습니다.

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
- **조치** — AI Studio에서 발급한 올바른 키를 입력해 `200 OK` 응답을 확인했습니다. 상태 코드와 본문을 함께 읽습니다.

### 2-4. 웹 서버가 없는 상태에서 접속함

```text
$ curl -sS -I http://localhost
curl: (7) Failed to connect to localhost port 80 after 0 ms: Could not connect to server
```

- **원인** — HTTP 상태 코드가 없습니다. 요청이 웹 서버까지 가지 못했고, 80번 포트에서 듣는 프로그램이 없다는 뜻입니다. 페이지가 없을 때의 `404`나 접근이 막혔을 때의 `403`과 구분됩니다. (실제 EC2 인스턴스에서도 Nginx 설치 전 같은 `curl: (7)` 오류를 확인했습니다.)
- **조치** — `sudo apt-get install -y nginx`로 설치하고 `sudo systemctl enable --now nginx`로 시작한 뒤 `HTTP/1.1 200 OK`를 확인했습니다.
