"""Black-box smoke test for the prebuilt Windows demo, using Chrome and Playwright."""

import argparse
import json
import os
import re
import socket
import subprocess
import threading
import time
import uuid
from contextlib import ExitStack, contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = "https://localhost:44316"
SERVICES = (
    ("IDP/RGF.Demo.IDP/src", "RGF.Demo.IDP", 11900),
    ("src/RGFDemo.WebAPI", "RGFDemo.WebAPI", 11913),
    ("src/RGFDemo.BlazorApp", "RGFDemo.BlazorApp", 44316),
)
AI = "Recrovit__AI__Providers__OpenAI__"
LOCAL_KEY = "local-test-only"
MODEL_CALL = ("/v1/responses", "gpt-6-luna")


class LocalProvider(BaseHTTPRequestHandler):
    def do_POST(self):
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.calls.append((self.path, request["model"]))
        if self.headers.get("Authorization") != f"Bearer {LOCAL_KEY}":
            self.reply(401, {"error": {"message": "Test key rejected", "code": "invalid_api_key"}})
            return

        output = request["text"]["format"]["schema"]["properties"]["output"]
        answer = {"userMessage": "Local test response", "output": {}}
        if "intent" in output["properties"]:
            answer = {"userMessage": None, "output": {
                "intent": "chat", "language": "eng", "targetMode": None,
                "targetEntityName": None, "targetEntityVersion": None}}
        self.reply(200, {
            "id": "resp_test", "object": "response", "created_at": 1700000000,
            "status": "completed", "model": request["model"],
            "output": [{"id": "msg_test", "type": "message", "role": "assistant", "status": "completed",
                        "content": [{"type": "output_text", "text": json.dumps(answer), "annotations": []}]}],
            "usage": {"input_tokens": 100, "output_tokens": 20, "total_tokens": 120,
                      "input_tokens_details": {"cached_tokens": 0}, "output_tokens_details": {"reasoning_tokens": 0}}
        })

    def reply(self, status, body):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())


@contextmanager
def local_provider():
    with HTTPServer(("127.0.0.1", 0), LocalProvider) as provider:
        provider.calls = []
        thread = threading.Thread(target=provider.serve_forever, daemon=True)
        thread.start()
        try:
            yield provider
        finally:
            provider.shutdown()
            thread.join()


def listening(port):
    with socket.socket() as sock:
        sock.settimeout(0.3)
        return sock.connect_ex(("127.0.0.1", port)) == 0


