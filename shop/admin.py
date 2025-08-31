from django.contrib import admin
from .models import Category, Product, CartItem, Order, ContactMessage, UserProfile

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("name",)}
    list_display = ("name", "slug")
    search_fields = ("name",)

from django.utils.html import format_html

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("name",)}
    list_display = ("name", "category", "price", "stock", "image_tag")
    list_filter = ("category",)
    search_fields = ("name", "description")
    readonly_fields = ("image_tag",)
    fieldsets = (
        (None, {
            "fields": ("name", "slug", "category", "description", "price", "stock", "image", "image_tag")
        }),
    )

    def image_tag(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="max-height: 100px; max-width: 100px;" />', obj.image.url)
        return "No Image"
    image_tag.short_description = "Image Preview"

@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ("product", "quantity")

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "status", "created_at", "total")
    list_filter = ("created_at", "status")
    search_fields = ("user__username",)

@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "created_at")
    search_fields = ("name", "email")

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "address")
    search_fields = ("user__username",)
