# 클라우드에 내 작업 공간 만들고 AI 붙여 보기 — Codyssey_3-1

[![Lab tools](https://github.com/timmy51840/Codyssey_3-1/actions/workflows/test.yml/badge.svg)](https://github.com/timmy51840/Codyssey_3-1/actions/workflows/test.yml)

Codyssey AI/SW 기초 「클라우드와 AI API」 미션 저장소입니다. AWS 서울 리전에 시험용 서버 한 대를 만들어 웹 서버 응답과 AI API 호출을 확인하고, 만든 자원을 모두 지운 뒤 남은 것이 없는지 조회합니다.

[실행 기록](docs/run-log.md) · [자원 정리 체크리스트](docs/cleanup-checklist.md) · [오류 및 조치 기록](docs/troubleshooting.md)

> **현재 상태: 실습 및 자원 정리 완료 (2026-12-31, AWS 서울 리전 `ap-northeast-2`).** 실습용 IAM 사용자(`practice-user`)로 EC2 생성·SSH 접속·Nginx `200 OK`·Gemini API `200 OK`·보너스(껐다 켜기) 비교·자원 삭제 후 재조회·CloudTrail 이벤트 확인까지 모두 완료하고 실제 출력 원문을 문서 3곳에 반영했습니다.

**서버를 끄면 요금도 멈출까요?** 절반만 맞습니다. 인스턴스와 공인 IPv4 주소의 요금은 멈추지만 디스크 요금은 계속 나갑니다. 이 실습의 서버를 30일 동안 켜 두면 약 13.69달러, 꺼 두기만 하면 약 0.73달러, 삭제하면 0달러입니다. 그래서 이 미션은 서버를 만드는 일만큼 지우고 확인하는 일을 중요하게 다룹니다.

## 목차

1. [실행 환경과 전체 흐름](#1-실행-환경과-전체-흐름)
2. [수행 항목 체크리스트](#2-수행-항목-체크리스트)
3. [저장소 구조](#3-저장소-구조)
4. [실습 순서](#4-실습-순서)
   - [준비](#41-준비) · [IAM 사용자](#42-iam-사용자로-접속) · [키페어](#43-키페어-만들기) · [인스턴스 생성](#44-인스턴스-만들기) · [SSH 접속](#45-ssh로-접속하기)
   - [웹 서버](#46-웹-서버-응답-확인) · [AI API](#47-ai-api-호출) · [보너스](#48-보너스-껐다가-다시-켜기) · [정리](#49-정리하고-다시-조회하기) · [기록 옮기기](#410-기록-옮기고-점검하기)
5. [개념 정리 (과제 목표)](#5-개념-정리-과제-목표)
   - [5.1 IAM과 리전](#51-루트-대신-iam-사용자) · [5.2 키페어와 보안 그룹](#52-키페어와-보안-그룹) · [5.3 웹 서버 응답](#53-인스턴스-안의-웹-서버)
   - [5.4 API 키](#54-ai-api와-환경변수) · [5.5 비용과 정리](#55-비용과-정리) · [5.6 오류 읽기](#56-오류-메시지로-원인-좁히기)
6. [자주 만나는 오류](#6-자주-만나는-오류)
7. [보안·개인정보 처리](#7-보안개인정보-처리)
8. [검증 결과](#8-검증-결과)
9. [직접 설명해 보기](#9-직접-설명해-보기)

## 1. 실행 환경과 전체 흐름

| 구분 | 사용하는 것 |
|---|---|
| 클라우드 | AWS 서울 리전 `ap-northeast-2` (무료 플랜, IAM 사용자 `practice-user`) |
| 서버 | EC2 `t3.micro` 1대(`CpuCredits=standard`), Ubuntu 24.04.5 LTS, gp3 디스크 8GiB |
| 웹 서버 | Nginx 1.24.0 |
| AI API | Google Gemini API, 무료 등급 `gemini-helium` |
| 언어 | Python 3.12.3 (인스턴스 내부, 표준 라이브러리만 사용) |
| 내 PC | Windows 11의 WSL 터미널 |

명령을 실행하는 장소가 세 곳입니다. 지금 어디에 있는지 헷갈리면 `hostname`을 먼저 확인합니다.

```text
내 PC (WSL)                     AWS CloudShell (브라우저)
  키 파일 보관                      IAM 사용자의 권한으로 실행
  ssh로 서버에 접속                 aws-lab.sh: 자원 생성, 조회, 삭제
        │                                   │
        │ SSH 22번 포트                     │ AWS API
        │ 내 IP에서만 허용                  │
        ▼                                   ▼
  ┌───────────────── EC2 인스턴스 (서울 리전) ─────────────────┐
  │  server-lab.sh: Nginx 설치 → http://localhost → 200        │
  │  call_once.py:  환경변수의 키 → Gemini API → 응답 원문     │
  └────────────────────────────────────────────────────────────┘
```

## 2. 수행 항목 체크리스트

| 요구 사항 | 수행 내용 | 기록한 곳 | 상태 |
|---|---|---|---|
| 1. IAM 사용자 접근 | 루트 MFA 설정, `practice-user` 정책 3개 연결, `get-caller-identity` 확인 | [run-log 1장](docs/run-log.md#1-iam-사용자-접속) | 완료 |
| 2. 인스턴스 생성과 키 접속 | `t3.micro`(`i-0dad1214d591ab950`), `codyssey-3-1-key` (`chmod 400`), SSH 22/tcp 내 IP 제한·접속 | [run-log 2장](docs/run-log.md#2-인스턴스-생성과-ssh-접속) | 완료 |
| 3. 인스턴스 내부 응답 | Nginx 1.24.0 설치, 페이지 배치, `HTTP/1.1 200 OK` 확인 | [run-log 3장](docs/run-log.md#3-웹-서버-응답) | 완료 |
| 4. AI API 호출과 키 관리 | `AI_API_KEY` 환경변수 설정, `gemini-helium` `200 OK` 응답 원문, 키 흔적 0개·`unset` | [run-log 4장](docs/run-log.md#4-ai-api-호출) | 완료 |
| 5. 자원 정리와 비용 | EC2 종료·키페어/보안그룹/로컬 키 삭제, 재조회 0건, CloudTrail 2건, 비용 조사 | [체크리스트](docs/cleanup-checklist.md) | 완료 |
| 오류와 조치 | 실제 AWS 실습 오류 3건 + 사전 재현 오류 4건 | [troubleshooting](docs/troubleshooting.md) | 완료 |
| 보너스. 껐다가 다시 켜기 | 중지→재시작 전후 비교표(`15.164.217.149` → `13.125.216.39`) 및 장기 운영 점검 기준 | [run-log 5장](docs/run-log.md#5-보너스-껐다가-다시-켜기) | 완료 |

## 3. 저장소 구조

```text
Codyssey_3-1/
├── docs/
│   ├── run-log.md             IAM 접속부터 AI API 호출까지 실행 기록
│   ├── cleanup-checklist.md   자원 식별자, 비용, 삭제 후 조회, CloudTrail
│   └── troubleshooting.md     오류 메시지 원문과 조치
├── scripts/
│   ├── aws-lab.sh             CloudShell에서 자원 생성, 조회, 삭제
│   ├── server-lab.sh          인스턴스 안에서 웹 서버 설치와 상태 확인
│   ├── call_once.py           AI API 1회 호출
│   └── check_docs.py          제출 전 비밀값, 식별자, 빈칸 검사
├── web/index.html             Nginx가 보낼 페이지
├── tests/                     단위 테스트와 모의 AWS 검사
├── .github/workflows/         자동 검사 설정
└── README.md
```

두 셸 스크립트는 실행할 명령을 `$` 뒤에 먼저 보여 준 다음 실행합니다. 스크립트가 무엇을 하는지 화면에서 바로 읽고, 필요하면 그 줄만 복사해 다시 실행할 수 있습니다.

## 4. 실습 순서

### 4.1 준비

- [ ] 루트 사용자에 MFA를 설정합니다. 계정 메뉴 → **보안 자격 증명** → **MFA 디바이스 할당**
- [ ] **결제 및 비용 관리**에서 무료 플랜인지 유료 플랜인지 확인합니다. 유료 플랜이면 **예산**에서 알림을 만듭니다.
- [ ] [Google AI Studio](https://aistudio.google.com/api-keys)에서 API 키를 만듭니다. 결제 수단은 등록하지 않아도 됩니다.
- [ ] 무료 등급에서 입력한 내용은 [제품 개선에 사용될 수 있습니다](https://ai.google.dev/gemini-api/docs/pricing). 개인정보나 비밀을 질문에 넣지 않습니다.

### 4.2 IAM 사용자로 접속

루트 사용자로 하는 일은 이 단계까지입니다.

1. **IAM → 사용자 → 사용자 생성**에서 `practice-user`를 만들고 콘솔 접근을 허용합니다.
2. **직접 정책 연결**에서 세 정책을 선택합니다.

   | 정책 | 필요한 이유 |
   |---|---|
   | `AmazonEC2FullAccess` | 인스턴스, 볼륨, 키페어, 보안 그룹의 생성과 삭제 |
   | `AWSCloudShellFullAccess` | 브라우저에서 AWS CLI 사용 |
   | `AWSCloudTrail_ReadOnlyAccess` | 생성과 종료 이벤트 조회 |

3. 로그아웃하고 `https://<계정 번호>.signin.aws.amazon.com/console`에서 `practice-user`로 로그인합니다.
4. 오른쪽 위에서 **아시아 태평양(서울)**을 선택하고 CloudShell을 엽니다.

```sh
git clone https://github.com/timmy51840/Codyssey_3-1.git
cd Codyssey_3-1
bash scripts/aws-lab.sh identity
```

ARN이 `user/practice-user`로 끝나면 다음으로 갑니다. 루트 사용자라면 스크립트가 멈춥니다.

### 4.3 키페어 만들기

콘솔의 **EC2 → 키 페어 → 키 페어 생성**에서 이름을 `codyssey-3-1-key`, 형식을 `.pem`으로 정합니다. 프라이빗 키는 이때 한 번만 내려받을 수 있습니다. CloudShell을 거치지 않고 내 PC에만 두려고 이 단계는 콘솔에서 합니다.

내 PC의 WSL에서 리눅스 홈으로 옮기고 나만 읽을 수 있게 바꿉니다. `<Windows 사용자>`는 자신의 폴더 이름입니다.

```sh
mkdir -p ~/.ssh && chmod 700 ~/.ssh
mv "/mnt/c/Users/<Windows 사용자>/Downloads/codyssey-3-1-key.pem" ~/.ssh/
chmod 400 ~/.ssh/codyssey-3-1-key.pem
ls -l ~/.ssh/codyssey-3-1-key.pem
```

### 4.4 인스턴스 만들기

내 PC에서 공인 IP를 확인하고, 나온 주소를 **CloudShell**의 `create` 뒤에 적습니다. CloudShell에서 확인한 IP는 AWS 쪽 주소라 사용할 수 없습니다.

```sh
curl https://checkip.amazonaws.com        # 내 PC
```

```sh
bash scripts/aws-lab.sh create <내 IP>    # CloudShell
```

보안 그룹을 만들어 내 IP에만 22번 포트를 열고, `t3.micro` 한 대를 실행한 다음 자원의 식별자와 생성 시각을 표로 보여 줍니다. **여기서부터 요금이 발생합니다.** 이미 실습 인스턴스가 있으면 두 번째 서버를 만들지 않습니다.

### 4.5 SSH로 접속하기

```sh
ssh -i ~/.ssh/codyssey-3-1-key.pem ubuntu@<공인 IPv4 주소>
```

처음 접속하면 서버의 지문을 보여 주고 계속할지 묻습니다. `yes`를 입력한 뒤 인스턴스 안에서 저장소를 받습니다.

```sh
git clone https://github.com/timmy51840/Codyssey_3-1.git
cd Codyssey_3-1
bash scripts/server-lab.sh where
```

### 4.6 웹 서버 응답 확인

```sh
bash scripts/server-lab.sh web
```

설치 전에는 연결에 실패하고, 설치 후에는 `HTTP/1.1 200 OK`가 나와야 합니다. 80번 포트는 보안 그룹에서 열지 않았으므로 내 PC의 브라우저에서는 열리지 않는 것이 정상입니다.

### 4.7 AI API 호출

```sh
read -rsp 'AI_API_KEY: ' AI_API_KEY && export AI_API_KEY && echo
printenv | grep -c '^AI_API_KEY='
python3 scripts/call_once.py
history -a
bash scripts/server-lab.sh key-traces
```

`printenv` 뒤에 `grep -c`를 붙여 키 값 대신 개수만 확인합니다. 보너스를 하지 않는다면 `unset AI_API_KEY`로 키를 지웁니다.

### 4.8 보너스: 껐다가 다시 켜기

정리하기 전에 합니다. 인스턴스 안에서 흔적을 남깁니다.

```sh
bash scripts/server-lab.sh mark
bash scripts/server-lab.sh state
```

CloudShell에서 `bash scripts/aws-lab.sh restart`를 실행하면 SSH 접속이 끊어집니다. 다시 켜진 뒤 출력된 **새 공인 IPv4 주소**로 접속해 `state`를 한 번 더 실행하고 두 결과를 비교합니다.

### 4.9 정리하고 다시 조회하기

**인스턴스를 지우면 그 안의 기록도 사라집니다.** 내 PC로 먼저 가져옵니다.

```sh
scp -i ~/.ssh/codyssey-3-1-key.pem ubuntu@<공인 IPv4 주소>:server-lab.log .    # 내 PC
```

```sh
bash scripts/aws-lab.sh cleanup    # CloudShell. 인스턴스 ID를 입력해야 삭제
bash scripts/aws-lab.sh verify
bash scripts/aws-lab.sh events     # 보이지 않으면 몇 분 뒤 다시
```

이어서 내 PC의 키 파일을 `rm -f ~/.ssh/codyssey-3-1-key.pem`으로 지우고, AI Studio에서 실습용 API 키를 삭제합니다.

### 4.10 기록 옮기고 점검하기

CloudShell의 `~/codyssey-3-1.log`와 내 PC로 가져온 `server-lab.log`에서 출력 원문을 문서로 옮깁니다. 로그 파일은 `.gitignore`에 있어 저장소에 올라가지 않습니다.

```sh
python3 scripts/check_docs.py --final
```

비밀값, 가리지 않은 내 IP, 두 문서의 식별자 차이, 남은 `⏳`를 찾습니다. 문제가 0건일 때 제출합니다.

## 5. 개념 정리 (과제 목표)

### 5.1 루트 대신 IAM 사용자

**내 계정인데 왜 사용자를 또 만들까요?**

루트 사용자는 계정 해지와 결제 정보 변경까지 할 수 있습니다. 비밀번호가 새거나 명령을 잘못 입력했을 때 피해 범위도 계정 전체입니다. IAM 사용자는 정책으로 허용한 일만 할 수 있고, 문제가 생기면 그 사용자만 막을 수 있습니다. CloudTrail에도 사용자 이름이 남아 누가 한 작업인지 구분됩니다.

`AmazonEC2FullAccess`는 EC2 전체 권한이라 이 실습에 필요한 것보다 넓습니다. 대신 IAM 사용자 관리나 결제 설정 권한은 들어 있지 않습니다. 실제 운영에서는 필요한 작업과 자원만 허용하도록 더 좁힙니다.

**리전**은 자원이 실제로 놓이는 지역입니다. EC2 목록은 리전마다 따로 있어서, 서울에 만든 서버는 다른 리전을 선택하면 보이지 않습니다. 목록이 비었다고 자원이 없는 것은 아니므로 조회할 때 리전부터 확인합니다. [aws-lab.sh](scripts/aws-lab.sh)는 항상 `ap-northeast-2`를 사용합니다.

### 5.2 키페어와 보안 그룹

SSH에 접속하려면 서로 다른 두 조건을 통과해야 합니다.

| | 보안 그룹 | 키페어 |
|---|---|---|
| 확인하는 것 | 어느 주소에서 왔는가 | 맞는 키를 가지고 있는가 |
| 막히면 | 응답이 없어 `Connection timed out` | `Permission denied (publickey)` |
| 이 실습의 설정 | 22번 포트, `<내 IP>/32` | `codyssey-3-1-key` 한 개 |

- **키페어** — 서버에는 퍼블릭 키가, 내 PC에는 프라이빗 키가 있습니다. 서버는 내 PC가 프라이빗 키를 가지고 있는지 확인할 뿐 키 자체를 받지 않습니다. AWS도 프라이빗 키를 보관하지 않으므로 잃어버리면 다시 내려받을 수 없습니다.
- **`chmod 400`** — 소유자만 읽을 수 있다는 뜻입니다. 다른 사용자가 읽을 수 있는 키는 SSH가 사용을 거부합니다. [실제로 거부된 메시지](docs/troubleshooting.md#2-1-키-파일-권한이-너무-넓음)를 기록해 두었습니다.
- **`/32`** — 주소 하나만 허용한다는 뜻입니다. `0.0.0.0/0`은 인터넷 전체에 문을 여는 설정입니다.

접속한 뒤에는 `hostname`과 `whoami`로 서버 안인지 확인합니다. `where`는 인스턴스 안에서만 열리는 `169.254.169.254`에 자기 ID를 물어 콘솔의 ID와 비교할 수 있게 합니다.

### 5.3 인스턴스 안의 웹 서버

`curl -I http://localhost`는 **서버가 자기 자신에게** 응답 머리글만 요청하는 명령입니다. 결과에 따라 확인할 곳이 다릅니다.

| 결과 | 뜻 | 확인할 곳 |
|---|---|---|
| `Could not connect to server` | 80번 포트에서 듣는 프로그램이 없음 | `systemctl is-active nginx` |
| `403` 또는 `404` | 웹 서버는 응답했지만 페이지를 줄 수 없음 | 파일 위치와 권한 |
| `200 OK` | 웹 서버와 페이지가 모두 준비됨 | 본문이 내가 놓은 페이지인지 확인 |

Ubuntu의 Nginx는 설치 직후 기본 페이지로도 `200`을 돌려줄 수 있습니다. 그래서 `web`은 상태 줄 다음에 본문의 `<h1>`까지 출력해 [내 페이지](web/index.html)가 나온 것인지 확인합니다.

`localhost`에서 성공했다고 외부에서도 열리는 것은 아닙니다. 외부 요청은 보안 그룹을 먼저 통과해야 합니다. 이 미션은 내부 응답만 확인하므로 80번 포트를 열지 않았습니다.

### 5.4 AI API와 환경변수

[call_once.py](scripts/call_once.py)는 요청 한 건을 보내고 상태 코드와 응답 본문을 그대로 출력합니다. 키는 주소가 아니라 `x-goog-api-key` 헤더에 넣습니다. 주소에 넣으면 접속 기록에 함께 남을 수 있기 때문입니다.

**키는 어디에 저장될 수 있을까요?** 환경변수라는 이름만으로 안전해지지 않습니다. 설정하는 방법에 따라 남는 곳이 다릅니다.

| 방법 | 키가 남을 수 있는 곳 | 서버를 껐다 켜면 |
|---|---|---|
| 코드에 직접 작성 | 소스 파일과 Git 이력 전체 | 남음 |
| `export AI_API_KEY=값` 입력 | 현재 셸의 메모리, `~/.bash_history` | 기록 파일에 남음 |
| `~/.bashrc`나 `.env`에 저장 | 디스크의 파일 | 남음 |
| **`read -rsp`로 입력 후 `export`** | 현재 셸과 거기서 실행한 프로그램의 메모리 | 사라짐 |

이 실습은 한 번만 호출하므로 마지막 방법을 골랐습니다. 접속할 때마다 다시 입력해야 하지만 파일을 지우는 일을 잊어도 키가 디스크에 남지 않습니다. 다만 같은 사용자와 root는 실행 중인 프로그램의 환경변수를 읽을 수 있습니다. 계속 운영하는 서비스라면 비밀값 전용 저장소를 사용하는 편이 낫습니다.

요청 본문의 `"store": false`는 이 대화를 서비스에 보관하지 말라는 설정입니다. 기본값으로는 무료 등급에서 [하루 동안 저장](https://ai.google.dev/gemini-api/docs/interactions-overview)됩니다. 제품 개선에 쓰일 수 있다는 무료 등급의 데이터 정책과는 별개입니다.

### 5.5 비용과 정리

자원마다 요금이 시작하고 멈추는 때가 다릅니다.

| 자원 | 시작 | 인스턴스를 끄면 | 인스턴스를 삭제하면 |
|---|---|---|---|
| EC2 인스턴스 | `running`이 된 때 | 멈춤 | 멈춤 |
| 공인 IPv4 주소 | 할당된 때 | 반환되어 멈춤 | 멈춤 |
| EBS 볼륨 | 만들어진 때 | **계속 나감** | 함께 삭제되어 멈춤 |
| 키페어, 보안 그룹 | 요금 없음 | — | 따로 지워야 사라짐 |

볼륨이 함께 삭제되는 것은 `DeleteOnTermination=true`로 만들었기 때문입니다. 이 값이 `false`인 볼륨은 서버가 없어진 뒤에도 남아 요금이 나갑니다. 단가와 계산은 [체크리스트 2장](docs/cleanup-checklist.md#2-비용-조사)에 있습니다.

정리는 **삭제 명령을 내린 것**이 아니라 **다시 조회해 없는 것을 본 것**으로 끝납니다. `verify`는 이름표로 거르지 않고 서울 리전 전체를 조회합니다. 이름표를 붙이지 않고 만든 자원은 거른 목록에서 빠질 수 있기 때문입니다.

- 종료한 인스턴스는 한동안 `terminated` 상태로 보입니다. 요금은 나가지 않습니다.
- `default` 보안 그룹은 처음부터 있던 것이라 남아 있어야 합니다.
- CloudTrail의 이벤트 기록은 지난 90일의 관리 작업을 보여 줍니다. 자원이 사라진 뒤에도 누가 언제 만들고 지웠는지 확인할 수 있습니다.

### 5.6 오류 메시지로 원인 좁히기

메시지를 읽을 때 **요청이 어디까지 갔는지**를 먼저 봅니다.

```text
프로그램이 보내기 전에 멈춤   → 환경변수, 명령, 파일 권한
보냈지만 응답이 없음          → 주소, 네트워크, 보안 그룹, 서버 실행 여부
상태 코드가 돌아옴            → 상대가 받았음. 코드와 본문의 이유를 함께 읽기
```

잘못된 키로 Gemini API를 호출했을 때 돌아온 코드는 키 문제로 흔히 알려진 `401`이 아니라 `400`이었습니다. 본문의 `API_KEY_INVALID`를 보고서야 요청 형식이 아니라 키 문제라는 것을 알 수 있습니다. 그래서 [오류 기록](docs/troubleshooting.md)에는 해석만 적지 않고 원문과 조치를 짝으로 남깁니다.

## 6. 자주 만나는 오류

| 증상 | 가능한 원인 | 확인과 조치 |
|---|---|---|
| SSH가 `Connection timed out` | 내 IP가 바뀌었거나 보안 그룹의 주소가 다름 | 내 PC에서 IP를 다시 확인하고 `aws-lab.sh allow-ip <내 IP>` |
| SSH가 `Connection refused` | 서버가 아직 부팅 중 | 잠시 뒤 다시 접속 |
| `Permission denied (publickey)` | 키 파일이나 사용자 이름이 다름 | 키 경로 확인, Ubuntu 이미지의 사용자는 `ubuntu` |
| `UNPROTECTED PRIVATE KEY FILE` | 키 파일을 다른 사용자도 읽을 수 있음 | 리눅스 홈으로 옮기고 `chmod 400` |
| `UnauthorizedOperation`, `AccessDenied` | IAM 사용자에게 권한이 없음 | 메시지에 나온 작업 이름과 연결한 정책 비교 |
| API가 `429` | 호출 한도 초과 | 잠시 기다린 뒤 다시 호출 |
| 이벤트가 보이지 않음 | CloudTrail 반영 전이거나 리전이 다름 | 리전 확인 후 몇 분 뒤 `events` 재실행 |
| 보안 그룹이 지워지지 않음 | 인스턴스가 아직 사용 중 | `terminated`가 된 뒤 다시 삭제 |

## 7. 보안·개인정보 처리

- **키 파일과 API 키** — 저장소에 넣지 않습니다. `.pem`, `.env`, 로그 파일은 `.gitignore`로 제외했습니다.
- **내 공인 IP** — 집 주소처럼 쓰일 수 있어 문서에는 `<MY_IP>`로 적습니다. `aws-lab.sh`는 화면과 로그에서 자동으로 가립니다.
- **AI API 응답** — 응답 본문에 키가 섞여 나오더라도 `<AI_API_KEY>`로 바꿔 출력합니다.
- **삭제 확인** — `cleanup`은 인스턴스 ID를 직접 입력해야 실행됩니다.
- **노출됐을 때** — 파일에서 지우는 것보다 발급 화면에서 그 키를 폐기하는 일이 먼저입니다. Git 이력과 이미 복사된 값은 되돌릴 수 없습니다.

## 8. 검증 결과

2026년 12월 31일에 실제 AWS 서울 리전(`ap-northeast-2`) 계정과 로컬 자동 검사에서 모두 검증했습니다.

| 검사 | 확인한 내용 | 결과 |
|---|---|---|
| 실제 AWS 실습 전 과정 | `practice-user`로 `i-0dad1214d591ab950` 생성 → SSH → Nginx `200 OK` → Gemini `gemini-helium` `200 OK` → 보너스 재시작(`15.164.217.149` → `13.125.216.39`) → 전체 삭제·재조회 0건 → CloudTrail 2건 | 완료 ([실행 기록](docs/run-log.md) · [체크리스트](docs/cleanup-checklist.md)) |
| [check_docs.py](scripts/check_docs.py) (`--final`) | 비밀값·노출 IP 0건, 두 문서 자원 식별자 일치, 남은 빈칸 0곳 | 통과 |
| [test_call_once.py](tests/test_call_once.py) | 응답 원문 출력, 오류 코드별 안내, 키 숨김, 빈 키와 연결 실패 | 7개 통과 |
| [test_check_docs.py](tests/test_check_docs.py) | 비밀값, 내 IP, 식별자 불일치, 빈칸 찾기 | 5개 통과 |
| [test_aws_lab.py](tests/test_aws_lab.py) | 모의 AWS(moto)에서 생성 → IP 교체 → 재시작 → 삭제 → 조회 전 과정 | 1개 통과 |
| GitHub Actions | 단위 테스트·문서 점검·Ubuntu Nginx 응답 자동 검사 | [자동 검사](https://github.com/timmy51840/Codyssey_3-1/actions) |

```sh
python -m unittest -v tests.test_call_once tests.test_check_docs
python scripts/check_docs.py --final
```

`tests.test_aws_lab`은 AWS CLI와 `pip install 'moto[ec2,sts,server]'`가 필요하고, 없으면 건너뜁니다.

## 9. 직접 설명해 보기

먼저 자기 말로 답한 다음 항목을 펼칩니다. 실습을 마친 뒤에는 자신의 인스턴스 ID나 실제 오류를 예로 들어 봅니다.

<details>
<summary>1~5. 계정과 접속</summary>

1. **루트 사용자로 실습하지 않는 이유는 무엇인가요?** 사고가 났을 때 피해가 계정 전체로 번질 수 있습니다. IAM 사용자는 허용한 일만 할 수 있고 CloudTrail에서 작업자를 구분할 수 있습니다.
2. **EC2 목록이 비어 있으면 자원이 없는 건가요?** 다른 리전을 보고 있을 수 있습니다. 서울 리전을 선택했는지 먼저 확인합니다.
3. **보안 그룹이 있는데 키페어도 필요한가요?** 보안 그룹은 접속한 주소를, 키페어는 접속한 사람이 맞는 키를 가졌는지 확인합니다. 둘 중 하나만으로는 접속할 수 없습니다.
4. **키 파일을 왜 `400`으로 바꾸나요?** 다른 사용자가 읽을 수 있는 프라이빗 키는 SSH가 사용을 거부합니다.
5. **SSH가 시간 초과일 때와 `Permission denied`일 때 어디를 보나요?** 시간 초과면 주소와 보안 그룹을, 거부되면 키와 사용자 이름을 확인합니다. 거부 메시지가 왔다면 서버까지는 도착한 것입니다.

</details>

<details>
<summary>6~10. 웹 서버와 AI API</summary>

6. **`localhost`로 확인한 이유는 무엇인가요?** 인스턴스 안의 웹 서버가 동작하는지만 따로 확인하기 위해서입니다. 외부 네트워크와 보안 그룹의 영향을 받지 않습니다.
7. **`200`이 나왔는데 본문도 확인하는 이유는 무엇인가요?** 웹 서버의 기본 페이지도 `200`일 수 있어, 내가 놓은 페이지인지 구분하기 위해서입니다.
8. **`export`를 빼면 어떻게 되나요?** 변수가 현재 셸에만 있고 새로 실행한 Python에는 전달되지 않습니다.
9. **`read -s`로 입력하면 무엇이 좋은가요?** 키가 화면과 셸 기록에 남지 않습니다. 메모리에는 있으므로 다 쓴 뒤 `unset`하거나 셸을 종료합니다.
10. **API 호출이 실패하면 무엇부터 읽나요?** 상태 코드와 본문의 이유를 함께 읽습니다. 서비스마다 같은 문제에 다른 코드를 쓸 수 있습니다.

</details>

<details>
<summary>11~15. 비용과 정리</summary>

11. **인스턴스를 끄기만 하면 비용이 0인가요?** 아닙니다. EBS 볼륨은 삭제할 때까지 요금이 나갑니다.
12. **껐다가 켜면 공인 IPv4 주소가 왜 바뀌나요?** 자동 할당된 주소는 끌 때 반환되고 켤 때 새로 받습니다. 고정하려면 탄력적 IP를 쓰지만 그 주소에도 요금이 있습니다.
13. **디스크의 파일과 메모리의 파일은 어떻게 다른가요?** EBS에 있는 파일은 껐다 켜도 남습니다. 메모리에 있던 파일, 실행 중인 프로세스, 셸의 환경변수는 사라집니다.
14. **삭제 명령이 성공했는데 왜 다시 조회하나요?** 함께 만들어진 볼륨이나 다른 자원이 남을 수 있습니다. 목록에서 직접 확인해야 비용이 끝났다고 판단할 수 있습니다.
15. **자원을 지운 뒤에도 만든 시각을 알 수 있나요?** CloudTrail의 `RunInstances`와 `TerminateInstances`에서 시각, 사용자, 인스턴스 ID를 확인합니다.

</details>

[목차로 돌아가기](#목차)
