from unittest.mock import Mock

from django.contrib.admin import AdminSite
from django.test import RequestFactory, SimpleTestCase

from .admin import NotificationEventTypeAdmin
from .models import NotificationEventType


class NotifyMvpAdminBoundaryTests(SimpleTestCase):
    def setUp(self):
        self.admin = NotificationEventTypeAdmin(NotificationEventType, AdminSite())
        self.request = RequestFactory().get("/admin/notify-v2/event-types/")
        self.request.user = Mock(has_perm=Mock(return_value=True))

    def test_generic_admin_preserves_get_inspection_but_refuses_writes(self):
        self.assertTrue(self.admin.has_change_permission(self.request))
        self.assertFalse(self.admin.has_add_permission(self.request))
        self.assertFalse(self.admin.has_delete_permission(self.request))
        self.assertEqual(
            set(self.admin.get_readonly_fields(self.request)),
            {field.name for field in NotificationEventType._meta.fields},
        )

        post = RequestFactory().post("/admin/notify-v2/event-types/1/change/")
        post.user = self.request.user
        self.assertFalse(self.admin.has_change_permission(post))
