# AI Generated Start
"""Run Web API + SPA: python -m xagent"""

from __future__ import annotations

import uvicorn

from xagent.shared.config import load_config


def main() -> None:
    cfg = load_config()
    web = cfg.get("web") or {}
    host = web.get("host", "0.0.0.0")
    port = int(web.get("port", 8080))
    uvicorn.run("xagent.web.app:create_app", factory=True, host=host, port=port, reload=False)


if __name__ == "__main__":
    main()
# AI Generated End
