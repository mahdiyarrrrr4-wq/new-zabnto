# PocketBase server with this project's migrations.
# Set PB_VERSION to the release you tested (0.30.0 was used for the first run).
FROM alpine:3.20

ARG PB_VERSION=0.30.0
RUN apk add --no-cache ca-certificates unzip wget \
 && wget -q -O /tmp/pb.zip \
      "https://github.com/pocketbase/pocketbase/releases/download/v${PB_VERSION}/pocketbase_${PB_VERSION}_linux_amd64.zip" \
 && unzip -q /tmp/pb.zip -d /pb && rm /tmp/pb.zip && chmod +x /pb/pocketbase

WORKDIR /pb
COPY pb_migrations /pb/pb_migrations
EXPOSE 8090
ENTRYPOINT ["/pb/pocketbase"]
CMD ["serve", "--http=0.0.0.0:8090", "--migrationsDir=/pb/pb_migrations"]
