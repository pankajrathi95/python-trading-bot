"""Long/short order placement helpers."""

import logging
import os

logger = logging.getLogger(__name__)

MAX_STOP_LOSS_PERCENT = float(os.getenv("TRADE_MAX_SL_PERCENT", "2"))
RISK_REWARD_MULTIPLIER = float(os.getenv("TRADE_RR_MULTIPLIER", "2"))


def _stop_loss_percent(current_price, stop_loss_price):
    current = float(current_price)
    return (current - float(stop_loss_price)) / current


def _split_quantities(quantity_to_order):
    stop_loss_quantity = round(quantity_to_order / 2, 3)
    take_profit_quantity = quantity_to_order - stop_loss_quantity
    return stop_loss_quantity, take_profit_quantity


def long_order(binance, stop_loss_price, quantity_to_order, current_price):
    stop_loss_perc = _stop_loss_percent(current_price, stop_loss_price)
    logger.debug("Long stop-loss percent: %s", stop_loss_perc)
    if abs(stop_loss_perc) * 100 > MAX_STOP_LOSS_PERCENT:
        return

    take_profit_price = round(
        float(current_price)
        + (float(current_price) * abs(stop_loss_perc * RISK_REWARD_MULTIPLIER)),
        1,
    )
    binance.close_all_positions()
    logger.info("Long market order: %s", binance.buy_order(quantity_to_order))
    stop_loss_quantity, take_profit_quantity = _split_quantities(quantity_to_order)
    logger.info(
        "Long TP: %s",
        binance.take_profit_for_long(take_profit_price, take_profit_quantity),
    )
    logger.info(
        "Long SL: %s",
        binance.stop_loss_for_long(stop_loss_price, stop_loss_quantity),
    )


def short_order(binance, stop_loss_price, quantity_to_order, current_price):
    stop_loss_perc = _stop_loss_percent(current_price, stop_loss_price)
    logger.debug("Short stop-loss percent: %s", stop_loss_perc)
    if abs(stop_loss_perc) * 100 > MAX_STOP_LOSS_PERCENT:
        return

    take_profit_price = round(
        float(current_price)
        - (float(current_price) * abs(stop_loss_perc * RISK_REWARD_MULTIPLIER)),
        1,
    )
    binance.close_all_positions()
    logger.info("Short market order: %s", binance.sell_order(quantity_to_order))
    stop_loss_quantity, take_profit_quantity = _split_quantities(quantity_to_order)
    logger.info(
        "Short TP: %s",
        binance.take_profit_for_short(take_profit_price, take_profit_quantity),
    )
    logger.info(
        "Short SL: %s",
        binance.stop_loss_for_short(stop_loss_price, stop_loss_quantity),
    )
