# Paper 5 analysis container (CPU). Reproduces every analysis that runs from the released score/logit
# files (confirmatory, exploratory, secondary, figures). GPU training used the RunPod PyTorch 2.8.0 /
# CUDA 12.8 image; see docs/reproducibility.md. Data are not included: mount PhysioNet downloads read-only.
FROM python:3.12.3-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /opt/p5
COPY container/requirements.txt /tmp/requirements.txt
RUN pip install --index-url https://download.pytorch.org/whl/cpu torch==2.8.0 \
 && grep -v '^torch' /tmp/requirements.txt | pip install -r /dev/stdin
COPY src/ src/
COPY scripts/ scripts/
COPY configs/ configs/
COPY tests/ tests/
COPY lock/ lock/
COPY manifests/ manifests/
COPY splits/ splits/
ENV PYTHONPATH=/opt/p5/src
RUN useradd -m p5 && chown -R p5 /opt/p5
USER p5
CMD ["python3", "tests/run_tests.py"]
