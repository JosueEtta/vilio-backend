from django.urls import path

from drm.views import DeviceRegistrationView


urlpatterns = [
    path("devices/register/", DeviceRegistrationView.as_view(), name="device-register"),
]
