import json
import sys
import os
from datetime import datetime, timedelta

from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.db.models import Avg

from .models import Baby, VitalSign, AlertStack as AlertStackModel
from .data_structures import baby_registry
from .excel_logger import log_vital

# Add ml_model to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'ml_model'))
from predictor import predict_hypoxia

class DangerStack:
    def __init__(self):
        self.stack = []

    def push(self, item):
        self.stack.append(item)

    def get_all(self):
        return self.stack
    
def _sync_registry():
    """Load all active babies into the in-memory linked list."""
    for baby in Baby.objects.filter(is_active=True):
        node = baby_registry.get_baby(baby.id)
        if not node:
            node = baby_registry.add_baby(baby.id, baby.name, baby.patient_id)
        # Load recent vitals into history
        for v in baby.vitals.order_by('timestamp')[:50]:
            node.vitals_history.append({
                'timestamp': v.timestamp.isoformat(),
                'spo2': v.spo2,
                'heart_rate': v.heart_rate,
                'temperature': v.temperature,
                'pf_index': v.pf_index,
                'prediction_level': v.prediction_level,
            })


# ─── PAGE VIEWS ────────────────────────────────────────────────────────────────

def dashboard(request):

    babies = Baby.objects.filter(is_active=True)

    critical = DangerStack()
    warning = DangerStack()
    normal = DangerStack()

    for baby in babies:

        level = baby.get_alert_level()

        if level == 2:
            critical.push(baby)

        elif level == 1:
            warning.push(baby)

        else:
            normal.push(baby)

    ordered_babies = (
        critical.get_all() +
        warning.get_all() +
        normal.get_all()
    )

    # Build baby_data (your template expects this)
    baby_data = []

    for baby in ordered_babies:
        latest = baby.get_latest_vitals()
        baby_data.append({
            "baby": baby,
            "latest": latest,
            "alert_level": baby.get_alert_level()
        })

    return render(
        request,
        "neonatal_app/dashboard.html",
        {
            "baby_data": baby_data,
            "total": len(baby_data),
            "critical_count": len(critical.get_all()),
            "warning_count": len(warning.get_all())
        }
    )


def baby_detail(request, baby_id):
    """Individual baby vitals page."""
    baby = get_object_or_404(Baby, id=baby_id)
    latest = baby.get_latest_vitals()
    recent_alerts = AlertStackModel.objects.filter(baby=baby, acknowledged=False).order_by('-timestamp')[:5]
    node = baby_registry.get_baby(baby_id)
    stack_data = node.alert_stack.to_list()[:10] if node else []
    return render(request, 'neonatal_app/baby_detail.html', {
        'baby': baby,
        'latest': latest,
        'recent_alerts': recent_alerts,
        'stack_data': json.dumps(stack_data),
        'is_critical': node.is_critical() if node else False,
    })


# ─── API ENDPOINTS ─────────────────────────────────────────────────────────────

@csrf_exempt
def api_submit_vitals(request):
    """POST vitals → predict → log → return result."""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)

    try:
        data = json.loads(request.body)
        baby_id = data['baby_id']
        spo2 = float(data['spo2'])
        heart_rate = float(data['heart_rate'])
        temperature = float(data['temperature'])
        pf_index = float(data['pf_index'])
    except (KeyError, ValueError) as e:
        return JsonResponse({'error': str(e)}, status=400)

    baby = get_object_or_404(Baby, id=baby_id)

    # ML prediction
    level, confidence = predict_hypoxia(spo2, heart_rate, temperature, pf_index)

    # Save to DB
    vital = VitalSign.objects.create(
        baby=baby,
        spo2=spo2,
        heart_rate=heart_rate,
        temperature=temperature,
        pf_index=pf_index,
        prediction_level=level,
    )

    # Push to alert stack in DB
    level_messages = {
        0: f"{baby.name}: Vitals normal.",
        1: f"WARNING: {baby.name} showing abnormal vitals.",
        2: f"CRITICAL: {baby.name} hypoxia risk!",
    }
    AlertStackModel.objects.create(
        baby=baby,
        level=level,
        message=level_messages.get(level, ''),
    )

    # Push to in-memory linked list
    node = baby_registry.get_baby(baby_id)
    if not node:
        node = baby_registry.add_baby(baby_id, baby.name, baby.patient_id)
    node.add_vital({
        'timestamp': vital.timestamp.isoformat(),
        'spo2': spo2,
        'heart_rate': heart_rate,
        'temperature': temperature,
        'pf_index': pf_index,
        'prediction_level': level,
    }, level)

    # Log to Excel
    log_vital(baby.patient_id, baby.name, spo2, heart_rate, temperature,
              pf_index, level, confidence)

    return JsonResponse({
        'status': 'ok',
        'prediction_level': level,
        'confidence': {str(k): round(v * 100, 1) for k, v in confidence.items()},
        'is_critical': node.is_critical(),
        'timestamp': vital.timestamp.isoformat(),
        'vital_id': vital.id,
    })


def api_vitals_history(request, baby_id):
    """GET last N vitals for chart rendering."""
    baby = get_object_or_404(Baby, id=baby_id)
    limit = int(request.GET.get('limit', 50))
    vitals = baby.vitals.order_by('-timestamp')[:limit]
    data = []
    for v in reversed(list(vitals)):
        data.append({
            'timestamp': v.timestamp.strftime('%H:%M:%S'),
            'spo2': v.spo2,
            'heart_rate': v.heart_rate,
            'temperature': v.temperature,
            'pf_index': v.pf_index,
            'prediction_level': v.prediction_level,
        })
    return JsonResponse({'vitals': data, 'baby_name': baby.name})


def api_alert_stack(request, baby_id):
    """GET current alert stack for a baby."""
    baby = get_object_or_404(Baby, id=baby_id)
    node = baby_registry.get_baby(baby_id)
    stack = node.alert_stack.to_list() if node else []
    return JsonResponse({
        'stack': stack,
        'is_critical': node.is_critical() if node else False,
        'stack_top': node.alert_stack.peek() if node else None,
    })


@csrf_exempt
def api_acknowledge_alert(request, baby_id):
    """POST: acknowledge all unread alerts for a baby."""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    AlertStackModel.objects.filter(baby_id=baby_id, acknowledged=False).update(acknowledged=True)
    return JsonResponse({'status': 'acknowledged'})


def api_babies_status(request):
    """GET status summary of all babies (for dashboard polling)."""
    babies = Baby.objects.filter(is_active=True)
    result = []
    for baby in babies:
        latest = baby.get_latest_vitals()
        node = baby_registry.get_baby(baby.id)
        result.append({
            'id': baby.id,
            'name': baby.name,
            'patient_id': baby.patient_id,
            'alert_level': baby.get_alert_level(),
            'is_critical': node.is_critical() if node else False,
            'latest': {
                'spo2': latest.spo2 if latest else None,
                'heart_rate': latest.heart_rate if latest else None,
                'temperature': latest.temperature if latest else None,
                'pf_index': latest.pf_index if latest else None,
            } if latest else None,
        })
    return JsonResponse({'babies': result})


@csrf_exempt
def api_add_baby(request):
    """POST: add a new baby to the system."""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    try:
        data = json.loads(request.body)
        baby = Baby.objects.create(
            name=data['name'],
            patient_id=data['patient_id'],
            birth_date=data['birth_date'],
            gestational_age=float(data['gestational_age']),
            birth_weight=float(data['birth_weight']),
            ward=data.get('ward', 'NICU'),
        )
        baby_registry.add_baby(baby.id, baby.name, baby.patient_id)
        return JsonResponse({'status': 'ok', 'id': baby.id})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)
