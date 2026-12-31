# 클라우드 자원 점검 및 정리 체크리스트

식별자는 [실행 기록](run-log.md)과 똑같이 적었습니다. 공인 IPv4 주소만 예외로, 보너스 과제에서 인스턴스를 다시 켠 뒤 새로 할당된 값(`13.125.216.39`)을 적었습니다.

## 1. 자원 목록

| 자원 | 식별자 | 생성 시각 | 과금 시작 시점 | 정리 후 조회 결과 |
|---|---|---|---|---|
| EC2 인스턴스 | `i-0dad1214d591ab950` | `2026-12-31T05:56:43+00:00` | `running` 상태가 된 때부터 초 단위. 켤 때마다 최소 60초 | `terminated` (종료됨) |
| 키페어 | `key-0493d2b270c12d59c` (`codyssey-3-1-key`) | `2026-12-31T05:56:29.207000+00:00` | 요금 없음 | 0개 (`[]`, 로컬 `.pem` 파일도 삭제) |
| EBS 볼륨 (gp3, 8GiB) | `vol-07a97d3fa19c05a5e` | `2026-12-31T05:56:44.609000+00:00` | 볼륨이 만들어진 때부터 삭제할 때까지. 인스턴스를 꺼도 계속 | 0개 (`[]`, 인스턴스 종료와 함께 자동 삭제) |
| 보안 그룹 | `sg-0c23ba249f483b492` (`codyssey-3-1-sg`) | 해당 없음 | 요금 없음 | 삭제됨 (기본 그룹 `default`만 남음) |
| 공인 IPv4 주소 | `13.125.216.39` | 해당 없음 | 인스턴스에 할당된 때부터 초 단위, 최소 60초. 인스턴스를 끄면 반환 | 인스턴스 종료(`terminated`)로 반환됨 (탄력적 IP `[]`) |

- **생성 시각** — 인스턴스를 껐다가 켜면 `LaunchTime`이 다시 켠 시각(`2026-12-31T06:01:23+00:00`)으로 바뀝니다. 표에는 처음 생성된 시각(`2026-12-31T05:56:43+00:00`, CloudTrail `RunInstances` 시각과 일치)을 적었습니다.
- **해당 없음** — 보안 그룹과 자동 할당된 공인 IPv4 주소는 조회 결과에 생성 시각이 제공되지 않습니다.
- 추가로 생성한 AWS 자원은 없습니다.

## 2. 비용 조사

서울 리전(`ap-northeast-2`) Linux 온디맨드 요금입니다. 2026년 12월 31일에 AWS 요금표에서 확인했습니다. 세금은 넣지 않았습니다.

| 자원 | 단가 (USD) | 2시간 켜 두면 | 30일 켜 두면 | 끈 채로 30일 두면 |
|---|---:|---:|---:|---:|
| t3.micro | 시간당 0.013 | 0.026 | 9.36 | 0 |
| 공인 IPv4 주소 | 시간당 0.005 | 0.010 | 3.60 | 0 |
| gp3 8GiB | GB·월당 0.0912 | 0.002 | 0.73 | 0.73 |
| **합계** | | **약 0.04** | **약 13.69** | **약 0.73** |

- 이번 실습은 **무료 플랜(Free Plan)** 계정에서 총 약 **5분 26초**(14:56:43 ~ 15:02:09 KST) 동안만 인스턴스를 실행한 뒤 즉시 종료·삭제했습니다. 온디맨드 환산 사용량도 약 0.002달러 수준이며 무료 플랜 크레딧 안에서 처리됩니다.
- 끈 인스턴스는 사용 요금이 멈추지만 EBS 디스크 요금은 남습니다. **중지는 정리가 아닙니다.**
- `t3.micro`의 기준선은 vCPU당 10%입니다. 기본값인 Unlimited 모드에서 평균 사용량이 기준선을 넘으면 Linux 기준 vCPU 시간당 0.05달러가 더 붙을 수 있습니다. 이 실습은 `CpuCredits=standard`로 만들어 추가 요금 대신 속도가 제한되도록 했습니다.
- 무료 플랜에서는 요금이 크레딧에서 차감되고, 크레딧을 모두 쓰거나 가입 후 6개월이 지나면 플랜이 끝납니다. 유료 플랜은 크레딧을 넘는 금액이 청구됩니다.

