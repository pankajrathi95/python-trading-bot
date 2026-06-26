from django.db import models


class Order(models.Model):
    ORDER_TYPE_CHOICES = [
        ("LONG", "Long"),
        ("SHORT", "Short"),
    ]
    ORDER_STATUS_CHOICES = [
        ("IN_PROGRESS", "In Progress"),
        ("CANCELLED", "Cancelled"),
        ("COMPLETED", "Completed"),
    ]

    order_type = models.TextField(choices=ORDER_TYPE_CHOICES)
    entry_price = models.DecimalField(decimal_places=2, max_digits=10)
    exit_price = models.DecimalField(
        decimal_places=2,
        max_digits=10,
        null=True,
        blank=True,
    )
    order_status = models.TextField(choices=ORDER_STATUS_CHOICES)

    def calculate_pnl(self):
        if self.exit_price is None:
            return None

        if self.order_type == "LONG":
            pnl = ((self.exit_price - self.entry_price) / self.entry_price) * 100
        else:
            pnl = ((self.entry_price - self.exit_price) / self.entry_price) * 100

        return f"{round(pnl, 2)} %"

    def calculate_abs_pnl(self):
        if self.exit_price is None:
            return None

        if self.order_type == "LONG":
            pnl = self.exit_price - self.entry_price
        else:
            pnl = self.entry_price - self.exit_price

        return f"{round(pnl, 2)} $"

    pnl = property(calculate_pnl)
    absolute_pnl = property(calculate_abs_pnl)

    def __str__(self):
        return f"ID: {self.id}"


class ApiAlert(models.Model):
    ALERT_TYPE_CHOICES = [
        ("LONG", "Long"),
        ("SHORT", "Short"),
    ]

    close_price = models.DecimalField(decimal_places=2, max_digits=10)
    open_price = models.DecimalField(decimal_places=2, max_digits=10)
    high_price = models.DecimalField(decimal_places=2, max_digits=10)
    low_price = models.DecimalField(decimal_places=2, max_digits=10)
    current_price = models.DecimalField(decimal_places=2, max_digits=10)
    client_ip = models.TextField(max_length=15)
    time = models.DateTimeField()
    alert_type = models.TextField(choices=ALERT_TYPE_CHOICES)

    def __str__(self):
        return f"ID: {self.id}"
