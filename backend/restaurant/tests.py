import secrets, uuid
from decimal import Decimal
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APITestCase
from rest_framework.authtoken.models import Token
from .models import Category, FoodItem, CartItem, Order, RestaurantTable
class RestaurantTests(APITestCase):
    def setUp(self):
        self.password=secrets.token_urlsafe(24)
        self.customer=User.objects.create_user('customer',password=self.password)
        self.other=User.objects.create_user('other',password=self.password)
        self.manager=User.objects.create_user('manager',password=self.password,is_staff=True)
        self.category=Category.objects.create(name='Meals')
        self.food=FoodItem.objects.create(name='Rice bowl',description='Fresh lunch',price='125.50',category=self.category)
        self.table=RestaurantTable.objects.create(number=1,capacity=4)
    def auth(self,user=None): self.client.force_authenticate(user=user or self.customer)
    def checkout(self,**extra):
        self.auth();self.client.post('/api/cart/',{'food':self.food.pk,'quantity':2})
        return self.client.post('/api/orders/',{'checkout_key':str(uuid.uuid4()),'payment_method':'cash',**extra},format='json')
    def test_registration_cannot_escalate_role(self):
        r=self.client.post('/api/register/',{'username':'new','email':'new@example.com','password':self.password,'is_staff':True,'is_superuser':True})
        self.assertEqual(r.status_code,201);u=User.objects.get(username='new');self.assertFalse(u.is_staff);self.assertFalse(u.is_superuser);self.assertNotEqual(u.password,self.password)
    def test_login_logout_revokes_token(self):
        r=self.client.post('/api/login/',{'username':'customer','password':self.password});self.assertEqual(r.status_code,200)
        self.client.credentials(HTTP_AUTHORIZATION='Token '+r.data['token']);self.assertEqual(self.client.get('/api/profile/').status_code,200)
        self.assertEqual(self.client.post('/api/logout/').status_code,204);self.assertEqual(self.client.get('/api/profile/').status_code,401)
    def test_protected_endpoints(self):
        for path in ['orders/','cart/','tables/','customers/','dashboard/','profile/','payments/']:
            self.assertEqual(self.client.get('/api/'+path).status_code,401,path)
    def test_customers_cannot_manage(self):
        self.auth()
        for path,data in [('categories/',{'name':'New'}),('foods/',{}),('tables/',{'number':2,'capacity':2})]: self.assertEqual(self.client.post('/api/'+path,data).status_code,403)
        self.assertEqual(self.client.get('/api/dashboard/').status_code,403);self.assertEqual(self.client.get('/api/customers/').status_code,403)
    def test_unavailable_food_hidden_and_unorderable(self):
        self.food.available=False;self.food.save();self.assertEqual(self.client.get('/api/foods/').data,[])
        self.assertEqual(self.client.get(f'/api/foods/{self.food.pk}/').status_code,404)
        self.auth();self.assertEqual(self.client.post('/api/cart/',{'food':self.food.pk,'quantity':1}).status_code,400)
    def test_quantities_rejected(self):
        self.auth()
        for q in [0,-1,100,'abc',1.5]: self.assertEqual(self.client.post('/api/cart/',{'food':self.food.pk,'quantity':q}).status_code,400)
        self.assertFalse(CartItem.objects.exists())
    def test_cart_ownership(self):
        self.auth();self.client.post('/api/cart/',{'food':self.food.pk,'quantity':1});item=CartItem.objects.get()
        self.auth(self.other);self.assertEqual(self.client.get('/api/cart/').data['items'],[]);self.client.delete(f'/api/cart/{item.pk}/');self.assertTrue(CartItem.objects.filter(pk=item.pk).exists())
    def test_backend_total_and_price_snapshot(self):
        r=self.checkout(total='0.01',unit_price='0.01');self.assertEqual(r.status_code,201);self.assertEqual(Decimal(r.data['total']),Decimal('251.00'))
        self.food.price='999.00';self.food.save();o=Order.objects.get();self.assertEqual(o.items.get().unit_price,Decimal('125.50'));self.assertFalse(CartItem.objects.exists())
    def test_checkout_replay_does_not_duplicate(self):
        key=str(uuid.uuid4());r=self.checkout(checkout_key=key);self.assertEqual(r.status_code,201)
        r2=self.client.post('/api/orders/',{'checkout_key':key,'payment_method':'cash'});self.assertEqual(r2.status_code,201);self.assertEqual(r.data['id'],r2.data['id']);self.assertEqual(Order.objects.count(),1)
    def test_empty_cart_and_invalid_payment(self):
        self.auth();r=self.client.post('/api/orders/',{'checkout_key':str(uuid.uuid4()),'payment_method':'cash'});self.assertEqual(r.status_code,400)
        self.assertEqual(self.checkout(payment_method='bitcoin').status_code,400)
    def test_availability_rechecked_and_transaction_rolls_back(self):
        self.auth();self.client.post('/api/cart/',{'food':self.food.pk,'quantity':1});self.food.available=False;self.food.save()
        r=self.client.post('/api/orders/',{'checkout_key':str(uuid.uuid4()),'payment_method':'cash','table':self.table.pk});self.assertEqual(r.status_code,400);self.table.refresh_from_db();self.assertEqual(self.table.status,'available');self.assertFalse(Order.objects.exists());self.assertEqual(CartItem.objects.count(),1)
    def test_table_claim_and_release(self):
        r=self.checkout(table=self.table.pk);self.assertEqual(r.status_code,201);self.table.refresh_from_db();self.assertEqual(self.table.status,'occupied')
        r2=self.checkout(table=self.table.pk);self.assertEqual(r2.status_code,400);self.assertEqual(Order.objects.count(),1)
        self.auth(self.manager);self.client.patch(f"/api/orders/{r.data['id']}/status/",{'status':'cancelled'});self.table.refresh_from_db();self.assertEqual(self.table.status,'available')
    def test_order_privacy_and_status_permissions(self):
        r=self.checkout();oid=r.data['id'];self.assertEqual(self.client.patch(f'/api/orders/{oid}/status/',{'status':'completed'}).status_code,403)
        self.auth(self.other);self.assertEqual(self.client.get('/api/orders/').data,[])
        for suffix in ['', 'bill/']:self.assertEqual(self.client.get(f'/api/orders/{oid}/{suffix}').status_code,404)
        self.auth(self.manager);self.assertEqual(len(self.client.get('/api/orders/').data),1)
    def test_complete_sale_payment_and_transitions(self):
        r=self.checkout();oid=r.data['id'];payment=r.data['payment']['id'];self.auth(self.manager)
        self.assertEqual(self.client.patch(f'/api/orders/{oid}/status/',{'status':'completed'}).status_code,400)
        for state in ['confirmed','preparing','ready']: self.assertEqual(self.client.patch(f'/api/orders/{oid}/status/',{'status':state}).status_code,200)
        self.assertEqual(self.client.patch(f'/api/orders/{oid}/status/',{'status':'completed'}).status_code,400)
        self.assertEqual(self.client.post(f'/api/payments/{payment}/pay/').status_code,200)
        self.assertEqual(self.client.post(f'/api/payments/{payment}/pay/').status_code,200)
        self.assertEqual(self.client.patch(f'/api/orders/{oid}/status/',{'status':'completed'}).status_code,200)
        d=self.client.get('/api/dashboard/');self.assertEqual(d.status_code,200);self.assertEqual(Decimal(d.data['total_sales']),Decimal('251.00'))
    def test_cancelled_orders_not_sales_or_payable(self):
        r=self.checkout();self.auth(self.manager);self.client.patch(f"/api/orders/{r.data['id']}/status/",{'status':'cancelled'})
        self.assertEqual(self.client.post(f"/api/payments/{r.data['payment']['id']}/pay/").status_code,400)
        self.assertEqual(Decimal(self.client.get('/api/dashboard/').data['total_sales']),0)
    def test_customer_cannot_record_payment(self):
        r=self.checkout();self.assertEqual(self.client.post(f"/api/payments/{r.data['payment']['id']}/pay/").status_code,403)
    def test_manager_crud_validation_and_protected_category(self):
        self.auth(self.manager);self.assertEqual(self.client.post('/api/categories/',{'name':'Desserts'}).status_code,201)
        self.assertEqual(self.client.patch(f'/api/foods/{self.food.pk}/',{'price':'-1'}).status_code,400)
        self.assertEqual(self.client.patch(f'/api/foods/{self.food.pk}/',{'available':False}).status_code,200)
        self.assertEqual(self.client.delete(f'/api/categories/{self.category.pk}/').status_code,400)
        self.assertEqual(self.client.post('/api/tables/',{'number':2,'capacity':0}).status_code,400)
        self.assertEqual(self.client.patch(f'/api/tables/{self.table.pk}/',{'status':'reserved'}).status_code,200)
    def test_profile_and_customer_disable(self):
        self.auth();self.client.patch('/api/profile/',{'first_name':'Fahad','is_staff':True});self.customer.refresh_from_db();self.assertEqual(self.customer.first_name,'Fahad');self.assertFalse(self.customer.is_staff)
        Token.objects.create(user=self.customer);self.auth(self.manager);r=self.client.patch(f'/api/customers/{self.customer.pk}/',{'is_active':False},format='json');self.assertEqual(r.status_code,200);self.assertFalse(Token.objects.filter(user=self.customer).exists())
    def test_active_table_cannot_be_edited(self):
        self.checkout(table=self.table.pk);self.auth(self.manager);self.assertEqual(self.client.patch(f'/api/tables/{self.table.pk}/',{'status':'available'}).status_code,400)
    def test_food_image_upload(self):
        from PIL import Image
        from io import BytesIO
        from tempfile import TemporaryDirectory
        file=BytesIO();Image.new('RGB',(8,8),'red').save(file,'PNG')
        self.auth(self.manager)
        with TemporaryDirectory() as directory, self.settings(MEDIA_ROOT=directory):
            r=self.client.patch(f'/api/foods/{self.food.pk}/',{'image':SimpleUploadedFile('dish.png',file.getvalue(),content_type='image/png')},format='multipart');self.assertEqual(r.status_code,200)
