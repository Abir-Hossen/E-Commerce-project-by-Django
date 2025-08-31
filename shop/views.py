from django.contrib.auth.decorators import login_required
@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'shop/order_history.html', {'orders': orders})
from django.http import JsonResponse
from django.shortcuts import render

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from .models import Product, Category, CartItem, Order, OrderItem, ContactMessage, UserProfile
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import AuthenticationForm
from django import forms
from .models import UserProfile

class CustomUserCreationForm(forms.ModelForm):
    username = forms.CharField(max_length=150, required=True)
    password1 = forms.CharField(label='Password', widget=forms.PasswordInput)
    password2 = forms.CharField(label='Confirm Password', widget=forms.PasswordInput)

    class Meta:
        model = UserProfile
        fields = ['full_name', 'phone', 'address', 'city', 'postal_code', 'country']

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            self.add_error('password2', 'Passwords do not match.')
        return cleaned_data
def register(request):
    if request.user.is_authenticated:
        return redirect('shop:home')
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = User.objects.create_user(
                username=form.cleaned_data['username'],
                password=form.cleaned_data['password1']
            )
            profile = form.save(commit=False)
            profile.user = user
            profile.save()
            login(request, user)
            messages.success(request, 'Registration successful!')
            return redirect('shop:home')
    else:
        form = CustomUserCreationForm()
    return render(request, 'shop/register.html', {'form': form})

def login_view(request):
    if request.user.is_authenticated:
        return redirect('shop:home')
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, 'Logged in successfully!')
            return redirect('shop:home')
    else:
        form = AuthenticationForm()
    return render(request, 'shop/login.html', {'form': form})

def logout_view(request):
    logout(request)
    messages.success(request, 'Logged out successfully!')
    return redirect('shop:home')

def home(request):
    query = request.GET.get('q', '')
    category_slug = request.GET.get('category', '')
    products = Product.objects.all()
    if query:
        products = products.filter(name__icontains=query)
    if category_slug:
        products = products.filter(category__slug=category_slug)
    categories = Category.objects.all()
    return render(request, 'shop/home.html', {
        'products': products,
        'categories': categories,
        'query': query,
        'selected_category': category_slug
    })

def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        if not request.user.is_authenticated:
            messages.error(request, 'You must be logged in to add products to your cart.')
            return redirect('shop:login')
        quantity = 1
        try:
            quantity = int(request.POST.get('quantity', 1))
        except ValueError:
            quantity = 1
        cart_item, created = CartItem.objects.get_or_create(user=request.user, product=product)
        if created:
            cart_item.quantity = quantity
        else:
            cart_item.quantity += quantity
        cart_item.save()
        messages.success(request, f'Added {quantity} x {product.name} to cart.')
        return redirect('shop:view_cart')
    return render(request, 'shop/product_detail.html', {'product': product})

def products_by_category(request, category_slug):
    category = get_object_or_404(Category, slug=category_slug)
    products = Product.objects.filter(category=category)
    categories = Category.objects.all()
    return render(request, 'shop/products_by_category.html', {'category': category, 'products': products, 'categories': categories})

def add_to_cart(request, product_id):
    # Update cart count in session for navbar
    cart_count = CartItem.objects.filter(user=request.user).count()
    request.session['cart_count'] = cart_count
    if not request.user.is_authenticated:
        messages.error(request, 'You must be logged in to add products to your cart.')
        return redirect('shop:login')
    product = get_object_or_404(Product, pk=product_id)
    quantity = 1
    if request.method == 'POST':
        try:
            quantity = int(request.POST.get('quantity', 1))
        except ValueError:
            quantity = 1
    cart_item, created = CartItem.objects.get_or_create(user=request.user, product=product)
    if created:
        cart_item.quantity = quantity
    else:
        cart_item.quantity += quantity
    cart_item.save()
    messages.success(request, f'Added {quantity} x {product.name} to cart.')
    return redirect('shop:view_cart')

