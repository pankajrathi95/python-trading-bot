from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from .models import ApiAlert
from .binance import Binance
import ast
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import requests
import json
from decimal import Decimal


@csrf_exempt
def alert(request):
    if (request.method == "POST"):
        leverage = 10
        body_str = request.body.decode("UTF-8")
        print(body_str)
        mydata = ast.literal_eval(body_str)
        api_alert = ApiAlert()
        api_alert.alert_type = mydata["type"]
        api_address = get_client_ip(request)

        close_price = str(round(float(mydata.get("close_price", 0)), 1))
        low_price = str(round(float(mydata.get("low_price", 0)), 1))
        high_price = str(round(float(mydata.get("high_price", 0)), 1))
        open_price = str(round(float(mydata.get("open_price", 0)), 1))

        api_alert.client_ip = api_address
        api_alert.close_price = close_price
        api_alert.low_price = low_price
        api_alert.high_price = high_price
        api_alert.open_price = open_price
        time_utc = datetime.now()
        api_alert.time = time_utc.astimezone(ZoneInfo('Asia/Kolkata'))

        binance = Binance("xP169m11oOLEmCz43gJV4zoRvv5Y7idtIr1VbskGgBwj9VjEhwrxTNsFTtuQ1ncl", "LXay9CrX1YbWzDFVBdQaPdW97wM1G8DiRSjh6GsdXs8sTG4x8plmwGvult4KIPgc", "BTCBUSD", leverage)
        price_now = binance.get_current_price()
        print(price_now)
        api_alert.current_price = price_now

        if api_address not in ['52.89.214.238', '34.212.75.30', '54.218.53.128', '52.32.178.7']:
            api_alert.save()
            print("[ERROR] - Request coming from an unknown IP")
            return HttpResponse(status=500)
    
        # We would get the current balance and take 20% of it as every trade but the problem is when it triggers for the second
        # time and there is already open position then the next order placed with be less than our 20% as the open 
        # positions have to be closed then calculate current balance and then trade so for now I'm commenting the below code
        # and adding a hardcoded value like 20 or 25. In near future we would implement this.
        # quantity_to_order = round((binance.get_current_balance(symbol='BUSD') * 0.2 * leverage) / float(price_now), 3)
        quantity_to_order = round((20 * leverage) / float(price_now), 3)
        if mydata.get("type") == "LONG":
            long_order(binance, low_price, quantity_to_order, price_now)
        else:
            short_order(binance, high_price, quantity_to_order, price_now)

        api_alert.save()
        return HttpResponse(status=204)
    else:
        return HttpResponse(status=501)

def deprecated_get_binance_current_price(symbol="BTCBUSD"):
    url = f"https://fapi.binance.com/fapi/v1/ticker/24hr?symbol={symbol}"
    data = requests.get(url)
    return json.loads(data.text).get("lastPrice", 0)

def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip.split(':')[0]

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
