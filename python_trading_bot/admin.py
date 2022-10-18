from django.contrib import admin
from .models import Order, ApiAlert


class OrderAdmin(admin.ModelAdmin):
    list_filter = ['order_status']
    list_display = ('id', 'order_type', 'entry_price', 'exit_price', 'order_status',  'absolute_pnl', 'pnl')


class ApiAlertAdmin(admin.ModelAdmin):
    list_display = ("id", "open_price", "close_price", "high_price", "low_price", "alert_type", "current_price", "time", "client_ip")
    
admin.site.register(Order, OrderAdmin)
admin.site.register(ApiAlert, ApiAlertAdmin)