from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.routers import DefaultRouter
from restaurant import views as v
router=DefaultRouter()
for route,view,base in [('categories',v.CategoryViewSet,'category'),('foods',v.FoodViewSet,'food'),('tables',v.TableViewSet,'table'),('orders',v.OrderViewSet,'order'),('customers',v.CustomerViewSet,'customer'),('payments',v.PaymentViewSet,'payment')]: router.register(route,view,basename=base)
urlpatterns=[path('admin/',admin.site.urls),path('api/register/',v.register),path('api/login/',v.login),path('api/logout/',v.logout),path('api/profile/',v.profile),path('api/cart/',v.cart),path('api/cart/<int:pk>/',v.cart_item),path('api/dashboard/',v.dashboard),path('api/',include(router.urls))]+static(settings.MEDIA_URL,document_root=settings.MEDIA_ROOT)
