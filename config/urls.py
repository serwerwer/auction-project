"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from accounts.views import AuctionSignupView
from config.views import home, privacy_policy, serve_auction_photo

urlpatterns = [
    path("", home, name="home"),
    path("admin/", admin.site.urls),
    path(
        "auctions/", include("auctions.urls")
    ),  # the part of the URL after auctions/ should be handled by that module
    path(
        "accounts/signup/",
        AuctionSignupView.as_view(),
        name="auction_signup",
    ),
    path("accounts/", include("allauth.urls")),
    path("accounts/", include("accounts.urls")),
    path("polityka-prywatnosci", privacy_policy, name="privacy_policy"),
]

# This is a stting only relevant for development.
# It enables displaying photos on the website
# It uploads files from the files saved on the computer
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )
# This configures serving photos on production
else:
    urlpatterns += [
        path(
            "media/auction_photos/<str:filename>",
            serve_auction_photo,
        ),
    ]
