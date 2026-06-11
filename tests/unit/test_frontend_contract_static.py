# AI Generated Start
from pathlib import Path


STATIC = Path(__file__).resolve().parents[2] / "src" / "xagent" / "web" / "static"


def test_run_store_is_loaded_before_history():
    html = (STATIC / "index.html").read_text(encoding="utf-8")

    assert "/static/js/store/run_store.js" in html
    assert html.index("/static/js/store/run_store.js") < html.index("/static/js/history.js")


def test_workspace_success_opens_workbench_overview():
    js = (STATIC / "js" / "workspace.js").read_text(encoding="utf-8")

    assert 'Router.goSession(id, "overview")' in js
    assert 'Router.goSession(this.sessionId, "overview")' in js


def test_command_palette_new_run_opens_create_wizard():
    js = (STATIC / "js" / "components" / "CommandPalette.js").read_text(encoding="utf-8")

    assert 'Router.go("/projects/new")' in js
# AI Generated End
