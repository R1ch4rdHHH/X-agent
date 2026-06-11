# AI Generated Start
import json
from pathlib import Path

from fastapi.testclient import TestClient

from xagent.web.app import create_app


ROOT = Path(__file__).resolve().parents[2]
FRONTEND_SRC = ROOT / "frontend" / "src"


def test_react_frontend_scaffold_contract():
    package = json.loads((ROOT / "frontend" / "package.json").read_text(encoding="utf-8"))
    assert package["dependencies"]["react"].startswith("^19.")
    assert package["dependencies"]["xstate"].startswith("^5.")
    assert package["devDependencies"]["tailwindcss"].startswith("^3.")
    assert package["devDependencies"]["vite"].startswith("^6.")
    assert package["scripts"]["build"] == "node ./scripts/build.cjs"


def test_react_frontend_uses_requested_palette():
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8").lower()
    assert "#eab84b" in css
    assert "#f5d9af" in css
    assert "#451e02" in css


def test_react_feature_parity_modules_exist():
    """React app includes pages and workbench tabs aligned with legacy UI."""
    required = [
        FRONTEND_SRC / "pages" / "CommandCenterPage.tsx",
        FRONTEND_SRC / "pages" / "ProjectsPage.tsx",
        FRONTEND_SRC / "pages" / "DataVaultPage.tsx",
        FRONTEND_SRC / "pages" / "SettingsPage.tsx",
        FRONTEND_SRC / "pages" / "ModelZooPage.tsx",
        FRONTEND_SRC / "features" / "workbench" / "RunWorkbench.tsx",
        FRONTEND_SRC / "features" / "workbench" / "tabs" / "ReviewTab.tsx",
        FRONTEND_SRC / "features" / "workbench" / "tabs" / "ExperimentsTab.tsx",
        FRONTEND_SRC / "components" / "CommandPalette.tsx",
        FRONTEND_SRC / "layout" / "AppShell.tsx",
    ]
    for path in required:
        assert path.exists(), f"missing {path.relative_to(ROOT)}"


def test_static_routes_serve_spa(project_env):
    client = TestClient(create_app())
    for path in ("/launch", "/dashboard", "/projects", "/data", "/settings", "/model-zoo"):
        res = client.get(path)
        assert res.status_code == 200
        assert "root" in res.text.lower() or "x-agent" in res.text.lower()
# AI Generated End
