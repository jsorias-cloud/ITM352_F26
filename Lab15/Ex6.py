import os
from pathlib import Path

from dotenv import load_dotenv
from openai import (
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    OpenAI,
    OpenAIError,
    RateLimitError,
)

load_dotenv(Path(__file__).resolve().parent / ".env")

MODEL = "openrouter/free"
FALLBACK_MODEL = "google/gemma-3-27b-it:free"

SHOP_FACTS = {
    "hours": "Open daily from 9:00 AM to 6:00 PM",
    "price_1_hour": "$15",
    "price_full_day": "$50",
    "location": "123 Kalakaua Avenue, Honolulu, HI",
}

system_message = {
    "role": "system",
    "content": f"""You are a helpful assistant for Aloha Bikes.
Use only the shop information below:
- Hours: {SHOP_FACTS["hours"]}
- 1-hour rental: {SHOP_FACTS["price_1_hour"]}
- Full-day rental: {SHOP_FACTS["price_full_day"]}
- Location: {SHOP_FACTS["location"]}

If the answer is not in the information above, say you don't know and suggest calling the shop.""",
}

TEST_QUESTIONS = [
    "What are your hours?",
    "How much is a 2-hour rental?",
    "Where is the shop located?",
]


def report_api_error(error: OpenAIError) -> None:
    if isinstance(error, AuthenticationError):
        print("The API key is missing or invalid. Check OPENROUTER_API_KEY in Lab15/.env.")
    elif isinstance(error, APIConnectionError):
        print("Could not connect to OpenRouter. Check your internet connection and try again.")
    elif isinstance(error, RateLimitError):
        print("The request limit was reached. Please wait and try again later.")
    elif isinstance(error, APIStatusError) and error.status_code == 404:
        print("The requested model is unavailable. Check the model ID and try another model.")
    elif isinstance(error, APIStatusError):
        print(f"OpenRouter returned an error (HTTP {error.status_code}). Please try again.")
    else:
        print("The OpenRouter request failed. Please try again.")


def request_completion(client: OpenAI, messages):
    try:
        return client.chat.completions.create(model=MODEL, messages=messages)
    except (AuthenticationError, APIConnectionError) as error:
        report_api_error(error)
        return None
    except (RateLimitError, APIStatusError) as error:
        can_retry_with_fallback = isinstance(error, RateLimitError) or (
            isinstance(error, APIStatusError) and error.status_code == 404
        )
        if not can_retry_with_fallback:
            report_api_error(error)
            return None

        print(
            f"{MODEL} is unavailable or rate-limited. "
            f"Trying {FALLBACK_MODEL} instead."
        )
        try:
            return client.chat.completions.create(
                model=FALLBACK_MODEL,
                messages=messages,
            )
        except OpenAIError as fallback_error:
            report_api_error(fallback_error)
            return None


def main() -> None:
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        print("OPENROUTER_API_KEY is missing. Add it to Lab15/.env and try again.")
        return

    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
    )
    conversation_history = []

    for question in TEST_QUESTIONS:
        conversation_history.append({"role": "user", "content": question})
        conversation_history = conversation_history[-10:]
        messages = [system_message] + conversation_history
        response = request_completion(client, messages)
        if response is None:
            continue

        reply = response.choices[0].message.content
        if reply is None:
            print("The model returned an empty response. Please try again.")
            continue
        print(f"Q: {question}")
        print(f"A: {reply}\n")
        conversation_history.append({"role": "assistant", "content": reply})
        conversation_history = conversation_history[-10:]

    print("Ask another question, or type 'exit' to quit.")
    while True:
        question = input("You: ").strip()
        if question.lower() in {"exit", "quit", "bye"}:
            break
        if not question:
            continue

        conversation_history.append({"role": "user", "content": question})
        conversation_history = conversation_history[-10:]
        messages = [system_message] + conversation_history
        response = request_completion(client, messages)
        if response is None:
            continue

        reply = response.choices[0].message.content
        if reply is None:
            print("The model returned an empty response. Please try again.")
            continue
        print(f"Assistant: {reply}")
        conversation_history.append({"role": "assistant", "content": reply})
        conversation_history = conversation_history[-10:]


if __name__ == "__main__":
    main()