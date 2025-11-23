from fasthtml.common import *
import asyncio
from main import run_agent_with_logging

app, rt = fast_app()

messages = []
agent_message_history = []
cart = {}

products = [
    {"name": "Tea", "price": 1.99, "emoji": "🍵"},
    {"name": "Coffee", "price": 2.50, "emoji": "☕"},
    {"name": "Cookies", "price": 3.75, "emoji": "🍪"},
    {"name": "Cake Slice", "price": 4.25, "emoji": "🍰"},
    {"name": "Sandwich", "price": 5.50, "emoji": "🥪"},
    {"name": "Juice", "price": 2.99, "emoji": "🧃"},
    {"name": "Water Bottle", "price": 1.50, "emoji": "🚰"},
    {"name": "Smoothie", "price": 3.99, "emoji": "🥤"},
]

def ProductCard(name, price, emoji):
    return Div(
        Span(emoji, style="font-size: 36px;"),
        Div(name, style="font-weight: 600; font-size: 15px; margin-top: 6px;"),
        Div(f"${price:.2f}", style="color: #2563eb; font-weight: 600; font-size: 14px; margin-top: 2px;"),
        cls="product-card",
        style="""
            width: 120px;
            flex-shrink: 0;
            background: #e0e7ff;
            border-radius: 14px;
            padding: 16px 14px;
            margin-right: 12px;
            text-align: center;
            cursor: pointer;
            box-shadow: 0 4px 14px rgb(37 99 235 / 0.17);
            transition: transform 0.2s;
        """,
        onmouseover="this.style.transform='scale(1.05)'",
        onmouseout="this.style.transform='scale(1)'",
        hx_post="/send",
        hx_target="#chat-messages",
        hx_swap="beforeend",
        hx_vals={"message": f"Add {name} to cart"},
    )

def CartItem(name, price, emoji, quantity):
    return Div(
        Div(
            Span(emoji, style="font-size: 28px;"),
            Div(
                Div(name, style="font-weight: 600; font-size: 14px; color: #1e3a8a;"),
                Div(f"${price:.2f}", style="color: #3b82f6; font-weight: 500; font-size: 12px;"),
                style="flex: 1; margin-left: 8px;"
            ),
            style="display: flex; align-items: center; margin-bottom: 8px;"
        ),
        Div(
            Button("-", hx_post=f"/cart/decrease/{name}", hx_target="#cart-items", hx_swap="innerHTML",
                   style="padding: 4px 14px; border-radius: 6px; border: none; background: #bae6fd; font-weight: 600; cursor: pointer;"),
            Span(str(quantity), style="margin: 0 12px; font-weight: 700; color: #1e3a8a; font-size: 14px;"),
            Button("+", hx_post=f"/cart/increase/{name}", hx_target="#cart-items", hx_swap="innerHTML",
                   style="padding: 4px 14px; border-radius: 6px; border: none; background: #3b82f6; color: white; font-weight: 700; cursor: pointer;"),
            style="display: flex; align-items: center; justify-content: center;"
        ),
        style="""
            display: flex;
            padding: 10px 16px;
            border-radius: 16px;
            margin-bottom: 12px;
            background: #dbeafe;
            align-items: center;
        """,
    )

def ChatMessage(text, is_user=False):
    alignment = "flex-end" if is_user else "flex-start"
    bg_color = "#3b82f6" if is_user else "#e0e7ff"
    text_color = "white" if is_user else "#172554"
    border_radius = "18px 18px 3px 18px" if is_user else "18px 18px 18px 3px"
    return Div(
        text,
        style=f"""
            max-width: 70%;
            margin: 10px 0;
            padding: 14px 18px;
            border-radius: {border_radius};
            background: {bg_color};
            color: {text_color};
            align-self: {alignment};
            box-shadow: 0 4px 14px rgb(59 130 246 / 0.10);
            font-weight: 500;
            animation: fadeIn 0.22s;
        """
    )

