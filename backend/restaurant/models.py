import uuid
from decimal import Decimal
from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
class Category(models.Model):
    name=models.CharField(max_length=80,unique=True)
    description=models.CharField(max_length=240,blank=True)
    class Meta: ordering=['name']
    def __str__(self): return self.name
class FoodItem(models.Model):
    name=models.CharField(max_length=120)
    description=models.TextField(max_length=2000)
    category=models.ForeignKey(Category,on_delete=models.PROTECT,related_name='foods')
    price=models.DecimalField(max_digits=9,decimal_places=2,validators=[MinValueValidator(Decimal('0.01'))])
    image=models.ImageField(upload_to='foods/',blank=True)
    image_url=models.URLField(blank=True)
    available=models.BooleanField(default=True)
    class Meta:
        ordering=['name']
        constraints=[models.CheckConstraint(condition=models.Q(price__gt=0),name='positive_food_price')]
    def __str__(self): return self.name
class RestaurantTable(models.Model):
    number=models.PositiveIntegerField(unique=True,validators=[MinValueValidator(1)])
    capacity=models.PositiveIntegerField(validators=[MinValueValidator(1),MaxValueValidator(30)])
    status=models.CharField(max_length=12,choices=[(s,s.title()) for s in ['available','reserved','occupied']],default='available')
    class Meta: ordering=['number']
class CartItem(models.Model):
    user=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE)
    food=models.ForeignKey(FoodItem,on_delete=models.CASCADE)
    quantity=models.PositiveIntegerField(validators=[MinValueValidator(1),MaxValueValidator(99)])
    class Meta:
        constraints=[models.UniqueConstraint(fields=['user','food'],name='one_cart_food'),models.CheckConstraint(condition=models.Q(quantity__gte=1,quantity__lte=99),name='valid_cart_quantity')]
class Order(models.Model):
    STATUSES=['pending','confirmed','preparing','ready','completed','cancelled']
    number=models.UUIDField(default=uuid.uuid4,unique=True,editable=False)
    customer=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    table=models.ForeignKey(RestaurantTable,on_delete=models.PROTECT,null=True,blank=True)
    status=models.CharField(max_length=12,choices=[(s,s.title()) for s in STATUSES],default='pending')
    total=models.DecimalField(max_digits=12,decimal_places=2)
    notes=models.CharField(max_length=500,blank=True)
    checkout_key=models.UUIDField(unique=True)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta: ordering=['-created_at','-id']
class OrderItem(models.Model):
    order=models.ForeignKey(Order,on_delete=models.CASCADE,related_name='items')
    food=models.ForeignKey(FoodItem,on_delete=models.SET_NULL,null=True)
    name=models.CharField(max_length=120)
    quantity=models.PositiveIntegerField()
    unit_price=models.DecimalField(max_digits=9,decimal_places=2)
class Payment(models.Model):
    METHODS=['cash','card','mobile_banking']
    order=models.OneToOneField(Order,on_delete=models.CASCADE,related_name='payment')
    method=models.CharField(max_length=20,choices=[(s,s.replace('_',' ').title()) for s in METHODS])
    status=models.CharField(max_length=8,choices=[('pending','Pending'),('paid','Paid')],default='pending')
    paid_at=models.DateTimeField(null=True,blank=True)
