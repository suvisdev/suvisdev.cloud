# 1. Python이 설치된 기본 환경을 가져옵니다.
FROM python:3.13-slim

# 2. 도커 내부에서 작업할 폴더 위치를 지정합니다.
WORKDIR /suvisdev

# 2-1. torch(CPU)·kiwipiepy 가 쓰는 OpenMP 런타임. OpenCV·matplotlib 용 GUI 라이브러리는 쓰는 코드가 없어 뺐다(ADR-0042).
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# 3. 라이브러리 설치를 위해 패키지 파일을 먼저 복사합니다.
COPY requirements.txt .

# 4. 백엔드에 필요한 라이브러리들을 설치합니다.
#    torch는 CPU 휠로 바꿔 설치한다 — 노트북 backend 파드엔 GPU 런타임이 없어
#    (`k8s/backend.yaml`에 nvidia 설정 없음, 파드 안 `torch.cuda.is_available()`=False)
#    cu126 휠 + nvidia-* 라이브러리 9GB가 전부 죽은 무게였다(2026-09-28, 이미지 14.9GB).
#    requirements.txt는 데스크톱 `.venv`(학습·GPU 테스트)용 cu126 핀을 그대로 유지한다.
RUN sed -e 's#whl/cu126#whl/cpu#' -e 's/+cu126/+cpu/' requirements.txt > /tmp/requirements-cpu.txt \
    && pip install --no-cache-dir --timeout 120 --retries 5 -r /tmp/requirements-cpu.txt \
    && rm /tmp/requirements-cpu.txt

# 5. 내 컴퓨터의 suvisdev 폴더 안 소스코드를 도커 컴퓨터로 전부 복사합니다.
COPY . .

# 5-1. Sentry release = 이 이미지를 빌드한 git 짧은 해시(deploy.sh가 --build-arg GIT_SHA로 넘김). 없으면 빈 값 → release 없이 보낸다.
#      소스 복사 뒤에 둬서 해시가 바뀌어도 위 라이브러리 설치 층은 캐시를 그대로 쓴다.
ARG GIT_SHA=""
ENV SENTRY_RELEASE=${GIT_SHA}

# 6. 도커가 실행될 때 FastAPI를 8000포트로 실행합니다.
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
