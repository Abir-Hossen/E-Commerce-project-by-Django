from django.shortcuts import render

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from .models import Product, Category, CartItem, Order, ContactMessage, UserProfile
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
def register(request):
    if request.user.is_authenticated:
        return redirect('shop:home')
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Registration successful!')
            return redirect('shop:home')
    else:
        form = UserCreationForm()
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
    products = Product.objects.all()
    categories = Category.objects.all()
    return render(request, 'shop/home.html', {'products': products, 'categories': categories})

def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    return render(request, 'shop/product_detail.html', {'product': product})

def products_by_category(request, category_slug):
    category = get_object_or_404(Category, slug=category_slug)
    products = Product.objects.filter(category=category)
    categories = Category.objects.all()
    return render(request, 'shop/products_by_category.html', {'category': category, 'products': products, 'categories': categories})

def add_to_cart(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    cart = request.session.get('cart', {})
    cart[str(product_id)] = cart.get(str(product_id), 0) + 1
    request.session['cart'] = cart
    messages.success(request, f'Added {product.name} to cart.')
    return redirect('shop:home')

def view_cart(request):
    cart = request.session.get('cart', {})
    cart_items = []
    total = 0
    for product_id, quantity in cart.items():
        product = get_object_or_404(Product, pk=product_id)
        cart_items.append({'product': product, 'quantity': quantity, 'subtotal': product.price * quantity})
        total += product.price * quantity
    return render(request, 'shop/cart.html', {'cart_items': cart_items, 'total': total})

def checkout(request):
    cart = request.session.get('cart', {})
    if not cart:
        messages.error(request, 'Your cart is empty.')
        return redirect('shop:home')
    if request.method == 'POST':
        if not request.user.is_authenticated:
            messages.error(request, 'You must be logged in to checkout.')
            return redirect('login')
        from django.db import transaction
        try:
            with transaction.atomic():
                order = Order.objects.create(user=request.user)
                for product_id, quantity in cart.items():
                    product = get_object_or_404(Product, pk=product_id)
                    product.refresh_from_db()
                    if product.stock < quantity:
                        messages.error(request, f'Not enough stock for {product.name}.')
                        raise Exception('Stock error')
                    product.stock -= quantity
                    product.save()
                    cart_item = CartItem.objects.create(product=product, quantity=quantity)
                    order.items.add(cart_item)
                order.save()
                request.session['cart'] = {}
                return redirect('shop:order_success')
        except Exception:
            return redirect('shop:view_cart')
    return render(request, 'shop/checkout.html')

def order_success(request):
    return render(request, 'shop/order_success.html')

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
        address = request.POST.get('address')
        profile.address = address
        profile.save()
        messages.success(request, 'Profile updated!')
    return render(request, 'shop/user_profile.html', {'profile': profile})
