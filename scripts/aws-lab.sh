#!/usr/bin/env bash
# AWS CloudShell에서 실습 자원을 만들고, 조회하고, 지웁니다.
# 실행한 명령과 출력은 ~/codyssey-3-1.log 에도 남습니다. 내 공인 IP는 <MY_IP>로 가립니다.
set -euo pipefail

export AWS_REGION=ap-northeast-2 AWS_DEFAULT_REGION=ap-northeast-2 AWS_PAGER=""

TAG=codyssey-3-1
KEY_NAME=codyssey-3-1-key
SG_NAME=codyssey-3-1-sg
UBUNTU_OWNER=099720109477 # Ubuntu를 만드는 Canonical의 AWS 계정
UBUNTU_NAME='ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*'

STATE_FILE="$HOME/codyssey-3-1.env"
LOG_FILE="$HOME/codyssey-3-1.log"
INSTANCE_ID="" VOLUME_ID="" SG_ID="" MASK_IPS=""

usage() {
    cat <<'TEXT'
사용법: bash scripts/aws-lab.sh <명령>

  identity          지금 로그인한 계정 번호와 사용자 ARN 확인
  create <내 IP>    보안 그룹과 t3.micro 인스턴스 1대 생성
  allow-ip <내 IP>  내 IP가 바뀌었을 때 SSH 허용 출처 교체
  show              만든 자원의 식별자, 생성 시각, 상태 조회
  restart           (보너스) 인스턴스를 껐다가 다시 켜고 전후 비교
  cleanup           인스턴스, 키페어, 보안 그룹 삭제
  verify            삭제한 뒤 남은 자원 조회
  events            CloudTrail에서 생성, 종료 이벤트 조회
TEXT
}

die() { echo "[중단] $*" >&2; exit 1; }

save_state() {
    printf 'INSTANCE_ID=%q\nVOLUME_ID=%q\nSG_ID=%q\nMASK_IPS=%q\n' \
        "$INSTANCE_ID" "$VOLUME_ID" "$SG_ID" "$MASK_IPS" > "$STATE_FILE"
}

# 명령을 화면에 적은 다음 실행합니다. 그대로 복사해 다시 실행할 수 있습니다.
run() {
    local word line='$'
    for word in "$@"; do
        if [[ $word == *"'"* ]]; then word="\"$word\""
        elif [[ ! $word =~ ^[A-Za-z0-9_./:=,@+-]+$ ]]; then word="'$word'"; fi
        line+=" $word"
    done
    printf '\n%s\n' "$line"
    "$@"
}

mask() {
    local ip args=(-e '')
    for ip in $MASK_IPS; do args+=(-e "s/${ip//./\\.}/<MY_IP>/g"); done
    sed -u "${args[@]}"
}

