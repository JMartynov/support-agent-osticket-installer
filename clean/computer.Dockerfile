# An empty computer: no Git, no Python, no uv, no password store. Tests only.
FROM ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends curl ca-certificates openssh-client >/dev/null \
    && useradd --create-home person
USER person
WORKDIR /home/person
