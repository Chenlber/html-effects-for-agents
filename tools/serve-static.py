#!/usr/bin/env python3
"""纯静态文件服务：补足 PRD §3.3 要求的 Content-Type charset。

用法: python3 serve-static.py <dist目录> <端口>
无应用逻辑、无后端、无写操作；仅按文件扩展名给出正确的 MIME 与 charset。
"""
import functools
import http.server
import sys


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".html": "text/html; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".md": "text/markdown; charset=utf-8",
        ".txt": "text/plain; charset=utf-8",
        ".js": "text/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".xml": "application/xml; charset=utf-8",
        ".webp": "image/webp",
        ".jpg": "image/jpeg",
        ".png": "image/png",
        ".svg": "image/svg+xml",
    }

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    root, port = sys.argv[1], int(sys.argv[2])
    handler = functools.partial(Handler, directory=root)
    print("serving %s on 0.0.0.0:%d" % (root, port), flush=True)
    http.server.ThreadingHTTPServer(("0.0.0.0", port), handler).serve_forever()
