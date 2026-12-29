from django.urls import path

from users.device_views import (
    DeviceLogoutView,
    DeviceRegistrationView,
    RegisteredDeviceListView,
)


urlpatterns = [
    path("devices/", RegisteredDeviceListView.as_view(), name="device-list"),
    path("devices/register/", DeviceRegistrationView.as_view(), name="device-register"),
    path(
        "devices/<int:device_id>/logout/",
        DeviceLogoutView.as_view(),
        name="device-logout",
    ),
]
