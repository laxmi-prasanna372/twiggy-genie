
import asyncio
import os

from app.ai_agent import chat_with_twiggy


async def main():

    token = os.getenv("TWIGGY_TEST_TOKEN")

    if not token:
        print("ERROR: TWIGGY_TEST_TOKEN is missing.")
        return

    print("Connecting to Twiggy Genie AI Agent...")

    message = "Yes, place my order now."

    print("\nCustomer:")
    print(message)

    print("\nTwiggy Genie:")

    try:
        response = await chat_with_twiggy(
            message=message,
            access_token=token
        )

        print(response)

    except Exception as error:
        print("\nAgent test failed:")
        print(type(error).__name__, str(error))


if __name__ == "__main__":
    asyncio.run(main())
