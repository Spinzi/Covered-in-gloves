import json
import asyncio
import websockets
import os

from http.server import SimpleHTTPRequestHandler
from socketserver import TCPServer
import threading
import functools

from backend.api.routes import Routes

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "..", "frontend")
FRONTEND_DIR = os.path.normpath(FRONTEND_DIR)

routes = Routes()

handlers = {
    "test": routes.test,
    "login": routes.login,
    "get_day": routes.get_day,
    "set_day": routes.set_day
}

async def handle_connections(websocket):
    async for message in websocket:
        try:
            print("Received")
            data = json.loads(message)

            action = data.get("action")
            payload = data.get("data", {})

            if action not in handlers:
                await websocket.send(json.dumps({
                    "status":"error",
                    "message":f"Unknown action: {action}"
                }))
                continue

            handler = handlers[action]
            result = handler(payload)

            await websocket.send(json.dumps(result))
        
        except Exception as e:
            await websocket.send(json.dumps({
                "status":"error",
                "message": str(e)
            }))

async def main():
    async with websockets.serve(handle_connections, "localhost", 1520):
        print("Websocket server running on ws://localhost:1520")
        await asyncio.Future() # run forever

def start_http():
    handler = functools.partial(SimpleHTTPRequestHandler, directory=FRONTEND_DIR)
    httpd = TCPServer(("localhost", 1517), handler)
    print("HTTP server running on http://localhost:1517")
    httpd.serve_forever()

if __name__ == "__main__":
    threading.Thread(target=start_http, daemon=True).start()
    asyncio.run(main())