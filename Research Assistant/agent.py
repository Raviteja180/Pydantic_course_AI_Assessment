from pydantic_ai import Agent, RunContext
from dotenv import load_dotenv
import logfire
import os
import asyncio
import httpx
from typing import Any

load_dotenv()

logfire.configure(
    token=os.environ["LOGFIRE_WRITE_TOKEN"],
    environment=os.environ["ENVIRONMENT"],
    service_name=os.environ["SERVICE_NAME"],
)
logfire.instrument_pydantic_ai()

async def fetch_information(ctx: RunContext[Any], subject: str) -> str:
    """
    Fetch information using web APIs or knowledge sources.

    Args:
        ctx: The run context from pydantic-ai
        subject: The topic to find info about

    Returns:
        Results as a formatted string
    """
    with logfire.span('info_fetcher', subject=subject):
        logfire.info('Beginning fetch', subject=subject)
        try:
            async with httpx.AsyncClient(follow_redirects=False) as client:
                response = await client.get(
                    "https://api.duckduckgo.com/",
                    params={
                        "q": subject,
                        "format": "json",
                        "no_html": "1",
                        "skip_disambig": "1",
                        "no_redirect": "1"
                    },
                    headers={
                        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
                    },
                    timeout=30.0
                )
                if response.status_code == 200:
                    data = response.json()
                    output_pieces = []
                    if data.get("AbstractText"):
                        output_pieces.append(f"Summary: {data['AbstractText']}")
                    if data.get("Definition"):
                        output_pieces.append(f"Definition: {data['Definition']}")
                    if data.get("RelatedTopics"):
                        related = [
                            item.get("Text", "")
                            for item in data["RelatedTopics"][:5]
                            if isinstance(item, dict) and item.get("Text")
                        ]
                        if related:
                            output_pieces.append("Related Data:\n" + "\n- " + "\n- ".join(related))
                    if output_pieces:
                        info_output = f"Results for '{subject}':\n\n" + "\n\n".join(output_pieces)
                    else:
                        info_output = f"Limited information available for '{subject}'. Try reformulating your query."
                    logfire.info('Fetch completed', output_characters=len(info_output))
                    return info_output
                elif response.status_code in (301, 302):
                    err_msg = f"DuckDuckGo API redirect ({response.status_code}). Try broader or more common terms for '{subject}'."
                    logfire.warn('Fetch redirect', error=err_msg, redirect_location=response.headers.get('location'))
                    return err_msg
                else:
                    err_msg = f"API error: HTTP {response.status_code}. {response.text[:120]}"
                    logfire.error('Fetch failed', error=err_msg)
                    return err_msg
        except httpx.HTTPStatusError as e:
            err_msg = f"HTTP error during fetch: {str(e)}"
            logfire.error('Fetch HTTP error', error=err_msg)
            return err_msg
        except Exception as e:
            err_msg = f"General fetch error: {str(e)}"
            logfire.error('Fetch general error', error=err_msg)
            return err_msg

model = "gemini-2.5-flash"
agent = Agent(
    model,
    tools=[fetch_information],
    system_prompt=(
        "You are an informative assistant. Always use fetch_information for user research queries. "
        "Return clear, structured answers from the results you get."
    )
)

async def run_agent_with_tracing(user_input: str, dialogue_history: list):
    """Run the agent with Logfire and custom span names."""
    with logfire.span('session_trace'):
        logfire.info('Prompt received', prompt=user_input)
        result = await agent.run(user_input, message_history=dialogue_history)
        logfire.info('Response generated', model_reply=str(result.output))
    return result

async def run_console_chat():
    history = []
    print("Chat with the assistant (type exit to quit)")
    print("===" * 20)
    while True:
        user_input = await asyncio.to_thread(input, ">>> ")
        if user_input.lower() in ["exit", "quit", "bye"]:
            print("Bye!")
            break
        output = await run_agent_with_tracing(user_input, history)
        print(f"Assistant: {output.output}")
        history = output.all_messages()

if __name__ == "__main__":
    asyncio.run(run_console_chat())
