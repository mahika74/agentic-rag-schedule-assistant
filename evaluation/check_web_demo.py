#!/usr/bin/env python3
"""Dependency-free checks for the FastAPI-served portfolio web demo."""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app.py"
HTML = ROOT / "frontend" / "index.html"
CSS = ROOT / "frontend" / "styles.css"
JS = ROOT / "frontend" / "app.js"
DATABASE = ROOT / "database.py"
TIME_UTILS = ROOT / "time_utils.py"


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)
    print(f"PASS {message}")


def collect_routes(tree: ast.AST) -> dict[tuple[str, str], ast.FunctionDef]:
    routes: dict[tuple[str, str], ast.FunctionDef] = {}
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for decorator in node.decorator_list:
            if not isinstance(decorator, ast.Call):
                continue
            target = decorator.func
            if not (
                isinstance(target, ast.Attribute)
                and isinstance(target.value, ast.Name)
                and target.value.id == "app"
                and target.attr in {"get", "post"}
                and decorator.args
                and isinstance(decorator.args[0], ast.Constant)
            ):
                continue
            routes[(target.attr.upper(), str(decorator.args[0].value))] = node
    return routes


def main() -> int:
    for path in (APP, HTML, CSS, JS, DATABASE, TIME_UTILS):
        check(path.is_file(), f"{path.relative_to(ROOT)} exists")

    app_source = APP.read_text(encoding="utf-8")
    html_source = HTML.read_text(encoding="utf-8")
    css_source = CSS.read_text(encoding="utf-8")
    js_source = JS.read_text(encoding="utf-8")

    tree = ast.parse(app_source, filename=str(APP))
    routes = collect_routes(tree)
    check(("GET", "/") in routes, "GET / route is registered")
    root_source = ast.get_source_segment(app_source, routes[("GET", "/")]) or ""
    check("FileResponse" in root_source and "index.html" in root_source,
          "GET / serves the interactive frontend")
    check(("GET", "/health") in routes, "GET /health remains available")
    check(("GET", "/schedule") in routes, "GET /schedule remains available")
    check(("POST", "/chat") in routes, "POST /chat remains available")
    check('"/static"' in app_source and "StaticFiles" in app_source,
          "frontend assets are served from /static")
    check("get_session_identity" in app_source and "set_cookie" in app_source,
          "API assigns an opaque browser-session cookie")
    check("httponly=True" in app_source and "samesite=\"lax\"" in app_source,
          "session cookie uses HttpOnly and SameSite=Lax")
    check("repository.load_or_create_schedule" in app_source and "repository.save_schedule" in app_source,
          "API loads and saves schedules through the database repository")
    check("session_vectorstore" in app_source and "collection_name=f\"schedule_{suffix}\"" in app_source,
          "RAG collection is scoped to the visitor session")
    check("DATABASE_URL" in DATABASE.read_text(encoding="utf-8"),
          "database supports an environment-configured connection URL")
    check("timezone_name" in DATABASE.read_text(encoding="utf-8"),
          "database stores the browser session timezone")
    check("x-timezone" in app_source and "local_today(timezone_name)" in app_source,
          "API interprets schedule dates in the stored session timezone")
    check("load_dotenv()" in app_source,
          "local .env values load before Gemini client imports")
    check("ZoneInfo" in TIME_UTILS.read_text(encoding="utf-8"),
          "timezone validation uses IANA timezone identifiers")

    check('href="/static/styles.css"' in html_source,
          "HTML loads the local stylesheet")
    check('src="/static/app.js"' in html_source,
          "HTML loads the local application script")
    check('id="chat-form"' in html_source and 'id="message-input"' in html_source,
          "HTML exposes the chat form")
    check('id="event-list"' in html_source,
          "HTML exposes the schedule list")
    check('fetch("/health"' in js_source,
          "frontend checks backend health")
    check('fetch("/schedule"' in js_source,
          "frontend loads schedule events")
    check('fetch("/chat"' in js_source,
          "frontend sends chat requests")
    check("@media (max-width: 720px)" in css_source,
          "stylesheet includes a mobile layout")

    print("Web demo contract checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
