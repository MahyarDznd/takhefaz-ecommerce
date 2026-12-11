from django.contrib import admin

from .models import OTPCode


@admin.register(OTPCode)
class OTPCodeAdmin(admin.ModelAdmin):
    list_display = ("phone", "code", "purpose", "is_used", "attempts", "created_at", "expires_at")
    list_filter = ("purpose", "is_used", "created_at")
    search_fields = ("phone", "code")
    readonly_fields = ("created_at",)
    date_hierarchy = "created_at"
