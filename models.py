from django.db import models

class Position(models.Model):
    symbol = models.CharField(max_length=30, unique=True)
    entry_price = models.FloatField()
    stop_price = models.FloatField()
    target_price = models.FloatField()
    quantity = models.PositiveIntegerField()
    opened_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.symbol} x {self.quantity}"

class Trade(models.Model):
    symbol = models.CharField(max_length=30)
    entry_price = models.FloatField()
    exit_price = models.FloatField()
    quantity = models.PositiveIntegerField()
    pnl = models.FloatField()
    reason = models.CharField(max_length=40)
    closed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-closed_at"]
