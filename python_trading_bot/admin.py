from django.contrib import admin
from .models import Order


class OrderAdmin(admin.ModelAdmin):
    list_filter = ['order_status']
    fields = ("order_type", "entry_price", "exit_price", "order_status")
    list_display = ('id', 'order_type', 'entry_price', 'exit_price', 'order_status',  'absolute_pnl', 'pnl')
    
admin.site.register(Order, OrderAdmin)