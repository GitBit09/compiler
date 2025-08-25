from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('django.contrib.auth.urls')),  # Auth URLs
    path('', include('compiler.urls')),  # Include your app's URLs
     path('', include('compiler.urls')),
]
