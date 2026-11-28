from pathlib import Path

from aiohttp import web


class OverlayServer:

    def __init__(
        self,
        host: str,
        port: int,
    ):
        self.host = host
        self.port = port

        self.app = web.Application()

        # 프로젝트 루트
        project_root = (
            Path(__file__)
            .resolve()
            .parents[2]
        )

        self.overlay_path = (
            project_root
            / "web"
            / "index.html"
        )

        self.app.router.add_get(
            "/overlay",
            self.overlay,
        )

    async def overlay(
        self,
        request: web.Request,
    ):
        if not self.overlay_path.exists():

            print(
                "[Overlay] File not found:",
                self.overlay_path,
            )

            return web.Response(
                status=404,
                text="Overlay page not found.",
            )

        print(
            "[Overlay] Serving:",
            self.overlay_path,
        )

        return web.FileResponse(
            self.overlay_path
        )

    async def start(self):

        runner = web.AppRunner(
            self.app
        )

        await runner.setup()

        site = web.TCPSite(
            runner,
            self.host,
            self.port,
        )

        await site.start()

        print(
            "Overlay server: "
            f"http://{self.host}:{self.port}/overlay"
        )

        return runner