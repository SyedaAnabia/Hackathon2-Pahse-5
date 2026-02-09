import asyncio
import websockets
import json

async def test_websocket():
    uri = "ws://localhost:8001/ws"
    async with websockets.connect(uri) as websocket:
        # Send a test message
        await websocket.send(json.dumps({"test": "message", "from": "client"}))
        print("Sent test message to WebSocket server")
        
        # Listen for messages
        try:
            response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
            print(f"Received from server: {response}")
        except asyncio.TimeoutError:
            print("No message received within 5 seconds")

if __name__ == "__main__":
    print("Testing WebSocket connection...")
    asyncio.run(test_websocket())