from django.urls import path

from . import views

app_name = "data_import"

urlpatterns = [
    path("export/", views.retired_model_tools, name="export_form"),
    path(
        "export/<str:model_name>/<str:export_format>/",
        views.retired_model_tools,
        name="export_data",
    ),
    path("import/", views.retired_model_tools, name="import_data"),
    path("model-fields/", views.retired_model_tools, name="get_model_fields"),
]
