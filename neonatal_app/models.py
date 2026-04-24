from django.db import models
from django.utils import timezone


class Baby(models.Model):
    name = models.CharField(max_length=100)
    patient_id = models.CharField(max_length=20, unique=True)
    birth_date = models.DateField()
    gestational_age = models.FloatField(help_text="Gestational age in weeks")
    birth_weight = models.FloatField(help_text="Birth weight in grams")
    ward = models.CharField(max_length=50, default="NICU")
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} ({self.patient_id})"

    def get_latest_vitals(self):
        return self.vitals.order_by('-timestamp').first()

    def get_alert_level(self):
        latest = self.get_latest_vitals()
        if latest:
            return latest.prediction_level
        return 0


class VitalSign(models.Model):
    baby = models.ForeignKey(Baby, on_delete=models.CASCADE, related_name='vitals')
    timestamp = models.DateTimeField(default=timezone.now)
    spo2 = models.FloatField(help_text="Oxygen saturation (%)")
    heart_rate = models.FloatField(help_text="Heart rate (bpm)")
    temperature = models.FloatField(help_text="Temperature (°C)")
    pf_index = models.FloatField(help_text="PaO2/FiO2 ratio")
    prediction_level = models.IntegerField(default=0, help_text="0=Normal, 1=Warning, 2=Critical")

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.baby.name} @ {self.timestamp}: SpO2={self.spo2}%"


class AlertStack(models.Model):
    """Stack-based alert tracking per baby"""
    baby = models.ForeignKey(Baby, on_delete=models.CASCADE, related_name='alerts')
    level = models.IntegerField(help_text="0=Normal, 1=Warning, 2=Critical")
    message = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    acknowledged = models.BooleanField(default=False)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        levels = {0: "Normal", 1: "Warning", 2: "Critical"}
        return f"{self.baby.name} - {levels.get(self.level, 'Unknown')} @ {self.timestamp}"
