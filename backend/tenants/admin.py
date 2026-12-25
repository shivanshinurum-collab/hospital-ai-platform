from django.contrib import admin

# Register your models here.

from django.contrib import admin

from .models import Hospital, Branch


class BranchInline(admin.TabularInline):
    model = Branch
    extra = 1


@admin.register(Hospital)
class HospitalAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "status", "contact_email")
    list_filter = ("status",)
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [BranchInline]


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ("name", "hospital", "city", "state", "is_active")
    list_filter = ("hospital", "is_active", "city")
    search_fields = ("name", "hospital__name", "city")
