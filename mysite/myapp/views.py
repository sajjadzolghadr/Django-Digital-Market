from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Sum , Q,Avg
from django.shortcuts import render,get_object_or_404,redirect
from .forms import ProductForm, RegisterForm, ReviewForm, ProfileForm , CategoryForm , CouponForm
from .models import Product, OrderDetail, Purchase, Order, Customer, Wishlist, Review, Notification, Coupon
from django.http import FileResponse
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from collections import defaultdict
from django.utils import timezone
from datetime import timedelta
from django.core.paginator import Paginator
from django.db import transaction
from django.utils.http import url_has_allowed_host_and_scheme
# Create your views here.
def index(request):
    query = request.GET.get('q', '')
    sort = request.GET.get('sort', '')
    min_price = request.GET.get('min_price', '')
    max_price = request.GET.get('max_price', '')
    products = Product.objects.select_related('seller').all()
    if request.user.is_authenticated and request.user.groups.filter(name='seller').exists():
        products = products.filter(seller=request.user)

    if min_price:
        products = products.filter(price__gte=min_price)

    if max_price:
        products = products.filter(price__lte=max_price)

    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query)
        )
    if sort == 'newest':
        products = products.order_by('-created_at')
    elif sort == 'oldest':
        products = products.order_by('created_at')
    elif sort == 'cheap':
        products = products.order_by('price')
    elif sort == 'expensive':
        products = products.order_by('-price')
    orders = Order.objects.select_related('customer').all()
    customers = Customer.objects.select_related('user').all()
    seller_products = products
    seller_orders = orders
    if request.user.is_authenticated and request.user.groups.filter(name='seller').exists():
        seller_products = Product.objects.filter(seller=request.user)
        seller_orders = Order.objects.filter(details__product__seller=request.user).distinct()

    if request.user.is_authenticated:
        total_sales = OrderDetail.objects.filter(
            product__seller=request.user,
            has_paid=True
        ).aggregate(total=Sum('amount'))['total'] or 0
    else:
        total_sales = 0
    latest_product = Product.objects.order_by('-id').first()
    latest_order = Order.objects.order_by('-id').first()
    latest_user = User.objects.order_by('-id').first()
    if request.user.is_authenticated and request.user.groups.filter(name='seller').exists():
        for product in products:
            product.sold_quantity = OrderDetail.objects.filter(
                product=product,
                has_paid=True
            ).aggregate(
                total=Sum('quantity')
            )['total'] or 0

            product.sold_revenue = OrderDetail.objects.filter(
                product=product,
                has_paid=True
            ).aggregate(
                total=Sum('amount')
            )['total'] or 0
    if request.user.is_authenticated:
        for product in products:
            product.cart_purchase = Purchase.objects.filter(
                user=request.user,
                product=product
            ).first()
    else:
        for product in products:
            product.cart_purchase = None
    for product in products:
        product.discounted_price = product.price * (100 - product.discount) / 100
    return render(request, 'myapp/index.html', {'products': products,'orders': orders,'total_sales': total_sales,'latest_product': latest_product, 'latest_order': latest_order, 'latest_user': latest_user,'customers': customers,'seller_products': seller_products,'seller_orders': seller_orders,'query': query,'sort': sort,'min_price': min_price,'max_price': max_price})

@login_required
def detail(request, id):
    product = get_object_or_404(Product, id=id)
    purchase = Purchase.objects.filter(user=request.user,product=product).first()
    product.discounted_price = (product.price * (100 - product.discount) / 100)
    reviews = Review.objects.filter(product=product).select_related('customer__user')
    average_rating = reviews.aggregate(avg=Avg('rating'))['avg']
    review_count = reviews.count()
    can_review = False
    if hasattr(request.user, 'customer'):
        can_review = OrderDetail.objects.filter(
            order__customer=request.user.customer,
            product=product,
            has_paid=True
        ).exists()

    return render(request, 'myapp/detail.html', {
        'product': product,
        'reviews': reviews,
        'can_review': can_review,
        'average_rating': average_rating,
        'review_count': review_count,
        'purchase': purchase,
    })


def create_product(request):
    if not request.user.groups.filter(name='seller').exists():
        return redirect('invalid')
    if request.method == 'POST':
        form = ProductForm(request.POST or None, request.FILES or None)
        if form.is_valid():
            new_product=form.save(commit=False)
            new_product.seller = request.user
            new_product.save()
            return redirect('index')
    else:
        form = ProductForm()

    return render(request, 'myapp/create_product.html', {'form': form})


