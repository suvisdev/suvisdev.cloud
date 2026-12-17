# k8s 매니페스트 — 구 docker-compose.yaml 대체 (2026-09-07)

구 `docker-compose.yaml`(nginx·certbot·backend·auth·db·redis·pgadmin·cloudflared·neo4j)을
쿠버네티스 매니페스트로 전환한 것. **데스크톱(로컬 개발)은 이 WSL2에 직접 설치한
k3s를 쓰고, 노트북(프로덕션) 컷오버 때 같은 매니페스트를 재사용한다.**
(Docker Desktop의 Kubernetes 토글은 쓰지 않는다 — 켜지 말 것, RAM만 소모.)

## k3s 설치 (1회)

```bash
# systemd가 PID 1인 WSL2 배포판에서 (이 데스크톱 확인됨)
curl -sfL https://get.k3s.io | sudo sh -s - --write-kubeconfig-mode 644
# kubectl이 k3s를 보게 (셸 프로필에 추가)
echo 'export KUBECONFIG=/etc/rancher/k3s/k3s.yaml' >> ~/.bashrc
```

- Traefik(Ingress)·ServiceLB(LoadBalancer)·local-path(StorageClass) 내장 —
  별도 컨트롤러 설치 없음.
- 제거는 `k3s-uninstall.sh` 하나로 끝(데이터 포함 전부 삭제되니 주의).

## 첫 배포

```bash
# 1. 이미지 빌드 + k3s containerd로 import (k3s는 도커와 이미지 저장소가 분리돼 있다)
docker build -t suvisdev-app:latest ./suvisdev
docker save suvisdev-app:latest | sudo k3s ctr images import -
# 2. 배포 (Secret 생성 + 전체 apply)
./k8s/deploy.sh
# 3. 확인
kubectl -n suvisdev get pods -w
```

이후 코드 변경 배포는 `./k8s/deploy.sh --build` 한 방(빌드→import→apply→rollout).

### `sudo k3s ctr images import` 비번 없이 (선택, 배포 매끄럽게)

`deploy.sh --build`의 `sudo k3s ctr images import`가 매번 비밀번호를 물어
`!`(TTY 없음) 실행을 막는다. 그 한 명령만 NOPASSWD로 열면 배포가 비대화식으로
돈다(2026-09-09 결정, 옵션 B — 불변 이미지 방식 유지, hostPath 코드 마운트는
`.env` override 문제로 폐기). 머신마다 1회:

```bash
K3S=$(command -v k3s)   # 보통 /usr/local/bin/k3s
echo "$USER ALL=(root) NOPASSWD: $K3S ctr images import *" | sudo tee /etc/sudoers.d/k3s-image-import
sudo chmod 0440 /etc/sudoers.d/k3s-image-import
sudo visudo -c          # 문법 검증(반드시 OK 확인)
```

범위는 `k3s ctr images import`(로컬 이미지 import) 한 서브커맨드뿐 — 전체
`k3s`/`sudo`가 아니다. 이후 `deploy.sh --build`가 비번 프롬프트 없이 완주한다.

## CI/CD (2026-10-01)

| 워크플로 | 러너 | 언제 | 하는 일 |
|---|---|---|---|
| `backend-ci.yml` | GitHub(ubuntu) | PR·main push(`suvisdev/`·`k8s/`) | ruff·mypy·import-linter·pytest |
| `frontend-ci.yml` | GitHub(ubuntu) | PR·main push(`suvis/`) | pnpm 10 install·type-check·lint (배포는 Vercel 연동) |
| `backend-deploy.yml` | **노트북 셀프호스티드**(라벨 `prod`, 유일) | main의 backend-ci 성공 / 수동 | 노트북 `deploy.sh --external-db --build` → 외부 200 확인(2026-11-08부터 노트북 한 대뿐) |

**main에 백엔드가 머지되면 자동 배포된다.** 손으로 `deploy.sh`를 돌릴 일은 Secret만 바꿀 때
(`.env` 수정 후 `./k8s/deploy.sh --external-db`)나 러너가 죽었을 때뿐이다. 수동 재배포는
GitHub Actions → backend-deploy → Run workflow.

**머지는 PR의 CI가 등록·통과한 뒤에 한다** — 10-05 #171을 CI 등록 전에 머지해 main CI가 취소됐고 재실행으로 복구했다.

- 운영 서버는 NAT 뒤라 GitHub이 접속 못 한다 → 서버의 러너가 GitHub에 붙어 잡을 받는다. 저장소가
  비공개라 외부 PR은 러너에서 돌 수 없고, PR 검사는 전부 GitHub 러너에서 돈다.
- 코드는 잡의 체크아웃(CI 통과 커밋), 데이터·`.env`는 `SUVISDEV_DATA_ROOT`(러너 `~/actions-runner/.env`)가
  가리키는 운영 저장소. hostPath가 `DirectoryOrCreate`라 경로가 틀리면 빈 폴더가 조용히 붙는다 —
  deploy.sh가 `datasets`가 없으면 중단한다. 개발 중인 그 저장소의 브랜치는 건드리지 않는다.

러너 설치(서버마다 1회, 집 데스크톱으로 옮길 때도 동일):

