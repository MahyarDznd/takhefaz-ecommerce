from django.contrib import admin

from .models import Address, OTPCode, Profile


@admin.register(OTPCode)
class OTPCodeAdmin(admin.ModelAdmin):
    list_display = ("phone", "code", "purpose", "is_used", "attempts", "created_at", "expires_at")
    list_filter = ("purpose", "is_used", "created_at")
    search_fields = ("phone", "code")
    readonly_fields = ("created_at",)
    date_hierarchy = "created_at"


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ("full_name", "phone", "province", "city", "title", "is_default", "user")
    list_filter = ("province", "is_default")
    search_fields = ("full_name", "phone", "city", "address", "user__username")
    list_select_related = ("user",)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "full_name", "email", "created_at")
    search_fields = ("full_name", "email", "user__username")
    readonly_fields = ("created_at",)