@login_required
def orders_list(request):
    orders = Order.objects.filter(
        customer__user=request.user
    ).prefetch_related('details').order_by('-created_at')

    for order in orders:
        details = order.details.all()

        order.item_count = sum(
            detail.quantity
            for detail in details
        )

        order.total = sum(
            detail.amount
            for detail in details
        )

        order.final_total = max(
            0,
            order.total - order.discount_amount
        )
        order.product_discounts = [
            detail for detail in details
            if detail.product_discount > 0
        ]

    return render(request, 'myapp/order_list.html', {
        'orders': orders
    })

@login_required
def order_detail(request, id):
    order = get_object_or_404(
        Order,
        id=id,
        customer__user=request.user
    )

    details = OrderDetail.objects.filter(order=order)
    total = sum(detail.amount for detail in details)

    final_total = max(0, total - order.discount_amount)

    return render(request, 'myapp/order_detail.html', {
        'order': order,
        'details': details,
        'total': total,
        'final_total': final_total,
    })


def edit_product(request,id):
    product =Product.objects.get(id=id)
    if product.seller != request.user:
        return redirect('invalid')
    if request.method == 'POST':
        form = ProductForm(request.POST or None, request.FILES or None,instance=product)
        if form.is_valid():
            form.save()
            return redirect('index')
    else:
        form = ProductForm(instance=product)

    return render(request, 'myapp/edit_product.html', {'form': form, 'product': product})

@login_required
def delete_product(request, id):
    product = get_object_or_404(Product, id=id)

    if product.seller != request.user:
        return redirect('invalid')

    if request.method == 'POST':

        OrderDetail.objects.filter(
            product=product,
            has_paid=False
        ).delete()

        product.delete()

        messages.success(request, 'Product deleted successfully.')
        return redirect('index')

    return render(
        request,
        'myapp/delete_product.html',
        {'product': product}
    )

def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect('login')
    else:
        form = RegisterForm()

    return render(request, 'myapp/register.html', {'form': form})


def invalid(request):
    return render(request, 'myapp/invalid.html')

@login_required
def add_to_cart(request, id):
    product = get_object_or_404(Product, id=id)

    if request.method != 'POST':
        return redirect('index')

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (ValueError, TypeError):
        messages.error(request, 'Please enter a valid quantity.')
        return redirect('index')

    if quantity < 1:
        messages.error(request, 'Quantity must be at least 1.')
        return redirect('index')

    if product.stock <= 0:
        messages.error(request, 'Sorry, this product is currently out of stock.')
        return redirect('index')

    purchase = Purchase.objects.filter(
        user=request.user,
        product=product
    ).first()

    current_quantity = purchase.quantity if purchase else 0
    new_quantity = current_quantity + quantity

    if new_quantity > product.stock:
        messages.error(
            request,
            f'Only {product.stock} units are available. You already have {current_quantity} in your cart.'
        )
        return redirect('index')

    if purchase:
        purchase.quantity = new_quantity
        purchase.save()
    else:
        Purchase.objects.create(
            user=request.user,
            product=product,
            quantity=quantity
        )

    messages.success(request, 'Product added to your cart successfully.')
    return redirect('index')
@login_required
def my_purchases(request):
    purchases = Purchase.objects.filter(
        user=request.user
    ).select_related('product')

    for purchase in purchases:
        product = purchase.product

        purchase.original_subtotal = product.price * purchase.quantity

        purchase.discounted_price = (
            product.price * (100 - product.discount) / 100
        )

        purchase.subtotal = (
            purchase.discounted_price * purchase.quantity
        )

    total = sum(
        purchase.subtotal
        for purchase in purchases
    )

    return render(request, 'myapp/my_purchases.html', {
        'purchases': purchases,
        'total': total
    })


