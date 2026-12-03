import httpx
from functools import lru_cache

GITHUB_RAW = "https://raw.githubusercontent.com/jayantsingh924/devpedia/main"

async def fetch_topic_content(technology: str, module: str) -> str:
    """DevPedia se specific topic ka content fetch karo"""
    url = f"{GITHUB_RAW}/topics/{technology}/{module}.md"
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        if response.status_code == 200:
            return response.text
        return ""

async def fetch_quiz_data(technology: str, module: str) -> str:
    """DevPedia se quiz YAML fetch karo"""
    url = f"{GITHUB_RAW}/topics/{technology}/quizzes/{module}.yaml"
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        if response.status_code == 200:
            return response.text
        return ""
