# 클라우드 인스턴스와 AI API 실행 기록

명령과 출력 원문을 순서대로 적는 문서입니다. 실행 방법은 [README 4장](../README.md#4-실습-순서)에 있습니다.

- `⏳`가 있는 칸은 **아직 실습하지 않은 자리**입니다. 직접 실행해 나온 출력으로 바꿉니다. 예시 값을 넣지 않습니다.
- 내 PC의 공인 IP는 `<MY_IP>`로 가립니다. `aws-lab.sh`의 로그에는 이미 가려져 있고, SSH 접속 안내의 `Last login ... from` 줄은 직접 가립니다.
- API 키, 비밀번호, 키 파일 내용은 적지 않습니다.
- AWS CLI가 표시하는 `+00:00` 시각은 UTC입니다. 한국 시각은 9시간을 더합니다.

| 항목 | 값 |
|---|---|
| 실습 날짜 | ⏳ |
| 리전 | 아시아 태평양(서울) `ap-northeast-2` |
| IAM 사용자 | `practice-user` |
| 요금 플랜 | ⏳ 무료 / 유료 (유료라면 예산 알림 금액) |
| 루트 사용자 MFA | ⏳ 설정 확인 |
| AI 서비스와 모델 | Google Gemini API, `gemini-helium` |

## 1. IAM 사용자 접속

### 1.1 콘솔 화면

오른쪽 위 계정 메뉴와 리전 선택기의 글자를 옮겨 적습니다.

```text
⏳
```

### 1.2 계정 번호와 사용자 ARN

CloudShell에서 실행합니다. ARN 끝이 `user/practice-user`이면 루트가 아닌 실습용 사용자입니다.

```text
$ bash scripts/aws-lab.sh identity
⏳
```

## 2. 인스턴스 생성과 SSH 접속

### 2.1 키페어

| 항목 | 값 |
|---|---|
| 이름 | `codyssey-3-1-key` |
| 식별자 | ⏳ `key-` |
| 생성 시각 | ⏳ |
| 보관 위치 | 내 PC의 WSL `~/.ssh/codyssey-3-1-key.pem` (저장소에는 넣지 않음) |

### 2.2 자원 생성

보안 그룹의 SSH 22/tcp 허용 출처가 `<MY_IP>/32` 하나인지, 인스턴스 유형이 `t3.micro`인지 확인합니다.

```text
$ bash scripts/aws-lab.sh create <MY_IP>
⏳
```

| 항목 | 값 |
|---|---|
| 인스턴스 ID | ⏳ `i-` |
| 생성 시각 (`LaunchTime`) | ⏳ |
| EBS 볼륨 ID | ⏳ `vol-` |
| 보안 그룹 ID | ⏳ `sg-` |
| 공인 IPv4 주소 | ⏳ 처음 켰을 때의 값 |

### 2.3 키 파일 권한과 접속

앞의 두 명령은 내 PC에서, `where`는 인스턴스 안에서 실행합니다. 권한은 `-r--------`이어야 합니다.

```text
$ ls -l ~/.ssh/codyssey-3-1-key.pem
⏳
$ ssh -i ~/.ssh/codyssey-3-1-key.pem ubuntu@<공인 IPv4 주소>
⏳
$ bash scripts/server-lab.sh where
⏳
```

`where`의 마지막 줄은 서버가 자기 자신에게 물어 얻은 인스턴스 ID입니다. 2.2의 ID와 같은지 비교합니다.

## 3. 웹 서버 응답

설치 전 실패, 설치, 응답 확인을 한 번에 기록합니다. `HTTP/1.1 200 OK`와 `Server` 줄이 들어가야 합니다.

```text
$ bash scripts/server-lab.sh web
⏳
```

## 4. AI API 호출

### 4.1 환경변수 설정

키 값은 화면과 셸 기록에 남지 않게 입력합니다. 아래의 `1`은 이름이 `AI_API_KEY`인 환경변수가 한 개 있다는 뜻입니다.

```text
$ read -rsp 'AI_API_KEY: ' AI_API_KEY && export AI_API_KEY && echo
AI_API_KEY: (입력한 값은 표시되지 않음)
$ printenv | grep -c '^AI_API_KEY='
⏳
```

### 4.2 요청과 응답 원문

```text
$ python3 scripts/call_once.py
⏳
```

### 4.3 키 흔적 확인과 제거

`history -a`로 현재 셸의 기록을 파일에 쓴 다음 검사해야 방금 입력한 명령까지 확인할 수 있습니다.

```text
$ history -a
$ bash scripts/server-lab.sh key-traces
⏳
$ unset AI_API_KEY
$ printenv | grep -c '^AI_API_KEY='
⏳
```

## 5. 보너스: 껐다가 다시 켜기

**5장은 정리하기 전에 실행합니다.** 끄기 전에 `mark`로 비교용 흔적을 남기고 `state`를 한 번, 다시 켠 뒤 새 주소로 접속해 `state`를 한 번 더 실행합니다.

```text
$ bash scripts/server-lab.sh mark
⏳
$ bash scripts/server-lab.sh state
⏳ (끄기 전)
```

```text
$ bash scripts/aws-lab.sh restart
⏳
```

```text
$ bash scripts/server-lab.sh state
⏳ (다시 켠 뒤)
```

### 남은 것과 사라진 것

| 확인한 것 | 끄기 전 | 다시 켠 뒤 | 결과 |
|---|---|---|---|
| 인스턴스 ID | ⏳ | ⏳ | ⏳ |
| EBS 볼륨 ID와 생성 시각 | ⏳ | ⏳ | ⏳ |
| 디스크의 파일 `~/on-disk.txt` | ⏳ | ⏳ | ⏳ |
| 메모리의 파일 `/dev/shm/in-memory.txt` | ⏳ | ⏳ | ⏳ |
| 직접 띄운 프로세스 `sleep` | ⏳ | ⏳ | ⏳ |
| 셸에서 export한 `AI_API_KEY` | ⏳ | ⏳ | ⏳ |
| Nginx와 HTTP 응답 | ⏳ | ⏳ | ⏳ |
| 사설 IPv4 주소 | ⏳ | ⏳ | ⏳ |
| 공인 IPv4 주소 | 2.2에 기록 | [체크리스트](cleanup-checklist.md)에 기록 | ⏳ |
| `LaunchTime` | ⏳ | ⏳ | ⏳ |

### 서버를 오래 켜 둘 때 먼저 확인할 것

⏳ 위 표를 보고 직접 정리합니다. 디스크에 있어야 할 데이터가 메모리에만 있지 않은지, 재부팅 뒤 자동으로 시작되지 않는 프로그램이 있는지, 바뀐 주소를 어디에서 쓰고 있는지, 꺼 두어도 계속 나가는 비용이 무엇인지부터 살펴봅니다.
