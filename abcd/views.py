from django.utils import timezone
from django.shortcuts import get_object_or_404, render, redirect
from django.http import HttpResponse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.db.models import F
from .models import NewUser, Order, PaymentTransaction, Product, Shipment, StockMovement, Warehouse
from django.http import JsonResponse
from .models import  Order
from django.shortcuts import render
from django.shortcuts import get_object_or_404
from .move_utils import geocode_address, move_towards
from geopy.distance import geodesic
import random
import string

# --- Helper Functions for User Type Checks ---
def is_admin(user):
    return user.is_superuser

def is_supplier(user):
    return user.user_type == 'supplier'

def is_logistic_partner(user):
    return user.user_type == 'logistic_partner'

def is_customer(user):
    return user.user_type == 'customer'
def user_login(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)

            if user.is_superuser:
                return redirect('admin_dashboard')

            elif hasattr(user, 'user_type'):
                if user.user_type == 'supplier':
                    return redirect('supplier_dashboard')

                elif user.user_type == 'logistic_partner':
                    return redirect('logistics_dashboard')

                elif user.user_type == 'customer':
                    # ✅ Send login email to customer
                    try:
                        send_mail(
                            subject="Welcome Back to Supply Chain Management System",
                            message=f"""Hello {user.full_name},

We noticed you just logged in to your Supply Chain Management account on {timezone.now().strftime('%Y-%m-%d %H:%M:%S')}.

If this was you, you can safely ignore this message.

If you didn’t log in or suspect unauthorized access, please reset your password immediately or contact our support team.

Thank you,
Support Team
Supply Chain Management System
""",
                            from_email=settings.DEFAULT_FROM_EMAIL,
                            recipient_list=[user.email],
                            fail_silently=True,
                        )
                    except Exception as e:
                        print(f"Email error: {e}")

                    return redirect('index')

                else:
                    messages.error(request, "Invalid user type.")
            else:
                messages.error(request, "User type not defined.")
        else:
            messages.error(request, "Invalid username or password.")

    return render(request, 'login.html')

def logout_view(request):
    logout(request)
    return redirect('user_login')


def index(request):
    return render(request, 'index.html')

def about(request):
    return render(request, 'about.html')


def services(request):
    return render(request, 'services.html')

# ---======================== Admin Views ---=====================================================

@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    context = {
        'suppliers_count': NewUser.objects.filter(user_type='supplier').count(),
        'logistic_partners_count': NewUser.objects.filter(user_type='logistic_partner').count(),
        'orders_count': Order.objects.count(),
        'shipments_count': Shipment.objects.filter(shipment_status='in_transit').count(),
        'recent_orders': Order.objects.order_by('-order_date')[:5],
    }
    return render(request, 'admin1/admin-dashboard.html', context)

@login_required
@user_passes_test(is_admin)
def view_suppliers(request):
    suppliers = NewUser.objects.filter(user_type='supplier')
    return render(request, 'admin1/view_suppliers.html', {'suppliers': suppliers})

@login_required
@user_passes_test(is_admin)
def edit_supplier(request, user_id):
    supplier = get_object_or_404(NewUser, id=user_id, user_type='supplier')
    if request.method == 'POST':
        supplier.full_name = request.POST.get('full_name')
        supplier.email = request.POST.get('email')
        supplier.contact_no = request.POST.get('phone')
        password = request.POST.get('password')
        if password:
            supplier.password = make_password(password)
        supplier.save()
        messages.success(request, "Supplier updated successfully.")
        return redirect('view_suppliers')
    return render(request, 'admin1/edit_supplier.html', {'supplier': supplier})

@login_required
@user_passes_test(is_admin)
def delete_supplier(request, user_id):
    supplier = get_object_or_404(NewUser, id=user_id, user_type='supplier')
    supplier.delete()
    messages.success(request, "Supplier deleted successfully.")
    return redirect('view_suppliers')

@login_required
@user_passes_test(is_admin)
def view_logistic_partners(request):
    logistic_partners = NewUser.objects.filter(user_type='logistic_partner')
    return render(request, 'admin1/view_logistic_partners.html', {'logistic_partners': logistic_partners})