@contextmanager
def service(directory, name, port, env, logs, configuration):
    with (logs / f"{name}.log").open("w") as log:
        proc = subprocess.Popen(["dotnet", f"bin/{configuration}/net10.0/{name}.dll", "--urls", f"https://localhost:{port}"],
                                cwd=ROOT / directory, env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(300):
                if proc.poll() is not None:
                    raise RuntimeError(f"{name} startup failed. Check the application logs.")
                if listening(port):
                    break
                time.sleep(0.5)
            else:
                raise TimeoutError(f"{name} startup timed out.")
            yield
        finally:
            proc.terminate()
            proc.wait(timeout=10)


@contextmanager
def demo(env, logs, configuration):
    if any(listening(port) for _, _, port in SERVICES):
        raise RuntimeError("The demo ports must be free.")
    with ExitStack() as stack:
        for directory, name, port in SERVICES:
            stack.enter_context(service(directory, name, port, env, logs, configuration))
        yield


def sign_in(browser, user, page=None):
    page = page or browser.new_page()
    page.set_default_timeout(25000)
    page.goto(URL + "/rgf")
    page.get_by_placeholder("Username", exact=True).fill(user)
    page.get_by_placeholder("Password", exact=True).fill("rgfdemo")
    page.get_by_role("button", name="Login", exact=True).click()
    page.get_by_text(f"Hello, RGF {user}!").first.wait_for()
    page.get_by_role("button", name="Recroby").first.wait_for()
    return page


def ask(page, expected):
    page.get_by_role("button", name="Recroby").first.click()
    page.locator("textarea:visible").last.fill("Hello")
    page.get_by_role("button", name="Send", exact=True).click()
    page.get_by_text(expected, exact=False).first.wait_for()


def check(browser, env, logs, provider, admin_first, configuration):
    # Use the local Responses API for both runs, including the rejected placeholder key.
    env[AI + "Type"] = "OpenAICompatible"
    env[AI + "Endpoint"] = f"http://127.0.0.1:{provider.server_port}/v1"
    env[AI + "ApiKey"] = "<YOUR_OPENAI_API_KEY>"
    with demo(env, logs, configuration):
        page = browser.new_page()
        page.goto(URL)
        assert page.evaluate("async () => (await fetch('/api/userinfo')).status") == 401
        assert page.goto("https://localhost:11913/api/rgf/capabilities").json()["recrobyEnabled"]
        page.close()
        if admin_first:
            sign_in(browser, "admin").close()
        page = sign_in(browser, "user1")
        page.goto(URL + "/userinfo")
        expect(page.locator("dd", has_text="RGF user1")).to_be_visible(timeout=20000)
        page.get_by_role("button", name="Sign out").click()
        confirm = page.get_by_role("button", name="Yes")
        done = page.get_by_text("You are now logged out")
        confirm.or_(done).wait_for()
        if confirm.is_visible():
            confirm.click()
        done.wait_for()
        page = sign_in(browser, "admin", page)
        page.locator('select:has(option[value="10001"])').select_option(label="1997 Sales Overview Dashboard")
        page.get_by_text("Total Net Revenue (1997)").first.wait_for()
        page.locator('select:has(option[value="10001"])').select_option(label="1997 Sales Breakdown Dashboard")
        page.get_by_text("Net Revenue by Product Category (1997)").first.wait_for()
        page.get_by_text("Northwind", exact=True).first.click()
        page.get_by_text("Order Details", exact=True).first.click()
        page.get_by_text("Queso Cabrales", exact=True).first.dblclick()
        slider = page.locator("#customRange1")
        slider.press("End")
        slider.press("Tab")
        expect(slider).to_have_value("1")
        page.get_by_text("Apply", exact=True).last.click()
        # RecroDict can return the scoped Discount key when the translation is missing.
        errors = page.locator("form:has(#customRange1) .validation-message")
        expect(errors.filter(has_text=re.compile(r"\bdiscount\b", re.I)).first).to_be_visible(timeout=25000)
        page.goto(URL + "/rgf")
        page.get_by_text("Northwind", exact=True).first.click()
        page.get_by_text("Products", exact=True).first.click()
        page.get_by_text("Chai", exact=True).first.wait_for()
        ask(page, "configuration error")
        assert provider.calls == [MODEL_CALL], provider.calls
        page.close()

    provider.calls.clear()
    env[AI + "ApiKey"] = LOCAL_KEY
    with demo(env, logs, configuration):
        page = sign_in(browser, "admin")
        ask(page, "Local test response")
        assert provider.calls == [MODEL_CALL] * 2, provider.calls
        page.close()
        provider.calls.clear()
        page = sign_in(browser, "user1")
        ask(page, "AI Credit access is disabled")
        assert not provider.calls, provider.calls
        page.close()


def localdb_connection():
    info = subprocess.check_output(["SqlLocalDB", "info", "MSSQLLocalDB"])
    pipe = re.search(rb"np:\\\\\.\\pipe\\LOCALDB#[0-9A-Fa-f]+\\tsql\\query", info)
    if not pipe:
        raise RuntimeError("An already running MSSQLLocalDB instance is required.")
    return f"Server={pipe[0].decode()};Trusted_Connection=True;TrustServerCertificate=True;"


def test_environment(database, run_id, mvc=False):
    logs = ROOT / ".codex-logs"
    logs.mkdir(exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(
        ("RECROVIT__", "CONNECTIONSTRINGS__", "RGF_", "JWTBEAREROPTIONS__", "ASPNETCORE_", "DOTNET_ENVIRONMENT"))}
    env["ASPNETCORE_ENVIRONMENT"] = "Development"
    env["NO_PROXY"] = "localhost,127.0.0.1,::1"
    if not mvc or database == "SQLServer":
        local = localdb_connection()
    if not mvc:
        env["ConnectionStrings__DefaultConnection"] = local + "Database=RGF.Demo.IDP.Test." + run_id
    name = ("RGFDemoMVC" if mvc else "RGFDemo") + ".Test." + run_id
    key = "ConnectionStrings__" + database
    if database == "SQLServer":
        env[key] = local + "Database=" + name
    elif database == "PostgreSQL":
        source = os.environ[key]
        connection, count = re.subn(r"(?i)(^|;)\s*Database\s*=[^;]*", rf"\1Database={name}", source)
        if count != 1 or re.search(r"(?i)(^|;)\s*(dbname|initial catalog)\s*=", connection):
            raise ValueError("Expected one explicit PostgreSQL Database setting.")
        env[key] = connection
    else:
        env[key] = os.environ[key]
    env["Recrovit__RecroGridFramework__DefaultConnectionName"] = database
    return env


def check_oracle_schema(connection):
    import oracledb

    fields = {k.strip().lower(): v for part in connection.split(";") if part.strip()
              for k, v in [part.split("=", 1)]}
    with oracledb.connect(user=fields["user id"], password=fields["password"], dsn=fields["data source"]) as db:
        with db.cursor() as cursor:
            cursor.execute("select count(*) from dual where sys_context('USERENV', 'CURRENT_SCHEMA') = user")
            if not cursor.fetchone()[0] or int(db.version.split(".")[0]) < 21:
                raise RuntimeError("The demo requires the connected user's own Oracle 21c+ schema.")
            cursor.execute("select count(*) from user_tables")
            if cursor.fetchone()[0]:
                raise RuntimeError("The Oracle schema is not empty. No tables were changed.")


def check_mvc(browser, env, logs, configuration):
    if listening(11913):
        raise RuntimeError("Stop the Web API and MVC before the manual initialization test.")
    env["Recrovit__RecroSec__SingleUserMode"] = "true"
    with service("Legacy/RGFDemo.MVC", "RGF.Demo.MVC", 11913, env, logs, configuration):
        page = browser.new_page()
        page.goto("https://localhost:11913/RGF/Admin/InitDatabase")
        page.locator("#initdatabase").click()
        with page.expect_response(lambda r: r.url.endswith("/RecroGrid/InitDatabase"), timeout=180000) as response:
            page.get_by_text("Yes", exact=True).last.click()
        assert response.value.ok
        response.value.finished()
        # The MVC endpoint also returns HTTP 200 on import errors. Check the completed progress list.
        progress = page.locator("#files:not(:has(.indicator-icon))")
        expect(progress.locator("li").last).to_have_text(
            "Import.Update RGFDemo/1.1/1997.Sales.Breakdown.Dashboard.json", timeout=25000)
        expect(progress).to_contain_text("import-mvc.sql")
        expect(progress).not_to_contain_text("init-recroby.sql")
        page.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--configuration", choices=["Debug", "Release"], default="Debug",
                        help="Build configuration of the prebuilt applications (default: Debug).")
    parser.add_argument("--database", choices=["SQLServer", "PostgreSQL", "Oracle26"], default="SQLServer")
    parser.add_argument("--admin-first", action="store_true")
    parser.add_argument("--mvc", action="store_true")
    parser.add_argument("--oracle-prepared", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without Python optimization so all smoke test assertions are enabled.")
    if args.database == "Oracle26" and not args.oracle_prepared:
        parser.error("Prepare an empty Oracle demo schema and confirm with --oracle-prepared.")
    run_id = uuid.uuid4().hex[:12]
    print(f"Testing {args.database} in {args.configuration}, run {run_id}", flush=True)
    env = test_environment(args.database, run_id, args.mvc)
    if args.database == "Oracle26":
        check_oracle_schema(env["ConnectionStrings__Oracle26"])
    logs = ROOT / ".codex-logs"
    with TemporaryDirectory(dir=logs) as temp, sync_playwright() as pw:
        env["APPDATA"] = temp
        with pw.chromium.launch(channel="chrome") as browser:
            if args.mvc:
                check_mvc(browser, env, Path(temp), args.configuration)
            else:
                with local_provider() as provider:
                    check(browser, env, Path(temp), provider, args.admin_first, args.configuration)
    print(f"{args.configuration} smoke test passed.")


if __name__ == "__main__":
    main()
