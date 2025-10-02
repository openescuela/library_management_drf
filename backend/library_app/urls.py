from rest_framework import routers
from django.urls import path, include
from .views import AuthorViewSet, BookViewSet, UserViewSet, LoanViewSet, RegisterView, me_view
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

router = routers.DefaultRouter()
router.register(r"authors", AuthorViewSet, basename="author")
router.register(r"books", BookViewSet, basename="book")
router.register(r"users", UserViewSet, basename="user")
router.register(r"loans", LoanViewSet, basename="loan")

urlpatterns = [
    # All CRUD endpoints under /api/
    path("", include(router.urls)),

    # Authentication endpoints
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("auth/me/", me_view, name="me"), 
]
