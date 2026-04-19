def run(state, action, price):

    if action == "buy" and not state["in_trade"]:
        qty = state["balance"] / price
        state["position"] = qty
        state["balance"] = 0
        state["entry_price"] = price
        state["in_trade"] = True

    elif action == "sell" and state["in_trade"]:
        state["balance"] = state["position"] * price
        state["position"] = 0
        state["entry_price"] = None
        state["in_trade"] = False

    return state