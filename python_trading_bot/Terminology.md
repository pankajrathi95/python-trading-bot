Terminology
base asset refers to the asset that is the quantity of a symbol.
quote asset refers to the asset that is the price of a symbol.

ENUM definitions
Symbol type:

FUTURE

Contract type (contractType):
-----
PERPETUAL
CURRENT_MONTH
NEXT_MONTH
CURRENT_QUARTER
NEXT_QUARTER
PERPETUAL_DELIVERING

Contract status(contractStatus，status):
------
PENDING_TRADING
TRADING
PRE_DELIVERING
DELIVERING
DELIVERED
PRE_SETTLE
SETTLING
CLOSE

Order status (status):
----
NEW
PARTIALLY_FILLED
FILLED
CANCELED
REJECTED
EXPIRED

Order types (orderTypes, type):
----
LIMIT
MARKET
STOP
STOP_MARKET
TAKE_PROFIT
TAKE_PROFIT_MARKET
TRAILING_STOP_MARKET

Order side (side):
---
BUY
SELL

Position side (positionSide):
---
BOTH
LONG
SHORT

Time in force (timeInForce):
---
GTC - Good Till Cancel
IOC - Immediate or Cancel
FOK - Fill or Kill
GTX - Good Till Crossing (Post Only)

Working Type (workingType)
----
MARK_PRICE
CONTRACT_PRICE

Response Type (newOrderRespType)
----
ACK
RESULT

Kline/Candlestick chart intervals:
---
m -> minutes; h -> hours; d -> days; w -> weeks; M -> months


API Key
49ba4823eee56989703bf8988498c533a246e1b8e70c6c01ca822492a9722748
API Secret
0cadf88fbd028a237c78c41a8b3054f1d106a5ae1f9dd8922c65308faac76090
API Docs

