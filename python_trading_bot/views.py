from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from .models import ApiAlert
import ast
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import requests
import json

@csrf_exempt
def alert(request):
    if (request.method == "POST"):
        body_str = request.body.decode("UTF-8")
        print(body_str)
        mydata = ast.literal_eval(body_str)
        api_alert = ApiAlert()
        api_alert.alert_type = mydata["type"]
        api_alert.client_ip = get_client_ip(request)
        api_alert.close_price = mydata.get("close_price", 0)
        api_alert.low_price = mydata.get("low_price", 0)
        api_alert.high_price = mydata.get("high_price", 0)
        api_alert.open_price = mydata.get("open_price", 0)
        time_utc = datetime.now()
        api_alert.time = time_utc.astimezone(ZoneInfo('Asia/Kolkata'))
        api_alert.current_price = get_binance_current_price()
        api_alert.save()

        return HttpResponse(status=204)
    else:
        return HttpResponse(status=501)

def get_binance_current_price(symbol="BTCUSDT"):
    url = f"https://fapi.binance.com/fapi/v1/ticker/24hr?symbol={symbol}"
    data = requests.get(url)
    print(data)
    print(data.text)
    return json.loads(data.text).get("lastPrice", 0)

def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip