import asyncio
import pytest
from unittest.mock import patch
import websockets  # upewnij się, że masz w dependencies

class FakeWebSocket:
    def __init__(self):
        self.sent = []
        self.recv_queue = asyncio.Queue()
        self.closed = False

    async def send(self, message):
        if self.closed:
            raise ConnectionError("Connection closed")
        self.sent.append(message)

    async def recv(self):
        if self.closed:
            raise ConnectionError("Connection closed")
        return await self.recv_queue.get()

    async def __aenter__(self):
        if self.closed:
            raise ConnectionError("Connection closed")
        return self

    async def __aexit__(self, exc_type, exc, tb):
        self.closed = True

@pytest.mark.asyncio
@patch("websockets.connect")
async def test_multiple_messages_and_disconnect(mock_connect):
    ws1 = FakeWebSocket()
    ws2 = FakeWebSocket()
    mock_connect.side_effect = [ws1, ws2]

    async with websockets.connect("ws://fake") as client1, websockets.connect("ws://fake") as client2:
        # Klient 1 wysyła kilka wiadomości
        messages = ["msg1", "msg2", "msg3"]
        for msg in messages:
            await client1.send(msg)
            # Symulujemy broadcast do klienta 2
            await ws2.recv_queue.put(msg)

        # Klient 2 odbiera wszystkie wiadomości
        received = []
        for _ in messages:
            received.append(await client2.recv())

        assert received == messages
        assert ws1.sent == messages

    # Po wyjściu z kontekstu klienci są "rozłączeni"
    with pytest.raises(ConnectionError):
        await ws1.send("should fail")

    with pytest.raises(ConnectionError):
        await ws2.recv()

