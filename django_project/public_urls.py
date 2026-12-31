"""Legacy public URLConf for installations using the original module path."""

from .urls import PLATFORM_ADMIN_URLPATTERNS, urlpatterns

__all__ = ["PLATFORM_ADMIN_URLPATTERNS", "urlpatterns"]
