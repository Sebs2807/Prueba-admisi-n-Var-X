from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'lists', views.ListViewSet, basename='list')
router.register(r'games', views.GameViewSet, basename='game')

urlpatterns = [
    path('', include(router.urls)),
]
