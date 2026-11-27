from django.core.management.base import BaseCommand
from abcd.models import Order
from abcd.move_utils import move_towards
from geopy.distance import geodesic

class Command(BaseCommand):
    help = 'Simulates delivery at 20 km/h every 10 seconds'

    def handle(self, *args, **kwargs):
        for order in Order.objects.filter(is_delivered=False):
            current = (order.current_lat, order.current_lng)
            destination = (order.customer_lat, order.customer_lng)
            distance = geodesic(current, destination).meters

            if distance < 10:
                order.is_delivered = True
                order.save()
                self.stdout.write(f"Order #{order.order_id} delivered.")

                continue

            new_lat, new_lng = move_towards(
                order.current_lat,
                order.current_lng,
                order.customer_lat,
                order.customer_lng,
                55.6  # 20km/h = 5.56 m/s × 10 sec = 55.6m
            )

            order.current_lat = new_lat
            order.current_lng = new_lng
            order.save()
            self.stdout.write(f"Order #{order.id} moved to ({new_lat}, {new_lng})")