def view_cart(request):
    cart_count = CartItem.objects.filter(user=request.user).count()
    request.session['cart_count'] = cart_count
    if not request.user.is_authenticated:
        messages.error(request, 'You must be logged in to view your cart.')
        return redirect('shop:login')
    cart_items = CartItem.objects.filter(user=request.user)
    error = None
    if request.method == 'POST':
        for item in cart_items:
            new_quantity = request.POST.get(f'quantity_{item.product.pk}')
            remove = request.POST.get(f'remove_{item.product.pk}')
            if remove:
                item.delete()
                continue
            if new_quantity:
                try:
                    new_quantity = int(new_quantity)
                    if new_quantity > item.product.stock:
                        error = f"Not enough stock for {item.product.name}."
                        continue
                    if new_quantity > 0:
                        item.quantity = new_quantity
                        item.save()
                    else:
                        item.delete()
                except ValueError:
                    pass
        if error:
            messages.error(request, error)
        else:
            messages.success(request, 'Cart updated!')
    cart_items = CartItem.objects.filter(user=request.user)
    for item in cart_items:
        item.subtotal = item.product.price * item.quantity
    total = sum(item.subtotal for item in cart_items)
    return render(request, 'shop/cart.html', {'cart_items': cart_items, 'total': total})

def checkout(request):
    if not request.user.is_authenticated:
        messages.error(request, 'You must be logged in to checkout.')
        return redirect('shop:login')
    cart_items = CartItem.objects.filter(user=request.user)
    if not cart_items.exists():
        messages.error(request, 'Your cart is empty.')
        return redirect('shop:home')
    if request.method == 'POST':
        from django.db import transaction
        print('Received POST request for checkout')
        if not request.user.is_authenticated:
            print('User not authenticated')
            messages.error(request, 'You must be logged in to checkout.')
            return redirect('shop:login')
        cart_items = CartItem.objects.filter(user=request.user)
        if not cart_items.exists():
            print('Cart is empty')
            messages.error(request, 'Your cart is empty.')
            return redirect('shop:home')
        shipping_address = request.POST.get('shipping_address', '')
        shipping_city = request.POST.get('shipping_city', '')
        shipping_postal_code = request.POST.get('shipping_postal_code', '')
        shipping_country = request.POST.get('shipping_country', '')
        try:
            with transaction.atomic():
                order = Order(user=request.user, total=0)
                try:
                    order.save()
                    print('Order object saved:', order)
                except Exception as e:
                    print('Order save error:', e)
                    raise
                order_total = 0
                for item in cart_items:
                    product = Product.objects.get(pk=item.product.pk)
                    print(f'Processing product {product.name}, stock before: {product.stock}, quantity: {item.quantity}')
                    if product.stock < item.quantity:
                        print(f'Not enough stock for {product.name}')
                        messages.error(request, f'Not enough stock for {product.name}.')
                        raise Exception('Stock error')
                    product.stock -= item.quantity
                    try:
                        product.save()
                        print(f'Stock after save: {product.stock}')
                    except Exception as e:
                        print('Product save error:', e)
                        raise
                    subtotal = product.price * item.quantity
                    order_total += subtotal
                    order_item = OrderItem(order=order, product=product, quantity=item.quantity, price=product.price)
                    try:
                        order_item.save()
                        print('OrderItem saved:', order_item)
                    except Exception as e:
                        print('OrderItem save error:', e)
                        raise
                order.total = order_total
                try:
                    order.save()
                    print('Order total updated and saved:', order.total)
                except Exception as e:
                    print('Order total save error:', e)
                    raise
                CartItem.objects.filter(user=request.user).delete()
                print('Cart cleared')
                request.session['cart_count'] = 0
                try:
                    profile = UserProfile.objects.get(user=request.user)
                    profile.address = shipping_address
                    profile.city = shipping_city
                    profile.postal_code = shipping_postal_code
                    profile.country = shipping_country
                    profile.save()
                    print('Profile updated')
                except Exception as e:
                    print('Profile update error:', e)
                request.session['order_id'] = order.id
                messages.success(request, 'Order placed successfully!')
                print('Order placement complete, redirecting to order history.')
                return redirect('shop:order_history')
        except Exception as e:
            print('Checkout error:', e)
            messages.error(request, f'There was a problem placing your order: {e}. Please check your cart and try again.')
            return redirect('shop:view_cart')
    profile = None
    if request.user.is_authenticated:
        try:
            profile = UserProfile.objects.get(user=request.user)
        except UserProfile.DoesNotExist:
            profile = None
    total = sum(item.product.price * item.quantity for item in cart_items)
    shipping_address = profile.address if profile else ''
    shipping_city = profile.city if profile else ''
    shipping_postal_code = profile.postal_code if profile else ''
    shipping_country = profile.country if profile else ''
    return render(request, 'shop/checkout.html', {
        'cart_items': cart_items,
        'total': total,
        'shipping_address': shipping_address,
        'shipping_city': shipping_city,
        'shipping_postal_code': shipping_postal_code,
        'shipping_country': shipping_country,
    })