@rt("/")
def get():
    return Html(
        Head(
            Title("RefreshMart"),
            Style("""
                body {
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    background: #eff6ff;
                    margin: 0; padding: 0;
                    min-height: 100vh;
                    display: flex;
                    flex-direction: column;
                    align-items: center;
                    color: #1e40af;
                }
                #cart-sidebar {
                    position: fixed;
                    left: 20px;
                    top: 32px;
                    width: 240px;
                    background: white;
                    border-radius: 18px;
                    padding: 20px 14px;
                    box-shadow: 0 4px 16px rgb(59 130 246 / 0.10);
                    height: 420px;
                    overflow-y: auto;
                    color: #1e40af;
                    z-index: 20;
                }
                #cart-sidebar h2 {
                    font-weight: 700;
                    margin-bottom: 10px;
                    font-size: 20px;
                    text-align: center;
                }
                #product-strip {
                    margin-left: 270px;
                    margin-top: 30px;
                    display: flex;
                    flex-wrap: nowrap;
                    overflow-x: auto;
                    gap: 14px;
                    background: white;
                    border-radius: 20px;
                    min-height: 136px;
                    height: 140px;
                    width: 80vw;
                    max-width: 1120px;
                    box-shadow: 0 8px 22px rgb(37 99 235 / 0.13);
                }
                #product-strip::-webkit-scrollbar {
                    height: 8px;
                }
                #product-strip::-webkit-scrollbar-thumb {
                    background: #3b82f6;
                    border-radius: 12px;
                }
                #chat-area {
                    margin-left: 270px;
                    margin-top: 18px;
                    flex: 1;
                    max-width: 900px;
                    width: 80vw;
                    background: white;
                    border-radius: 22px;
                    box-shadow: 0 8px 30px rgb(59 130 246 / 0.09);
                    display: flex;
                    flex-direction: column;
                    min-height: 400px;
                    padding: 26px;
                }
                #chat-header {
                    font-size: 22px;
                    font-weight: 700;
                    margin-bottom: 18px;
                    color: #1e3a8a;
                    letter-spacing: 0.5px;
                }
                #chat-messages {
                    flex: 1;
                    overflow-y: auto;
                    display: flex;
                    flex-direction: column;
                }
                #input-form {
                    display: flex;
                    margin-top: 20px;
                }
                #input-message {
                    flex: 1;
                    font-size: 16px;
                    border-radius: 22px;
                    padding: 14px 20px;
                    border: 2px solid #93c5fd;
                    outline: none;
                    color: #1e3a8a;
                    font-weight: 500;
                }
                #input-message:focus {
                    border-color: #2563eb;
                    box-shadow: 0 0 15px rgba(37, 99, 235, 0.19);
                }
                #send-btn {
                    background: #3b82f6;
                    color: white;
                    border: none;
                    border-radius: 20px;
                    font-size: 16px;
                    cursor: pointer;
                    padding: 12px 28px;
                    margin-left: 16px;
                    font-weight: 700;
                    transition: background-color 0.2s ease;
                }
                #send-btn:hover {
                    background: #2563eb;
                }
                #send-btn:active {
                    background: #1d4ed8;
                }
                @keyframes fadeIn {
                    from {
                        opacity: 0;
                        transform: translateY(9px);
                    }
                    to {
                        opacity: 1;
                        transform: translateY(0);
                    }
                }
            """),
        ),
        Body(
            Div(
                Div("Your Cart", cls="cart-header", id="cart-sidebar-header"),
                Div(Div("Cart is empty", cls="cart-empty"), id="cart-items"),
                id="cart-sidebar"
            ),
            Div(
                *[ProductCard(p["name"], p["price"], p["emoji"]) for p in products],
                id="product-strip"
            ),
            Div(
                Div("RefreshMart Assistant", id="chat-header"),
                Div("", id="chat-messages", hx_get="/messages", hx_trigger="load", hx_swap="innerHTML"),
                Form(
                    Input(type="text", id="input-message", name="message", placeholder="Message or add product..."),
                    Button("Send", id="send-btn", type="submit"),
                    hx_post="/send",
                    hx_target="#chat-messages",
                    hx_swap="beforeend",
                    id="input-form",
                ),
                id="chat-area",
            ),
            Script(src="https://unpkg.com/htmx.org@1.9.10"),
        ),
    )

@rt("/messages")
def get():
    result = [ChatMessage("Welcome! How can I help you today?", is_user=False)]
    for msg in messages:
        result.append(ChatMessage(msg["text"], is_user=msg["is_user"]))
    return result

@rt("/send")
async def post(message: str):
    global agent_message_history
    bot_response = ""

    if message.strip():
        messages.append({"text": message, "is_user": True})
        if message.lower().strip() in ["clear", "clear chat", "reset"]:
            messages.clear()
            agent_message_history = []
            cart.clear()
            bot_response = "Chat cleared! How can I help you next?"
            messages.append({"text": bot_response, "is_user": False})
        else:
            try:
                result = await run_agent_with_logging(message, agent_message_history)
                bot_response = result.output
                agent_message_history = result.all_messages()

                import json
                for msg in result.all_messages():
                    if hasattr(msg, "parts"):
                        for part in msg.parts:
                            if part.__class__.__name__ == "ToolReturnPart":
                                try:
                                    cart_action = json.loads(part.content)
                                    action = cart_action.get("action")
                                    product_name = cart_action.get("product")
                                    quantity = cart_action.get("quantity", 1)
                                    if action == "add":
                                        cart[product_name] = cart.get(product_name, 0) + quantity
                                    elif action == "remove":
                                        cart.pop(product_name, None)
                                    elif action == "update":
                                        if quantity > 0:
                                            cart[product_name] = quantity
                                        else:
                                            cart.pop(product_name, None)
                                except Exception:
                                    pass

                # Clean up any accidentally negative or zero quantities
                keys_to_remove = [k for k, v in cart.items() if v <= 0]
                for k in keys_to_remove:
                    cart.pop(k)

                messages.append({"text": bot_response, "is_user": False})

            except Exception as e:
                bot_response = f"Sorry, I encountered an error: {str(e)}"
                messages.append({"text": bot_response, "is_user": False})

    result = [ChatMessage(bot_response, is_user=False)]
    cart_div = Div(*get_cart_items(), id="cart-items", **{"hx-swap-oob": "innerHTML"})
    result.append(cart_div)
    return result

def get_cart_items():
    """Generate cart items HTML and filter out empty entries."""
    if not cart or all(v <= 0 for v in cart.values()):
        cart.clear()
        return [Div("Cart is empty", cls="cart-empty")]
    items = []
    for name, qty in cart.items():
        if qty > 0:
            product = next((p for p in products if p["name"] == name), None)
            if product:
                items.append(CartItem(name, product["price"], product["emoji"], qty))
    return items

serve()
