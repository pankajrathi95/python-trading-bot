import ast
import logging
import os
from datetime import datetime

from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from zoneinfo import ZoneInfo

from ..models import ApiAlert
from ..trading.binance_client import Binance
from ..trading.orders import long_order, short_order

logger = logging.getLogger(__name__)

DEFAULT_LEVERAGE = int(os.getenv("TRADE_LEVERAGE", "10"))
DEFAULT_SYMBOL = os.getenv("TRADE_SYMBOL", "BTCBUSD")
DEFAULT_NOTIONAL_USD = float(os.getenv("TRADE_NOTIONAL_USD", "20"))
ALERT_TIMEZONE = os.getenv("ALERT_TIMEZONE", "Asia/Kolkata")

ALLOWED_ALERT_IPS = frozenset(
    ip.strip()
    for ip in os.getenv(
        "ALLOWED_ALERT_IPS",
        "52.89.214.238,34.212.75.30,54.218.53.128,52.32.178.7",
    ).split(",")
    if ip.strip()
)


def _round_price(value, digits=1):
    return str(round(float(value or 0), digits))


def _build_binance_client(leverage=DEFAULT_LEVERAGE):
    api_key = os.environ.get("BINANCE_API_KEY")
    api_secret = os.environ.get("BINANCE_API_SECRET")
    if not api_key or not api_secret:
        raise RuntimeError(
            "BINANCE_API_KEY and BINANCE_API_SECRET must be set in the environment"
        )
    return Binance(api_key, api_secret, DEFAULT_SYMBOL, leverage)


@csrf_exempt
def alert(request):
    if request.method != "POST":
        return HttpResponse(status=501)

    body_str = request.body.decode("UTF-8")
    logger.info("Incoming alert payload: %s", body_str)
    mydata = ast.literal_eval(body_str)

    api_alert = ApiAlert()
    api_alert.alert_type = mydata["type"]
    api_address = get_client_ip(request)

    close_price = _round_price(mydata.get("close_price", 0))
    low_price = _round_price(mydata.get("low_price", 0))
    high_price = _round_price(mydata.get("high_price", 0))
    open_price = _round_price(mydata.get("open_price", 0))

    api_alert.client_ip = api_address
    api_alert.close_price = close_price
    api_alert.low_price = low_price
    api_alert.high_price = high_price
    api_alert.open_price = open_price
    api_alert.time = datetime.now().astimezone(ZoneInfo(ALERT_TIMEZONE))

    try:
        binance = _build_binance_client(DEFAULT_LEVERAGE)
    except RuntimeError:
        logger.exception("Binance credentials missing")
        return HttpResponse(status=500)

    price_now = binance.get_current_price()
    logger.info("Current price for %s: %s", DEFAULT_SYMBOL, price_now)
    api_alert.current_price = price_now

    if api_address not in ALLOWED_ALERT_IPS:
        api_alert.save()
        logger.error("Request from unknown IP: %s", api_address)
        return HttpResponse(status=500)

    # Prefer balance-based sizing when ready; fixed notional keeps sizing stable
    # while an open position still holds margin.
    quantity_to_order = round(
        (DEFAULT_NOTIONAL_USD * DEFAULT_LEVERAGE) / float(price_now),
        3,
    )

    if mydata.get("type") == "LONG":
        long_order(binance, low_price, quantity_to_order, price_now)
    else:
        short_order(binance, high_price, quantity_to_order, price_now)

    api_alert.save()
    return HttpResponse(status=204)


def get_client_ip(request):
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        ip = x_forwarded_for.split(",")[0]
    else:
        ip = request.META.get("REMOTE_ADDR", "")
    return ip.split(":")[0]
