from django.apps import AppConfig
from django.db import connections
from django.db.utils import OperationalError

class CoreConfig(AppConfig):
    name = 'core'
    def ready(self):
        """Check DB connection when Django starts"""
        db_conn = connections['default']
        try:
            db_conn.cursor()  # test connection
            print("✅ Database connection established successfully!")
        except OperationalError as e:
            print("❌ Database connection failed:", e)