@login_required
@user_passes_test(is_admin)
def edit_logistic_partner(request, user_id):
    partner = get_object_or_404(NewUser, id=user_id, user_type='logistic_partner')
    if request.method == 'POST':
        partner.full_name = request.POST.get('full_name')
        partner.email = request.POST.get('email')
        partner.contact_no = request.POST.get('phone')
        password = request.POST.get('password')
        if password:
            partner.password = make_password(password)
        partner.save()
        messages.success(request, "Logistic Partner updated successfully.")
        return redirect('view_logistic_partners')
    return render(request, 'admin1/edit_logistic_partner.html', {'partner': partner})

@login_required
@user_passes_test(is_admin)
def delete_logistic_partner(request, user_id):
    partner = get_object_or_404(NewUser, id=user_id, user_type='logistic_partner')
    partner.delete()
    messages.success(request, "Logistic Partner deleted successfully.")
    return redirect('view_logistic_partners')

@login_required
@user_passes_test(is_admin)
def add_warehouse(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        location = request.POST.get('location')
        if name and location:
            Warehouse.objects.create(name=name, location=location)
            messages.success(request, 'Warehouse added successfully.')
            return redirect('warehouse_list')
        else:
            messages.error(request, 'Both fields are required.')
    return render(request, 'admin1/add_warehouse.html')

@login_required
@user_passes_test(is_admin)
def warehouse_list(request):
    warehouses = Warehouse.objects.all()
    return render(request, 'admin1/warehouse_list.html', {'warehouses': warehouses})

@login_required
@user_passes_test(is_admin)
def edit_warehouse(request, pk):
    warehouse = get_object_or_404(Warehouse, id=pk)
    if request.method == 'POST':
        warehouse.name = request.POST['name']
        warehouse.location = request.POST['location']
        warehouse.save()
        messages.success(request, 'Warehouse updated successfully.')
        return redirect('warehouse_list')
    return render(request, 'admin1/edit_warehouse.html', {'warehouse': warehouse})

@login_required
@user_passes_test(is_admin)
def delete_warehouse(request, pk):
    get_object_or_404(Warehouse, id=pk).delete()
    messages.success(request, 'Warehouse deleted successfully.')
    return redirect('warehouse_list')

@login_required
@user_passes_test(is_admin)
def product_list(request):
    products = Product.objects.all()
    return render(request, 'admin1/product_list.html', {'products': products})

@login_required
@user_passes_test(is_admin)
def add_product(request):
    suppliers = NewUser.objects.filter(user_type='supplier')
    warehouses = Warehouse.objects.all()
    if request.method == 'POST':
        name = request.POST['name']
        sku = request.POST['sku']
        quantity = request.POST['quantity']
        restock_threshold = request.POST['restock_threshold']
        warehouse_id = request.POST['warehouse']
        supplier_id = request.POST['supplier']
        Product.objects.create(
            name=name,
            sku=sku,
            quantity=quantity,
            restock_threshold=restock_threshold,
            warehouse_id=warehouse_id,
            supplier_id=supplier_id
        )
        messages.success(request, 'Product added successfully.')
        return redirect('product_list')
    return render(request, 'admin1/add_product.html', {'suppliers': suppliers, 'warehouses': warehouses})

@login_required
@user_passes_test(is_admin)
def edit_product(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    warehouses = Warehouse.objects.all()
    suppliers = NewUser.objects.filter(user_type='supplier')
    if request.method == 'POST':
        product.name = request.POST['name']
        product.sku = request.POST['sku']
        product.quantity = request.POST['quantity']
        product.restock_threshold = request.POST['restock_threshold']
        product.warehouse_id = request.POST['warehouse']
        product.supplier_id = request.POST['supplier']
        product.save()
        messages.success(request, 'Product updated successfully.')
        return redirect('product_list')
    return render(request, 'admin1/edit_product.html', {
        'product': product,
        'warehouses': warehouses,
        'suppliers': suppliers,
    })

@login_required
@user_passes_test(is_admin)
def delete_product(request, product_id):
    get_object_or_404(Product, id=product_id).delete()
    messages.success(request, 'Product deleted successfully.')
    return redirect('product_list')

@login_required
@user_passes_test(is_admin)
def create_shipment(request, order_id):
    try:
        order = Order.objects.get(order_id=order_id, order_status='processing')
    except Order.DoesNotExist:
        messages.error(request, f"No 'processing' order with ID {order_id} found.")
        return redirect('admin_order_list')

    logistics_partners = NewUser.objects.filter(user_type='logistic_partner')

    if request.method == 'POST':
        logistics_partner_id = request.POST.get('logistics_partner')
        estimated_delivery = request.POST.get('estimated_delivery')

        logistics_partner = get_object_or_404(NewUser, id=logistics_partner_id)
        tracking_number = ''.join(random.choices(string.ascii_uppercase + string.digits, k=10))

        warehouse_address = order.product.warehouse.location
        customer_address = order.delivery_address

        order.warehouse_address = warehouse_address
        order.delivery_address = customer_address

        # ✅ Geocode actual addresses
        warehouse_lat, warehouse_lng = geocode_address(warehouse_address)
        customer_lat, customer_lng = geocode_address(customer_address)

        order.warehouse_lat = warehouse_lat
        order.warehouse_lng = warehouse_lng
        order.customer_lat = customer_lat
        order.customer_lng = customer_lng

        # ✅ Start current location at warehouse
        order.current_lat = warehouse_lat
        order.current_lng = warehouse_lng
        order.order_status = 'shipped'
        order.save()

        # ✅ Send email to customer
        
        try:
            send_mail(
                subject="📦 Your Order Has Been Shipped!",
                message=f"""Dear {order.customer.full_name},

Your order (ID: {order.order_id}) for "{order.product.name}" has been shipped and is now on its way!

🗓 Estimated Delivery Date: {estimated_delivery}
🚚 Delivered by: {logistics_partner.full_name}
🏠 Delivery Address: {order.delivery_address}

You can track your shipment in real-time using your dashboard.

Thank you for shopping with us!

Regards,  
Supply Chain Management Team
""",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[order.customer.email],
                fail_silently=False,
            )
            print("✅ Shipment email sent to customer.")
        except Exception as e:
            print("❌ Failed to send shipment email:", e)
        

        Shipment.objects.create(
            order=order,
            logistics_partner=logistics_partner,
            tracking_number=tracking_number,
            shipment_status='in_transit',
            estimated_delivery=estimated_delivery,
            current_location=warehouse_address
        )

        messages.success(request, f"Shipment created for Order {order_id} with tracking {tracking_number}.")
        return redirect('admin_order_list')

    return render(request, 'admin1/create_shipment.html', {
        'order': order,
        'logistics_partners': logistics_partners
    })


@login_required
@user_passes_test(is_admin)
def mark_shipment_delivered(request, tracking_number):
    shipment = get_object_or_404(Shipment, tracking_number=tracking_number)
    shipment.shipment_status = 'delivered'
    shipment.save()
    shipment.order.order_status = 'delivered'
    shipment.order.save()
    messages.success(request, f"Shipment {tracking_number} marked as Delivered.")
    return redirect('admin_order_list')

@login_required
@user_passes_test(is_admin)
def mark_order_paid(request, order_id):
    order = get_object_or_404(Order, order_id=order_id)
    order.order_status = 'paid'
    order.save()
    messages.success(request, f"Order {order_id} marked as Paid.")
    return redirect('admin_order_list')

@login_required
@user_passes_test(is_admin)
def shipment_list(request):
    active_shipments = Shipment.objects.filter(shipment_status__in=['in_transit', 'out_for_delivery'])
    return render(request, 'admin1/shipment_list.html', {'active_shipments': active_shipments})


@login_required
@user_passes_test(is_admin)
def stock_chart(request):
    products = Product.objects.all()
    labels = [product.name for product in products]
    data = [product.quantity for product in products]
    return render(request, 'admin1/stock_chart.html', {'labels': labels, 'data': data})


@login_required
@user_passes_test(is_admin)
def track_shipment_admin(request, tracking_number):
    shipment = get_object_or_404(Shipment, tracking_number=tracking_number)
    order = shipment.order

    context = {
        'order_id': order.order_id,
        'customer_lat': order.customer_lat,
        'customer_lng': order.customer_lng,
        'warehouse_lat': order.warehouse_lat,
        'warehouse_lng': order.warehouse_lng,
        'current_lat': order.current_lat,
        'current_lng': order.current_lng,
        'is_delivered': order.is_delivered,
        'tracking_number': tracking_number
    }

    return render(request, 'admin1/track_location.html', context)

@login_required
@user_passes_test(is_admin)
def admin_order_list(request):
    orders = Order.objects.all().order_by('-order_id')  # Latest orders first
    order_shipment_map = {}

    for order in orders:
        # Get the first shipment for each order, if exists
        shipment = order.shipments.first()
        if shipment:
            order_shipment_map[order.order_id] = shipment

    return render(request, 'admin1/order_list.html', {
        'orders': orders,
        'order_shipment_map': order_shipment_map
    })


@login_required
@user_passes_test(is_admin)
def order_detail_admin(request, order_id):
    try:
        order = Order.objects.get(order_id=order_id)
    except Order.DoesNotExist:
        messages.error(request, f"No order with ID {order_id} found.")
        return redirect('admin_order_list')
    return render(request, 'admin1/order_detail.html', {'order': order})
# --------------------------------------- Supplier Views --------------------------------------------------

def add_supplier(request):
    if request.method == 'POST':
        full_name = request.POST.get('full_name')
        email = request.POST.get('email')
        contact_no = request.POST.get('phone')
        password = request.POST.get('password')
        username = email if email else contact_no

        if NewUser.objects.filter(email=email).exists():
            messages.error(request, "Email already exists.")
            return render(request, 'supplier/add_supplier.html')
        if NewUser.objects.filter(contact_no=contact_no).exists():
            messages.error(request, "Phone number already exists.")
            return render(request, 'supplier/add_supplier.html')

        NewUser.objects.create(
            username=username,
            full_name=full_name,
            email=email,
            contact_no=contact_no,
            password=make_password(password),
            user_type='supplier',
        )
        messages.success(request, "Supplier added successfully. Please login.")
        return redirect('add_supplier')
    return render(request, 'supplier/add_supplier.html')

@login_required
@user_passes_test(is_supplier)
def supplier_dashboard(request):
    products = Product.objects.filter(supplier=request.user)
    movements = StockMovement.objects.filter(product__supplier=request.user)
    context = {
        'total_movements': movements.count(),
        'stock_in_movements': movements.filter(movement_type='in').count(),
        'stock_out_movements': movements.filter(movement_type='out').count(),
        'low_stock_products': products.filter(quantity__lt=F('restock_threshold')).count(),
        'recent_movements': movements.order_by('-created_at')[:5],
    }
    return render(request, 'supplier/dashboard.html', context)

@login_required
@user_passes_test(is_supplier)
def stock_movement_list(request):
    movements = StockMovement.objects.filter(product__supplier=request.user).order_by('-created_at')
    movement_type = request.GET.get('type')
    if movement_type in ['in', 'out', 'adjust']:
        movements = movements.filter(movement_type=movement_type)
    context = {
        'movements': movements,
        'total_movements': StockMovement.objects.filter(product__supplier=request.user).count(),
        'stock_in_movements': StockMovement.objects.filter(product__supplier=request.user, movement_type='in').count(),
        'stock_out_movements': StockMovement.objects.filter(product__supplier=request.user, movement_type='out').count(),
        'adjust_movements': StockMovement.objects.filter(product__supplier=request.user, movement_type='adjust').count(),
    }
    return render(request, 'supplier/stock_movement_list.html', context)

from django.core.mail import send_mail
from django.conf import settings

@login_required
@user_passes_test(is_supplier)
def add_stock_movement(request):
    products = Product.objects.filter(supplier=request.user)

    if request.method == 'POST':
        product_id = request.POST.get('product')
        movement_type = request.POST.get('movement_type')
        quantity = request.POST.get('quantity')
        reason = request.POST.get('reason', '')

        if not all([product_id, movement_type, quantity]):
            messages.error(request, "All required fields must be filled.")
            return render(request, 'supplier/add_stock_movement.html', {'products': products})

        try:
            quantity = int(quantity)
            if quantity < 0:
                raise ValueError("Quantity cannot be negative.")
        except ValueError:
            messages.error(request, "Invalid quantity. Please enter a valid number.")
            return render(request, 'supplier/add_stock_movement.html', {'products': products})

        product = get_object_or_404(Product, id=product_id, supplier=request.user)

        if movement_type not in ['in', 'out', 'adjust']:
            messages.error(request, "Invalid movement type.")
            return render(request, 'supplier/add_stock_movement.html', {'products': products})

        # ✅ Update stock
        if movement_type == 'in':
            product.quantity += quantity
        elif movement_type == 'out':
            if product.quantity < quantity:
                messages.error(request, "Insufficient stock for this operation.")
                return render(request, 'supplier/add_stock_movement.html', {'products': products})
            product.quantity -= quantity
        elif movement_type == 'adjust':
            product.quantity = quantity

        product.save()

        # ✅ DEBUG PRINTS
        print("🚨 Checking threshold...")
        print(f"Product: {product.name} | Quantity: {product.quantity} | Threshold: {product.restock_threshold}")

        # ✅ STEP 1: Send email alert if quantity drops below restock threshold
        
        if product.quantity < product.restock_threshold:
            try:
                print("📧 Attempting to send email to:", request.user.email)

                send_mail(
                    subject="⚠️ Low Stock Alert",
                    message=f"""Hello {request.user.full_name},

The stock for your product "{product.name}" has dropped below the restock threshold.

📦 Current Quantity: {product.quantity}
📉 Threshold: {product.restock_threshold}

Please restock it soon to avoid order delays.

Regards,
Supply Chain Management System
""",
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[request.user.email],
                    fail_silently=False,
                )
                print("✅ Email sent.")
            except Exception as e:
                print("❌ Email sending error:", e)
        

        # Save stock movement
        StockMovement.objects.create(
            product=product,
            movement_type=movement_type,
            quantity=quantity,
            reason=reason
        )

        messages.success(request, "Stock movement added successfully.")
        return redirect('stock_movement_list')

    return render(request, 'supplier/add_stock_movement.html', {'products': products})


@login_required
@user_passes_test(is_supplier)
def supplier_order_list(request):
    orders = Order.objects.filter(product__supplier=request.user, order_status='pending')
    return render(request, 'supplier/order_list.html', {'orders': orders})

@login_required
@user_passes_test(is_supplier)
def low_stock_products_supplier(request):
    low_stock = Product.objects.filter(supplier=request.user, quantity__lt=F('restock_threshold'))
    return render(request, 'supplier/low_stock_products.html', {'products': low_stock})


@login_required
@user_passes_test(is_supplier)
def confirm_order(request, order_id):
    order = get_object_or_404(Order, order_id=order_id, order_status='pending')
    order.order_status = 'processing'
    order.save()
    messages.success(request, f"Order {order_id} confirmed.")
    return redirect('supplier_order_list')

# --- ===================================Logistic Partner Views =========================================---

def add_logistic_partner(request):
    if request.method == 'POST':
        full_name = request.POST.get('full_name')
        email = request.POST.get('email')
        contact_no = request.POST.get('phone')
        password = request.POST.get('password')
        username = email if email else contact_no

        if NewUser.objects.filter(email=email).exists():
            messages.error(request, "Email already exists.")
            return render(request, 'logistics/add_logistic_partner.html')
        if NewUser.objects.filter(contact_no=contact_no).exists():
            messages.error(request, "Phone number already exists.")
            return render(request, 'logistics/add_logistic_partner.html')

        NewUser.objects.create(
            username=username,
            full_name=full_name,
            email=email,
            contact_no=contact_no,
            password=make_password(password),
            user_type='logistic_partner',
        )
        messages.success(request, "Logistic partner added successfully. Please login.")
        return redirect('add_logistic_partner')
    return render(request, 'logistics/add_logistic_partner.html')

@login_required
@user_passes_test(is_logistic_partner)
def logistics_dashboard(request):
    shipments = Shipment.objects.filter(logistics_partner=request.user).select_related('order')
    in_transit = shipments.filter(shipment_status='in_transit').order_by('-estimated_delivery')[:5]
    delivered = shipments.filter(shipment_status='delivered').order_by('-estimated_delivery')[:5]
    context = {
        'total_shipments': shipments.count(),
        'in_transit_shipments': shipments.filter(shipment_status='in_transit').count(),
        'delivered_shipments': shipments.filter(shipment_status='delivered').count(),
        'recent_shipments': shipments.order_by('-estimated_delivery')[:5],
    }
    return render(request, 'logistics/dashboard.html', context)


@login_required
@user_passes_test(is_logistic_partner)
def shipment_list_partner(request):
    status = request.GET.get('status')  # get status from query string
    shipments = Shipment.objects.filter(logistics_partner=request.user)

    if status in ['in_transit', 'delivered', 'delayed']:
        shipments = shipments.filter(shipment_status=status)

    return render(request, 'logistics/shipment_list.html', {'shipments': shipments})


@login_required
@user_passes_test(is_logistic_partner)
def update_shipment(request, shipment_id):
    try:
        shipment = Shipment.objects.get(tracking_number=shipment_id, logistics_partner=request.user)
    except Shipment.DoesNotExist:
        messages.error(request, f"No shipment with tracking number {shipment_id} assigned to you.")
        return redirect('shipment_list_partner')
    if request.method == 'POST':
        shipment_status = request.POST.get('shipment_status')
        current_location = request.POST.get('current_location')
        shipment.shipment_status = shipment_status
        shipment.current_location = current_location
        if shipment_status == 'delivered':
            shipment.order.order_status = 'delivered'
            shipment.order.save()
        shipment.save()
        messages.success(request, f"Shipment {shipment_id} updated successfully.")
        return redirect('shipment_list_partner')
    return render(request, 'logistics/update_shipment.html', {'shipment': shipment})



@login_required
@user_passes_test(is_logistic_partner)
def track_location_view(request, shipment_id):
    shipment = get_object_or_404(Shipment, id=shipment_id)
    order = shipment.order
    return render(request, 'track_location.html', {
        'order_id': order.order_id,
        'customer_lat': order.customer_lat,
        'customer_lng': order.customer_lng,
        'warehouse_lat': order.warehouse_lat,
        'warehouse_lng': order.warehouse_lng,
        'current_lat': order.current_lat,
        'current_lng': order.current_lng,
        'is_delivered': order.is_delivered
    })


# --================================================- Customer Views ---=========================

def add_customer(request):
    if request.method == 'POST':
        full_name = request.POST.get('full_name')
        email = request.POST.get('email')
        contact_no = request.POST.get('phone')
        password = request.POST.get('password')
        username = email if email else contact_no

        if NewUser.objects.filter(email=email).exists():
            messages.error(request, "Email already exists.")
            return render(request, 'register.html')
        if NewUser.objects.filter(contact_no=contact_no).exists():
            messages.error(request, "Phone number already exists.")
            return render(request, 'register.html')

        NewUser.objects.create(
            username=username,
            full_name=full_name,
            email=email,
            contact_no=contact_no,
            password=make_password(password),
            user_type='customer',
        )

        if email:
            try:
                send_mail(
                    subject="Registration Successful",
                    message=f"Dear {full_name},\n\nYour registration was successful. You can now log in to the Supply Chain Management System.",
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[email],
                    fail_silently=False,
                )
            except Exception as e:
                messages.warning(request, f"User registered, but failed to send email: {e}")

        messages.success(request, "User added successfully. Please login.")
        return redirect('user_login')
    return render(request, 'register.html')


def update_location(request):
    if request.method == 'POST':
        order_id = request.POST.get('order_id')
        lat = request.POST.get('latitude')
        lon = request.POST.get('longitude')
        order = Order.objects.get(id=order_id)
        OrderLocation.objects.create(order=order, latitude=lat, longitude=lon)
        return JsonResponse({'status': 'Location updated'})

def get_order_location(request, order_id):
    from django.shortcuts import get_object_or_404
    from .models import Order

    try:
        loc = OrderLocation.objects.filter(order_id=order_id).last()
        if loc:
            return JsonResponse({
                'latitude': loc.latitude,
                'longitude': loc.longitude,
                'timestamp': loc.timestamp
            })
    except:
        pass

    order = get_object_or_404(Order, order_id=order_id)
    return JsonResponse({
        'latitude': order.current_lat,
        'longitude': order.current_lng,
        'timestamp': None
    })


def track_order_view(request, order_id):
    return render(request, 'track_order.html', {'order_id': order_id})

from django.core.mail import send_mail
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from .models import Product, Order, StockMovement

@login_required
@user_passes_test(lambda u: u.user_type == 'customer')
def place_order(request):
    products = Product.objects.all()

    if request.method == 'POST':
        product_id = request.POST.get('product')
        quantity = request.POST.get('quantity')
        delivery_address = request.POST.get('delivery_address', '').strip()

        if not delivery_address:
            messages.error(request, "Delivery address is required.")
            return render(request, 'place_order.html', {'products': products})

        try:
            quantity = int(quantity)
            if quantity <= 0:
                raise ValueError("Quantity must be positive.")
        except ValueError:
            messages.error(request, "Invalid quantity.")
            return render(request, 'place_order.html', {'products': products})

        product = get_object_or_404(Product, id=product_id)

        if product.quantity < quantity:
            messages.error(request, f"Insufficient stock for {product.name}.")
            return render(request, 'place_order.html', {'products': products})

        total_amount = quantity * 100

        # Simulated coordinates (could be replaced with real geolocation)
        lat = 12.9716
        lng = 77.5946

        order = Order.objects.create(
            customer=request.user,
            product=product,
            quantity=quantity,
            total_amount=total_amount,
            order_status='pending',
            delivery_address=delivery_address,
            warehouse_address=product.warehouse.location,
            customer_lat=lat,
            customer_lng=lng,
            warehouse_lat=lat,
            warehouse_lng=lng,
            current_lat=lat,
            current_lng=lng
        )

        # ✅ Send email to customer
        send_mail(
            subject="Order Confirmation - Supply Chain Management",
            message=f"""Dear {request.user.full_name},

Thank you for placing your order with us!

🧾 Order ID: {order.order_id}
📦 Product: {product.name}
🔢 Quantity: {quantity}
💰 Total Amount: ₹{total_amount}
🏠 Delivery Address: {delivery_address}

You will receive another email when your order is shipped.

Best regards,
Supply Chain Management Team
""",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[request.user.email],
            fail_silently=True,
        )

        # ✅ Send email to supplier
        if product.supplier and product.supplier.email:
            send_mail(
                subject="New Order Received for Your Product",
                message=f"""Hello {product.supplier.full_name},

A new order has been placed for your product.

🧾 Order ID: {order.order_id}
📦 Product: {product.name}
🔢 Quantity: {quantity}
👤 Customer: {request.user.full_name}
📍 Delivery Address: {delivery_address}

Please log in to your supplier dashboard to confirm the order.

Regards,
Supply Chain Management System
""",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[product.supplier.email],
                fail_silently=True,
            )

        # ✅ Update product quantity
        product.quantity -= quantity
        product.save()

        # ✅ STEP: Low stock alert email to supplier
        if product.quantity < product.restock_threshold:
            try:
                send_mail(
                    subject="⚠️ Low Stock Alert",
                    message=f"""Hello {product.supplier.full_name},

The stock for your product "{product.name}" has dropped below the restock threshold due to a recent order.

📦 Current Quantity: {product.quantity}
📉 Threshold: {product.restock_threshold}

Please restock it soon to avoid delays.

Regards,  
Supply Chain Management System
""",
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[product.supplier.email],
                    fail_silently=False,
                )
                print("✅ Low stock email sent to:", product.supplier.email)
            except Exception as e:
                print("❌ Email error:", e)

        # ✅ Save stock movement
        StockMovement.objects.create(
            product=product,
            movement_type='out',
            quantity=quantity,
            reason=f"Order {order.order_id}"
        )

        messages.success(request, f"Order {order.order_id} placed successfully.")
        return redirect('order_list')

    return render(request, 'place_order.html', {'products': products})




@login_required
@user_passes_test(is_customer)
def order_list(request):
    orders = Order.objects.filter(customer=request.user).order_by('-order_id')
    valid_statuses = ['shipped', 'delivered', 'paid']  # pass this to template
    
    context = {
        'orders': orders,
        'has_orders': orders.exists(),
        'valid_statuses': valid_statuses,
    }
    return render(request, 'order_list.html', context)


@login_required
@user_passes_test(is_customer)
def track_shipment(request, tracking_number):
    try:
        shipment = Shipment.objects.get(tracking_number=tracking_number, order__customer=request.user)
    except Shipment.DoesNotExist:
        messages.error(request, f"No shipment with tracking number {tracking_number} found.")
        return redirect('order_list')
    return render(request, 'track_shipment.html', {'shipment': shipment})


@login_required
@user_passes_test(is_customer)
def process_payment(request, order_id):
    try:
        order = Order.objects.get(order_id=order_id, customer=request.user, order_status__iexact='delivered')
    except Order.DoesNotExist:
        messages.error(request, f"Order {order_id} is not available for payment.")
        return redirect('order_list')

    if request.method == 'POST':
        payment_method = request.POST.get('payment_method')
        card_number = request.POST.get('card_number')
        bank_account = request.POST.get('bank_account')
        upi_id = request.POST.get('upi_id')
        account_holder = request.POST.get('account_holder')
        ifsc_code = request.POST.get('ifsc_code')

        # ✅ UPI validation
        if payment_method == 'upi':
            if not upi_id or '@' not in upi_id:
                messages.error(request, "Invalid UPI ID")
                return redirect('process_payment', order_id=order_id)

        # Create transaction
        PaymentTransaction.objects.create(
            order=order,
            payment_method=payment_method,
            payment_status='paid',
            payment_date=timezone.now(),
            amount=order.total_amount,
            card_number=card_number if payment_method == 'credit_card' else None,
            bank_account=bank_account if payment_method == 'bank_transfer' else None,
            ifsc_code=ifsc_code if payment_method == 'bank_transfer' else None,
            account_holder=account_holder if payment_method == 'bank_transfer' else None,
            upi_id=upi_id if payment_method == 'upi' else None
        )

        # ✅ Mark order as paid
        order.order_status = 'paid'
        order.save()

        send_mail(
    subject="Payment Confirmation",
    message=f"Dear {order.customer.full_name},\n\nYour payment for Order #{order.order_id} has been successfully processed.\nThank you for shopping with us.",
    from_email=settings.DEFAULT_FROM_EMAIL,
    recipient_list=[order.customer.email],
    fail_silently=False,
)

        messages.success(request, f"Payment for Order {order_id} processed successfully.")
        return redirect('order_list')

    return render(request, 'payments/process_payment.html', {'order': order})


from datetime import datetime

def order_tracking(request, order_id):
    order = get_object_or_404(Order, order_id=order_id)
    shipment = order.shipments.first()

    if not shipment:
        return JsonResponse({'error': 'No shipment found for this order'}, status=404)

    now = timezone.now()
    start_time = order.order_date
    end_time = shipment.estimated_delivery

    total_seconds = (end_time - start_time).total_seconds()
    elapsed_seconds = (now - start_time).total_seconds()

    # Clamp progress between 0 and 1
    progress = min(max(elapsed_seconds / total_seconds, 0), 1)

    # Calculate interpolated position
    lat1, lng1 = order.warehouse_lat, order.warehouse_lng
    lat2, lng2 = order.customer_lat, order.customer_lng

    new_lat = lat1 + (lat2 - lat1) * progress
    new_lng = lng1 + (lng2 - lng1) * progress

    # Mark as delivered if progress is 100%
    if progress >= 1.0:
        order.current_lat = lat2
        order.current_lng = lng2
        order.order_status = "delivered"
        order.is_delivered = True
    else:
        order.current_lat = new_lat
        order.current_lng = new_lng

    order.save()

    return JsonResponse({
        'current_lat': order.current_lat,
        'current_lng': order.current_lng,
        'is_delivered': order.is_delivered
    })


def tracking_map(request, order_id):
    order = Order.objects.get(order_id=order_id)
    
    context = {
        'order_id': order.order_id,
        'customer_lat': order.customer_lat,
        'customer_lng': order.customer_lng,
        'warehouse_lat': order.warehouse_lat,
        'warehouse_lng': order.warehouse_lng,
        'current_lat': order.current_lat,
        'current_lng': order.current_lng,
        'is_delivered': order.is_delivered
    }

    return render(request, 'track_location.html', context)