```bash
V=$(gh api repos/actions/runner/releases/latest --jq .tag_name | sed 's/^v//')
mkdir -p ~/actions-runner && cd ~/actions-runner
curl -fsSL -o r.tgz "https://github.com/actions/runner/releases/download/v$V/actions-runner-linux-x64-$V.tar.gz" && tar xzf r.tgz && rm r.tgz
T=$(gh api -X POST repos/suvisdev/suvisdev.cloud/actions/runners/registration-token --jq .token)
./config.sh --url https://github.com/suvisdev/suvisdev.cloud --token "$T" --name "$(hostname)" --labels prod --work _work --unattended --replace
echo "SUVISDEV_DATA_ROOT=$HOME/projects/suvisdev" >> .env
# 상시 실행: systemd 유저 서비스(lora-server와 같은 방식, linger 필요)
mkdir -p ~/.config/systemd/user && cat > ~/.config/systemd/user/actions-runner.service <<'UNIT'
[Unit]
Description=GitHub Actions runner (label prod)
After=network-online.target
[Service]
WorkingDirectory=%h/actions-runner
ExecStart=%h/actions-runner/run.sh
Restart=always
RestartSec=10
KillMode=process
[Install]
WantedBy=default.target
UNIT
systemctl --user daemon-reload && systemctl --user enable --now actions-runner
loginctl show-user "$USER" -p Linger   # Linger=yes 여야 로그아웃·재부팅 후에도 돈다
```

전제: 사용자가 `docker` 그룹, `sudo k3s ...`가 NOPASSWD(비대화식 서비스라 비번을 못 친다).
서버를 옮기면 옛 러너는 `./config.sh remove --token <제거 토큰>`으로 빼야 두 서버가 같은 잡을 다투지 않는다.

## compose → k8s 대응표

| 구 compose | k8s | 접근 |
|-----------|-----|------|
| `db` (pgvector) | StatefulSet + PVC(local-path) | `localhost:5432` (ServiceLB) |
| `redis` | Deployment + PVC | `localhost:6379` |
| `backend` | Deployment (initContainer로 db/redis 대기) | `localhost:8000` |
| `auth` | Deployment (같은 이미지, command만 교체) | `localhost:9000` |
| `pgadmin` | Deployment, **기본 꺼짐**(replicas 0) | 켜면 `localhost:5050` |
| `neo4j` | **삭제(2026-09-29)** — 읽는 코드·데이터 없음, 쓰지 않기로 결정 | — |
| `cloudflared` | Deployment, **기본 꺼짐 — 노트북 전용, 데스크톱에서 켜지 말 것** | — |
| `nginx` + `certbot` | `ingress.yaml` (k3s 내장 Traefik; TLS는 Cloudflare가 종단) | — |
| `env_file: suvisdev/.env` | Secret `suvisdev-env` (deploy.sh가 매번 갱신) | — |
| 바인드 마운트 (datasets·crawled) | hostPath — 노드가 이 WSL이라 저장소 경로 그대로 | — |
| `extra_hosts: host.docker.internal` | hostAliases → `10.42.0.1`(flannel cni0 = 호스트) | — |

꺼진 것 켜기: `kubectl -n suvisdev scale deploy/<이름> --replicas=1`

## 자주 쓰는 명령

```bash
kubectl -n suvisdev get pods                       # 상태
kubectl -n suvisdev logs -f deploy/backend         # 로그 (구 docker logs -f)
kubectl -n suvisdev exec -it deploy/backend -- sh  # 셸 (구 docker exec)
kubectl -n suvisdev rollout restart deploy/backend # 재시작
kubectl -n suvisdev scale deploy/backend --replicas=0  # 내리기(리소스 회수)
sudo k3s ctr images ls | grep suvisdev             # import된 이미지 확인
```

## 구 compose 볼륨의 DB 데이터 이전 (필요할 때만)

구 도커 볼륨(`suvisdevcloud_db_data` 등)은 지우지 않고 남겨뒀다. 데이터가 필요하면:

```bash
# 구 볼륨을 임시 컨테이너로 띄워 덤프
docker run -d --name olddb -v suvisdevcloud_db_data:/var/lib/postgresql/data \
  -e POSTGRES_PASSWORD=unused pgvector/pgvector:pg16
docker exec olddb pg_dumpall -U <POSTGRES_USER> > /tmp/old_db.sql
docker rm -f olddb
# k3s db로 복원
kubectl -n suvisdev exec -i db-0 -- psql -U <POSTGRES_USER> -d postgres < /tmp/old_db.sql
```

## 노트북(프로덕션) k3s 컷오버 — 단계별 계획

데스크톱(개발)은 데이터가 덤프 한 번이면 복구되므로 db·redis를 클러스터 안에
넣었지만, **노트북은 프로덕션 데이터가 살아 있으므로 컴퓨트와 상태를 동시에
옮기지 않는다**:

1. **1단계 — 앱만 k3s로**: backend·auth·cloudflared만 파드로. db·redis는 기존
   도커 컨테이너 그대로 두고, `external-db-redis.yaml`(셀렉터 없는 Service +
   EndpointSlice → `10.42.0.1`)로 연결한다. `deploy.sh --external-db`가 db.yaml·
   redis.yaml 대신 이 파일과 ingress.yaml을 apply한다. Service 이름이 `db`/`redis`라
   연결 문자열이 compose 시절과 같고 앱 수정이 없다(ExternalName은 CNAME 방식이라
   IP를 못 가리켜 못 씀). 절차는 아래 "노트북 1단계 실행 절차".
2. **2단계 — redis 이관**: 캐시라 날아가도 안전한 것부터 StatefulSet/PVC 연습.
3. **3단계 — db(pgvector) 판단**: 단일 노드에선 local-path PVC도 결국 같은
   디스크라 실익이 작다. 끝까지 밖에 둬도 무방(상용에서도 흔한 구성).

### 노트북 1단계 실행 절차 (2026-09-07 컷오버 완료 — 재현·롤백용 기록)