@login_required
def submit_order(request):
    if request.method == 'POST':
        purchases = Purchase.objects.filter(
            user=request.user
        ).select_related('product')

        customer = get_object_or_404(Customer, user=request.user)

        if not purchases.exists():
            return redirect('my_purchases')

        # Check stock availability
        for purchase in purchases:
            if purchase.quantity > purchase.product.stock:
                messages.error(
                    request,
                    f'Not enough stock for "{purchase.product.name}". '
                    f'Available: {purchase.product.stock}, '
                    f'Requested: {purchase.quantity}.'
                )
                return redirect('my_purchases')

        # Calculate cart total after product discounts
        subtotal = sum(
            purchase.product.price
            * (100 - purchase.product.discount) / 100
            * purchase.quantity
            for purchase in purchases
        )

        # Validate coupon
        coupon = None
        discount_amount = 0
        coupon_code = request.POST.get('coupon_code', '').strip().upper()

        if coupon_code:
            coupon = Coupon.objects.filter(code__iexact=coupon_code).first()
            if not coupon or not coupon.is_valid():
                messages.error(request, 'Invalid or expired coupon code.')
                return redirect('my_purchases')

            # Check whether this user has already used this coupon
            if Order.objects.filter(
                    customer=customer,
                    coupon=coupon
            ).exists():
                messages.error(
                    request,
                    'You have already used this coupon.'
                )
                return redirect('my_purchases')

            discount_amount = subtotal * coupon.discount / 100

        # Create order
        order = Order.objects.create(
            customer=customer,
            coupon=coupon,
            discount_amount=discount_amount
        )

        for purchase in purchases:
            product = purchase.product

            original_amount = product.price * purchase.quantity

            OrderDetail.objects.create(
                order=order,
                product=product,
                quantity=purchase.quantity,
                original_amount=original_amount,
                product_discount=product.discount,
                amount=(
                               product.price
                               * (100 - product.discount) / 100
                       ) * purchase.quantity,
                has_paid=False
            )

        Notification.objects.create(
            user=request.user,
            message=f"Order #{order.id} was created successfully."
        )

        purchases.delete()

        messages.success(
            request,
            f'Order created successfully. Coupon discount: ${discount_amount:.2f}'
        )

        return redirect('orders_list')

    return redirect('my_purchases')



@login_required
def delete_order(request, id):
    order = get_object_or_404(
        Order,
        id=id,
        customer__user=request.user
    )

    if request.method == 'POST':
        if order.details.filter(has_paid=True).exists():
            messages.error(
                request,
                'Paid orders cannot be deleted.'
            )
            return redirect('orders_list')

        order.delete()

        messages.success(
            request,
            'Order deleted successfully.'
        )

        return redirect('orders_list')

    return redirect('orders_list')

@login_required
def pay_order(request, id):
    if request.method != 'POST':
        return redirect('order_detail', id=id)

    try:
        with transaction.atomic():
            order = get_object_or_404(
                Order.objects.select_for_update(),
                id=id,
                customer__user=request.user
            )

            details = list(
                OrderDetail.objects.filter(
                    order=order,
                    has_paid=False
                ).select_for_update().order_by('product_id')
            )

            if not details:
                return redirect('order_detail', id=order.id)

            # Check stock availability before processing payment
            for detail in details:
                product = Product.objects.select_for_update().get(
                    id=detail.product_id
                )

                if product.stock < detail.quantity:
                    raise ValueError(
                        f'Not enough stock for "{product.name}". '
                        f'Available: {product.stock}, '
                        f'Requested: {detail.quantity}.'
                    )

                product.stock -= detail.quantity
                product.save(update_fields=['stock'])

                if product.stock <= 3:
                    Notification.objects.create(
                        user=product.seller,
                        message=(
                            f'Low stock alert: "{product.name}" '
                            f'has only {product.stock} units left.'
                        )
                    )

                detail.has_paid = True
                detail.save(update_fields=['has_paid'])

            total = sum(detail.amount for detail in details)

            Notification.objects.create(
                user=request.user,
                message=f"Order #{order.id} was paid successfully. Total: ${total:.2f}"
            )

            seller_products = defaultdict(list)

            for detail in details:
                seller_products[detail.product.seller].append(
                    detail.product.name
                )

            for seller, products in seller_products.items():
                Notification.objects.create(
                    user=seller,
                    message=f"Order #{order.id} contains {len(products)} of your products."
                )

    except ValueError as error:
        messages.error(request, str(error))

    return redirect('order_detail', id=id)

@login_required
def download_product(request, id):
    detail = get_object_or_404(
        OrderDetail,
        id=id,
        order__customer__user=request.user,
        has_paid=True
    )

    product = detail.product

    if not product.file:
        return redirect('invalid')

    return FileResponse(
        product.file.open('rb'),
        as_attachment=True,
        filename=product.file.name.split('/')[-1]
    )

@login_required
def my_downloads(request):
    if request.user.groups.filter(name='seller').exists():
        return redirect('invalid')
    downloads = OrderDetail.objects.filter(
        order__customer__user=request.user,
        has_paid=True
    ).select_related('product', 'order')

    return render(request, 'myapp/my_downloads.html', { 'downloads': downloads})


