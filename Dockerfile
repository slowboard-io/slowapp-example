# The example slowapp. The base is pinned by tag and digest; Dependabot opens one PR when
# slowapp-base releases, bumping this and the workflow ref in .github/workflows/app.yml together.
FROM ghcr.io/mike-anderson/slowapp-python:1.6.0@sha256:022b844da493968889ccfd9fdda053e837c2bdec21e3bf3e70cf9eae993dc1a1
COPY slowapp.toml /app/slowapp.toml
COPY moon /opt/app/moon
ENV PYTHONPATH=/opt/app:/opt/slowapp
RUN python3 -m compileall -q /opt/app
ENTRYPOINT ["python3", "-m", "moon"]
CMD ["job", "render"]
