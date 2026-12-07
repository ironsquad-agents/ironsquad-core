"""HTTP server. Binds to localhost: only the auth proxy in the same pod can reach it."""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .authz import is_allowed
from .config import Config
from .render import page
from .sources import github_reviews, parse_actions, read_workspace


def collect(cfg: Config):
    actions, errors = [], []
    try:
        actions += parse_actions(read_workspace(cfg))
    except Exception as exc:  # noqa: BLE001
        errors.append(f"Workspace: {exc}")
    try:
        actions += github_reviews(cfg)
    except Exception as exc:  # noqa: BLE001
        errors.append(f"GitHub: {exc}")
    return actions, errors


def make_handler(cfg: Config):
    class Handler(BaseHTTPRequestHandler):
        server_version = "ironsquad-panel"

        def _send(self, code: int, body: str, ctype: str = "text/html; charset=utf-8"):
            data = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):  # noqa: N802
            if self.path == "/healthz":
                return self._send(200, "ok", "text/plain")
            user = self.headers.get(cfg.identity_header)
            if not is_allowed(user, cfg):
                return self._send(403, "<h1>403</h1><p>Access denied.</p>")
            actions, errors = collect(cfg)
            return self._send(200, page(cfg.title, user, actions, errors))

        def log_message(self, fmt, *args):  # keep access log, without query strings
            super().log_message(fmt, *args)

    return Handler


def main():
    cfg = Config()
    ThreadingHTTPServer((cfg.bind, cfg.port), make_handler(cfg)).serve_forever()


if __name__ == "__main__":
    main()
