"""
Constantes documentadas. Sin IDs de instrumentos hardcodeados.
"""

INITIAL_CASH = 1_000_000

ORDER_SIDES = ("BUY", "SELL")
ORDER_TYPES = ("MARKET", "LIMIT")
ORDER_STATUSES = ("FILLED", "PENDING", "REJECTED")
BUG_LEVELS = ("off", "easy", "medium", "hard")

DOCUMENTED_INSTRUMENT_FIELDS = ("ticker", "name", "last_price", "close_price")
DOCUMENTED_HOLDING_FIELDS = (
    "ticker",
    "quantity",
    "last_price",
    "close_price",
    "avg_cost_price",
)
