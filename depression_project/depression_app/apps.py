from django.apps import AppConfig


class DepressionAppConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'depression_app'
class YourAppConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'your_app'  # replace with your actual app name

    def ready(self):
        import depression_app.signals  # this triggers signals when app loads
