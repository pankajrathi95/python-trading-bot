from django.db import models


class Order(models.Model):
    order_type = models.TextField(
        choices=[('LONG', 'Long'), ('SHORT', 'Short')]
    )
    entry_price = models.DecimalField(
        decimal_places=2,
        max_digits=10
    )
    exit_price = models.DecimalField(
        decimal_places=2,
        max_digits=10,
        null=True,
        blank=True
    )

    def calculate_pnl(self):
        if self.exit_price is None:
            return None
        
        if self.order_type == "LONG":
            pnl = ((self.exit_price - self.entry_price) / self.entry_price ) * 100
        else:
            pnl = ((self.entry_price - self.exit_price) / self.entry_price ) * 100
        
        return "{} %".format(round(pnl, 2))
    
    def calculate_abs_pnl(self):
        if self.exit_price is None:
            return None
        
        if self.order_type == "LONG":
            pnl = self.exit_price - self.entry_price
        else:
            pnl = self.entry_price - self.exit_price
        
        return "{} $".format(round(pnl, 2))
    
    pnl = property(calculate_pnl)
    absolute_pnl = property(calculate_abs_pnl)
    order_status = models.TextField(
        choices=[
            ('IN_PROGRESS', 'In Progress'), 
            ('CANCELLED', 'Cancelled'),
            ('COMPLETED', 'Completed')
        ]
    )
    
    def __str__(self):
        return f"ID: {str(self.id)}"


class ApiAlert(models.Model):
    close_price = models.DecimalField(
        decimal_places=2,
        max_digits=10
    )
    open_price = models.DecimalField(
        decimal_places=2,
        max_digits=10
    )
    high_price = models.DecimalField(
        decimal_places=2,
        max_digits=10
    )
    low_price = models.DecimalField(
        decimal_places=2,
        max_digits=10
    )
    current_price = models.DecimalField(
        decimal_places=2,
        max_digits=10
    )
    client_ip = models.TextField(
        max_length=15
    )
    time = models.DateTimeField()
    alert_type = models.TextField(
        choices=[('LONG', 'Long'), ('SHORT', 'Short')]
    )

    def __str__(self):
        return f"ID: {str(self.id)}"