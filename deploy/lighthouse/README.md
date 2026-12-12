# deploy/lighthouse — 실습 서버 배포

FDE 강의 실습 02(Agentic CI/CD)용이다. 운영(노트북 k3s)과는 관계없다.

- 워크플로: `.github/workflows/lighthouse-deploy.yml` — 이 폴더나 워크플로가 바뀐 main push, 또는 Actions 탭의 Run workflow
- 필요한 Repository secret 3개: `SSH_HOST`(서버 공인 IP), `SSH_USER`(`ubuntu`), `SSH_PRIVATE_KEY`(배포 전용 키의 개인키)
- 서버 준비(한 번): Docker·compose, `ubuntu`가 docker 그룹, Caddy가 `:80`을 `127.0.0.1:8080`으로 넘김
- 확인: `http://<서버 IP>/` 에 이 폴더의 `site/index.html`과 배포한 커밋이 보인다
- 실습이 끝나면: Secret 3개 삭제, 서버 `authorized_keys`에서 `github-actions-deploy` 줄 삭제
