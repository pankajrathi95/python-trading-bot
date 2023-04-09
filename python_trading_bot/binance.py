from binance.client import Client
from binance.enums import *

class Binance:
    def __init__(self, api_key, api_secret, symbol, leverage, margin_type="ISOLATED"):
        self.symbol = symbol
        self.client = Client(api_key, api_secret)
        lev_resp = self.client.futures_change_leverage(symbol=symbol, leverage=leverage)
        # print(lev_resp)
        # set_margin = self.client.futures_change_margin_type(symbol=symbol, marginType=margin_type)
        # print(set_margin)

    def buy_order(self, quantity):
        # print(quantity)
        order = self.client.futures_create_order(
            symbol=self.symbol,
            side=SIDE_BUY,
            type=ORDER_TYPE_MARKET,
            quantity=quantity)
        return order

    def sell_order(self, quantity):
        order = self.client.futures_create_order(
            symbol=self.symbol,
            side=SIDE_SELL,
            type=ORDER_TYPE_MARKET,
            quantity=quantity)
        return order

    def take_profit_for_long(self, stop_price, quantity):
        order = self.client.futures_create_order(
            symbol=self.symbol,
            side=SIDE_SELL,
            type=FUTURE_ORDER_TYPE_TAKE_PROFIT_MARKET,
            quantity=quantity,
            stopPrice= stop_price)
        return order
    
    def take_profit_for_short(self, stop_price, quantity):
        order = self.client.futures_create_order(
            symbol=self.symbol,
            side=SIDE_BUY,
            type=FUTURE_ORDER_TYPE_TAKE_PROFIT_MARKET,
            quantity=quantity,
            stopPrice= stop_price)
        return order
    
    def stop_loss_for_long(self, stop_price, quantity):
        order = self.client.futures_create_order(
            symbol=self.symbol,
            side=SIDE_SELL,
            type=FUTURE_ORDER_TYPE_STOP_MARKET,
            quantity=quantity,
            stopPrice= stop_price)
        return order

    def stop_loss_for_short(self, stop_price, quantity):
        order = self.client.futures_create_order(
            symbol=self.symbol,
            side=SIDE_BUY,
            type=FUTURE_ORDER_TYPE_STOP_MARKET,
            quantity=quantity,
            stopPrice= stop_price)
        return order

    def get_current_balance(self, symbol):
        balances = self.client.futures_account_balance()
        print(balances)
        for balance in balances:
            if balance['asset'] == symbol:
                print(balance)
                return round(float(balance['balance']), 2)

    def get_current_price(self):
        ticker = self.client.futures_symbol_ticker(symbol=self.symbol)
        price = ticker.get('price', 0)
        return price

    def close_all_positions(self):
        self.client.futures_cancel_all_open_orders(symbol=self.symbol)
        # Get open positions
        positions = self.client.futures_position_information()
        # Close all open positions
        for position in positions:
            if float(position['positionAmt']) != 0 and position['symbol'] == self.symbol:
                if position['positionSide'] == 'BOTH':
                    if float(position['positionAmt']) > 0:
                        self.client.futures_create_order(symbol=position['symbol'], side='SELL', type='MARKET', quantity=position['positionAmt'])
                    elif float(position['positionAmt']) < 0:
                        self.client.futures_create_order(symbol=position['symbol'], side='BUY', type='MARKET', quantity=abs(float(position['positionAmt'])))
                elif position['positionSide'] == 'LONG':
                    self.client.futures_create_order(symbol=position['symbol'], side='SELL', type='MARKET', quantity=position['positionAmt'])
                elif position['positionSide'] == 'SHORT':
                    self.client.futures_create_order(symbol=position['symbol'], side='BUY', type='MARKET', quantity=abs(float(position['positionAmt'])))