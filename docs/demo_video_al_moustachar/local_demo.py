"""Run the real browser walkthrough against an isolated demo instance."""
import json
import logging
import os
import re
import subprocess
import sys
import tempfile
import time
import threading
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RETRY = "retry" in sys.argv or os.environ.get("ALM_VIDEO_RETRY") == "1"
CAP = HERE / ("capture_retry" if RETRY else "capture")
PORT = 8181 if RETRY else 8180
URL = f"http://127.0.0.1:{PORT}/index.html"


def serve():
    from fastapi.staticfiles import StaticFiles
    import uvicorn
    from backend.main import app
    from orchestration.adapters.astra_client import AstraDBAdapter, COLL_LEGAL_ARTICLES, COLL_FAQ_ENTRIES
    from orchestration.adapters.langflow_client import LangflowClient, LangflowClientError

    messages = []
    original = AstraDBAdapter.get_collection

    class LocalCollection:
        def __init__(self, name):
            self.name = name

        def find(self, query, limit=3):
            return [m for m in messages if all(m.get(k) == v for k, v in query.items())][-limit:] if self.name == "chat_messages" else []

        def insert_one(self, doc):
            if self.name != "chat_messages":
                raise RuntimeError("Demo collection is read only")
            messages.append(doc)

    def collection(adapter, name):
        if name in (COLL_LEGAL_ARTICLES, COLL_FAQ_ENTRIES):
            return original(adapter, name)
        return LocalCollection(name)

    AstraDBAdapter.get_collection = collection
    def unavailable(*args, **kwargs):
        raise LangflowClientError("External workflow disabled for the isolated demo")

    LangflowClient.run_document_agent = unavailable
    LangflowClient.run_fallback_agent = unavailable
    app.mount("/", StaticFiles(directory=ROOT / "frontend" / "dist", html=True))
    class SafeLog(logging.Handler):
        def emit(self, record):
            if record.name not in ("backend.routes.chat", "orchestration.adapters.llm_client", "orchestration.nodes.reflection"):
                return
            exception = type(record.exc_info[1]).__name__ if record.exc_info else ""
            status = re.findall(r"HTTP\s+(\d{3})", record.getMessage())
            provider = next((x for x in ("groq", "gemini") if x in record.getMessage().lower()), "")
            with (CAP / "provider_status.txt").open("a", encoding="ascii") as log:
                print(record.name, record.levelname, provider, ",".join(status), exception, file=log)

    logging.getLogger().handlers = [SafeLog()]
    logging.getLogger().setLevel(logging.WARNING)
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=PORT, access_log=False))

    def wait_for_stop():
        stop = Path(os.environ["ALM_VIDEO_STOP"])
        while not stop.exists():
            time.sleep(.2)
        server.should_exit = True

    threading.Thread(target=wait_for_stop, daemon=True).start()
    server.run()


