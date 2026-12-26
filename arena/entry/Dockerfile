FROM ubuntu:24.04 AS build
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates clang-18 curl git lld-18 \
    && rm -rf /var/lib/apt/lists/* && ln -s clang-18 /usr/bin/clang && ln -s ld.lld-18 /usr/bin/ld.lld
ARG BLOOD=0.0.23
RUN curl -fsSL --retry 5 -o /tmp/blood.tar.gz \
        "https://github.com/anomalyco/blood/releases/download/v$BLOOD/blood-$BLOOD-linux-x86_64.tar.gz" \
    && echo "22bc7b4896607dfc0d69dab91db54416b94367b81646e77d12054f682866ec9a  /tmp/blood.tar.gz" | sha256sum -c - \
    && mkdir /opt/blood && tar -xzf /tmp/blood.tar.gz -C /opt/blood && rm /tmp/blood.tar.gz \
    && ln -s "$(find /opt/blood -type f -name blood | head -1)" /usr/local/bin/blood
# The commit of exudate that is measured. Its server is bench/arena.
ARG EXUDATE=v0.3.0
RUN git clone -q https://github.com/R3DIANCE/exudate.git /src && git -C /src checkout -q "$EXUDATE"
WORKDIR /src
RUN blood pkg fetch && blood build arena.main --release $(cat bench/arena/flags 2>/dev/null) -o /server

FROM ubuntu:24.04
COPY --from=build /server /server
EXPOSE 8080
ENTRYPOINT ["/server"]
