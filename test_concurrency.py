import asyncio
import httpx
import time

URL = "http://127.0.0.1:8000/api/summarize"
PAYLOAD = {
    "text": "Artificial intelligence and FastAPI are transforming modern software development by allowing high concurrency and fast API responses.",
    "length": "Brief"
}

async def send_request(user_name):
    async with httpx.AsyncClient(timeout=30.0) as client:
        print(f"[{user_name}] Request bhej raha hai...")
        start = time.time()
        response = await client.post(URL, json=PAYLOAD)
        elapsed = time.time() - start
        
        # Yahan hum response text print karwa rahe hain taake asli error pata chal jaye
        print(f"[{user_name}] Status: {response.status_code}, Response: {response.text} (Time: {elapsed:.2f}s)")
        return response.status_code

async def main():
    print("--- Concurrency Test Shuru Ho Raha Hai ---")
    await asyncio.gather(
        send_request("User-A"),
        send_request("User-B"),
        send_request("User-C")
    )

if __name__ == "__main__":
    asyncio.run(main())