출처: [EC2 상태별 과금](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-instance-lifecycle.html) · [EC2 요금](https://aws.amazon.com/ec2/pricing/on-demand/) · [EBS 요금](https://aws.amazon.com/ebs/pricing/) · [공인 IPv4 요금](https://aws.amazon.com/vpc/pricing/) · [버스트 기준선](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/burstable-credits-baseline-concepts.html) · [무료 플랜](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html)

## 3. 정리

```text
$ bash scripts/aws-lab.sh cleanup

===== cleanup | 2026-12-31 15:02:08 KST =====
삭제 대상: 인스턴스 i-0dad1214d591ab950, 볼륨 vol-07a97d3fa19c05a5e, 키페어 codyssey-3-1-key, 보안 그룹 sg-0c23ba249f483b492
되돌릴 수 없습니다. 계속하려면 인스턴스 ID를 그대로 입력하세요.

$ aws ec2 terminate-instances --instance-ids i-0dad1214d591ab950 --output table
-------------------------------
|     TerminateInstances      |
+-----------------------------+
||   TerminatingInstances    ||
|+---------------------------+|
||        InstanceId         ||
|+---------------------------+|
||  i-0dad1214d591ab950      ||
|+---------------------------+|
|||      CurrentState       |||
||+-------+-----------------+||
||| Code  |      Name       |||
||+-------+-----------------+||
|||  32   |  shutting-down  |||
||+-------+-----------------+||
|||      PreviousState      |||
||+---------+---------------+||
|||  Code   |     Name      |||
||+---------+---------------+||
|||  16     |  running      |||
||+---------+---------------+||

$ aws ec2 wait instance-terminated --instance-ids i-0dad1214d591ab950

$ aws ec2 delete-key-pair --key-name codyssey-3-1-key
{
    "Return": true,
    "KeyPairId": "key-0493d2b270c12d59c"
}

$ aws ec2 delete-security-group --group-id sg-0c23ba249f483b492
{
    "Return": true,
    "GroupId": "sg-0c23ba249f483b492"
}
```

로컬에 저장한 프라이빗 키 파일도 삭제했습니다.

```text
$ rm -f ~/.ssh/codyssey-3-1-key.pem
$ ls -la ~/.ssh/codyssey-3-1-key.pem
ls: cannot access '/home/timmy/.ssh/codyssey-3-1-key.pem': No such file or directory
```

- [x] 인스턴스 종료, 상태 `terminated` 확인
- [x] 볼륨 목록 0개 확인 (인스턴스와 함께 자동 삭제)
- [x] 클라우드의 키페어 삭제 (`key-0493d2b270c12d59c`)
- [x] 보안 그룹 `codyssey-3-1-sg` (`sg-0c23ba249f483b492`) 삭제 (`default`만 남음)
- [x] 탄력적 IP 0개 확인
- [x] 내 PC의 키 파일(`~/.ssh/codyssey-3-1-key.pem`) 삭제
- [x] 인스턴스 내 환경변수 제거 및 키 흔적 파일 0개 확인

## 4. 정리 후 다시 조회

`cleanup`과 별도로 다시 실행해 서울 리전 전체 자원을 조회한 결과입니다.

```text
$ bash scripts/aws-lab.sh verify

===== verify | 2026-12-31 15:02:49 KST =====

$ aws ec2 describe-instances --output json --query 'Reservations[].Instances[].{Id:InstanceId,State:State.Name}'
[
    {
        "Id": "i-0dad1214d591ab950",
        "State": "terminated"
    }
]

$ aws ec2 describe-volumes --output json --query 'Volumes[].{Id:VolumeId,State:State}'
[]

$ aws ec2 describe-key-pairs --output json --query 'KeyPairs[].KeyName'
[]

$ aws ec2 describe-security-groups --output json --query 'SecurityGroups[].{Id:GroupId,Name:GroupName}'
[
    {
        "Id": "sg-0da7bd7082e8c1342",
        "Name": "default"
    }
]

$ aws ec2 describe-addresses --output json --query 'Addresses[].AllocationId'
[]
```

공인 IPv4 주소는 조회할 목록이 없어 인스턴스의 종료(`terminated`) 상태와 탄력적 IP 0개로 대신 확인했습니다.

## 5. CloudTrail 이벤트

```text
$ bash scripts/aws-lab.sh events

===== events | 2026-12-31 15:04:27 KST =====

$ aws cloudtrail lookup-events --output table --lookup-attributes AttributeKey=ResourceName,AttributeValue=i-0dad1214d591ab950 --query "Events[?EventName=='RunInstances' || EventName=='TerminateInstances'].{Time:EventTime,Event:EventName,User:Username,Instance:Resources[?ResourceType=='AWS::EC2::Instance']|[0].ResourceName}"
---------------------------------------------------------------------------------------------
|                                       LookupEvents                                        |
+--------------------+-----------------------+-----------------------------+----------------+
|        Event       |       Instance        |            Time             |     User       |
+--------------------+-----------------------+-----------------------------+----------------+
|  TerminateInstances|  i-0dad1214d591ab950  |  2026-12-31T15:02:09+09:00  |  practice-user |
|  RunInstances      |  i-0dad1214d591ab950  |  2026-12-31T14:56:43+09:00  |  practice-user |
+--------------------+-----------------------+-----------------------------+----------------+
두 이벤트가 모두 보이지 않으면 몇 분 뒤 다시 실행하세요.
```

| 이벤트 | 시각 (KST) | 사용자 | 인스턴스 ID |
|---|---|---|---|
| `RunInstances` | `2026-12-31T14:56:43+09:00` | `practice-user` | `i-0dad1214d591ab950` |
| `TerminateInstances` | `2026-12-31T15:02:09+09:00` | `practice-user` | `i-0dad1214d591ab950` |