사전 확인된 전제(09-07 실측): systemd PID 1, RAM 15GB, 도커 네이티브(Desktop 아님),
db·redis가 `0.0.0.0:5432/6379`로 노출, lora-server·Ollama가 `0.0.0.0` 바인딩,
`.env`에 따옴표 값 없음, `suvisdev-app:latest` 이미지 빌드돼 있음.

```bash
# 0. (pull 직후) compose 파일 로컬 복구 — 롤백·운영 수단. untracked로 남겨둔다
git show c8e09fa:docker-compose.yaml > docker-compose.yaml

# 1. k3s 설치. --disable servicelb: 호스트 80/443(nginx)·5432/6379(도커)와 포트를
#    다투지 않게 ServiceLB를 끈다. LoadBalancer 타입 Service는 <pending>으로 남지만
#    cloudflared→Traefik→backend가 전부 ClusterIP라 동작엔 무관. LAN 노출도 없어진다.
curl -sfL https://get.k3s.io | sudo sh -s - --write-kubeconfig-mode 644 --disable servicelb
echo 'export KUBECONFIG=/etc/rancher/k3s/k3s.yaml' >> ~/.bashrc && export KUBECONFIG=/etc/rancher/k3s/k3s.yaml
kubectl get nodes   # Ready 확인

# 2. 이미 빌드된 이미지를 k3s containerd로 import (재빌드 불필요)
docker save suvisdev-app:latest | sudo k3s ctr images import -

# 3. 배포 (cloudflared는 replicas 0이라 아직 트래픽 안 받음)
./k8s/deploy.sh --external-db
kubectl -n suvisdev get pods -w      # backend·auth Running + READY 1/1 까지 대기

# 4. 클러스터 안에서 프로덕션 DB로 붙는지 검증 (Traefik ClusterIP + Host 헤더)
TRAEFIK=$(kubectl -n kube-system get svc traefik -o jsonpath='{.spec.clusterIP}')
curl -s -H 'Host: api.suvisdev.cloud' "http://$TRAEFIK/mova/movies?limit=2" | head -c 300
curl -s -H 'Host: api.suvisdev.cloud' "http://$TRAEFIK/.well-known/jwks.json" | head -c 200
```

**5. 트래픽 전환**. 원격 관리형 터널이라 라우트(`api → http://nginx:80`,
`auth → http://auth:9000`, `ssh → ssh://host.docker.internal:22`)는 대시보드에 있고
매니페스트로 못 바꾼다. 대시보드를 건드리는 대신 **클러스터 안에 `nginx`라는
ExternalName Service(`nginx-alias.yaml`)를 두어 Traefik으로 넘긴다** — `auth`는
k8s Service로 그대로 해석되고, `ssh`는 cloudflared.yaml hostAliases가 호스트로
매핑한다(단 이 WSL엔 sshd가 없어 compose 시절부터 죽어 있던 라우트).
`deploy.sh --external-db`가 별칭을 이미 apply했으므로 남은 건 커넥터 교체뿐:

```bash
docker compose --env-file suvisdev/.env stop cloudflared
kubectl -n suvisdev scale deploy/cloudflared --replicas=1
kubectl -n suvisdev logs -f deploy/cloudflared     # "Registered tunnel connection" 4개 확인
curl -s -o /dev/null -w '%{http_code}\n' 'https://api.suvisdev.cloud/mova/movies?limit=1'   # 200
```

실제 09-07 컷오버 때는 별칭을 나중에 만들어 라우트 전환~별칭 apply 사이 약 6분간
api가 502였다(auth는 정상). 지금은 deploy.sh가 별칭을 먼저 만들므로 재발 없음.

**롤백**: `kubectl -n suvisdev scale deploy/cloudflared --replicas=0` →
`docker compose --env-file suvisdev/.env start cloudflared` (도커 backend·auth·nginx가
살아 있어야 함 — 6단계로 내렸다면 `start backend auth nginx` 먼저).
> 11-28 현재 이 롤백은 못 쓴다 — 도커 backend·auth·nginx·cloudflared 컨테이너와 compose 정의가 없다(09-29 정리).
> 다시 만든다면 Redis 기본 사용자가 꺼져 있으니 `REDIS_URL=redis://app:<REDIS_PASSWORD>@redis:6379/0`을 줘야 한다(아래 "Redis 비밀번호").

**6. 안정 확인 후 정리**: `docker compose --env-file suvisdev/.env stop backend auth nginx`
(db·redis는 계속 도커. `down`은 쓰지 말 것 — 컨테이너를 지워 롤백이 느려진다).
이후 코드 배포는 `./k8s/deploy.sh --external-db --build`.

## 알려진 차이·주의

- **노트북 단독(2026-11-08~, ADR-0008)**: 앱·DB·Redis·lora 전부 노트북. DB·Redis 는 저장소 루트 untracked `docker-compose.yaml`(프로젝트 `suvisdev`).
  노트북이 꺼지면 사이트가 꺼진다. 예전 노트북 우선·집컴 예비 구성(2026-10-05~11-07)의 판단기·동기화 스크립트는 삭제했다(git 기록에 남음).
- **올라마 중계기(2026-10-05)**: backend의 `OLLAMA_BASE_URL`은 `:11435`(호스트의 HAProxy)다. 노트북 GPU가
  켜져 있으면 노트북 올라마, 꺼지면 호스트 올라마(:11434)로 자동으로 간다. 중계기 컨테이너가 없으면 올라마 호출이
  전부 실패하니 새 서버에선 `k8s/ollama-proxy/README.md` 설치를 먼저 한다.
