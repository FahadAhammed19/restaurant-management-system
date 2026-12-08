from decimal import Decimal
from django.db import transaction
from rest_framework.exceptions import ValidationError
from .models import Order, OrderItem, Payment, CartItem, FoodItem, RestaurantTable
class OrderService:
    @staticmethod
    @transaction.atomic
    def checkout(user,data):
        prior=Order.objects.filter(checkout_key=data['checkout_key']).first()
        if prior:
            if prior.customer_id!=user.pk: raise ValidationError('Checkout reference is already in use.')
            return prior
        cart=list(CartItem.objects.select_for_update().filter(user=user).order_by('id'))
        if not cart: raise ValidationError('Your cart is empty.')
        foods={f.pk:f for f in FoodItem.objects.select_for_update().filter(pk__in=[i.food_id for i in cart])}
        if any(i.food_id not in foods or not foods[i.food_id].available for i in cart): raise ValidationError('A food item is no longer available. Please update your cart.')
        table=data.get('table')
        if table:
            claimed=RestaurantTable.objects.filter(pk=table.pk,status='available').update(status='occupied')
            if not claimed: raise ValidationError('This table is no longer available.')
        total=sum((foods[i.food_id].price*i.quantity for i in cart),Decimal('0.00'))
        if total>Decimal('9999999999.99'): raise ValidationError('Order total is too large.')
        order=Order.objects.create(customer=user,table=table,total=total,notes=data.get('notes',''),checkout_key=data['checkout_key'])
        OrderItem.objects.bulk_create([OrderItem(order=order,food=foods[i.food_id],name=foods[i.food_id].name,quantity=i.quantity,unit_price=foods[i.food_id].price) for i in cart])
        Payment.objects.create(order=order,method=data['payment_method'])
        CartItem.objects.filter(pk__in=[i.pk for i in cart]).delete()
        return order
    @staticmethod
    @transaction.atomic
    def transition(order_id,new_status):
        order=Order.objects.select_for_update().get(pk=order_id)
        transitions={'pending':['confirmed','cancelled'],'confirmed':['preparing','cancelled'],'preparing':['ready','cancelled'],'ready':['completed','cancelled'],'completed':[],'cancelled':[]}
        if new_status==order.status: return order
        if new_status not in transitions[order.status]: raise ValidationError('Invalid order status transition.')
        if new_status=='completed' and order.payment.status!='paid': raise ValidationError('Record payment before completing the order.')
        if new_status=='cancelled' and order.payment.status=='paid': raise ValidationError('Paid orders cannot be cancelled in this demo. Refund processing is not implemented.')
        order.status=new_status;order.save(update_fields=['status'])
        if new_status in ['completed','cancelled'] and order.table_id:
            RestaurantTable.objects.filter(pk=order.table_id,status='occupied').update(status='available')
        return order
