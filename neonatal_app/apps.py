from django.apps import AppConfig


class NeonatalAppConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'neonatal_app'

    def ready(self):
        # Pre-train ML model on startup if not present
        import os
        import sys
        ml_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'ml_model')
        if ml_path not in sys.path:
            sys.path.insert(0, ml_path)
        try:
            from predictor import get_model
            get_model()
        except Exception as e:
            print(f"ML model init warning: {e}")