- **호스트 프로세스 접근**(Ollama :11434 · lora-server :8200 등): 파드의
  `host.docker.internal`이 hostAliases로 `10.42.0.1`(flannel cni0 게이트웨이 =
  이 WSL 호스트)에 매핑돼 있다. 호스트 쪽 프로세스가 0.0.0.0에 바인딩돼
  있어야 한다(Ollama는 `OLLAMA_HOST=0.0.0.0` 확인됨).
- **Secret의 .env 파싱**: `kubectl --from-env-file`은 따옴표를 값에 포함시킨다
  (compose도 동일). 값에 따옴표를 안 쓰는 현 .env 관례를 유지할 것.
- **RAM**: k3s 자체가 상시 ~600MB+를 쓴다(WSL 총 5.8GB). 안 쓸 땐
  `sudo systemctl stop k3s`로 내려도 된다(파드 상태는 재기동 시 복원).
- **노트북 프로덕션은 09-07부터 k3s 1단계**(backend·auth·cloudflared 파드, db·redis는
  도커 유지). compose 파일은 db·redis 운영과 롤백용으로 노트북에 로컬 복구돼 있다
  (untracked, 커밋에 안 딸려 들어감). 다른 머신에서 pull 뒤 필요하면:

  ```bash
  git show c8e09fa:docker-compose.yaml > docker-compose.yaml
  ```

  자체 k3s 컷오버 날 이 로컬 파일을 지우면 된다.


## DB 백업·복구 (2026-11-28)

- `k8s/backup/db_backup.sh`가 도커 DB `suvisdev-db-1`을 `pg_dump -Fc`로 `~/backups/auto_<이름>_<날짜_시각>.dump`에 받는다(잠금 대기 1분·덤프 1시간 상한). 쿠모니지 DB는 12-11부터 Google Cloud VM에 있어 쿠모니지 저장소의 `kumoniji-vm-backup` 타이머가 받는다(12-17 여기서 뺌).
  나만 읽게(600) 만들고, 그날 백업에 성공한 DB만, 자동 덤프(`auto_`) 중 14일 지난 것을 지운다(실패가 이어지는 DB의 마지막 덤프·손으로 둔 덤프는 그대로). 한 DB가 실패해도 다른 DB는 받고 종료 코드 1. DB에는 읽기만 한다.
- 매일 04:30 user 타이머. 스크립트 사본과 유닛을 함께 설치한다(서비스는 `~/.local/bin`의 사본을 돌린다 — 저장소 폴더가 어느 브랜치에 있든 상관없게, 스크립트가 바뀌면 다시 설치):
  `install -Dm700 k8s/backup/db_backup.sh ~/.local/bin/suvisdev-db-backup.sh && install -Dm644 -t ~/.config/systemd/user k8s/backup/db-backup.{service,timer} && systemctl --user daemon-reload && systemctl --user enable --now db-backup.timer`.
  확인 `systemctl --user list-timers | grep db-backup`, 기록 `journalctl --user -u db-backup`.
- 복구 리허설(운영 DB는 건드리지 않는다 — 버리는 컨테이너에 푼다):
  ```bash
  docker run --rm -d --name r -e POSTGRES_PASSWORD=x pgvector/pgvector:pg16   # 메인은 vector 형식 때문에 pgvector 이미지 필수
  until docker exec r pg_isready -h 127.0.0.1 -U postgres -q; do sleep 1; done   # TCP로 — 초기화용 임시 서버(소켓만)가 아닌 최종 서버까지
  docker exec r createdb -U postgres r
  docker exec -i r pg_restore -U postgres -d r --no-owner < ~/backups/auto_suvisdev_<날짜>.dump   # error 0건이어야 한다
  docker exec r psql -U postgres -d r -Atc 'select count(*) from movies'                    # 운영과 같은지
  docker stop r
  ```
  쿠모니지는 `postgres:16-alpine`으로 된다. 11-28 리허설: 두 DB 모두 error 0, 주요 테이블 행 수 운영과 일치.
- 한계: 백업이 같은 노트북 디스크에 있다 — 디스크가 죽으면 같이 잃는다. 다른 곳 사본은 아직 없다.

## 야간 백필 (2026-12-07)

- mova 백필 3종(영화 임베딩 `--limit 950` → 리뷰 임베딩 → 취향 벡터)과 검색 기록 사본 정리(`export_query_training.py --prune`, 12-09 ADR-0043)를 `k8s/backfill/nightly_backfill.sh`가 차례로 돈다. 로그는 `~/backfill_embeddings.log`·`~/backfill_review_embeddings.log`·`~/backfill_taste_vectors.log`·`~/export_query_training.log`.
- systemd 사용자 타이머 03:00, `Persistent=true` — 그 시각에 노트북이 꺼져 있었으면 다음에 켜질 때 한 번 돈다(옛 crontab은 그날을 건너뛰었다). 켜진 직후엔 백엔드가 `available`이 될 때까지 최대 30분 기다린다.
- 설치(백업과 같은 방식, 저장소 판이 바뀌면 다시):
  스크립트 사본은 main 배포(backend-deploy)가 매번 갱신한다. 처음 설치·단위 파일이 바뀔 때: `install -Dm700 k8s/backfill/nightly_backfill.sh ~/.local/bin/suvisdev-nightly-backfill.sh && install -Dm644 -t ~/.config/systemd/user k8s/backfill/nightly-backfill.{service,timer} && systemctl --user daemon-reload && systemctl --user enable --now nightly-backfill.timer`.
  옛 crontab 백필 줄이 남아 있으면 지운다(같이 돌면 잠금을 안 거쳐 같은 영화를 두 번 처리하고 Gemini 한도를 나눠 쓴다):
  `crontab -l | grep -vE 'backfill_(movie_embeddings|review_embeddings|taste_vectors)_cli\.py' | crontab -`(옮긴 세 개만).
  확인 `systemctl --user list-timers | grep backfill`, 손 실행 `systemctl --user start nightly-backfill.service`, 기록 `journalctl --user -u nightly-backfill`.
