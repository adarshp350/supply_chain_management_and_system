from django.core.management.base import BaseCommand
from your_app.models import Order
from your_app.move_utility import move_towards
from geopy.distance import geodesic
import time

class Command(BaseCommand):
    help = "Simulate package movement at 20 km/h from warehouse to customer"

    def handle(self, *args, **kwargs):
        # move every 30 seconds = 166 meters at 20 km/h
        step_distance_m = 166  # 20km/h = ~5.5 m/s

        print("⏳ Simulating shipments...")
        while True:
            active_orders = Order.objects.filter(order_status='shipped', is_delivered=False)

            for order in active_orders:
                start = (order.current_lat, order.current_lng)
                end = (order.customer_lat, order.customer_lng)

                dist_remaining = geodesic(start, end).meters
                print(f"Order {order.order_id}: {int(dist_remaining)}m remaining")

                if dist_remaining <= step_distance_m:
                    order.current_lat = order.customer_lat
                    order.current_lng = order.customer_lng
                    order.order_status = 'delivered'
                    order.is_delivered = True
                    print(f"✅ Order {order.order_id} delivered!")
                else:
                    new_lat, new_lng = move_towards(
                        order.current_lat, order.current_lng,
                        order.customer_lat, order.customer_lng,
                        step_distance_m
                    )
                    order.current_lat = new_lat
                    order.current_lng = new_lng
                    print(f"🚚 Order {order.order_id} moved to {new_lat:.6f}, {new_lng:.6f}")

                order.save()

            print("✅ Step complete. Sleeping for 30 seconds...\n")
            time.sleep(30)
