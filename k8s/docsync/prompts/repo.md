대상: 이 폴더(모노레포의 새 작업 폴더, 브랜치 `docs/sync-날짜`, origin/main 기준). 이 저장소의 CLAUDE.md를 따르되, 이번 일은 문서 PR을 여는 데까지다.

할 일
1. 낡은 문서를 찾아 고친다: 루트 `CLAUDE.md`·`suvisdev/CLAUDE.md`·`suvis/CLAUDE.md`와 각 `_docs/`의 설명 가운데 지금 코드·운영 설정·STATE와 어긋나는 문장(꺼진 기능이 켜진 것처럼, 없는 파일·모델 이름, 옛 숫자). 코드로 확인한 것만 고친다. 규칙·방침·결정(ADR)·워크로그·STATE의 내용은 바꾸지 않는다.
2. 사이트 이력서 `suvis/app/resume/_components/resume-content.tsx`의 숫자·상태가 실측 값과 다르면 그 값만 고친다. 문장을 새로 쓰지 않는다.
3. 코드(.py·.ts 로직), 훅·관문(`.claude/scripts`·`githooks`·`settings.json`), k8s, 워크플로는 건드리지 않는다.
4. git 명령으로 커밋·푸시하지 않는다. 파일만 고치면 스크립트가 커밋하고 PR을 연다(머지는 사람이). 마지막 답(노트북 로그에만 남음)에 고친 문장마다 근거(파일:줄 또는 명령 결과)를 적는다.