- 12-15: 주연 배우 인기도(`scripts/backfill_lead_popularity_cli.py`, 로그 `~/backfill_lead_popularity.log`)가 4번째 단계로 붙었다 — 값이 없거나 7일 지난 주연만
  TMDB에서 다시 받는다(한 명 약 0.6초 — 처음 6,100명은 45분 단계 상한을 넘어 두 번에 나눠 받는다, 한 명씩 저장해 이어 받음). 단계가 7개라 서비스 상한을 7시간으로 올렸다 — 단위 파일을 다시 설치한다(위 설치 줄).
  검색 기록 사본 정리가 5번째 단계로 붙어 단계가 8개 — 서비스 상한 8시간(단위 파일 다시 설치).
  용어 사전 후보 모으기(`scripts/collect_glossary_candidates_cli.py`, 로그 `~/collect_glossary_candidates.log`, ADR-0049)가 6번째 단계로 붙어 단계가 9개 — 서비스 상한 9시간(단위 파일 다시 설치).

## 검색 리랭커 (2026-12-09)

- mova 영화 검색은 벡터 상위 30편을 리랭커(BAAI/bge-reranker-v2-m3, llama-server `--reranking`)로 다시 채점해 8편을 고른다.
  `RERANKER_URL`이 비면 예전처럼 벡터 순서 그대로, 리랭커가 죽어도 벡터 순서로 계속 답한다. 근거는 `suvisdev/apps/mova/_docs/MOVA_RETRIEVAL_RUNLOG.md` 12-09.
- 모델 변환(1회, 남이 올린 GGUF 말고 원본에서): `HF_HOME=/tmp/hf uv run --no-project --with "torch==2.6.0+cpu" --with transformers --with sentencepiece --with protobuf --with numpy --with ~/llama.cpp/gguf-py --index https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match python - <<<'from huggingface_hub import snapshot_download; print(snapshot_download("BAAI/bge-reranker-v2-m3"))'`
  로 받은 폴더를 `python ~/llama.cpp/convert_hf_to_gguf.py <폴더> --outtype q8_0 --outfile ~/models/bge-reranker-v2-m3-q8_0.gguf`(같은 uv 옵션으로)로 바꾼다(629MB).
- 키: `umask 077; openssl rand -hex 32 > ~/.config/mova-reranker.keys`, 같은 값을 `suvisdev/.env`의 `RERANKER_API_KEY`에. `RERANKER_URL=http://host.docker.internal:8220`.
- 설치: `install -Dm644 -t ~/.config/systemd/user k8s/reranker/mova-reranker.service && systemctl --user daemon-reload && systemctl --user enable --now mova-reranker`.
  확인 `curl -s localhost:8220/health`, 그다음 `./k8s/deploy.sh --external-db`(Secret 갱신)와 백엔드 재시작. 로그 `[HubRagInteractor] ... rerank 30편`.
- 어드민 "서버 끄기·켜기"가 lora-server와 함께 끄고 켠다(설치 안 했으면 넘김, `k8s/ops-agent`). 설치 사본을 쓰므로 ops-agent도 다시 설치한다.
- GPU: 7.8B가 계속 올라가 있어서(ADR-0044) 리랭커 자리는 7.8B KV 캐시를 8비트로 줄여 만든다(ADR-0054, 1,024 → 544MB).
  리랭커보다 먼저 한 번 설치한다(sudo): `printf '[Service]\nEnvironment="OLLAMA_FLASH_ATTENTION=1"\nEnvironment="OLLAMA_KV_CACHE_TYPE=q8_0"\n' | sudo tee /etc/systemd/system/ollama.service.d/kv.conf && sudo systemctl daemon-reload && sudo systemctl restart ollama`.
  확인: Ollama 로그 `llama_kv_cache: size = 544.00 MiB ... K (q8_0)`, 세 개(7.8B·lora·리랭커)가 다 올라간 뒤 `nvidia-smi` 약 7.8/8.2GB(12-15).

## Redis 비밀번호 (2026-11-28)

- 도커 Redis(`suvisdev-redis-1`)는 ACL 파일로 `app` 사용자만 켜고 기본 사용자는 끈다 — 비밀번호 없이 붙으면 `NOAUTH`.
  비밀번호는 `suvisdev/.env`의 `REDIS_PASSWORD`, 파드는 `REDIS_URL=redis://app:$(REDIS_PASSWORD)@redis:6379/0`(backend·auth).
  6379가 Tailscale로 내 기기에 열려 있어서 넣었다(같은 이유로 방화벽도 막는다 — 아래).
