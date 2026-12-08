import os
from dotenv import load_dotenv
from openai import OpenAI, APIStatusError
load_dotenv(".env")
c = OpenAI(api_key=os.environ["GEMINI_API_KEY"],
           base_url="https://generativelanguage.googleapis.com/v1beta/openai/")
try:
    r = c.chat.completions.create(model=os.getenv("MODEL", "gemini-3.5-flash"),
        messages=[{"role": "user", "content": "Say hello in one word"}])
    print("OK:", r.choices[0].message.content)
except APIStatusError as e:
    print("ERROR", e.status_code, e.response.text)
