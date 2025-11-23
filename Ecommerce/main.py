from pydantic_ai import Agent, RunContext
from dotenv import load_dotenv
import logfire
import os
import asyncio
import json
from typing import Any

load_dotenv()

logfire.configure(
    token=os.environ["LOGFIRE_WRITE_TOKEN"],
    environment=os.environ["ENVIRONMENT"],
    service_name=os.environ["SERVICE_NAME"],
)
logfire.instrument_pydantic_ai()

AVAILABLE_PRODUCTS = [
    {"name": "Tea", "price": 1.99, "emoji": "🍵"},
    {"name": "Coffee", "price": 2.50, "emoji": "☕"},
    {"name": "Cookies", "price": 3.75, "emoji": "🍪"},
    {"name": "Cake Slice", "price": 4.25, "emoji": "🍰"},
    {"name": "Sandwich", "price": 5.50, "emoji": "🥪"},
    {"name": "Juice", "price": 2.99, "emoji": "🧃"},
    {"name": "Water Bottle", "price": 1.50, "emoji": "🚰"},
    {"name": "Smoothie", "price": 3.99, "emoji": "🥤"},
]

async def manage_cart(ctx: RunContext[Any], product_name: str, action: str, quantity: int = 1) -> str:
    with logfire.span("manage_cart", product_name=product_name, action=action):
        product = next((p for p in AVAILABLE_PRODUCTS if p["name"].lower() == product_name.lower()), None)
        if not product and action != "remove":
            available = ", ".join(p["name"] for p in AVAILABLE_PRODUCTS)
            return f"Sorry, '{product_name}' is not available. Available: {available}"
        logfire.info("Cart action", product=product_name, action=action, quantity=quantity)
        return json.dumps({
            "action": action,
            "product": product["name"] if product else product_name,
            "quantity": quantity,
            "price": product["price"] if product else 0,
            "emoji": product["emoji"] if product else "",
        })

model = "gemini-2.5-flash"
agent = Agent(
    model,
    tools=[manage_cart],
    system_prompt=(
        "You are a helpful shopping assistant. Use the manage_cart tool for all cart operations:\n"
        "- action='add' to add products (quantity defaults to 1)\n"
        "- action='remove' to remove products from cart\n"
        "- action='update' with quantity parameter to set specific quantity\n"
        "Available products: Tea, Coffee, Cookies, Cake Slice, Sandwich, Juice, Water Bottle, Smoothie.\n"
        "Be friendly and conversational in responses."
    )
)

async def run_agent_with_logging(user_input: str, message_history: list):
    with logfire.span("agent_interaction"):
        logfire.info("User input received", user_input=user_input)
        result = await agent.run(user_input, message_history=message_history)
        logfire.info("Agent output generated", agent_output=str(result.output))
    return result