@login_required
def sales_history(request):
    if not request.user.groups.filter(name='seller').exists():
        return redirect('invalid')

    period = request.GET.get('period', 'all')
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')
    search = request.GET.get('search', '')

    orders = Order.objects.filter(
        details__product__seller=request.user,
        details__has_paid=True
    ).distinct()

    if search:
        orders = orders.filter(
            Q(details__product__name__icontains=search) |
            Q(customer__user__username__icontains=search)
        ).distinct()

    now = timezone.now()

    if period == 'today':
        orders = orders.filter(
            created_at__date=timezone.localdate()
        )

    elif period == 'week':
        orders = orders.filter(
            created_at__gte=now - timedelta(days=7)
        )

    elif period == 'month':
        orders = orders.filter(
            created_at__gte=now - timedelta(days=30)
        )

    if start_date:
        orders = orders.filter(
            created_at__date__gte=start_date
        )

    if end_date:
        orders = orders.filter(
            created_at__date__lte=end_date
        )

    orders = orders.prefetch_related(
        'details__product'
    ).order_by('-created_at')

    paginator = Paginator(orders, 10)

    page_number = request.GET.get('page')

    orders = paginator.get_page(page_number)

    for order in orders:
        order.seller_total = sum(
            detail.amount
            for detail in order.details.all()
            if detail.product.seller == request.user
            and detail.has_paid
        )

    return render(request, 'myapp/sales_history.html', {
        'orders': orders,'period': period , 'start_date': start_date,
'end_date': end_date,'search': search,
    })

@login_required
def add_to_wishlist(request, id):
    product = get_object_or_404(Product, id=id)
    customer = get_object_or_404(Customer, user=request.user)

    Wishlist.objects.get_or_create(
        customer=customer,
        product=product
    )

    return redirect('index')

@login_required
def my_wishlist(request):
    if request.user.groups.filter(name='seller').exists():
        return redirect('invalid')
    customer = get_object_or_404(
        Customer,
        user=request.user
    )

    wishlist = Wishlist.objects.filter(
        customer=customer
    ).select_related('product')

    return render(request, 'myapp/wishlist.html', {
        'wishlist': wishlist
    })


@login_required
def remove_from_wishlist(request, id):
    customer = get_object_or_404(Customer, user=request.user)

    wishlist = get_object_or_404(
        Wishlist,
        id=id,
        customer=customer
    )

    wishlist.delete()

    return redirect('my_wishlist')

@login_required
def add_review(request, id):
    product = get_object_or_404(Product, id=id)
    customer = get_object_or_404(Customer, user=request.user)

    purchased = OrderDetail.objects.filter(
        order__customer=customer,
        product=product,
        has_paid=True
    ).exists()

    already_reviewed = Review.objects.filter(
        customer=customer,
        product=product
    ).exists()

    if not purchased:
        return redirect('invalid')

    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if already_reviewed:
            messages.warning(request, 'You have already reviewed this product.')
            return redirect('detail', id=product.id)

        if form.is_valid():
            review = form.save(commit=False)
            review.customer = customer
            review.product = product
            review.save()
            messages.success(request, 'Your review was submitted successfully.')
            return redirect('detail', id=product.id)

    else:
        form = ReviewForm()

    return render(request, 'myapp/add_review.html', {
        'form': form,
        'product': product,
    })

@login_required
def profile(request):
    if request.user.groups.filter(name='seller').exists():
        role = 'Seller'
    else:
        role = 'Customer'

    if request.method == 'POST':
        form = ProfileForm(request.POST, instance=request.user)

        if form.is_valid():
            form.save()
            return redirect('profile')
    else:
        form = ProfileForm(instance=request.user)

    return render(request, 'myapp/profile.html', {
        'form': form,
        'role': role
    })

@login_required
def change_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)

        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Password changed successfully.')
            return redirect('profile')
    else:
        form = PasswordChangeForm(request.user)

    return render(request, 'myapp/change_password.html', {
        'form': form
    })

@login_required
def notifications(request):
    notifications = Notification.objects.filter(
        user=request.user
    ).order_by('-created_at')

    return render(request, 'myapp/notifications.html', {
        'notifications': notifications
    })

@login_required
def mark_notification_read(request, id):
    notification = get_object_or_404(
        Notification,
        id=id,
        user=request.user
    )

    notification.is_read = True
    notification.save()

    return redirect('notifications')

def cart_redirect(request):
    next_url = request.POST.get('next')

    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()}
    ):
        return redirect(next_url)

    return redirect('my_purchases')

@login_required
def increase_quantity(request, id):
    purchase = get_object_or_404(
        Purchase,
        id=id,
        user=request.user
    )

    if purchase.quantity < purchase.product.stock:
        purchase.quantity += 1
        purchase.save()
    else:
        messages.error(
            request,
            f'Only {purchase.product.stock} units are available in stock.'
        )

    return cart_redirect(request)


