"""In-process WebSocket client manager for development sensor broadcasts."""

import asyncio

from fastapi import WebSocket, WebSocketDisconnect


class SensorConnectionManager:
    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections.add(websocket)

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            self._connections.discard(websocket)

    async def broadcast(self, message: dict) -> None:
        async with self._lock:
            connections = tuple(self._connections)

        disconnected: list[WebSocket] = []
        for connection in connections:
            try:
                await connection.send_json(message)
            except (WebSocketDisconnect, RuntimeError):
                disconnected.append(connection)

        if disconnected:
            async with self._lock:
                self._connections.difference_update(disconnected)


sensor_connections = SensorConnectionManager()