- 노트북의 무시 파일 `docker-compose.yaml` redis 서비스(지금 적용된 것과 같다):
  ```yaml
  redis:
    image: redis:7-alpine
    restart: unless-stopped
    ports:
      - "6379:6379"                      # 파드가 10.42.0.1:6379(호스트)로 붙는다 — 빼면 끊긴다
    volumes:
      - redis_data:/data
    environment:
      REDIS_PASSWORD: ${REDIS_PASSWORD:?suvisdev/.env에 REDIS_PASSWORD 필요}
      REDIS_DEFAULT_USER: "off"          # 전환 중에만 "on nopass ~* &* +@all"
      REDIS_PASSWORD_PREV: ${REDIS_PASSWORD_PREV:-}   # 비밀번호를 바꾸는 동안만 옛 값(.env) — app이 둘 다 받는다
    # 공식 진입점(docker-entrypoint.sh)을 거쳐야 redis 사용자로 내려가 돈다 — redis-server를 바로 exec하면 루트로 돈다.
    # ACL 파일은 redis만 읽게(600). 다시 시작할 때 /tmp 보호 규칙으로 남의 파일을 덮어쓰지 못해 먼저 지운다
    command: ["sh", "-c", "rm -f /tmp/users.acl && printf 'user app on >%s %s ~* &* +@all\\nuser default %s\\n' \"$$REDIS_PASSWORD\" \"$${REDIS_PASSWORD_PREV:+>$$REDIS_PASSWORD_PREV}\" \"$$REDIS_DEFAULT_USER\" > /tmp/users.acl && chown redis:redis /tmp/users.acl && chmod 600 /tmp/users.acl && exec docker-entrypoint.sh redis-server --aclfile /tmp/users.acl"]
    healthcheck:
      test: ["CMD-SHELL", "REDISCLI_AUTH=\"$$REDIS_PASSWORD\" redis-cli --user app ACL WHOAMI | grep -qx app"]   # 비밀번호는 환경 변수로(ps에 안 보이게)
  ```
  적용 `docker compose --env-file suvisdev/.env up -d redis`(컨테이너만 다시 만든다 — 볼륨은 그대로, `down -v` 금지).
- **이 변경을 머지하기 전 필수**(머지 = 자동 배포라 파드가 먼저 비밀번호로 붙는다. auth 준비 검사는 TCP뿐이라 실패해도 배포는 '완료'로 보인다):
  1. `suvisdev/.env`에 `REDIS_PASSWORD`(영문·숫자) 추가.
  2. compose를 위처럼 바꾸되 `REDIS_DEFAULT_USER: "on nopass ~* &* +@all"`로 두고 다시 만든다 — `app`이 파일에 남아 Redis가 다시 시작돼도 있고,
     기본 사용자도 켜져 있어 아직 옛 파드(비밀번호 없음)도 붙는다.
  3. 확인: `(REDISCLI_AUTH="$(sed -n 's/^REDIS_PASSWORD=//p' suvisdev/.env | tail -1)" docker exec -e REDISCLI_AUTH suvisdev-redis-1 redis-cli --user app ACL WHOAMI)` → 정확히 `app`
     (비밀번호는 명령줄 대신 환경 변수로 — `-e REDISCLI_AUTH`는 이름만 넘겨 ps에 값이 안 보인다. 셸에 `REDIS_PASSWORD`를 내보내 두지 않는다 —
     compose는 셸 값을 `--env-file`보다 먼저 써서, 나중에 `.env`만 바꾸고 다시 만들면 옛 값이 들어간다).
     (`ping`은 안 된다 — 인증이 틀려도 redis-cli가 같은 연결로 계속해 아직 켜진 기본 사용자로 `PONG`이 나온다. 이때는 `default`가 찍힌다)
  머지·배포 뒤 파드 로그에 Redis 오류가 없는지 보고 `REDIS_DEFAULT_USER: "off"`로 바꿔 다시 만든다(이때부터 무인증 `NOAUTH`).
- 비밀번호를 바꿀 때(app은 비밀번호를 여러 개 가질 수 있다 — 옛 파드는 옛 것, 새 파드는 새 것으로):
  ① `.env`에 `REDIS_PASSWORD=<새 값>`, `REDIS_PASSWORD_PREV=<옛 값>` → compose 다시 만들기(파일에 둘 다 — Redis가 다시 시작돼도 유지)
  → ② `./k8s/deploy.sh --external-db` 후 `kubectl -n suvisdev rollout restart deploy/backend deploy/auth`(Secret만 바뀌면 파드가 옛 값을 계속 쓴다)
  → ③ 롤아웃이 끝나고 로그 확인 뒤 `.env`에서 `REDIS_PASSWORD_PREV`를 지우고 compose 다시 만들기.
- `deploy.sh --external-db`는 시작 전에 도커 Redis에 `app`으로 실제 들어가지는지(`ACL WHOAMI`) 보고 아니면 멈춘다.
- **되돌릴 때는 Redis가 먼저**: 기본 사용자를 끈 뒤 이 변경을 되돌린 앱(비밀번호 없는 `REDIS_URL`)을 배포하면 `NOAUTH`로 로그인·토큰 갱신이 깨진다.
  앱을 되돌리기 전에 `REDIS_DEFAULT_USER: "on nopass ~* &* +@all"`로 다시 만든다.
