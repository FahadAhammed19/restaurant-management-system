from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from .models import Category, FoodItem, RestaurantTable, CartItem, Order, OrderItem, Payment
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model=User
        fields=['id','username','first_name','last_name','email','is_staff','is_active']
        read_only_fields=['id','username','is_staff','is_active']
class RegisterSerializer(serializers.ModelSerializer):
    password=serializers.CharField(write_only=True,validators=[validate_password])
    email=serializers.EmailField(required=True)
    class Meta:
        model=User
        fields=['username','email','first_name','last_name','password']
    def create(self,data): return User.objects.create_user(**data)
class CategorySerializer(serializers.ModelSerializer):
    class Meta: model=Category;fields='__all__'
class FoodSerializer(serializers.ModelSerializer):
    category_name=serializers.CharField(source='category.name',read_only=True)
    class Meta: model=FoodItem;fields='__all__'
    def validate_image(self,value):
        if value and value.size>5*1024*1024: raise serializers.ValidationError('Image must be under 5 MB.')
        return value
class TableSerializer(serializers.ModelSerializer):
    class Meta: model=RestaurantTable;fields='__all__'
class CartSerializer(serializers.ModelSerializer):
    food=FoodSerializer(read_only=True)
    subtotal=serializers.SerializerMethodField()
    class Meta: model=CartItem;fields=['id','food','quantity','subtotal']
    def get_subtotal(self,obj): return str(obj.food.price*obj.quantity)
class OrderItemSerializer(serializers.ModelSerializer):
    subtotal=serializers.SerializerMethodField()
    class Meta: model=OrderItem;fields=['id','food','name','quantity','unit_price','subtotal']
    def get_subtotal(self,obj): return str(obj.unit_price*obj.quantity)
class PaymentSerializer(serializers.ModelSerializer):
    class Meta: model=Payment;fields=['id','method','status','paid_at']
class OrderSerializer(serializers.ModelSerializer):
    items=OrderItemSerializer(many=True,read_only=True)
    payment=PaymentSerializer(read_only=True)
    customer_name=serializers.CharField(source='customer.username',read_only=True)
    table_number=serializers.IntegerField(source='table.number',read_only=True,default=None)
    class Meta: model=Order;fields=['id','number','customer_name','table','table_number','status','total','notes','created_at','items','payment']
class CheckoutSerializer(serializers.Serializer):
    checkout_key=serializers.UUIDField()
    payment_method=serializers.ChoiceField(choices=Payment.METHODS)
    table=serializers.PrimaryKeyRelatedField(queryset=RestaurantTable.objects.all(),required=False,allow_null=True)
    notes=serializers.CharField(max_length=500,required=False,allow_blank=True)
class CartInputSerializer(serializers.Serializer):
    food=serializers.PrimaryKeyRelatedField(queryset=FoodItem.objects.filter(available=True))
    quantity=serializers.IntegerField(min_value=1,max_value=99)
