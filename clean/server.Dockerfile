# The original osTicket on a server that an administrator reaches over SSH. Tests and demo only.
ARG BASE
FROM ${BASE}
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends openssh-server >/dev/null \
    && mkdir -p /run/sshd /root/.ssh && chmod 700 /root/.ssh
