FROM ubuntu:noble
ARG TARGETARCH

WORKDIR /master-server

RUN groupadd alterware-master && useradd -r -g alterware-master alterware-master

RUN mkdir -p /master-server /data && \
    chown alterware-master:alterware-master /master-server /data && \
    chmod 775 /master-server /data

COPY --chown=alterware-master:alterware-master --chmod=755 ./linux-${TARGETARCH}-release/alterware-master /master-server

USER alterware-master

VOLUME ["/data"]

EXPOSE 20810/udp

ENV AW_STATS_LOCATION="/data/stats.json"

ENTRYPOINT ["/master-server/alterware-master"]
