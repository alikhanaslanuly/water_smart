FROM golang:1.27-alpine AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY cmd ./cmd
COPY internal ./internal
COPY migrations ./migrations
RUN CGO_ENABLED=0 go build -trimpath -o /api ./cmd/api

FROM alpine:3.22
COPY --from=build /api /usr/local/bin/api
USER nobody
EXPOSE 8080
ENTRYPOINT ["api"]
