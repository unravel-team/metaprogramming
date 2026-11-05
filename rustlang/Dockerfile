FROM rust:1.98.1-bookworm AS builder
WORKDIR /app
COPY Cargo.toml Cargo.lock rust-toolchain.toml VERSION build.rs ./
COPY src ./src
ARG BUILD_VERSION=0.1.0-unknown
RUN BUILD_VERSION="$BUILD_VERSION" cargo build --locked --release

FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY --from=builder /app/target/release/rustlang /usr/local/bin/rustlang
USER 65532:65532
ENV HOST=0.0.0.0 PORT=8080
EXPOSE 8080
CMD ["rustlang", "serve"]
