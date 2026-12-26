import json
import os
from pathlib import Path

from datasette.app import Datasette
import uvicorn


ROOT = Path(__file__).resolve().parent
DEPLOYED = os.environ.get("INVENTORY_DEPLOYED") == "1"
DATABASE = ROOT / "data" / "inventory.db"


def create_app():
    if not DATABASE.is_file():
        raise FileNotFoundError("Run python3 prepare_snapshot.py SOURCE before starting Datasette")

    datasette = Datasette(
        immutables=[str(DATABASE)],
        metadata=json.loads((ROOT / "metadata.json").read_text()),
        template_dir=str(ROOT / "templates"),
        plugins_dir=str(ROOT / "plugins"),
        static_mounts=[("highway-assets", str(ROOT / "assets"))],
        settings={
            "allow_download": False,
            "default_page_size": 30,
            "force_https_urls": DEPLOYED,
            "max_returned_rows": 1000,
            "sql_time_limit_ms": 1000,
        },
    )
    native_app = datasette.app()

    async def application(scope, receive, send):
        if scope["type"] == "http":
            path = scope["path"]
            if path == "/":
                await send({
                    "type": "http.response.start",
                    "status": 303,
                    "headers": [(b"location", b"/dashboard")],
                })
                await send({"type": "http.response.body", "body": b""})
                return
            if path == "/healthz":
                await send({
                    "type": "http.response.start",
                    "status": 200,
                    "headers": [(b"content-type", b"text/plain; charset=utf-8")],
                })
                await send({"type": "http.response.body", "body": b"ok\n"})
                return
        await native_app(scope, receive, send)

    return application


app = create_app()

if __name__ == "__main__":
    uvicorn.run(
        app,
        host=os.environ.get("HOST", "0.0.0.0" if DEPLOYED else "127.0.0.1"),
        port=int(os.environ.get("PORT", "80" if DEPLOYED else "8001")),
        http="h11",
        loop="asyncio",
        ws="none",
        access_log=False,
    )
