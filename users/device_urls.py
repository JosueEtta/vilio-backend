from django.urls import path

from users.device_views import DeviceRegistrationView


urlpatterns = [
    path("devices/register/", DeviceRegistrationView.as_view(), name="device-register"),
]
