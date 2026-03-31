"""诊断 Flask 无法响应请求的问题"""
import sys
print(f"Python version: {sys.version}")

# 1. 测试最简单的 HTTP 服务器
print("\n=== 测试 1: 最简单的 Flask ===")
try:
    from flask import Flask
    app = Flask(__name__)

    @app.route("/test")
    def test():
        return "OK"

    print("Flask app 创建成功")
except Exception as e:
    print(f"Flask 创建失败: {e}")
    sys.exit(1)

# 2. 测试端口绑定
print("\n=== 测试 2: 端口绑定 ===")
import socket
def check_port(port):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    result = sock.connect_ex(('127.0.0.1', port))
    sock.close()
    return result == 0

print(f"端口 5000 是否被占用: {check_port(5000)}")
print(f"端口 8080 是否被占用: {check_port(8080)}")

# 3. 测试项目的 app 创建
print("\n=== 测试 3: 项目 app 创建 ===")
try:
    from src.main.web.app import create_app
    project_app = create_app()
    print("项目 app 创建成功")
except Exception as e:
    print(f"项目 app 创建失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 4. 测试 Test Client
print("\n=== 测试 4: Test Client ===")
try:
    with project_app.test_client() as client:
        resp = client.get("/health")
        print(f"/health 响应: {resp.status_code} - {resp.data}")
except Exception as e:
    print(f"Test Client 失败: {e}")
    import traceback
    traceback.print_exc()

# 5. 尝试用不同的方式启动
print("\n=== 测试 5: 使用 WSGI 服务器 ===")
try:
    from werkzeug.serving import make_server

    server = make_server('127.0.0.1', 5001, app)
    print("WSGI 服务器创建成功，监听 127.0.0.1:5001")
    print("尝试用 curl http://127.0.0.1:5001/test 访问")

    # 测试请求
    import threading
    import urllib.request

    def make_request():
        try:
            with urllib.request.urlopen('http://127.0.0.1:5001/test', timeout=5) as resp:
                print(f"请求成功: {resp.read().decode()}")
        except Exception as e:
            print(f"请求失败: {e}")

    # 启动请求线程
    thread = threading.Thread(target=make_request)
    thread.start()

    # 处理一个请求后退出
    server.handle_request()
    thread.join(timeout=5)

except Exception as e:
    print(f"WSGI 测试失败: {e}")
    import traceback
    traceback.print_exc()

print("\n=== 诊断完成 ===")