check_ip() {
    local octet
    [[ ${1:-} =~ ^([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})$ ]] ||
        die "내 공인 IPv4 주소를 숫자로 적으세요. 예: create 203.0.113.10"
    for octet in "${BASH_REMATCH[@]:1}"; do
        ((10#$octet <= 255)) || die "올바른 IPv4 주소가 아닙니다."
    done
    [[ ! $1 =~ ^(0|10|127)\. && ! $1 =~ ^192\.168\. && ! $1 =~ ^172\.(1[6-9]|2[0-9]|3[01])\. ]] ||
        die "공유기 안쪽 주소입니다. 내 PC에서 curl https://checkip.amazonaws.com 으로 나온 주소를 적으세요."
}

need_instance() { [[ -n $INSTANCE_ID ]] || die "기록된 인스턴스가 없습니다. create를 먼저 실행하세요."; }

refuse_root() {
    local arn
    arn=$(aws sts get-caller-identity --query Arn --output text)
    [[ $arn != *:root ]] || die "루트 사용자입니다. 실습용 IAM 사용자로 다시 로그인하세요."
}

identity() {
    echo "리전: $AWS_REGION"
    run aws sts get-caller-identity
    refuse_root
}

set_ssh_source() {
    local cidr found=""
    for cidr in $(aws ec2 describe-security-groups --group-ids "$SG_ID" \
        --query 'SecurityGroups[0].IpPermissions[].IpRanges[].CidrIp' --output text); do
        if [[ $cidr == "$1/32" ]]; then found=1; continue; fi
        run aws ec2 revoke-security-group-ingress --group-id "$SG_ID" --protocol tcp --port 22 --cidr "$cidr" --output text
    done
    [[ -n $found ]] ||
        run aws ec2 authorize-security-group-ingress --group-id "$SG_ID" --protocol tcp --port 22 --cidr "$1/32" --output table
}

create() {
    local running vpc image
    refuse_root
    running=$(aws ec2 describe-instances --query 'Reservations[].Instances[].InstanceId' --output text --filters \
        "Name=tag:Name,Values=$TAG" 'Name=instance-state-name,Values=pending,running,stopping,stopped')
    [[ -z $running ]] || die "실습 인스턴스가 이미 있습니다: $running"
    aws ec2 describe-key-pairs --key-names "$KEY_NAME" > /dev/null ||
        die "콘솔의 EC2 > 키 페어에서 $KEY_NAME 을 먼저 만드세요."

    vpc=$(aws ec2 describe-vpcs --filters Name=is-default,Values=true --query 'Vpcs[0].VpcId' --output text)
    [[ $vpc == vpc-* ]] || die "서울 리전에 기본 VPC가 없습니다."
    SG_ID=$(aws ec2 describe-security-groups --filters "Name=group-name,Values=$SG_NAME" "Name=vpc-id,Values=$vpc" \
        --query 'SecurityGroups[0].GroupId' --output text)
    if [[ $SG_ID != sg-* ]]; then
        run aws ec2 create-security-group --group-name "$SG_NAME" --description 'SSH from my IP only' --vpc-id "$vpc" --output table
        SG_ID=$(aws ec2 describe-security-groups --filters "Name=group-name,Values=$SG_NAME" "Name=vpc-id,Values=$vpc" \
            --query 'SecurityGroups[0].GroupId' --output text)
    fi
    save_state
    set_ssh_source "$1"

    image=$(aws ec2 describe-images --owners "$UBUNTU_OWNER" --filters "Name=name,Values=$UBUNTU_NAME" Name=state,Values=available \
        --query 'sort_by(Images,&CreationDate)[-1].ImageId' --output text)
    [[ $image == ami-* ]] || die "Ubuntu 24.04 이미지를 찾지 못했습니다."
    run aws ec2 describe-images --image-ids "$image" --query 'Images[0].[ImageId,Name]' --output text

    # standard: 기준선을 넘는 CPU 사용분을 추가 요금 대신 속도 제한으로 처리합니다.
    run aws ec2 run-instances --image-id "$image" --count 1 --instance-type t3.micro \
        --key-name "$KEY_NAME" --security-group-ids "$SG_ID" \
        --credit-specification CpuCredits=standard --metadata-options HttpTokens=required \
        --block-device-mappings 'DeviceName=/dev/sda1,Ebs={VolumeSize=8,VolumeType=gp3,DeleteOnTermination=true}' \
        --tag-specifications "ResourceType=instance,Tags=[{Key=Name,Value=$TAG}]" "ResourceType=volume,Tags=[{Key=Name,Value=$TAG}]" \
        --query 'Instances[0].[InstanceId,LaunchTime,State.Name]' --output text
    INSTANCE_ID=$(aws ec2 describe-instances --query 'Reservations[].Instances[].InstanceId' --output text --filters \
        "Name=tag:Name,Values=$TAG" 'Name=instance-state-name,Values=pending,running')
    save_state
    run aws ec2 wait instance-running --instance-ids "$INSTANCE_ID"
    VOLUME_ID=$(aws ec2 describe-volumes --filters "Name=attachment.instance-id,Values=$INSTANCE_ID" \
        --query 'Volumes[0].VolumeId' --output text)
    save_state
    show
}

describe_instance() {
    run aws ec2 describe-instances --instance-ids "$INSTANCE_ID" --output table --query \
        'Reservations[].Instances[].{Id:InstanceId,Type:InstanceType,State:State.Name,LaunchTime:LaunchTime,PublicIp:PublicIpAddress,PrivateIp:PrivateIpAddress}'
}

show() {
    need_instance
    describe_instance
    run aws ec2 describe-instance-credit-specifications --instance-ids "$INSTANCE_ID" --output table \
        --query 'InstanceCreditSpecifications[].{Id:InstanceId,CpuCredits:CpuCredits}'
    run aws ec2 describe-volumes --volume-ids "$VOLUME_ID" --output table \
        --query 'Volumes[].{Id:VolumeId,GiB:Size,Type:VolumeType,State:State,CreateTime:CreateTime}'
    run aws ec2 describe-key-pairs --key-names "$KEY_NAME" --output table \
        --query 'KeyPairs[].{Name:KeyName,Id:KeyPairId,Type:KeyType,CreateTime:CreateTime}'
    run aws ec2 describe-security-groups --group-ids "$SG_ID" --output table \
        --query 'SecurityGroups[].{Id:GroupId,Name:GroupName,Inbound:IpPermissions[].{Protocol:IpProtocol,From:FromPort,To:ToPort,Source:IpRanges[0].CidrIp}}'
}

restart() {
    need_instance
    echo "[1/3] 끄기 전"
    describe_instance
    run aws ec2 stop-instances --instance-ids "$INSTANCE_ID" --output table
    run aws ec2 wait instance-stopped --instance-ids "$INSTANCE_ID"
    echo "[2/3] 꺼진 상태"
    describe_instance
    run aws ec2 describe-volumes --volume-ids "$VOLUME_ID" --output table \
        --query 'Volumes[].{Id:VolumeId,State:State,CreateTime:CreateTime}'
    run aws ec2 start-instances --instance-ids "$INSTANCE_ID" --output table
    run aws ec2 wait instance-running --instance-ids "$INSTANCE_ID"
    echo "[3/3] 다시 켠 뒤"
    describe_instance
}

cleanup() {
    local answer
    need_instance
    echo "삭제 대상: 인스턴스 $INSTANCE_ID, 볼륨 $VOLUME_ID, 키페어 $KEY_NAME, 보안 그룹 $SG_ID"
    echo "되돌릴 수 없습니다. 계속하려면 인스턴스 ID를 그대로 입력하세요."
    read -r answer
    [[ $answer == "$INSTANCE_ID" ]] || die "입력한 값이 달라 아무것도 지우지 않았습니다."
    run aws ec2 terminate-instances --instance-ids "$INSTANCE_ID" --output table
    run aws ec2 wait instance-terminated --instance-ids "$INSTANCE_ID"
    run aws ec2 delete-key-pair --key-name "$KEY_NAME"
    run aws ec2 delete-security-group --group-id "$SG_ID"
    verify
}

# 이름표로 거르지 않고 서울 리전 전체를 조회해, 이름표 없이 남은 자원도 드러나게 합니다.
verify() {
    run aws ec2 describe-instances --output json --query 'Reservations[].Instances[].{Id:InstanceId,State:State.Name}'
    run aws ec2 describe-volumes --output json --query 'Volumes[].{Id:VolumeId,State:State}'
    run aws ec2 describe-key-pairs --output json --query 'KeyPairs[].KeyName'
    run aws ec2 describe-security-groups --output json --query 'SecurityGroups[].{Id:GroupId,Name:GroupName}'
    run aws ec2 describe-addresses --output json --query 'Addresses[].AllocationId'
}

events() {
    need_instance
    run aws cloudtrail lookup-events --output table \
        --lookup-attributes "AttributeKey=ResourceName,AttributeValue=$INSTANCE_ID" --query \
        "Events[?EventName=='RunInstances' || EventName=='TerminateInstances'].{Time:EventTime,Event:EventName,User:Username,Instance:Resources[?ResourceType=='AWS::EC2::Instance']|[0].ResourceName}"
    echo "두 이벤트가 모두 보이지 않으면 몇 분 뒤 다시 실행하세요."
}

# shellcheck source=/dev/null
[[ ! -f $STATE_FILE ]] || source "$STATE_FILE"
command=${1:-help}
case $command in
    create | allow-ip)
        check_ip "${2:-}"
        [[ " $MASK_IPS " == *" $2 "* ]] || MASK_IPS="${MASK_IPS:+$MASK_IPS }$2"
        ;;
    identity | show | restart | cleanup | verify | events) ;;
    *) usage; [[ $command == help ]] && exit 0 || exit 2 ;;
esac

{
    printf '\n===== %s | %s =====\n' "$command" "$(TZ=Asia/Seoul date '+%Y-%m-%d %H:%M:%S KST')"
    case $command in
        create) create "$2" ;;
        allow-ip) [[ -n $SG_ID ]] || die "보안 그룹이 없습니다."; save_state; set_ssh_source "$2" ;;
        *) "$command" ;;
    esac
} 2>&1 | mask | tee -a "$LOG_FILE"