def cancel_order(request, order_id):
    order = get_object_or_404(Order, pk=order_id, user=request.user)
    if order.status != 'cancelled':
        # Restore stock
        for item in order.order_items.all():
            product = item.product
            product.stock += item.quantity
            product.save()
        order.status = 'cancelled'
        order.save()
        messages.success(request, 'Order cancelled and stock restored.')
    else:
        messages.info(request, 'Order is already cancelled.')
    return redirect('shop:user_profile')

def order_success(request):
    order_id = request.session.pop('order_id', None)
    order = None
    if order_id:
        try:
            order = Order.objects.get(pk=order_id, user=request.user)
        except Order.DoesNotExist:
            order = None
    # Update order history immediately
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'shop/order_success.html', {'order': order, 'orders': orders})
def remove_from_cart(request, product_id):
    if not request.user.is_authenticated:
        return redirect('shop:login')
    try:
        cart_item = CartItem.objects.get(user=request.user, product_id=product_id)
        cart_item.delete()
        request.session['cart_count'] = CartItem.objects.filter(user=request.user).count()
        messages.success(request, 'Item removed from cart.')
    except CartItem.DoesNotExist:
        messages.error(request, 'Item not found in cart.')
    return redirect('shop:view_cart')

def contact(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        message = request.POST.get('message')
        ContactMessage.objects.create(name=name, email=email, message=message)
        messages.success(request, 'Your message has been sent!')
        return redirect('shop:contact')
    return render(request, 'shop/contact.html')

@login_required
def user_profile(request):
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        profile.full_name = request.POST.get('full_name', profile.full_name)
        profile.phone = request.POST.get('phone', profile.phone)
        profile.address = request.POST.get('address', profile.address)
        profile.city = request.POST.get('city', profile.city)
        profile.postal_code = request.POST.get('postal_code', profile.postal_code)
        profile.country = request.POST.get('country', profile.country)
        profile.save()
        # Password change logic
        old_password = request.POST.get('old_password')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        if old_password and new_password and confirm_password:
            if not request.user.check_password(old_password):
                messages.error(request, 'Current password is incorrect.')
            elif new_password != confirm_password:
                messages.error(request, 'New passwords do not match.')
            else:
                request.user.set_password(new_password)
                request.user.save()
                messages.success(request, 'Password updated! Please log in again.')
                return redirect('shop:login')
        else:
            messages.success(request, 'Profile updated!')
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    user_info = {
        'username': request.user.username,
        'email': request.user.email,
        'address': profile.address if profile else '',
        'city': profile.city if profile else '',
        'postal_code': profile.postal_code if profile else '',
        'country': profile.country if profile else '',
    }
    return render(request, 'shop/user_profile.html', {
        'profile': profile,
        'orders': orders,
        'user_info': user_info,
    })
