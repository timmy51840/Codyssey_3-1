# 클라우드 인스턴스와 AI API 실행 기록

명령과 출력 원문을 순서대로 기록한 문서입니다. 실행 절차는 [README 4장](../README.md#4-실습-순서)에 정리했습니다.

- 집 공인 IP는 개인정보 보호를 위해 `<MY_IP>`로 가렸습니다.
- API 키, 비밀번호, 프라이빗 키 파일 내용은 저장소에 포함하지 않았습니다.
- AWS CLI 출력의 `+00:00` 시각은 UTC이며 한국 시각(KST)은 9시간을 더한 값입니다.

| 항목 | 값 |
|---|---|
| 실습 날짜 | 2026-12-31 |
| 리전 | 아시아 태평양(서울) `ap-northeast-2` |
| IAM 사용자 | `practice-user` (계정 `092463576496`) |
| 요금 플랜 | 무료 플랜 (Free Plan) |
| 루트 사용자 MFA | 설정 완료 (`AccountMFAEnabled: 1`) |
| AI 서비스와 모델 | Google Gemini API, `gemini-helium` (무료 등급) |

## 1. IAM 사용자 접속

### 1.1 콘솔 화면

실습용 IAM 사용자(`practice-user`) 생성 및 서울 리전 선택 후 콘솔 오른쪽 위 메뉴 표시입니다.

```text
계정 메뉴
  practice-user @ 0924-6357-6496
리전 선택
  아시아 태평양(서울) ap-northeast-2
```

### 1.2 계정 번호와 사용자 ARN

ARN 끝이 `user/practice-user`이므로 루트 계정이 아닌 실습용 IAM 사용자입니다.

```text
$ bash scripts/aws-lab.sh identity

===== identity | 2026-12-31 14:56:26 KST =====
리전: ap-northeast-2

$ aws sts get-caller-identity
{
    "UserId": "AIDARLB2CGWYJGSZ3CWIA",
    "Account": "092463576496",
    "Arn": "arn:aws:iam::092463576496:user/practice-user"
}
```

## 2. 인스턴스 생성과 SSH 접속

### 2.1 키페어

| 항목 | 값 |
|---|---|
| 이름 | `codyssey-3-1-key` |
| 식별자 | `key-0493d2b270c12d59c` |
| 생성 시각 | `2026-12-31T05:56:29.207000+00:00` (2026-12-31 14:56:29 KST) |
| 보관 위치 | 내 PC의 WSL `~/.ssh/codyssey-3-1-key.pem` (저장소에는 넣지 않음, 실습 종료 후 삭제) |

### 2.2 자원 생성

보안 그룹의 SSH 22/tcp 허용 출처가 `<MY_IP>/32` 하나이고, 인스턴스 유형이 `t3.micro`(`CpuCredits: standard`)임을 확인했습니다. 기본 VPC(`vpc-0159c8f5951e8c705`)에 원래 있던 `default` 보안 그룹(`sg-0da7bd7082e8c1342`)은 건드리지 않고, 실습 전용 보안 그룹 `codyssey-3-1-sg`(`sg-0c23ba249f483b492`)를 별도로 생성했습니다.

```text
$ bash scripts/aws-lab.sh create <MY_IP>

===== create | 2026-12-31 14:56:29 KST =====

$ aws ec2 create-security-group --group-name codyssey-3-1-sg --description 'SSH from my IP only' --vpc-id vpc-0159c8f5951e8c705 --output table
-----------------------------------------------------------------------------------------------------
|                                        CreateSecurityGroup                                        |
+------------------+--------------------------------------------------------------------------------+
|  GroupId         |  sg-0c23ba249f483b492                                                          |
|  SecurityGroupArn|  arn:aws:ec2:ap-northeast-2:092463576496:security-group/sg-0c23ba249f483b492   |
+------------------+--------------------------------------------------------------------------------+

$ aws ec2 authorize-security-group-ingress --group-id sg-0c23ba249f483b492 --protocol tcp --port 22 --cidr <MY_IP>/32 --output table
-----------------------------------------------------------------------------------------------------------------
|                                         AuthorizeSecurityGroupIngress                                         |
+-------------------------------------------------------------+-------------------------------------------------+
|  Return                                                     |  True                                           |
+-------------------------------------------------------------+-------------------------------------------------+
||                                             SecurityGroupRules                                              ||
|+----------------------+--------------------------------------------------------------------------------------+|
||  CidrIpv4            |  <MY_IP>/32                                                                   ||
||  FromPort            |  22                                                                                  ||
||  GroupId             |  sg-0c23ba249f483b492                                                                ||
||  GroupOwnerId        |  092463576496                                                                        ||
||  IpProtocol          |  tcp                                                                                 ||
||  IsEgress            |  False                                                                               ||
||  SecurityGroupRuleArn|  arn:aws:ec2:ap-northeast-2:092463576496:security-group-rule/sgr-02ace87dcaea272dc   ||
||  SecurityGroupRuleId |  sgr-02ace87dcaea272dc                                                               ||
||  ToPort              |  22                                                                                  ||
|+----------------------+--------------------------------------------------------------------------------------+|

$ aws ec2 describe-images --image-ids ami-0989d715481214803 --query 'Images[0].[ImageId,Name]' --output text
ami-0989d715481214803	ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-20261229

$ aws ec2 run-instances --image-id ami-0989d715481214803 --count 1 --instance-type t3.micro --key-name codyssey-3-1-key --security-group-ids sg-0c23ba249f483b492 --credit-specification CpuCredits=standard --metadata-options HttpTokens=required --block-device-mappings 'DeviceName=/dev/sda1,Ebs={VolumeSize=8,VolumeType=gp3,DeleteOnTermination=true}' --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=codyssey-3-1}]' 'ResourceType=volume,Tags=[{Key=Name,Value=codyssey-3-1}]' --query 'Instances[0].[InstanceId,LaunchTime,State.Name]' --output text
i-0dad1214d591ab950	2026-12-31T05:56:43+00:00	pending

$ aws ec2 wait instance-running --instance-ids i-0dad1214d591ab950

$ aws ec2 describe-instances --instance-ids i-0dad1214d591ab950 --output table --query 'Reservations[].Instances[].{Id:InstanceId,Type:InstanceType,State:State.Name,LaunchTime:LaunchTime,PublicIp:PublicIpAddress,PrivateIp:PrivateIpAddress}'
---------------------------------------------
|             DescribeInstances             |
+-------------+-----------------------------+
|  Id         |  i-0dad1214d591ab950        |
|  LaunchTime |  2026-12-31T05:56:43+00:00  |
|  PrivateIp  |  172.31.42.65               |
|  PublicIp   |  15.164.217.149             |
|  State      |  running                    |
|  Type       |  t3.micro                   |
+-------------+-----------------------------+

$ aws ec2 describe-instance-credit-specifications --instance-ids i-0dad1214d591ab950 --output table --query 'InstanceCreditSpecifications[].{Id:InstanceId,CpuCredits:CpuCredits}'
---------------------------------------
|DescribeInstanceCreditSpecifications |
+-------------+-----------------------+
| CpuCredits  |          Id           |
+-------------+-----------------------+
|  standard   |  i-0dad1214d591ab950  |
+-------------+-----------------------+

$ aws ec2 describe-volumes --volume-ids vol-07a97d3fa19c05a5e --output table --query 'Volumes[].{Id:VolumeId,GiB:Size,Type:VolumeType,State:State,CreateTime:CreateTime}'
----------------------------------------------------
|                  DescribeVolumes                 |
+-------------+------------------------------------+
|  CreateTime |  2026-12-31T05:56:44.609000+00:00  |
|  GiB        |  8                                 |
|  Id         |  vol-07a97d3fa19c05a5e             |
|  State      |  in-use                            |
|  Type       |  gp3                               |
+-------------+------------------------------------+

$ aws ec2 describe-key-pairs --key-names codyssey-3-1-key --output table --query 'KeyPairs[].{Name:KeyName,Id:KeyPairId,Type:KeyType,CreateTime:CreateTime}'
----------------------------------------------------
|                 DescribeKeyPairs                 |
+-------------+------------------------------------+
|  CreateTime |  2026-12-31T05:56:29.207000+00:00  |
|  Id         |  key-0493d2b270c12d59c             |
|  Name       |  codyssey-3-1-key                  |
|  Type       |  rsa                               |
+-------------+------------------------------------+

$ aws ec2 describe-security-groups --group-ids sg-0c23ba249f483b492 --output table --query 'SecurityGroups[].{Id:GroupId,Name:GroupName,Inbound:IpPermissions[].{Protocol:IpProtocol,From:FromPort,To:ToPort,Source:IpRanges[0].CidrIp}}'
---------------------------------------------------
|             DescribeSecurityGroups              |
+--------------------------+----------------------+
|            Id            |        Name          |
+--------------------------+----------------------+
|  sg-0c23ba249f483b492    |  codyssey-3-1-sg     |
+--------------------------+----------------------+
||                    Inbound                    ||
|+------+------------+---------------------+-----+|
|| From | Protocol   |       Source        | To  ||
|+------+------------+---------------------+-----+|
||  22  |  tcp       |  <MY_IP>/32  |  22 ||
|+------+------------+---------------------+-----+|
```

| 항목 | 값 |
|---|---|
| 인스턴스 ID | `i-0dad1214d591ab950` |
| 생성 시각 (`LaunchTime`) | `2026-12-31T05:56:43+00:00` (2026-12-31 14:56:43 KST) |
| EBS 볼륨 ID | `vol-07a97d3fa19c05a5e` |
| 보안 그룹 ID | `sg-0c23ba249f483b492` |
| 공인 IPv4 주소 | `15.164.217.149` (처음 켰을 때의 값) |

### 2.3 키 파일 권한과 접속

`ls -l`과 `ssh`는 내 PC(WSL)에서, `where`는 EC2 인스턴스 안에서 실행했습니다. 키 파일 권한이 `-r--------`임을 확인했고, 인스턴스 메타데이터(IMDSv2)에서 돌려받은 ID `i-0dad1214d591ab950`가 2.2의 인스턴스 ID와 일치합니다.

```text
$ ls -l ~/.ssh/codyssey-3-1-key.pem
-r-------- 1 timmy timmy 1675 Dec 31 14:56 /home/timmy/.ssh/codyssey-3-1-key.pem

$ ssh -i ~/.ssh/codyssey-3-1-key.pem ubuntu@15.164.217.149
$ git clone https://github.com/timmy51840/Codyssey_3-1.git ~/Codyssey_3-1
Cloning into '/home/ubuntu/Codyssey_3-1'...
$ cd ~/Codyssey_3-1 && bash scripts/server-lab.sh where

===== where | 2026-12-31 14:57:51 KST =====

$ hostname
ip-172-31-42-65

$ whoami
ubuntu

$ grep PRETTY_NAME /etc/os-release
PRETTY_NAME="Ubuntu 24.04.5 LTS"

$ python3 --version
Python 3.12.3

$ TOKEN=$(curl -sf -m 3 -X PUT http://169.254.169.254/latest/api/token -H "X-aws-ec2-metadata-token-ttl-seconds: 60") && curl -sf -m 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id && echo
i-0dad1214d591ab950
```

## 3. 웹 서버 응답

설치 전에는 80번 포트 연결 실패(`curl: (7)`)를 확인했고, Nginx 설치 및 페이지 배치 후 `HTTP/1.1 200 OK`와 `Server: nginx/1.24.0 (Ubuntu)`, 본문 제목을 확인했습니다.

```text
$ bash scripts/server-lab.sh web

===== web | 2026-12-31 14:57:51 KST =====
[1/3] 설치 전

$ curl -sS -I http://localhost
curl: (7) Failed to connect to localhost port 80 after 0 ms: Couldn't connect to server
(종료 코드 7)
[2/3] 설치와 페이지 배치

$ sudo apt-get update -qq

$ sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq nginx > /dev/null

Running kernel seems to be up-to-date.

No services need to be restarted.

No containers need to be restarted.

No user sessions are running outdated binaries.

No VM guests are running outdated hypervisor (qemu) binaries on this host.

$ sudo install -m 644 web/index.html /var/www/html/index.html

$ sudo systemctl enable --now nginx
Synchronizing state of nginx.service with SysV service script with /usr/lib/systemd/systemd-sysv-install.
Executing: /usr/lib/systemd/systemd-sysv-install enable nginx
[3/3] 응답 확인

$ systemctl is-active nginx
active

$ curl -sS -I http://localhost
HTTP/1.1 200 OK
Server: nginx/1.24.0 (Ubuntu)
Date: Thu, 31 Dec 2026 05:59:32 GMT
Content-Type: text/html
Content-Length: 329
Last-Modified: Thu, 31 Dec 2026 05:59:25 GMT
Connection: keep-alive
ETag: "6b35ef3d-149"
Accept-Ranges: bytes

$ curl -sS http://localhost | grep "<h1>"
  <h1>Codyssey 3-1 practice server</h1>
```

## 4. AI API 호출

### 4.1 환경변수 설정

API 키는 명령행 인자나 파일에 적지 않고 표준 입력으로 읽어 현재 셸 메모리에만 `export`했습니다. 아래 `1`은 이름이 `AI_API_KEY`인 환경변수가 1개 설정되어 있다는 뜻입니다.

```text
$ read -rsp 'AI_API_KEY: ' AI_API_KEY && export AI_API_KEY && echo
AI_API_KEY: (입력한 값은 표시되지 않음)
$ printenv | grep -c '^AI_API_KEY='
1
```

### 4.2 요청과 응답 원문

EC2 인스턴스 내부에서 실행한 `call_once.py`의 요청, 상태 코드, 응답 본문 원문입니다.

```text
$ python3 scripts/call_once.py
[요청] POST https://generativelanguage.googleapis.com/v1beta/interactions
{"model": "gemini-helium", "input": "한 문장으로 자기소개를 써 주세요", "store": false}
[상태 코드] 200 OK
[응답 본문]
{"status":"completed","usage":{"total_tokens":679,"total_input_tokens":42,"input_tokens_by_modality":[{"modality":"text","tokens":42}],"total_cached_tokens":0,"total_output_tokens":31,"output_tokens_by_modality":[{"modality":"text","tokens":31}],"total_tool_use_tokens":0,"total_thought_tokens":606,"initial_input_tokens":42},"created":"2026-12-31T06:00:39Z","updated":"2026-12-31T06:00:39Z","service_tier":"standard","steps":[{"signature":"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","type":"thought"},{"content":[{"text":"저는 여러분의 궁금증을 해결하고, 글쓰기부터 아이디어 구상까지 다양한 작업을 함께 돕는 구글의 인공지능 제미나이입니다.","type":"text"}],"type":"model_output"}],"object":"interaction","model":"gemini-helium"}
[읽은 값]
모델: gemini-helium
토큰: 입력 42, 출력 31, 합계 679
답변: 저는 여러분의 궁금증을 해결하고, 글쓰기부터 아이디어 구상까지 다양한 작업을 함께 돕는 구글의 인공지능 제미나이입니다.
```

### 4.3 키 흔적 확인과 제거

홈 디렉터리, `/tmp`, `/var/www`와 셸 기록에서 키 값이 남은 파일이 0개임을 확인했고, 이후 `unset AI_API_KEY`로 현재 셸 환경변수도 제거했습니다.

```text
$ history -a
$ bash scripts/server-lab.sh key-traces
키 값이 남은 파일: 0개
$ unset AI_API_KEY
$ printenv | grep -c '^AI_API_KEY='
0
```

## 5. 보너스: 껐다가 다시 켜기

자원 정리 전에 수행했습니다. 끄기 전에 `mark`로 디스크 파일·메모리 파일·백그라운드 프로세스를 만든 뒤 `state`를 기록했고, `aws-lab.sh restart`로 인스턴스를 중지했다가 다시 켠 뒤 바뀐 공인 IP(`13.125.216.39`)로 접속해 `state`를 다시 확인했습니다.

```text
$ bash scripts/server-lab.sh mark

===== mark | 2026-12-31 15:00:39 KST =====

$ echo "disk $(date -Is)" | tee ~/on-disk.txt
disk 2026-12-31T06:00:39+00:00

$ echo "memory $(date -Is)" | tee /dev/shm/in-memory.txt
memory 2026-12-31T06:00:39+00:00

$ nohup sleep 86400 > /dev/null 2>&1 & echo "started"
started

$ bash scripts/server-lab.sh state

===== state | 2026-12-31 15:00:39 KST =====

$ uptime -s
2026-12-31 05:56:53

$ hostname
ip-172-31-42-65

$ cat ~/on-disk.txt
disk 2026-12-31T06:00:39+00:00

$ cat /dev/shm/in-memory.txt
memory 2026-12-31T06:00:39+00:00

$ pgrep -a -x sleep
2190 sleep 86400

$ printenv | grep -c "^AI_API_KEY="
1

$ systemctl is-active nginx
active

$ curl -sS -I http://localhost | head -n 1
HTTP/1.1 200 OK
```

```text
$ bash scripts/aws-lab.sh restart

===== restart | 2026-12-31 15:01:01 KST =====
[1/3] 끄기 전

$ aws ec2 describe-instances --instance-ids i-0dad1214d591ab950 --output table --query 'Reservations[].Instances[].{Id:InstanceId,Type:InstanceType,State:State.Name,LaunchTime:LaunchTime,PublicIp:PublicIpAddress,PrivateIp:PrivateIpAddress}'
---------------------------------------------
|             DescribeInstances             |
+-------------+-----------------------------+
|  Id         |  i-0dad1214d591ab950        |
|  LaunchTime |  2026-12-31T05:56:43+00:00  |
|  PrivateIp  |  172.31.42.65               |
|  PublicIp   |  15.164.217.149             |
|  State      |  running                    |
|  Type       |  t3.micro                   |
+-------------+-----------------------------+

$ aws ec2 stop-instances --instance-ids i-0dad1214d591ab950 --output table
---------------------------
|      StopInstances      |
+-------------------------+
||   StoppingInstances   ||
|+-----------------------+|
||      InstanceId       ||
|+-----------------------+|
||  i-0dad1214d591ab950  ||
|+-----------------------+|
|||    CurrentState     |||
||+-------+-------------+||
||| Code  |    Name     |||
||+-------+-------------+||
|||  64   |  stopping   |||
||+-------+-------------+||
|||    PreviousState    |||
||+--------+------------+||
|||  Code  |   Name     |||
||+--------+------------+||
|||  16    |  running   |||
||+--------+------------+||

$ aws ec2 wait instance-stopped --instance-ids i-0dad1214d591ab950
[2/3] 꺼진 상태

$ aws ec2 describe-instances --instance-ids i-0dad1214d591ab950 --output table --query 'Reservations[].Instances[].{Id:InstanceId,Type:InstanceType,State:State.Name,LaunchTime:LaunchTime,PublicIp:PublicIpAddress,PrivateIp:PrivateIpAddress}'
---------------------------------------------
|             DescribeInstances             |
+-------------+-----------------------------+
|  Id         |  i-0dad1214d591ab950        |
|  LaunchTime |  2026-12-31T05:56:43+00:00  |
|  PrivateIp  |  172.31.42.65               |
|  PublicIp   |  None                       |
|  State      |  stopped                    |
|  Type       |  t3.micro                   |
+-------------+-----------------------------+

$ aws ec2 describe-volumes --volume-ids vol-07a97d3fa19c05a5e --output table --query 'Volumes[].{Id:VolumeId,State:State,CreateTime:CreateTime}'
-------------------------------------------------------------------------
|                            DescribeVolumes                            |
+-----------------------------------+-------------------------+---------+
|            CreateTime             |           Id            |  State  |
+-----------------------------------+-------------------------+---------+
|  2026-12-31T05:56:44.609000+00:00 |  vol-07a97d3fa19c05a5e  |  in-use |
+-----------------------------------+-------------------------+---------+

$ aws ec2 start-instances --instance-ids i-0dad1214d591ab950 --output table
---------------------------
|     StartInstances      |
+-------------------------+
||   StartingInstances   ||
|+-----------------------+|
||      InstanceId       ||
|+-----------------------+|
||  i-0dad1214d591ab950  ||
|+-----------------------+|
|||    CurrentState     |||
||+--------+------------+||
|||  Code  |    Name     |||
||+--------+------------+||
|||  0     |  pending   |||
||+--------+------------+||
|||    PreviousState    |||
||+--------+------------+||
|||  Code  |   Name     |||
||+--------+------------+||
|||  80    |  stopped   |||
||+--------+------------+||

$ aws ec2 wait instance-running --instance-ids i-0dad1214d591ab950
[3/3] 다시 켠 뒤

$ aws ec2 describe-instances --instance-ids i-0dad1214d591ab950 --output table --query 'Reservations[].Instances[].{Id:InstanceId,Type:InstanceType,State:State.Name,LaunchTime:LaunchTime,PublicIp:PublicIpAddress,PrivateIp:PrivateIpAddress}'
---------------------------------------------
|             DescribeInstances             |
+-------------+-----------------------------+
|  Id         |  i-0dad1214d591ab950        |
|  LaunchTime |  2026-12-31T06:01:23+00:00  |
|  PrivateIp  |  172.31.42.65               |
|  PublicIp   |  13.125.216.39              |
|  State      |  running                    |
|  Type       |  t3.micro                   |
+-------------+-----------------------------+
```

```text
$ ssh -i ~/.ssh/codyssey-3-1-key.pem ubuntu@13.125.216.39
$ cd ~/Codyssey_3-1 && bash scripts/server-lab.sh state

===== state | 2026-12-31 15:01:43 KST =====

$ uptime -s
2026-12-31 06:01:29

$ hostname
ip-172-31-42-65

$ cat ~/on-disk.txt
disk 2026-12-31T06:00:39+00:00

$ cat /dev/shm/in-memory.txt
cat: /dev/shm/in-memory.txt: No such file or directory
(종료 코드 1)

$ pgrep -a -x sleep
(종료 코드 1)

$ printenv | grep -c "^AI_API_KEY="
0
(종료 코드 1)

$ systemctl is-active nginx
active

$ curl -sS -I http://localhost | head -n 1
HTTP/1.1 200 OK
```

### 남은 것과 사라진 것

| 확인한 것 | 끄기 전 | 다시 켠 뒤 | 결과 |
|---|---|---|---|
| 인스턴스 ID | `i-0dad1214d591ab950` | `i-0dad1214d591ab950` | 남음 |
| EBS 볼륨 ID와 생성 시각 | `vol-07a97d3fa19c05a5e` (`05:56:44+00:00`) | `vol-07a97d3fa19c05a5e` (`05:56:44+00:00`, 꺼진 동안도 `in-use`) | 남음 |
| 디스크의 파일 `~/on-disk.txt` | `disk 2026-12-31T06:00:39+00:00` | `disk 2026-12-31T06:00:39+00:00` | 남음 |
| 메모리의 파일 `/dev/shm/in-memory.txt` | `memory 2026-12-31T06:00:39+00:00` | `No such file or directory` | 사라짐 |
| 직접 띄운 프로세스 `sleep` | `2190 sleep 86400` | 없음 (종료 코드 1) | 사라짐 |
| 셸에서 export한 `AI_API_KEY` | `1` (현재 셸 메모리에 존재) | `0` (새 셸에 없음) | 사라짐 |
| Nginx와 HTTP 응답 | `active`, `HTTP/1.1 200 OK` | `active`, `HTTP/1.1 200 OK` (`systemctl enable` 덕분에 자동 기동) | 남음 |
| 사설 IPv4 주소 (`hostname`) | `172.31.42.65` (`ip-172-31-42-65`) | `172.31.42.65` (`ip-172-31-42-65`) | 남음 |
| 공인 IPv4 주소 | `15.164.217.149` (2.2에 기록) | `13.125.216.39` ([체크리스트](cleanup-checklist.md)에 기록) | 바뀜 (끄면 `None`으로 반환 후 재할당) |
| `LaunchTime` / 부팅 시각(`uptime -s`) | `2026-12-31T05:56:43+00:00` / `05:56:53` | `2026-12-31T06:01:23+00:00` / `06:01:29` | 바뀜 |

### 서버를 오래 켜 둘 때 먼저 확인할 것

1. **데이터 영속성**: 메모리(`/dev/shm`, 셸 환경변수)에 둔 값은 재시작하면 바로 사라지므로, 보존해야 하는 데이터는 EBS 디스크나 외부 저장소에 두고 백업 정책을 확인합니다.
2. **재부팅 후 서비스 자동 시작**: `nohup`으로 직접 띄운 `sleep`은 사라졌고 `systemctl enable`한 Nginx만 살아났습니다. 장시간 운영하는 프로세스는 systemd 서비스로 등록해 장애나 재부팅 뒤 자동으로 다시 뜨는지 확인합니다.
3. **주소 변경 영향**: 인스턴스를 껐다 켜면 자동 할당 공인 IPv4 주소가 바뀝니다(`15.164.217.149` → `13.125.216.39`). 외부에서 접속해야 하는 주소라면 고정 IP(탄력적 IP)나 도메인(DNS)·로드밸런서 연동 여부를 먼저 확인합니다.
4. **지속 과금과 예산·보안**: 인스턴스를 꺼 두기만 해도 EBS 볼륨(`in-use`) 요금은 계속 나가고, 켜 둔 동안에는 EC2·공인 IPv4 요금과 `t3.micro` CPU 크레딧 기준선 초과 여부를 함께 살펴야 합니다. 또한 보안 그룹에 불필요한 포트가 열려 있지 않은지, 임시 키나 환경변수가 남아 있지 않은지 점검합니다.
