from binance.client import Client
from binance.enums import (
    SIDE_BUY,
    SIDE_SELL,
    ORDER_TYPE_MARKET,
    FUTURE_ORDER_TYPE_TAKE_PROFIT_MARKET,
    FUTURE_ORDER_TYPE_STOP_MARKET,
)


class Binance:
    """Thin wrapper around the Binance futures client for a single symbol."""

    def __init__(self, api_key, api_secret, symbol, leverage, margin_type="ISOLATED"):
        self.symbol = symbol
        self.client = Client(api_key, api_secret)
        self.client.futures_change_leverage(symbol=symbol, leverage=leverage)
        # Margin type is set once per symbol; enable if needed:
        # self.client.futures_change_margin_type(symbol=symbol, marginType=margin_type)

    def _create_order(self, **kwargs):
        kwargs.setdefault("symbol", self.symbol)
        return self.client.futures_create_order(**kwargs)

    def buy_order(self, quantity):
        return self._create_order(
            side=SIDE_BUY,
            type=ORDER_TYPE_MARKET,
            quantity=quantity,
        )

    def sell_order(self, quantity):
        return self._create_order(
            side=SIDE_SELL,
            type=ORDER_TYPE_MARKET,
            quantity=quantity,
        )

    def take_profit_for_long(self, stop_price, quantity):
        return self._create_order(
            side=SIDE_SELL,
            type=FUTURE_ORDER_TYPE_TAKE_PROFIT_MARKET,
            quantity=quantity,
            stopPrice=stop_price,
        )

    def take_profit_for_short(self, stop_price, quantity):
        return self._create_order(
            side=SIDE_BUY,
            type=FUTURE_ORDER_TYPE_TAKE_PROFIT_MARKET,
            quantity=quantity,
            stopPrice=stop_price,
        )

    def stop_loss_for_long(self, stop_price, quantity):
        return self._create_order(
            side=SIDE_SELL,
            type=FUTURE_ORDER_TYPE_STOP_MARKET,
            quantity=quantity,
            stopPrice=stop_price,
        )

    def stop_loss_for_short(self, stop_price, quantity):
        return self._create_order(
            side=SIDE_BUY,
            type=FUTURE_ORDER_TYPE_STOP_MARKET,
            quantity=quantity,
            stopPrice=stop_price,
        )

    def get_current_balance(self, symbol):
        balances = self.client.futures_account_balance()
        for balance in balances:
            if balance["asset"] == symbol:
                return round(float(balance["balance"]), 2)
        return None

    def get_current_price(self):
        ticker = self.client.futures_symbol_ticker(symbol=self.symbol)
        return ticker.get("price", 0)

    def close_all_positions(self):
        self.client.futures_cancel_all_open_orders(symbol=self.symbol)
        positions = self.client.futures_position_information()
        for position in positions:
            if position["symbol"] != self.symbol:
                continue
            amount = float(position["positionAmt"])
            if amount == 0:
                continue
            side = SIDE_SELL if amount > 0 else SIDE_BUY
            self._create_order(
                side=side,
                type=ORDER_TYPE_MARKET,
                quantity=abs(amount),
            )
