# 클라우드 자원 점검 및 정리 체크리스트

식별자는 [실행 기록](run-log.md)과 똑같이 적습니다. 공인 IPv4 주소만 예외로, 보너스에서 다시 켠 뒤의 값을 적습니다. `⏳`는 아직 실습하지 않은 자리입니다.

## 1. 자원 목록

| 자원 | 식별자 | 생성 시각 | 과금 시작 시점 | 정리 후 조회 결과 |
|---|---|---|---|---|
| EC2 인스턴스 | ⏳ | ⏳ | `running` 상태가 된 때부터 초 단위. 켤 때마다 최소 60초 | ⏳ |
| 키페어 | ⏳ | ⏳ | 요금 없음 | ⏳ |
| EBS 볼륨 (gp3, 8GiB) | ⏳ | ⏳ | 볼륨이 만들어진 때부터 삭제할 때까지. 인스턴스를 꺼도 계속 | ⏳ |
| 보안 그룹 | ⏳ | 해당 없음 | 요금 없음 | ⏳ |
| 공인 IPv4 주소 | ⏳ | 해당 없음 | 인스턴스에 할당된 때부터 초 단위, 최소 60초. 인스턴스를 끄면 반환 | ⏳ |

- **생성 시각** — 인스턴스를 껐다가 켜면 `LaunchTime`이 다시 켠 시각으로 바뀝니다. 처음 만든 시각은 `create` 직후 출력이나 CloudTrail의 `RunInstances` 시각에서 옮깁니다.
- **해당 없음** — 보안 그룹과 자동 할당된 공인 IPv4 주소는 조회 결과에 생성 시각이 나오지 않습니다.
- 추가로 만든 자원이 있으면 행을 더합니다.

## 2. 비용 조사

서울 리전 Linux 온디맨드 요금입니다. 2026년 12월 31일에 AWS 요금표에서 확인했습니다. 세금은 넣지 않았습니다.

| 자원 | 단가 (USD) | 2시간 켜 두면 | 30일 켜 두면 | 끈 채로 30일 두면 |
|---|---:|---:|---:|---:|
| t3.micro | 시간당 0.013 | 0.026 | 9.36 | 0 |
| 공인 IPv4 주소 | 시간당 0.005 | 0.010 | 3.60 | 0 |
| gp3 8GiB | GB·월당 0.0912 | 0.002 | 0.73 | 0.73 |
| **합계** | | **약 0.04** | **약 13.69** | **약 0.73** |

- 끈 인스턴스는 사용 요금이 멈추지만 디스크 요금은 남습니다. **중지는 정리가 아닙니다.**
- t3.micro의 기준선은 vCPU당 10%입니다. Unlimited 모드에서 평균 사용량이 기준선을 넘으면 Linux 기준 vCPU 시간당 0.05달러가 더 붙을 수 있습니다. 이 실습은 `CpuCredits=standard`로 만들어 추가 요금 대신 속도가 제한되도록 했습니다.
- 무료 플랜에서는 요금이 크레딧에서 차감되고, 크레딧을 모두 쓰거나 가입 후 6개월이 지나면 플랜이 끝납니다. 유료 플랜은 크레딧을 넘는 금액이 청구됩니다.

출처: [EC2 상태별 과금](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-instance-lifecycle.html) · [EC2 요금](https://aws.amazon.com/ec2/pricing/on-demand/) · [EBS 요금](https://aws.amazon.com/ebs/pricing/) · [공인 IPv4 요금](https://aws.amazon.com/vpc/pricing/) · [버스트 기준선](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/burstable-credits-baseline-concepts.html) · [무료 플랜](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html)

## 3. 정리

```text
$ bash scripts/aws-lab.sh cleanup
⏳
```

- [ ] 인스턴스 종료, 상태 `terminated` 확인
- [ ] 볼륨 목록 0개 확인 (인스턴스와 함께 자동 삭제)
- [ ] 클라우드의 키페어 삭제
- [ ] 보안 그룹 `codyssey-3-1-sg` 삭제 (`default`는 원래 있던 그룹이라 남음)
- [ ] 탄력적 IP 0개 확인
- [ ] 내 PC의 키 파일 삭제
- [ ] AI Studio에서 실습용 API 키 삭제

## 4. 정리 후 다시 조회

`cleanup`과 별도로 다시 실행한 결과입니다. 이름표로 거르지 않고 서울 리전 전체를 조회합니다.

```text
$ bash scripts/aws-lab.sh verify
⏳
```

공인 IPv4 주소는 조회할 목록이 없어 인스턴스의 종료 상태로 대신 확인합니다.

## 5. CloudTrail 이벤트

```text
$ bash scripts/aws-lab.sh events
⏳
```

| 이벤트 | 시각 | 사용자 | 인스턴스 ID |
|---|---|---|---|
| `RunInstances` | ⏳ | ⏳ | ⏳ |
| `TerminateInstances` | ⏳ | ⏳ | ⏳ |
