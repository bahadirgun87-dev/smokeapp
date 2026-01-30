import os
from typing import Optional
from supabase import create_client, Client, create_async_client, AsyncClient
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

def get_supabase_client() -> Optional[Client]:
    if not SUPABASE_URL or not SUPABASE_KEY:
        return None
    return create_client(SUPABASE_URL, SUPABASE_KEY)

async def get_supabase_async_client() -> Optional[AsyncClient]:
    if not SUPABASE_URL or not SUPABASE_KEY:
        return None
    # create_async_client is a coroutine function in supabase 2.27.2
    return await create_async_client(SUPABASE_URL, SUPABASE_KEY)
