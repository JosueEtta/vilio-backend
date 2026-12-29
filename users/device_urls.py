from django.urls import path

from users.device_views import DeviceRegistrationView, RegisteredDeviceListView


urlpatterns = [
    path("devices/", RegisteredDeviceListView.as_view(), name="device-list"),
    path("devices/register/", DeviceRegistrationView.as_view(), name="device-register"),
]
