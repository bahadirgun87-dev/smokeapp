import os
from supabase import create_client, Client, create_async_client, AsyncClient
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    print("Warning: SUPABASE_URL or SUPABASE_KEY not set.")

def get_supabase_client() -> Client:
    return create_client(SUPABASE_URL, SUPABASE_KEY)

async def get_supabase_async_client() -> AsyncClient:
    # create_async_client is a coroutine function in supabase 2.27.2
    return await create_async_client(SUPABASE_URL, SUPABASE_KEY)
