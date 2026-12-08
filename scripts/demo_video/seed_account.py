import asyncio, sys, os
os.environ["USE_SQLITE"]="true"
from core.database import AsyncSessionLocal
from core.borrower_auth import create_account
async def main(login, pw):
    async with AsyncSessionLocal() as db:
        a = await create_account(db, login, pw, -1)
        print("created", a.user_id)
asyncio.run(main(sys.argv[1], sys.argv[2]))
