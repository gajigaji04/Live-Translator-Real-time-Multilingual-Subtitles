import asyncio
import json

import websockets


class CaptionServer:

    def __init__(
        self,
        host: str,
        port: int,
    ):
        self.host = host
        self.port = port

        self.clients = set()

    # =========================
    # Client Connection
    # =========================

    async def handler(
        self,
        websocket,
    ):
        self.clients.add(
            websocket
        )

        print(
            f"[WebSocket] Client connected "
            f"({len(self.clients)})"
        )

        try:

            await websocket.wait_closed()

        except Exception as error:

            print(
                "[WebSocket] Connection error:",
                error,
            )

        finally:

            self.clients.discard(
                websocket
            )

            print(
                f"[WebSocket] Client disconnected "
                f"({len(self.clients)})"
            )

    # =========================
    # Server Start
    # =========================

    async def start(self):

        await websockets.serve(
            self.handler,
            self.host,
            self.port,
        )

        print(
            f"WebSocket server: "
            f"ws://{self.host}:{self.port}"
        )

    # =========================
    # Broadcast
    # =========================

    async def broadcast(
        self,
        data: dict,
    ):
        if not self.clients:
            return

        message = json.dumps(
            data,
            ensure_ascii=False,
        )

        clients = list(
            self.clients
        )

        results = await asyncio.gather(
            *(
                self._send(
                    client,
                    message,
                )
                for client in clients
            ),
            return_exceptions=True,
        )

        for client, result in zip(
            clients,
            results,
        ):

            if isinstance(
                result,
                Exception,
            ):

                self.clients.discard(
                    client
                )

    # =========================
    # Send
    # =========================

    async def _send(
        self,
        client,
        message: str,
    ):
        try:

            await client.send(
                message
            )

        except Exception as error:

            print(
                "[WebSocket] Send error:",
                error,
            )

            raise