
import os
import time
import secrets
import subprocess

import requests

from frontend import make_adapters
from tbigs_gradio import build_app, THEME, CSS

def create_backend():

    from backend import create_app
    from services import ask, get_public_fleet, allow_chat
    from flask import request, jsonify

    app = create_app(
        ask=ask,
        fleet=get_public_fleet,
        token=os.environ["TBIGS_API_TOKEN"]
    )

    @app.before_request
    def usage_protection():

        if (
            request.path == "/api/v1/chat"
            and not allow_chat()
        ):
            return jsonify(
                error="Service busy. Please try again shortly."
            ), 429

    return app


def main():

    os.environ.setdefault(
        "TBIGS_API_TOKEN",
        secrets.token_urlsafe(48)
    )

    os.environ.setdefault(
        "TBIGS_DATA_DIR",
        "/app/data"
    )

    backend_url = "http://127.0.0.1:8000"

    backend_process = subprocess.Popen([
        "gunicorn",
        "--bind", "127.0.0.1:8000",
        "--workers", "1",
        "--threads", "4",
        "--timeout", "600",
        "app:create_backend()"
    ])

    try:

        ready = False

        for _ in range(60):

            if backend_process.poll() is not None:
                raise RuntimeError("Flask backend exited")

            try:

                r = requests.get(
                    backend_url + "/health",
                    timeout=2
                )

                if r.status_code == 200:
                    ready = True
                    break

            except requests.RequestException:
                pass

            time.sleep(1)

        if not ready:
            raise RuntimeError("Flask backend startup failed")

        ask, fleet = make_adapters(
            backend_url,
            os.environ["TBIGS_API_TOKEN"]
        )

        ui = build_app(
            ask=ask,
            fleet=fleet,
            admin=False
        )

        ui.queue(
            default_concurrency_limit=2,
            max_size=30
        )

        ui.launch(
            server_name="0.0.0.0",
            server_port=7860,
            share=False,
            auth=None,
            theme=THEME,
            css=CSS,
            show_error=False
        )

    finally:

        backend_process.terminate()

        try:
            backend_process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            backend_process.kill()


if __name__ == "__main__":
    main()
