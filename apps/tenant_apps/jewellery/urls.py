from django.urls import path
from apps.orgs.route_adapters import workspace_view
from . import views

app_name = "jewellery"
urlpatterns = [
    path("", workspace_view(views.home), name="home"),
    path("report/<str:name>/", workspace_view(views.register), name="register"),
    path("document/<int:pk>/", workspace_view(views.detail), name="detail"),
    path("entry/<str:kind>/", workspace_view(views.entry), name="entry"),
    path("find/<str:kind>/", workspace_view(views.find), name="find"),
    path("label/<int:pk>/", workspace_view(views.label), name="label"),
    path("estimate/", workspace_view(views.estimate), name="estimate"),
    path("opening.xlsx", workspace_view(views.template), name="template"),
]
