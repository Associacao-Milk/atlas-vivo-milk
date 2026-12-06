from __future__ import annotations

import argparse
import json
import mimetypes
import sys
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--root",
        type=Path,
        default=Path(r"C:\Users\Utilizador\MILK_AI_STATE_CANONICO"),
    )
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()

    root = args.root.resolve()
    sys.path.insert(0, str(root / "src"))

    from milk_ai.runtime_research_bridge import RuntimeResearchBridge

    runtime = RuntimeResearchBridge(root, persist_traces=False)

    if not hasattr(runtime, "atlas_vivo_visual"):
        raise RuntimeError(
            "Atlas Vivo visual projection is not active in runtime"
        )

    web_root = root / "atlas_vivo_webgl"

    class Handler(BaseHTTPRequestHandler):
        server_version = "MILKAtlasVivo/1.0"

        def log_message(self, fmt, *args):
            # Avoid persistent query logging.
            return

        def _headers(self, content_type, status=200):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header(
                "Permissions-Policy",
                "geolocation=(), camera=(), microphone=()",
            )
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; "
                "script-src 'self'; "
                "style-src 'self'; "
                "img-src 'self' data:; "
                "connect-src 'self'; "
                "font-src 'self'; "
                "object-src 'none'; "
                "frame-ancestors 'none'; "
                "base-uri 'none'; "
                "form-action 'self'",
            )
            self.end_headers()

        def _json(self, value, status=200):
            body = json.dumps(
                value, ensure_ascii=False, separators=(",", ":")
            ).encode("utf-8")
            self._headers("application/json; charset=utf-8", status)
            self.wfile.write(body)

        def do_GET(self):
            parsed = urlparse(self.path)

            if parsed.path == "/api/status":
                return self._json(runtime.atlas_vivo_visual.status())

            if parsed.path == "/api/constellation":
                q = parse_qs(parsed.query).get("q", [""])[0]
                if len(q) > 300:
                    return self._json(
                        {"error": "query_too_long"},
                        400,
                    )
                return self._json(
                    runtime.atlas_vivo_visual.constellation(q)
                )

            if parsed.path == "/api/territory":
                return self._json(
                    runtime.atlas_vivo_visual.territorial_overview()
                )

            rel = parsed.path.lstrip("/") or "index.html"
            candidate = (web_root / rel).resolve()

            try:
                candidate.relative_to(web_root.resolve())
            except Exception:
                self._headers("text/plain; charset=utf-8", 403)
                self.wfile.write(b"forbidden")
                return

            if not candidate.exists() or not candidate.is_file():
                self._headers("text/plain; charset=utf-8", 404)
                self.wfile.write(b"not found")
                return

            ctype, _ = mimetypes.guess_type(candidate.name)
            ctype = ctype or "application/octet-stream"
            if ctype.startswith("text/") or ctype in {
                "application/javascript",
                "application/json",
            }:
                ctype += "; charset=utf-8"

            self._headers(ctype)
            self.wfile.write(candidate.read_bytes())

    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)

    print("=" * 72)
    print("MILK — ATLAS VIVO WEBGL SOBERANO")
    print("=" * 72)
    print(f"LOCAL: http://127.0.0.1:{args.port}/")
    print("BIND: 127.0.0.1")
    print("REDE EXTERNA: False")
    print("WRITE-BACK: False")
    print("CTRL+C para encerrar.")
    httpd.serve_forever()


if __name__ == "__main__":
    main()
