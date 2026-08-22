from django.apps import AppConfig
import logging

logger = logging.getLogger(__name__)


class ApiConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'api'

    def ready(self):
        """Initialise Neo4j schema on app startup."""
        import os
        # Only run in the main process (not in manage.py commands like migrate)
        if os.environ.get('RUN_MAIN') == 'true' or os.environ.get('DJANGO_RUN_NEO4J_INIT'):
            try:
                from .graph_db import init_schema
                init_schema()
                logger.info("Neo4j schema bootstrap complete.")
            except Exception as e:
                logger.warning("Neo4j schema init skipped (will retry on first request): %s", e)
