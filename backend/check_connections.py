import asyncio, os
from dotenv import load_dotenv
from pymongo import AsyncMongoClient
from groq import AsyncGroq

load_dotenv()


async def check():
    for key in ["MONGODB_URI", "GROQ_API_KEY"]:
        if not os.getenv(key):
            print(key, "pending")
            continue
        try:
            if key == "MONGODB_URI":
                async with AsyncMongoClient(os.getenv(key), timeoutMS=8000) as db:
                    await db.admin.command("ping")
            else:
                async with AsyncGroq(timeout=12, max_retries=0) as client:
                    model = os.getenv("GROQ_MODEL") or "openai/gpt-oss-20b"
                    if model not in {m.id for m in (await client.models.list()).data}:
                        print(key, "configured model unavailable")
                        continue
            print(key, "reachable")
        except Exception:
            print(key, "check failed")


asyncio.run(check())
