#!/usr/bin/env bash
# EC2 인스턴스 안에서 실행합니다. 명령과 출력은 ~/server-lab.log 에도 남습니다.
# shellcheck disable=SC2016  # 화면에 적은 뒤 bash -c로 실행하므로 여기서는 펼치지 않습니다.
set -euo pipefail
cd "$(dirname "$0")/.."

usage() {
    cat <<'TEXT'
사용법: bash scripts/server-lab.sh <명령>

  where        접속한 곳이 EC2 인스턴스 안인지 확인
  web          Nginx 설치, 페이지 배치, HTTP 응답 확인
  key-traces   파일과 셸 기록에 API 키 값이 남았는지 검사
  mark         (보너스) 끄기 전에 비교용 흔적 남기기
  state        (보너스) 흔적과 서버 상태 확인. 끄기 전과 켠 뒤에 한 번씩 실행
TEXT
}

run() { printf '\n$ %s\n' "$1"; bash -c "$1"; }
# 실패하는 것도 관찰 대상일 때 사용합니다.
try() { run "$1" || echo "(종료 코드 $?)"; }

where() {
    run 'hostname'
    run 'whoami'
    run 'grep PRETTY_NAME /etc/os-release'
    run 'python3 --version'
    # 인스턴스 안에서만 열리는 주소입니다. 임시 토큰을 받은 다음 내 ID를 묻습니다.
    try 'TOKEN=$(curl -sf -m 3 -X PUT http://169.254.169.254/latest/api/token -H "X-aws-ec2-metadata-token-ttl-seconds: 60") && curl -sf -m 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id && echo'
}

web() {
    echo "[1/3] 설치 전"
    try 'curl -sS -I http://localhost'
    echo "[2/3] 설치와 페이지 배치"
    run 'sudo apt-get update -qq'
    run 'sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq nginx > /dev/null'
    run 'sudo install -m 644 web/index.html /var/www/html/index.html'
    run 'sudo systemctl enable --now nginx'
    echo "[3/3] 응답 확인"
    run 'systemctl is-active nginx'
    run 'curl -sS -I http://localhost'
    run 'curl -sS http://localhost | grep "<h1>"'
}

key_traces() {
    [[ -n ${AI_API_KEY:-} ]] || { echo "AI_API_KEY가 없습니다. unset 하기 전에 실행하세요."; exit 2; }
    local found
    # 키를 명령 인자로 넘기면 ps에 보이므로 파일처럼 읽힙니다.
    found=$(grep -rlF -f <(printf '%s\n' "$AI_API_KEY") "$HOME" /tmp /var/www 2>/dev/null | sort -u || true)
    if [[ -z $found ]]; then echo "키 값이 남은 파일: 0개"; return; fi
    echo "키 값이 남은 파일: $(wc -l <<< "$found")개"
    echo "$found"
    exit 1
}

mark() {
    run 'echo "disk $(date -Is)" | tee ~/on-disk.txt'
    run 'echo "memory $(date -Is)" | tee /dev/shm/in-memory.txt'
    run 'nohup sleep 86400 > /dev/null 2>&1 & echo "started"'
}

state() {
    run 'uptime -s'
    run 'hostname'
    try 'cat ~/on-disk.txt'
    try 'cat /dev/shm/in-memory.txt'
    try 'pgrep -a -x sleep'
    try 'printenv | grep -c "^AI_API_KEY="'
    try 'systemctl is-active nginx'
    try 'curl -sS -I http://localhost | head -n 1'
}

case ${1:-help} in
    where | web | mark | state) { printf '\n===== %s | %s =====\n' "$1" "$(TZ=Asia/Seoul date '+%Y-%m-%d %H:%M:%S KST')"; "$1"; } 2>&1 | tee -a ~/server-lab.log ;;
    key-traces) key_traces 2>&1 | tee -a ~/server-lab.log ;;
    help) usage ;;
    *) usage; exit 2 ;;
esac
