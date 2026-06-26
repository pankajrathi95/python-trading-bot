"""Long/short order placement helpers."""

from .binance_client import Binance  # noqa: F401 — re-export for callers


def long_order(binance, stop_loss_price, quantity_to_order, current_price):
    stop_loss_perc = (float(current_price) - float(stop_loss_price)) / float(current_price)
    print(stop_loss_perc)
    if abs(stop_loss_perc) * 100 > 2:
        return
    take_profit_price = round(float(current_price) + (float(current_price) * abs(stop_loss_perc * 2)), 1)
    binance.close_all_positions()
    print(binance.buy_order(quantity_to_order))
    stop_loss_quantity = round(quantity_to_order / 2, 3)
    take_profit_quantity = quantity_to_order - stop_loss_quantity

    print(binance.take_profit_for_long(take_profit_price, take_profit_quantity))
    print(binance.stop_loss_for_long(stop_loss_price, stop_loss_quantity))


def short_order(binance, stop_loss_price, quantity_to_order, current_price):
    stop_loss_perc = (float(current_price) - float(stop_loss_price)) / float(current_price)
    print(stop_loss_perc)
    if abs(stop_loss_perc) * 100 > 2:
        return

    take_profit_price = round(float(current_price) - (float(current_price) * abs(stop_loss_perc * 2)), 1)
    binance.close_all_positions()
    print(binance.sell_order(quantity_to_order))
    stop_loss_quantity = round(quantity_to_order / 2, 3)
    take_profit_quantity = quantity_to_order - stop_loss_quantity

    print(binance.take_profit_for_short(take_profit_price, take_profit_quantity))
    print(binance.stop_loss_for_short(stop_loss_price, stop_loss_quantity))
