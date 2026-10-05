# 11 Multithreaded Web Server

## Description

A concurrent HTTP/1.1 web server implemented with Python standard library sockets and a custom worker thread pool. Handles keep-alive/close connection lifecycles, routing, HTTP method parsing, and MIME types.

## Features

- Custom worker `ThreadPool` powered by `queue.Queue`
- Non-blocking socket listener dispatching client connections to workers
- HTTP/1.1 request line and header parser (GET, HEAD, POST)
- Dynamic MIME type resolution (.html, .json, .txt, .css, .js, .png, etc.)
- Health/status telemetry endpoint (`/status`)
- Integrated concurrency self-test suite (`--test`)

## Tools Needed

- Python 3.8+ (Standard Library only)

## How to Run

Start server on default port 8080:
```bash
python main.py
```

Start server with custom port and worker thread count:
```bash
python main.py --port 9000 --workers 8
```

Run test suite:
```bash
python main.py --test
```

## Usage / Examples

```bash
# In terminal:
$ python main.py --port 8080
Server listening on http://127.0.0.1:8080 with 4 workers.
Endpoints: GET /, GET /status, GET /echo?msg=..., POST /echo

# Query status:
$ curl http://127.0.0.1:8080/status
{"server": "OS-Multithreaded-Web-Server", "uptime_seconds": 3.12, "total_requests": 1, "workers": 4}

# Echo payload:
$ curl -X POST -d "Hello OS" http://127.0.0.1:8080/echo
Hello OS
```