- 로컬 모드(`--external-db` 없이, 클러스터 안 `redis.yaml`)는 Redis에 비밀번호가 없어 `deploy.sh`가 backend·auth의 `REDIS_URL`을 비밀번호 없는 `redis://redis:6379/0`으로 바꿔 apply한다.
- 방화벽: 도커가 연 포트(5432·5433·5434·6379)로 Tailscale(`tailscale0`)에서 들어오는 것을 `raw` 표 `PREROUTING`에서 버린다(IPv4·IPv6). 파드(10.42.x)·노트북 자신은 영향 없음.
  노트북 시스템 유닛 `k8s/firewall/docker-tailscale-block.service`(11-29). `DOCKER-USER`가 아니라 `raw PREROUTING`인 이유: Tailscale이 FORWARD 맨 앞에
  `ts-forward`(tailscale0 허용)를 끼우면 `DOCKER-USER` 차단을 건너뛰고, IPv6는 도커 사용자 공간 프록시로 INPUT을 타 FORWARD를 아예 안 지난다.
  `raw PREROUTING`은 DNAT·FORWARD·프록시보다 먼저라 어느 길이든 걸리고 Tailscale이 건드리지 않는다. 포트를 새로 열면 유닛의 `PORTS`에 더한다.
  docker **보다 먼저** 넣고, docker가 켜질 때만 같이 켜진다(`RequiredBy=docker.service` — 서버 끄기 뒤 재부팅해도 docker를 끌어오지 않고, 서버 켜기로 docker가 켜지면 같이).
  멈출 때 규칙을 지우지 않는다. IPv4·IPv6 중 하나라도 못 넣으면 이 유닛이 실패하고 docker도 뜨지 않는다(열린 채 돌지 않게).
  설치·다시 설치(터미널에서 — `!`로는 sudo 비밀번호를 못 받는다):
  `sudo systemctl disable --now docker-tailscale-block 2>/dev/null; sudo install -m644 k8s/firewall/docker-tailscale-block.service /etc/systemd/system/ && sudo systemctl daemon-reload && sudo systemctl start docker-tailscale-block && sudo systemctl enable docker-tailscale-block`
  (먼저 `disable --now`로 옛 판의 자동 시작 연결을 지우고 멈춘다. `start`를 `enable`보다 먼저 — `RequiredBy` 연결이 생긴 뒤 이 유닛을
  `restart`하면 systemd가 docker까지 다시 시작해 DB·Redis가 끊긴다. 운영 중에는 이 유닛을 restart하지 않는다). 확인 `sudo iptables -t raw -S PREROUTING`·`sudo ip6tables -t raw -S PREROUTING`에 `-i tailscale0 … --dports 5432,5433,5434,6379 -j DROP`.
  첫 판(11-29 오전 설치)이 넣은 `DOCKER-USER`의 `-i tailscale0 -j DROP`은 남아도 해가 없다(재부팅 때 사라짐).

## 클러스터 DNS 상위 서버 고정 (2026-12-15)

- CoreDNS는 k3s가 넘겨주는 `resolv.conf`로 바깥 이름을 묻는다. 기본값은 노트북 `/etc/resolv.conf`인데, 이 파일은 WSL이
  만들고 Tailscale이 덮어써서 내용이 바뀐다(12-15 아침: `100.100.100.100` + `fd7a:115c:a1e0::53`). 파드에는 IPv6가 없어
  `fd7a:…::53`이 걸리면 SERVFAIL — 파드 안 질의의 약 5%가 실패해 카카오 지도 영화관 찾기 등 바깥 호출이 가끔 "Name or service not known"으로 죽었다.
- 고정(sudo, 1회): `printf 'nameserver 10.255.255.254\nnameserver 100.100.100.100\n' | sudo tee /etc/rancher/k3s/resolv.conf &&
  echo 'resolv-conf: /etc/rancher/k3s/resolv.conf' | sudo tee -a /etc/rancher/k3s/config.yaml && sudo systemctl restart k3s`,
  그다음 `kubectl -n kube-system delete pod -l k8s-app=kube-dns`(새 설정은 파드를 다시 만들 때 들어감). 두 주소 모두 IPv4라 파드에서 닿는다
  (WSL DNS·Tailscale DNS, 파드 안에서 각 160번 실패 0).
- 확인: `sudo k3s crictl inspectp $(sudo k3s crictl pods --name coredns -q | head -1) | grep -A3 dns_config`, CoreDNS 로그에 `ERROR` 없음.
  12-15 적용 뒤 파드 안 이름 조회 460번 실패 0, 멀티턴 하네스 17/20 → 19/20(예매 지역 2문항).

## 메모리 상한 (2026-12-12, ADR-0052)

노트북 한 대에 다 올라가므로 서비스마다 상한을 둔다 — 하나가 넘치면 그것만 죽고 다시 뜬다.

| 대상 | 상한 | 넣는 곳 | 12-12 실측 최대(부팅 뒤 1시간) |
|------|------|---------|-----------|
| WSL 전체 | 22GB + 스왑 8GB | Windows `C:\Users\suteagy\.wslconfig`(`[wsl2]` 아래 `memory=22GB`·`swap=8GB` 한 줄씩) — `wsl --shutdown` 뒤 적용 | 전에는 기본값 15.9GB |
| backend 파드 | 3Gi | `k8s/backend.yaml` | 최대 872Mi |
| auth 파드 | 512Mi | `k8s/auth.yaml` | 최대 112Mi |
| cloudflared 파드 | 256Mi | `k8s/cloudflared.yaml` | 34Mi |
| lora-server | 4G, 스왑 0 | `systemctl --user set-property lora-server.service MemoryMax=4G MemorySwapMax=0` | 2.2GB(모델 올릴 때, 평소 0.4GB) |
| Ollama(7.8B·임베딩) | 9G | 아래 설치 줄(sudo) — WSL 22GB 적용 뒤에 | 6.8GB(모델 올릴 때, 평소 3.7GB) |
| 아르다 거짓말 탐지 | 5g | 아르다 저장소 compose(`mem_limit`) | — |

