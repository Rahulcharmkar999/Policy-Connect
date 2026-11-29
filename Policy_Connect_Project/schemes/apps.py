import sys
import django
from django.apps import AppConfig


# --- Section: Python 3.14 Compatibility Patch ---
def _patch_django_context_for_py314():
    """Fix Django <5.2 BaseContext.__copy__ incompatibility on Python 3.14+."""
    if sys.version_info >= (3, 14) and django.VERSION < (5, 2):
        from django.template.context import BaseContext

        def _base_context_copy(self):
            duplicate = object.__new__(type(self))
            duplicate.__dict__ = self.__dict__.copy()
            duplicate.dicts = self.dicts[:]
            return duplicate

        BaseContext.__copy__ = _base_context_copy


# --- Section: App Configuration ---
class SchemesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'schemes'

    def ready(self):
        _patch_django_context_for_py314()