def walkthrough(browser):
    from playwright.sync_api import expect

    context = browser.new_context(viewport={"width": 1280, "height": 800},
                                  record_video_dir=CAP, record_video_size={"width": 1280, "height": 800})
    page = context.new_page()
    start = time.monotonic()
    events, shots = {}, []
    page.on("pageerror", lambda _: events.setdefault("browser_exceptions", []).append("Uncaught exception"))
    page.on("response", lambda r: events.setdefault("http_errors", []).append([r.request.method, r.url.split("?")[0].split("/api/v1/")[-1], r.status]) if "/api/v1/" in r.url and r.status >= 400 else None)

    def shot(name):
        page.wait_for_timeout(550)
        page.screenshot(path=CAP / f"{name}.png")
        shots.append([name, round(time.monotonic() - start, 2)])

    def action(name, fn):
        try:
            events[name] = fn() or "OK"
        except Exception as exc:
            events[name] = {"error": type(exc).__name__}
            shot(name + "_error")
        finally:
            (CAP / "results.json").write_text(json.dumps({"results": events, "shots": shots}, ensure_ascii=False, indent=2), encoding="utf-8")

    def click(name, exact=False):
        page.get_by_role("button", name=name, exact=exact).first.click(timeout=6500)

    def navigate(group, name):
        click(group)
        click(name)

    def login(role):
        page.goto(URL)
        page.evaluate("localStorage.clear()")
        page.reload()
        click("Se connecter", True)
        page.get_by_text("Accès rapide Démo / Soutenance", exact=True).click()
        with page.expect_response(lambda r: "/auth/login" in r.url) as pending:
            click(role, True)
        assert pending.value.ok
        page.locator(".app-header").wait_for(timeout=6500)
        with page.expect_response(lambda r: "/auth/me" in r.url, timeout=10000) as profile:
            page.reload()
        assert profile.value.ok
        return profile.value.json()["role"]

    def landing():
        page.goto(URL)
        shot("01_accueil")
        click("العربية", True)
        expect(page.locator("html")).to_have_attribute("dir", "rtl")
        shot("02_arabe")
        click("Français", True)
        expect(page.locator("html")).to_have_attribute("dir", "ltr")

    def chat(name, question):
        navigate("Consultation & Analyse", "Assistant Juridique")
        box = page.locator("textarea").first
        box.fill(question)
        shot(name + "_question")
        with page.expect_response(lambda r: r.url.endswith("/api/v1/chat") and r.request.method == "POST", timeout=110000) as response:
            box.press("Enter")
        res = response.value
        page.locator(".chat-bubble--assistant").last.wait_for(timeout=12000)
        if res.ok:
            button = page.locator(".chat-bubble--assistant").last.locator(".chat-sources__toggle")
            if button.count():
                button.click()
        shot(name)
        if not res.ok:
            return {"http": res.status}
        result = res.json()
        return {k: result.get(k) for k in ("status", "sources", "confidence", "requires_human_review")}

    def filing():
        navigate("Démarches & Dossiers", "E-Filing")
        page.locator("#EFiling-parties").scroll_into_view_if_needed()
        for field, value in zip(page.locator("form input[type=text]").all(), ["Société Exemple A", "DEMO-01", "Adresse fictive A", "Société Exemple B", "Adresse fictive B", "Litige fictif de démonstration"]):
            field.fill(value)
        shot("09_efiling")
        with page.expect_response(lambda r: r.url.endswith("/efiling") and r.request.method == "POST", timeout=12000) as response:
            page.locator("form button[type=submit]").click()
        shot("10_depot")
        return {"http": response.value.status, "reference": response.value.json().get("reference")}

    def tracking():
        navigate("Démarches & Dossiers", "Suivi de Dossier")
        ref = events.get("efiling", {}).get("reference")
        if ref:
            item = page.get_by_text(ref, exact=False).last
            item.scroll_into_view_if_needed(timeout=6000)
            item.click()
        shot("11_suivi")
        return {"reference_found": bool(ref)}

    def mediation():
        navigate("Démarches & Dossiers", "Médiation")
        fields = page.locator("form input[type=text]")
        fields.nth(0).fill("Société Exemple A")
        fields.nth(1).fill("Société Exemple B")
        page.locator("form textarea").first.fill("Différend fictif pour la démonstration.")
        with page.expect_response(lambda r: r.url.endswith("/mediation") and r.request.method == "POST", timeout=15000) as response:
            page.locator("form button[type=submit]").click()
        shot("12_mediation")
        return {"http": response.value.status}

    def audit():
        navigate("Consultation & Analyse", "Audit Contrats")
        page.locator("textarea").fill("Contrat fictif de bail commercial. La clause résolutoire prévoit une résiliation pour loyers impayés sans mise en demeure. Les parties sont Société Exemple A et Société Exemple B.")
        shot("13_audit")
        with page.expect_response(lambda r: "/documents/analyze-text" in r.url, timeout=115000) as response:
            click("Lancer l’Audit Documentaire")
        shot("14_audit_resultat")
        res = response.value
        return {"http": res.status, **({k: res.json().get(k) for k in ("status", "sources", "requires_human_review")} if res.ok else {})}

    def role(label, nav, capture):
        result = login(label)
        navigate("Revue & Supervision", nav)
        shot(capture)
        return result

    try:
        action("langue", landing)
        action("citoyen", lambda: login("Utilisateur"))
        shot("03_navigation")
        if not RETRY:
            action("chikak", lambda: chat("04_chikak", "Quelles sont les conditions du divorce pour discorde (Chikak) ?"))
            action("consentement", lambda: chat("05_consentement", "ما هي شروط الطلاق بالتراضي وفق المادة 114 من مدونة الأسرة؟"))
        action("khul", lambda: chat("06_khul", "Quels articles 115 à 120 de la Moudawana encadrent le khul ?"))
        action("abstention", lambda: chat("07_abstention", "Quel article de la Moudawana fixe la procédure pour immatriculer une base sur Mars ?"))
        if not RETRY:
            action("efiling", filing)
            action("suivi", tracking)
            action("mediation", mediation)
            action("audit", audit)
            action("avocat", lambda: role("Avocat", "Portail Juriste", "15_juriste"))
            action("admin", lambda: role("Admin", "Supervision Admin", "16_admin"))
    finally:
        video = page.video
        context.close()
        video.save_as(CAP / "parcours_brut.webm")
        Path(video.path()).unlink(missing_ok=True)


def run():
    from playwright.sync_api import sync_playwright
    CAP.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="almoustachar-video-") as tmp:
        stop = Path(tmp) / "stop"
        env = dict(os.environ, PYTHONPATH=str(ROOT), DISABLE_MCP_MOUNT="1",
                   ALM_VIDEO_RETRY="1" if RETRY else "0", ALM_VIDEO_STOP=str(stop),
                   DATABASE_URL="sqlite:///" + (Path(tmp) / "demo.sqlite").as_posix(),
                   JWT_SECRET=os.urandom(32).hex())
        server = subprocess.Popen([sys.executable, str(__file__), "serve"], cwd=ROOT, env=env,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(60):
                if server.poll() is not None:
                    raise RuntimeError("Demo server exited")
                try:
                    urllib.request.urlopen(URL, timeout=1).close()
                    break
                except OSError:
                    time.sleep(.5)
            else:
                raise RuntimeError("Demo server unavailable")
            with sync_playwright() as pw:
                browser = pw.chromium.launch(channel="msedge")
                walkthrough(browser)
                browser.close()
        finally:
            stop.touch()
            server.wait(timeout=15)


if __name__ == "__main__":
    serve() if sys.argv[1:] == ["serve"] else run()