Ollama 설치 줄(터미널에서, 프롬프트 캐시 512MiB는 12-10에 넣은 것 — 기본 8GB가 RAM을 7.3GB까지 먹었다):
`sudo mkdir -p /etc/systemd/system/ollama.service.d && printf '[Service]\nEnvironment="LLAMA_ARG_CACHE_RAM=512"\n' | sudo tee /etc/systemd/system/ollama.service.d/cache.conf && printf '[Service]\nMemoryMax=9G\n' | sudo tee /etc/systemd/system/ollama.service.d/memory.conf && sudo systemctl daemon-reload && sudo systemctl restart ollama`
확인: `systemctl show ollama -p MemoryMax`, 모델을 한 번 내렸다 올린 뒤 `cat /sys/fs/cgroup/system.slice/ollama.service/memory.events`의 `oom_kill 0`, `kubectl -n suvisdev get pods`(재시작 횟수가 늘면 상한이 낮은 것 — `kubectl -n suvisdev describe pod <이름>`의 `OOMKilled`).

## 문서 맞춤 에이전트 (2026-12-12)

하루 한 번(06:30, 꺼져 있던 날은 켜질 때) Claude Code 헤드리스가 그날 바뀐 사실을 바깥 문서에 반영한다. 설명은 `docsync/docs_sync.sh` 머리 주석.

| 대상 | 하는 일 | 올리는 방식 |
|---|---|---|
| 지킬 블로그(`~/projects/suvisjk`) | 페이지 숫자·상태, 의미 있는 날은 포스트 하나 | 에이전트 전용 작업 폴더(`~/.cache/suvisdev-docsync/jekyll`, origin/main에서 새로 만듦)에서 고친 뒤 스크립트가 커밋·푸시(공개) — 사람 폴더의 초안·로컬 커밋은 섞이지 않는다. 비밀값·내부 주소·미수정 취약점·쿠모니지 보안 세부는 안 씀 |
| `apps/*/_docs/PORTFOLIO.md` | 바뀐 사실만 | 무시 파일이라 커밋 없음, 고치기 전 `~/backups/docsync_portfolio/<시각>/`에 사본(야간 백필이 바꾸는 `portfolio_docs` 밖) |
| 저장소 문서·사이트 이력서 | 낡은 문장·숫자 | 에이전트 전용 작업 폴더(`~/.cache/suvisdev-docsync/repo`)에서 PR만(지난 PR이 열려 있으면 건너뜀), 머지는 사람 |
| 바탕화면 이력서 폴더 | 수치 출처표 덧붙이기, `00_세션_정리.md`에 "다음 판에 반영할 것" | 에이전트는 그 두 파일의 사본만 고치고(폴더는 읽기만) 스크립트가 되돌려 놓는다 — 제출 문서는 손댈 수 없음 |

- 에이전트는 파일만 고친다(git·DB 권한 없음, 프로젝트 훅은 안 읽음). 메인 폴더 쓰기와 `.env`·`~/.config`·`~/.ssh` 읽기는 거부 규칙으로 막는다. 숫자는 스크립트가 읽기 전용으로 모아(`default_transaction_read_only`) 지시문 끝에 붙인다.
- 지킬은 푸시 전에 스크립트가 직접 검사한다: 추가된 줄에 `.env` 값·내부 IP(100.x·10.42.x·192.168.x)·32자 넘는 hex·키 경로가 있거나, 페이지·포스트·`_data` 밖의 파일(그림 등 바이너리 포함)이 바뀌면 푸시하지 않는다. 공개 커밋 메시지는 고정 문구(에이전트 요약은 로그에만). 바뀐 `_data` YAML·글 머리말이 안 읽히면 푸시하지 않고, 푸시 뒤 Pages 빌드(최대 20분)가 실패하면 그 커밋을 되돌린다(Liquid 오류 대비).
- 저장소 문서 PR은 머지돼야 그 범위가 끝난 것으로 친다(`~/.docs_sync.pending.repo` → 다음 실행에서 머지 확인 뒤 `last`로, 머지 안 하고 닫았으면 버리고 같은 범위를 다시 본다).
- 성공 기록이 없는 대상은 첫 시도 때 시작점(`~/.docs_sync.base.<대상>`)을 남겨 실패가 이어져도 범위가 밀리지 않는다. Pages 빌드를 확인 못 하면(연결·대기) 되돌리지 않고 실패로만 남긴다.
- 쿠모니지 커밋 제목은 바탕화면 이력서 대상에만 준다(공개되는 지킬·PORTFOLIO·저장소 PR에는 안 줌). 에이전트는 마지막 줄을 `결과: 완료`/`결과: 건너뜀`으로 끝내고, 완료가 아니면 그 대상은 실패로 남아 다음에 같은 범위를 다시 본다.
- 시작할 때 원격 가져오기·운영 DB 조회가 실패하면 아무것도 안 하고 끝낸다. 지난 성공 지점은 대상마다(`~/.docs_sync.last.<대상>`, 모노레포·쿠모니지 origin/main 커밋 — 커밋 시각이 아니라 범위로 세어 늦게 머지된 옛 커밋도 빠지지 않는다) — 성공한 대상만 나아가고, 건너뛰거나 실패한 대상은 다음에 같은 범위를 다시 본다. 로그 `~/docs_sync.log`.

```bash
# 설치(저장소 판이 바뀌면 다시)
D=~/.local/share/suvisdev-docs-sync; mkdir -p $D/prompts
cp k8s/docsync/docs_sync.sh $D/ && cp k8s/docsync/prompts/*.md $D/prompts/
cp k8s/docsync/docs-sync.{service,timer} ~/.config/systemd/user/
systemctl --user daemon-reload && systemctl --user enable --now docs-sync.timer
# 한 대상만 손으로(Claude Code 안에서 돌릴 때는 커밋 관문이 걸리지 않게 env -u CLAUDECODE):
#   env -u CLAUDECODE DOCS_SYNC_TARGETS=jekyll ~/.local/share/suvisdev-docs-sync/docs_sync.sh
# 끄기: systemctl --user disable --now docs-sync.timer
```

