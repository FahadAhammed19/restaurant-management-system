from django.contrib import admin
from .models import Category, FoodItem, RestaurantTable
admin.site.register([Category,FoodItem,RestaurantTable])
