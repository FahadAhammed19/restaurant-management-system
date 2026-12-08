from django.core.management.base import BaseCommand
from restaurant.models import Category,FoodItem,RestaurantTable
class Command(BaseCommand):
    help='Create fictional menu and tables; never creates accounts or passwords.'
    def handle(self,*args,**kwargs):
        menu=[('Burgers','Smoky beef burger','Flame-grilled beef, cheddar, pickles and house sauce.',390,'burger'),('Burgers','Garden burger','Chickpea patty, crisp lettuce and tangy herb dressing.',290,'burger'),('Pizza','Margherita','Tomato, mozzarella and fresh basil on a stone-baked crust.',650,'pizza'),('Rice & Meals','Chicken rice bowl','Grilled chicken, aromatic rice, seasonal greens and sesame.',350,'bowl'),('Rice & Meals','Vegetable bowl','Roasted vegetables, rice and a bright citrus dressing.',280,'bowl'),('Drinks','Mint lemonade','Fresh lime, mint and sparkling water.',120,'drink'),('Drinks','Iced coffee','Cold coffee with milk, served over ice.',160,'drink'),('Desserts','Chocolate brownie','Warm chocolate brownie with a rich cocoa finish.',190,'dessert')]
        for cat,name,description,price,art in menu:
            category,_=Category.objects.get_or_create(name=cat)
            FoodItem.objects.get_or_create(name=name,defaults={'category':category,'description':description,'price':price,'image_url':'http://localhost:5173/food/'+art+'.svg'})
        for number in range(1,9): RestaurantTable.objects.get_or_create(number=number,defaults={'capacity':2 if number<5 else 4})
        self.stdout.write(self.style.SUCCESS('Menu and tables are ready. Create accounts through registration / createsuperuser.'))
