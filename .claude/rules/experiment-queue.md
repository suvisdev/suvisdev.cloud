---
paths:
  - "suvisdev/scripts/eval_*.py"
  - "suvisdev/scripts/build_*.py"
  - "suvisdev/scripts/export_*.py"
  - ".claude/scripts/exp_queue.py"
---

## 실험·측정은 큐로 돌린다 (2026-12-09 사용자 지시)

평가·임베딩·리랭커·수집처럼 몇 분 이상 걸리는 작업은 `.claude/scripts/exp_queue.py`에 예약해 돌린다.
같은 자원을 쓰는 작업을 동시에 돌리면 둘 다 느려지고 지연 측정이 흐려진다(12-09: A·B 임베딩과 리랭커가 CPU를
나눠 써 리랭커 지연 16→24초, 임베딩 30분에 1/3). 자원이 겹치지 않는 작업은 같이 돌려 시간을 아낀다.

- **예약해 둔다**: 다음에 돌릴 작업을 미리 `add` 해 두면 앞 작업이 끝나는 즉시 이어서 돈다.
- **자원을 정확히 적는다**: 작업이 실제로 쓰는 것만. 모르면 `all`(다른 모든 작업과 겹침).
- **지연을 재는 작업**은 그 자원 외에 `cpu`도 적어 무거운 작업과 같이 돌지 않게 한다.
- **끝 알림**: `~/.cache/exp-queue/events.log`를 모니터로 지켜본다(시작·끝·코드 한 줄씩). 결과는 `<번호>.log`.
- **메모리 상한(12-10, ADR-0045)**: 작업은 `systemd-run --scope` 안에서 `MemoryMax=4G`(바꾸려면 `EXP_QUEUE_MEMORY_MAX`)로 돈다. 넘으면 그 작업만
  죽는다(코드 -9). 남은 메모리가 상한 + 2GB보다 적으면 새 작업 시작을 미루고 events.log에 "메모리 부족"을 남긴다.
- 운영 서비스(lora-server·Ollama 상주 모델·k3s)는 큐 밖이다 — 큐는 측정 작업끼리만 줄 세운다.

| 자원 | 무엇 | 예 |
|------|------|----|
| `ollama-cpu` | 노트북 Ollama의 CPU 모델(`bge-m3-cpu` 임베딩 등) — 요청이 한 줄로 처리된다. CPU 코어도 다 쓰므로 `cpu`를 함께 잡는다(자동) | 코퍼스 재임베딩, `eval_movie_retrieval.py`(질문·대조 임베딩) |
| `gpu` | 측정용으로 GPU에 올리는 것(torch cuda, 임시 llama-server) | 리랭커 `--device cuda`, GGUF 리랭커 서버 |
| `cpu` | 코어를 많이 쓰는 CPU 계산(torch CPU, 대량 토큰화) | 리랭커 `--device cpu`, BM25 색인 |
| `net-naver` | 네이버 검색 API(하루 25,000회) | 기사 수집 |
| `db` | 운영 DB를 길게 읽는 쿼리 | `--mode db`, 코퍼스 내보내기 |
