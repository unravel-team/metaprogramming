FROM golang:1.26-alpine AS build

WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY . .
# Supply the host build-version explicitly; Docker contexts normally omit Git history.
ARG BUILD_VERSION
RUN CGO_ENABLED=0 GOOS=linux go build -trimpath -ldflags="-s -w -X example.com/golang-scaffold.Version=$BUILD_VERSION" -o /out/golang ./cmd/golang

FROM gcr.io/distroless/static-debian12:nonroot

COPY --from=build /out/golang /golang
EXPOSE 8080
ENV PORT=8080
ENTRYPOINT ["/golang"]
