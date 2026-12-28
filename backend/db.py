import os, json, sqlite3, time
from dotenv import load_dotenv
from pymongo import AsyncMongoClient

load_dotenv()
env = os.getenv


class Store:
    def __init__(self, uri=None, path="demo.sqlite"):
        self.client = AsyncMongoClient(uri, timeoutMS=8000) if uri else None
        if uri:
            self.db = self.client[env("MONGODB_DB_NAME", "cynbit_scopeai")]
        else:
            self.sql = sqlite3.connect(path, check_same_thread=False)
            self.sql.execute(
                "create table if not exists records(kind,key,data,primary key(kind,key))"
            )

    async def init(self):
        if self.client:
            await self.client.admin.command("ping")
            for k in "users discovery_sessions messages documents requirements proposals proposal_versions leads service_catalogue knowledge_sources model_evaluations audit_logs ai_usage".split():
                await self.db[k].create_index([("owner", 1), ("updated", -1)])
            await self.db.users.create_index("email", unique=True)

    async def save(self, k, key, item, insert=False):
        d = {**item, "_id": key, "updated": time.time()}
        if self.client:
            if insert:
                await self.db[k].insert_one(d)
            else:
                await self.db[k].replace_one({"_id": key}, d, upsert=True)
        else:
            with self.sql:
                self.sql.execute(
                    ("insert" if insert else "replace") + " into records values(?,?,?)",
                    (k, key, json.dumps(d)),
                )

    async def get(self, k, key):
        if self.client:
            return await self.db[k].find_one({"_id": key})
        r = self.sql.execute(
            "select data from records where kind=? and key=?", (k, key)
        ).fetchone()
        return json.loads(r[0]) if r else None

    async def rows(self, k, **filters):
        if self.client:
            return await self.db[k].find(filters).sort("updated", -1).to_list()
        return [
            d
            for (v,) in self.sql.execute(
                'select data from records where kind=? order by json_extract(data,"$.updated") desc',
                (k,),
            )
            for d in [json.loads(v)]
            if all(d.get(a) == b for a, b in filters.items())
        ]

    async def delete(self, k, sid):
        if self.client:
            await self.db[k].delete_many({"sid": sid})
        else:
            with self.sql:
                self.sql.execute(
                    "delete from records where kind=? and json_extract(data,'$.sid')=?",
                    (k, sid),
                )
