"""本地演示靶场：故意缺少安全响应头并暴露 /admin，用于验证扫描器。"""
from http.server import BaseHTTPRequestHandler, HTTPServer

HOME = b"<html><head><title>Demo Target</title></head><body><h1>Pi-Sentinel Demo</h1><p>Intentionally insecure demo site.</p></body></html>"
ADMIN = b"<html><head><title>Admin Console</title></head><body><h1>Admin Console</h1></body></html>"


class Handler(BaseHTTPRequestHandler):
    server_version = "DemoServer/1.0"

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            body, code = HOME, 200
        elif self.path.startswith("/admin"):
            body, code = ADMIN, 200
        elif self.path == "/robots.txt":
            body, code = b"User-agent: *\nDisallow: /admin\n", 200
        else:
            body, code = b"not found", 404

        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()   # 故意不发送任何安全响应头
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print("demo target: http://127.0.0.1:8899")
    HTTPServer(("127.0.0.1", 8899), Handler).serve_forever()
