from decimal import Decimal
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.db import transaction, IntegrityError, OperationalError
from django.db.models import Sum, Count, Q
from django.db.models.functions import TruncDate
from django.db.models.deletion import ProtectedError
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes, action, throttle_classes
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser, BasePermission, SAFE_METHODS
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from rest_framework.exceptions import ValidationError, PermissionDenied
from rest_framework.throttling import AnonRateThrottle
from .models import *
from .serializers import *
from .services import OrderService
class AuthThrottle(AnonRateThrottle): scope='auth'
class ManagerOrRead(BasePermission):
    def has_permission(self,request,view): return request.method in SAFE_METHODS or (request.user.is_authenticated and request.user.is_staff)
@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([AuthThrottle])
def register(request):
    serializer=RegisterSerializer(data=request.data);serializer.is_valid(raise_exception=True)
    user=serializer.save();token=Token.objects.create(user=user)
    return Response({'token':token.key,'user':UserSerializer(user).data},status=201)
@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([AuthThrottle])
def login(request):
    user=authenticate(username=request.data.get('username'),password=request.data.get('password'))
    if not user: return Response({'detail':'Invalid username or password.'},status=400)
    token,_=Token.objects.get_or_create(user=user)
    return Response({'token':token.key,'user':UserSerializer(user).data})
@api_view(['POST'])
def logout(request):
    Token.objects.filter(user=request.user).delete()
    return Response(status=204)
@api_view(['GET','PATCH'])
def profile(request):
    serializer=UserSerializer(request.user,data=request.data,partial=True) if request.method=='PATCH' else UserSerializer(request.user)
    if request.method=='PATCH': serializer.is_valid(raise_exception=True);serializer.save()
    return Response(serializer.data)
class SafeDeleteMixin:
    def perform_destroy(self,instance):
        try: instance.delete()
        except ProtectedError: raise ValidationError('This record is in use. Update or disable it instead.')
class CategoryViewSet(SafeDeleteMixin,viewsets.ModelViewSet):
    queryset=Category.objects.all();serializer_class=CategorySerializer;permission_classes=[ManagerOrRead]
class FoodViewSet(SafeDeleteMixin,viewsets.ModelViewSet):
    serializer_class=FoodSerializer;permission_classes=[ManagerOrRead]
    def get_queryset(self):
        qs=FoodItem.objects.select_related('category').all()
        if not (self.request.user.is_authenticated and self.request.user.is_staff): qs=qs.filter(available=True)
        if self.request.query_params.get('category','').isdigit(): qs=qs.filter(category_id=self.request.query_params['category'])
        if self.request.query_params.get('q'): qs=qs.filter(Q(name__icontains=self.request.query_params['q'])|Q(description__icontains=self.request.query_params['q']))
        return qs
class TableViewSet(SafeDeleteMixin,viewsets.ModelViewSet):
    queryset=RestaurantTable.objects.all();serializer_class=TableSerializer;permission_classes=[IsAuthenticated,ManagerOrRead]
    def perform_update(self,serializer):
        table=serializer.instance
        if Order.objects.filter(table=table).exclude(status__in=['completed','cancelled']).exists(): raise ValidationError('Table has an active order; complete or cancel it first.')
        serializer.save()
class CustomerViewSet(viewsets.ModelViewSet):
    queryset=User.objects.filter(is_staff=False).order_by('id');serializer_class=UserSerializer;permission_classes=[IsAdminUser];http_method_names=['get','patch','head','options']
    def partial_update(self,request,*args,**kwargs):
        user=self.get_object()
        if 'is_active' in request.data:
            if type(request.data['is_active']) is not bool: raise ValidationError('is_active must be a boolean.')
            user.is_active=request.data['is_active'];user.save(update_fields=['is_active'])
            if not user.is_active: Token.objects.filter(user=user).delete()
        return super().partial_update(request,*args,**kwargs)
@api_view(['GET','POST','DELETE'])
def cart(request):
    if request.user.is_staff: raise PermissionDenied('Please use a customer account to order.')
    if request.method=='POST':
        s=CartInputSerializer(data=request.data);s.is_valid(raise_exception=True)
        CartItem.objects.update_or_create(user=request.user,food=s.validated_data['food'],defaults={'quantity':s.validated_data['quantity']})
    elif request.method=='DELETE': CartItem.objects.filter(user=request.user).delete()
    items=CartItem.objects.filter(user=request.user).select_related('food','food__category').order_by('id')
    return Response({'items':CartSerializer(items,many=True,context={'request':request}).data,'total':str(sum((i.food.price*i.quantity for i in items),Decimal('0.00')))})
@api_view(['DELETE'])
def cart_item(request,pk):
    CartItem.objects.filter(user=request.user,pk=pk).delete()
    return Response(status=204)
class OrderViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class=OrderSerializer
    def get_queryset(self):
        qs=Order.objects.select_related('customer','table','payment').prefetch_related('items')
        return qs if self.request.user.is_staff else qs.filter(customer=self.request.user)
    def create(self,request):
        if request.user.is_staff: raise PermissionDenied('Use a customer account to place an order.')
        s=CheckoutSerializer(data=request.data);s.is_valid(raise_exception=True)
        try: order=OrderService.checkout(request.user,s.validated_data)
        except (IntegrityError,OperationalError): raise ValidationError('Checkout is busy. Retry with the same checkout reference.')
        return Response(self.get_serializer(order).data,status=201)
    @action(detail=True,methods=['patch'],permission_classes=[IsAdminUser],url_path='status')
    def change_status(self,request,pk=None):
        self.get_object()
        order=OrderService.transition(pk,request.data.get('status'))
        return Response(self.get_serializer(order).data)
    @action(detail=True,methods=['get'])
    def bill(self,request,pk=None): return Response(self.get_serializer(self.get_object()).data)
class PaymentViewSet(viewsets.ReadOnlyModelViewSet):
    queryset=Payment.objects.select_related('order').all();serializer_class=PaymentSerializer;permission_classes=[IsAdminUser]
    @action(detail=True,methods=['post'])
    @transaction.atomic
    def pay(self,request,pk=None):
        payment=self.get_object()
        order=Order.objects.select_for_update().get(pk=payment.order_id)
        payment=Payment.objects.select_for_update().get(pk=payment.pk)
        if order.status=='cancelled': raise ValidationError('Cancelled orders cannot be paid.')
        if payment.status!='paid': payment.status='paid';payment.paid_at=timezone.now();payment.save()
        return Response(self.get_serializer(payment).data)
@api_view(['GET'])
@permission_classes([IsAdminUser])
def dashboard(request):
    sales=Order.objects.filter(status='completed',payment__status='paid')
    return Response({'total_foods':FoodItem.objects.count(),'total_categories':Category.objects.count(),'total_customers':User.objects.filter(is_staff=False).count(),'total_orders':Order.objects.count(),'today_orders':Order.objects.filter(created_at__date=timezone.localdate()).count(),'total_sales':str(sales.aggregate(total=Sum('total'))['total'] or Decimal('0.00')),'recent_orders':OrderSerializer(Order.objects.select_related('customer','table','payment').prefetch_related('items')[:8],many=True).data,'by_status':list(Order.objects.values('status').annotate(count=Count('id'))),'daily_sales':list(sales.annotate(day=TruncDate('created_at')).values('day').annotate(total=Sum('total'),orders=Count('id')).order_by('-day')[:30])})
