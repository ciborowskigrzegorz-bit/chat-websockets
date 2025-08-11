__all__ = ['handler', 'connected_clients', 'run_server']

import asyncio
import websockets

connected_clients = set()

async def handler(websocket, path):
    connected_clients.add(websocket)
    try:
        async for message in websocket:
            # Echo do wszystkich klientów oprócz nadawcy
            for conn in connected_clients:
                if conn != websocket:
                    await conn.send(message)
    finally:
        connected_clients.remove(websocket)

async def run_server(host='localhost', port=0):
    # reuse_address i reuse_port ułatwiają ponowne wiązanie portu (przy testach)
    server = await websockets.serve(handler, host, port, reuse_address=True, reuse_port=True)
    return server