@login_required
def decrease_quantity(request, id):
    purchase = get_object_or_404(
        Purchase,
        id=id,
        user=request.user
    )

    if purchase.quantity > 1:
        purchase.quantity -= 1
        purchase.save()
    else:
        purchase.delete()

    return cart_redirect(request)

@login_required
def remove_from_cart(request, id):
    purchase = get_object_or_404(
        Purchase,
        id=id,
        user=request.user
    )

    purchase.delete()

    return redirect('my_purchases')

@login_required
def edit_review(request, id):
    customer = get_object_or_404(Customer, user=request.user)

    review = get_object_or_404(
        Review,
        id=id,
        customer=customer
    )

    if request.method == 'POST':
        form = ReviewForm(request.POST, instance=review)

        if form.is_valid():
            form.save()
            messages.success(
                request,
                'Your review was updated successfully.'
            )
            return redirect('detail', id=review.product.id)
    else:
        form = ReviewForm(instance=review)

    return render(request, 'myapp/edit_review.html', {
        'form': form,
        'review': review
    })

@login_required
def delete_review(request, id):
    customer = get_object_or_404(Customer, user=request.user)

    review = get_object_or_404(
        Review,
        id=id,
        customer=customer
    )

    product_id = review.product.id

    if request.method == 'POST':
        review.delete()
        messages.success(
            request,
            'Your review was deleted successfully.'
        )
        return redirect('detail', id=product_id)

    return render(request, 'myapp/delete_review.html', {
        'review': review
    })


@login_required
def mark_all_notifications_read(request):
    if request.method == 'POST':
        Notification.objects.filter(
            user=request.user,
            is_read=False
        ).update(is_read=True)

    return redirect('notifications')

@login_required
def create_category(request):
    if not request.user.groups.filter(name='seller').exists():
        return redirect('invalid')

    if request.method == 'POST':
        form = CategoryForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(
                request,
                'Category created successfully.'
            )
            return redirect('index')

    else:
        form = CategoryForm()

    return render(
        request,
        'myapp/create_category.html',
        {'form': form}
    )

@login_required
def create_coupon(request):
    if not request.user.groups.filter(name='seller').exists():
        return redirect('invalid')

    if request.method == 'POST':
        form = CouponForm(request.POST)
        if form.is_valid():
            coupon = form.save(commit=False)
            coupon.seller = request.user
            coupon.save()
            messages.success(request, 'Coupon created successfully.')
            return redirect('create_coupon')
    else:
        form = CouponForm()

    return render(request, 'myapp/create_coupon.html', {
        'form': form
    })

@login_required
def my_coupons(request):
    if not request.user.groups.filter(name='seller').exists():
        return redirect('invalid')

    coupons = Coupon.objects.filter(
        seller=request.user
    ).order_by('-id')

    return render(request, 'myapp/my_coupons.html', {
        'coupons': coupons
    })

@login_required
def toggle_coupon(request, id):
    coupon = get_object_or_404(
        Coupon,
        id=id,
        seller=request.user
    )

    if not request.user.groups.filter(name='seller').exists():
        return redirect('invalid')

    if request.method == 'POST':
        coupon.active = not coupon.active
        coupon.save()
        messages.success(request, 'Coupon status updated successfully.')

    return redirect('my_coupons')


@login_required
def edit_coupon(request, id):
    if not request.user.groups.filter(name='seller').exists():
        return redirect('invalid')

    coupon = get_object_or_404(
        Coupon,
        id=id,
        seller=request.user
    )

    if request.method == 'POST':
        form = CouponForm(request.POST, instance=coupon)
        if form.is_valid():
            form.save()
            messages.success(request, 'Coupon updated successfully.')
            return redirect('my_coupons')
    else:
        form = CouponForm(instance=coupon)

    return render(request, 'myapp/edit_coupon.html', {
        'form': form,
        'coupon': coupon
    })


@login_required
def delete_coupon(request, id):
    if not request.user.groups.filter(name='seller').exists():
        return redirect('invalid')

    coupon = get_object_or_404(
        Coupon,
        id=id,
        seller=request.user
    )

    if request.method == 'POST':
        coupon.delete()
        messages.success(request, 'Coupon deleted successfully.')

    return redirect('my_coupons')

def add_to_compare(request, id):
    if request.method == 'POST':
        product = get_object_or_404(Product, id=id)

        compare_list = request.session.get('compare_list', [])

        if id in compare_list:
            messages.info(request, 'Product is already in comparison list.')

        elif len(compare_list) >= 4:
            messages.error(request, 'You can compare up to 4 products.')

        else:
            compare_list.append(id)
            request.session['compare_list'] = compare_list
            messages.success(request, 'Product added to comparison list.')

    return redirect('compare_products')