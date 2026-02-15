from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django import forms
from .models import UserProfile, Category, Products, Sales, salesItems
from django.http import HttpResponse
import csv
import json
from django.utils import timezone
from django.db.models import Q
from django.utils.html import format_html
from django.urls import path
from django.shortcuts import redirect
from django.contrib import messages
from datetime import datetime, date, timedelta


# -------------------------------
# Custom Forms for UserProfile
# -------------------------------
class CustomUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = UserProfile
        fields = ('username', 'full_name', 'email')

class CustomUserChangeForm(UserChangeForm):
    class Meta:
        model = UserProfile
        fields = ('username', 'full_name', 'email', 'is_active', 'is_staff', 'is_superuser')

# -------------------------------
# UserProfile Admin
# -------------------------------
class UserProfileAdmin(UserAdmin):
    add_form = CustomUserCreationForm
    form = CustomUserChangeForm
    model = UserProfile
    list_display = ('username', 'full_name', 'email', 'is_staff', 'is_superuser')
    list_filter = ('is_staff', 'is_superuser', 'is_active')
    fieldsets = (
        (None, {'fields': ('username', 'full_name', 'password')}),
        ('Permissions', {'fields': ('is_staff', 'is_active', 'is_superuser', 'groups', 'user_permissions')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'full_name', 'password1', 'password2', 'is_staff', 'is_active')}
         ),
    )
    search_fields = ('username', 'full_name')
    ordering = ('username',)

# -------------------------------
# POS Models Admin
# -------------------------------
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'description', 'status', 'date_added', 'date_updated')
    search_fields = ('name',)

@admin.register(Products)
class ProductsAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'category_id', 'price', 'status', 'date_added', 'date_updated')
    search_fields = ('code', 'name')
    list_filter = ('category_id', 'status')


# admin.py - Clean version without complex overrides
from django.contrib import admin
from django.http import HttpResponse
from django.utils import timezone
from django.utils.html import format_html
from django.urls import path
import csv
import json
from datetime import datetime, timedelta
from .models import Sales

# Simple Date Filter
class SimpleDateFilter(admin.SimpleListFilter):
    title = 'Filter by Date'
    parameter_name = 'date_filter'

    def lookups(self, request, model_admin):
        return (
            ('today', 'Today'),
            ('yesterday', 'Yesterday'),
            ('week', 'This Week'),
            ('month', 'This Month'),
            ('last_month', 'Last Month'),
        )

    def queryset(self, request, queryset):
        if self.value() == 'today':
            today = timezone.now().date()
            return queryset.filter(date_added__date=today)
        elif self.value() == 'yesterday':
            yesterday = timezone.now().date() - timedelta(days=1)
            return queryset.filter(date_added__date=yesterday)
        elif self.value() == 'week':
            today = timezone.now().date()
            start_of_week = today - timedelta(days=today.weekday())
            return queryset.filter(date_added__date__gte=start_of_week)
        elif self.value() == 'month':
            today = timezone.now().date()
            return queryset.filter(
                date_added__year=today.year,
                date_added__month=today.month
            )
        elif self.value() == 'last_month':
            today = timezone.now().date()
            first_day_of_this_month = today.replace(day=1)
            last_day_of_last_month = first_day_of_this_month - timedelta(days=1)
            first_day_of_last_month = last_day_of_last_month.replace(day=1)
            return queryset.filter(
                date_added__date__range=[first_day_of_last_month, last_day_of_last_month]
            )
        return queryset

@admin.register(Sales)
class SalesAdmin(admin.ModelAdmin):
    # Basic configuration - DO NOT OVERRIDE get_queryset or changelist_view
    list_display = ('code', 'payment_method', 'sub_total', 'grand_total', 'tax', 'date_added')
    search_fields = ('code', 'customer_phone')
    list_filter = (SimpleDateFilter, 'payment_method', 'date_added')
    date_hierarchy = 'date_added'
    list_per_page = 20

    # Add export actions
    actions = ['export_selected_csv', 'export_selected_json']

    # Export selected as CSV
    def export_selected_csv(self, request, queryset):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="selected_sales.csv"'

        writer = csv.writer(response)
        writer.writerow(['ID', 'Code', 'Customer Phone', 'Payment Method', 'Sub Total', 'Tax', 'Grand Total', 'Date Added'])

        for sale in queryset:
            writer.writerow([
                sale.id,
                sale.code,
                sale.customer_phone,
                sale.payment_method,
                sale.sub_total,
                sale.tax,
                sale.grand_total,
                sale.date_added.strftime('%Y-%m-%d %H:%M') if sale.date_added else ''
            ])

        self.message_user(request, f"Exported {queryset.count()} sales")
        return response
    export_selected_csv.short_description = "📥 Export selected as CSV"

    # Simple custom URLs - only for exports
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('export-all/', self.export_all_view),
            path('export-by-date/', self.export_by_date_view),
        ]
        return custom_urls + urls

    # Export all sales
    def export_all_view(self, request):
        queryset = Sales.objects.all()
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="all_sales.csv"'

        writer = csv.writer(response)
        writer.writerow(['ID', 'Code', 'Customer Phone', 'Payment Method', 'Sub Total', 'Tax', 'Grand Total', 'Date Added'])

        for sale in queryset:
            writer.writerow([
                sale.id,
                sale.code,
                sale.customer_phone,
                sale.payment_method,
                sale.sub_total,
                sale.tax,
                sale.grand_total,
                sale.date_added.strftime('%Y-%m-%d %H:%M') if sale.date_added else ''
            ])

        return response

    # Export by date range
    def export_by_date_view(self, request):
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')

        queryset = Sales.objects.all()

        if start_date and end_date:
            try:
                # Parse dates
                start = datetime.strptime(start_date, '%Y-%m-%d').date()
                end = datetime.strptime(end_date, '%Y-%m-%d').date()

                # Filter by date range
                queryset = queryset.filter(
                    date_added__date__gte=start,
                    date_added__date__lte=end
                )
            except ValueError:
                pass

        response = HttpResponse(content_type='text/csv')
        filename = f"sales_{start_date}_to_{end_date}" if start_date and end_date else "sales"
        response['Content-Disposition'] = f'attachment; filename="{filename}.csv"'

        writer = csv.writer(response)
        writer.writerow(['ID', 'Code', 'Customer Phone', 'Payment Method', 'Sub Total', 'Tax', 'Grand Total', 'Date Added'])

        for sale in queryset:
            writer.writerow([
                sale.id,
                sale.code,
                sale.customer_phone,
                sale.payment_method,
                sale.sub_total,
                sale.tax,
                sale.grand_total,
                sale.date_added.strftime('%Y-%m-%d %H:%M') if sale.date_added else ''
            ])

        return response

    # Change list template
    change_list_template = 'admin/sales_change_list.html'

@admin.register(salesItems)
class SalesItemsAdmin(admin.ModelAdmin):
    list_display = ('sale_id', 'product_id', 'price', 'qty', 'total')
    search_fields = ('sale_id__code', 'product_id__name')

# -------------------------------
# Register UserProfile
# -------------------------------
admin.site.register(UserProfile, UserProfileAdmin)
