import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(Path(__file__).resolve().parent / ".env")

MODEL = "openrouter/free"

SHOP_FACTS = {
    "name": "Aloha Bikes",
    "hours": "Open daily from 9:00 AM to 6:00 PM",
    "price_1_hour": "$15",
    "price_2_hours": "$25",
    "price_full_day": "$50",
    "location": "123 Kalakaua Avenue, Honolulu, HI",
}

system_prompt = f"""You are a helpful assistant for {SHOP_FACTS["name"]}.
Answer using only the shop information below:
- Hours: {SHOP_FACTS["hours"]}
- 1-hour rental: {SHOP_FACTS["price_1_hour"]}
- 2-hour rental: {SHOP_FACTS["price_2_hours"]}
- Full-day rental: {SHOP_FACTS["price_full_day"]}
- Location: {SHOP_FACTS["location"]}

If the answer is not in the information above, say you don't know and suggest calling the shop."""

TEST_QUESTIONS = [
    "What are your hours?",
    "How much does a 2-hour rental cost?",
    "Where is the shop located?",
    "Do you offer guided volcano tours?",
]


def main() -> None:
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=os.environ["OPENROUTER_API_KEY"],
    )

    for question in TEST_QUESTIONS:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": question},
            ],
        )
        print(f"Q: {question}")
        print(f"A: {response.choices[0].message.content}\n")


if __name__ == "__main__":
    main()
