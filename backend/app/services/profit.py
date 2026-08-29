def calculate_profit(
    selling_price: float,
    supplier_cost: float,
    shipping_cost: float = 0,
    payment_fee: float = 0,
    other_costs: float = 0,
) -> dict:

    total_cost = (
        supplier_cost
        + shipping_cost
        + payment_fee
        + other_costs
    )

    profit = selling_price - total_cost

    margin = (
        (profit / selling_price) * 100
        if selling_price > 0
        else 0
    )

    return {
        "selling_price": selling_price,
        "total_cost": total_cost,
        "profit": profit,
        "margin_percentage": round(margin, 2),
    }
