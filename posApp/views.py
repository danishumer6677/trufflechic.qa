from pickle import FALSE
from django.shortcuts import redirect, render
from django.http import HttpResponse
#from flask import jsonify
from posApp.models import Category, Products, Sales, salesItems
from django.db.models import Count, Sum
from django.db import transaction
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
import json, sys
from datetime import date, datetime
from .models import UserProfile
from django.contrib.auth import get_user_model
import pandas as pd
from io import BytesIO
from datetime import datetime, timedelta
from django.utils import timezone
from django.core.mail import EmailMessage
from django.conf import settings
from django.db.models import Sum, Avg
import os


# Signup view
UserProfile = get_user_model()

def signup_view(request):
    if request.method == 'POST':
        full_name = request.POST.get('full_name')
        username = request.POST.get('username')
        email = request.POST.get('email')
        phone_number = request.POST.get('phone_number')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if password != confirm_password:
            messages.error(request, "Passwords do not match!")
            return redirect('signup')

        if UserProfile.objects.filter(username=username).exists():
            messages.error(request, "Username already taken!")
            return redirect('signup')

        # Create user
        user = UserProfile.objects.create_user(
            username=username,
            password=password,
            full_name=full_name,
            email=email,
            phone_number=phone_number
        )
        messages.success(request, "Account created successfully!")
        return redirect('login')

    return render(request, 'posApp/signup.html')

# Login view
def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('home-page')
        else:
            messages.error(request, "Invalid username or password!")
            return redirect('login')

    return render(request, 'posApp/login.html')

# Logout view
@login_required
def logout_view(request):
    logout(request)
    return redirect('login')

# Create your views here.
@login_required
def home(request):
    now = datetime.now()
    current_year = now.strftime("%Y")
    current_month = now.strftime("%m")
    current_day = now.strftime("%d")
    categories = len(Category.objects.all())
    products = len(Products.objects.all())
    transaction = len(Sales.objects.filter(
        date_added__year=current_year,
        date_added__month = current_month,
        date_added__day = current_day
    ))
    today_sales = Sales.objects.filter(
        date_added__year=current_year,
        date_added__month = current_month,
        date_added__day = current_day
    ).all()
    total_sales = sum(today_sales.values_list('grand_total',flat=True))
    context = {
        'page_title':'Home',
        'categories' : categories,
        'products' : products,
        'transaction' : transaction,
        'total_sales' : total_sales,
    }
    return render(request, 'posApp/home.html',context)

def about(request):
    context = {
        'page_title':'About',
    }
    return render(request, 'posApp/about.html',context)

#Categories
@login_required
def category(request):
    category_list = Category.objects.all()
    # category_list = {}
    context = {
        'page_title':'Category List',
        'category':category_list,
    }
    return render(request, 'posApp/category.html',context)

@login_required
def manage_category(request):
    category = {}
    if request.method == 'GET':
        data =  request.GET
        id = ''
        if 'id' in data:
            id= data['id']
        if id.isnumeric() and int(id) > 0:
            category = Category.objects.filter(id=id).first()

    context = {
        'category' : category
    }
    return render(request, 'posApp/manage_category.html',context)

@login_required
def save_category(request):
    data =  request.POST
    resp = {'status':'failed'}
    try:
        if (data['id']).isnumeric() and int(data['id']) > 0 :
            save_category = Category.objects.filter(id = data['id']).update(name=data['name'], description = data['description'],status = data['status'])
        else:
            save_category = Category(name=data['name'], description = data['description'],status = data['status'])
            save_category.save()
        resp['status'] = 'success'
        messages.success(request, 'Category Successfully saved.')
    except:
        resp['status'] = 'failed'
    return HttpResponse(json.dumps(resp), content_type="application/json")

@login_required
def delete_category(request):
    data =  request.POST
    resp = {'status':''}
    try:
        Category.objects.filter(id = data['id']).delete()
        resp['status'] = 'success'
        messages.success(request, 'Category Successfully deleted.')
    except:
        resp['status'] = 'failed'
    return HttpResponse(json.dumps(resp), content_type="application/json")

# Products
@login_required
def products(request):
    product_list = Products.objects.all()
    context = {
        'page_title':'Product List',
        'products':product_list,
    }
    return render(request, 'posApp/products.html',context)

@login_required
def manage_products(request):
    product = {}
    categories = Category.objects.filter(status = 1).all()
    if request.method == 'GET':
        data =  request.GET
        id = ''
        if 'id' in data:
            id= data['id']
        if id.isnumeric() and int(id) > 0:
            product = Products.objects.filter(id=id).first()

    context = {
        'product' : product,
        'categories' : categories
    }
    return render(request, 'posApp/manage_product.html',context)

def test(request):
    categories = Category.objects.all()
    context = {
        'categories' : categories
    }
    return render(request, 'posApp/test.html',context)

@login_required
def save_product(request):
    data =  request.POST
    resp = {'status':'failed'}
    id= ''
    if 'id' in data:
        id = data['id']
    if id.isnumeric() and int(id) > 0:
        check = Products.objects.exclude(id=id).filter(code=data['code']).all()
    else:
        check = Products.objects.filter(code=data['code']).all()
    if len(check) > 0 :
        resp['msg'] = "Product Code Already Exists in the database"
    else:
        category = Category.objects.filter(id = data['category_id']).first()
        try:
            if (data['id']).isnumeric() and int(data['id']) > 0 :
                save_product = Products.objects.filter(id = data['id']).update(code=data['code'], category_id=category, name=data['name'], description = data['description'], price = float(data['price']),status = data['status'])
            else:
                save_product = Products(code=data['code'], category_id=category, name=data['name'], description = data['description'], price = float(data['price']),status = data['status'])
                save_product.save()
            resp['status'] = 'success'
            messages.success(request, 'Product Successfully saved.')
        except:
            resp['status'] = 'failed'
    return HttpResponse(json.dumps(resp), content_type="application/json")

@login_required
def delete_product(request):
    data =  request.POST
    resp = {'status':''}
    try:
        Products.objects.filter(id = data['id']).delete()
        resp['status'] = 'success'
        messages.success(request, 'Product Successfully deleted.')
    except:
        resp['status'] = 'failed'
    return HttpResponse(json.dumps(resp), content_type="application/json")

@login_required
def product_preview(request):
    prod_id = request.GET.get('id')
    product = Products.objects.filter(id=prod_id).first()
    context = {
        'product': product
    }
    return render(request, 'posApp/product_preview.html', context)

@login_required
def pos(request):
    products = Products.objects.filter(status = 1)
    product_json = []
    for product in products:
        product_json.append({'id':product.id, 'name':product.name, 'price':float(product.price)})
    context = {
        'page_title' : "Point of Sale",
        'products' : products,
        'product_json' : json.dumps(product_json)
    }
    # return HttpResponse('')
    return render(request, 'posApp/pos.html',context)

@login_required
def checkout_modal(request):
    grand_total = 0
    if 'grand_total' in request.GET:
        grand_total = request.GET['grand_total']
    context = {
        'grand_total' : grand_total,
    }
    return render(request, 'posApp/checkout.html',context)

@login_required
def save_pos(request):
    resp = {'status': 'failed', 'msg': ''}
    data = request.POST
    # print("Data:", data)

    # ---- TRANSACTION PREFIX ----
    pref = "TCPOS1"

    try:
        with transaction.atomic():

            # ---- GET LAST TRANSACTION CODE ----
            last_sale = Sales.objects.filter(code__startswith=pref).order_by('-id').first()
            last_number = int(last_sale.code[-8:]) if last_sale else 0
            code = f"{pref}{last_number + 1:08d}"

            # ---- PAYMENT METHOD ----
            payment_method = data.get('payment_method', 'cash').lower()
            customer_phone = data.get('customer_phone', '')

            # Tendered amount is optional for both cash and card
            tendered_amount = float(data.get('tendered_amount', 0) or 0)

            # Calculate change only for cash payments
            if payment_method == 'cash' and tendered_amount > 0:
                amount_change = max(0, tendered_amount - float(data.get('grand_total', 0)))
            else:
                amount_change = 0.0

            # DEBUG: Print what we're getting
            print(f"Payment method from form: {payment_method}")
            print(f"Customer phone: {customer_phone}")
            print(f"Tendered amount: {tendered_amount}")
            print(f"Amount change: {amount_change}")

            # ---- CREATE SALE ----
            sale = Sales.objects.create(
                code=code,
                sub_total=float(data.get('sub_total', 0)),
                tax=float(data.get('tax', 0)),
                tax_amount=float(data.get('tax_amount', 0)),
                grand_total=float(data.get('grand_total', 0)),
                tendered_amount=tendered_amount,
                amount_change=amount_change,
                customer_phone=customer_phone,
                payment_method=payment_method
            )

            # ---- CREATE SALE ITEMS ----
            for i, prod in enumerate(data.getlist('product_id[]')):
                product = Products.objects.get(id=prod)
                qty = float(data.getlist('qty[]')[i])
                price = float(data.getlist('price[]')[i])
                total = qty * price

                salesItems.objects.create(
                    sale_id=sale,
                    product_id=product,
                    qty=qty,
                    price=price,
                    total=total
                )

            # ---- SUCCESS RESPONSE ----
            resp['status'] = 'success'
            resp['sale_id'] = sale.pk
            resp['payment_method'] = payment_method
            messages.success(request, "Sale Record has been saved.")

            # Automatically return receipt URL
            resp['receipt_url'] = f"/pos/receipt?id={sale.pk}"

    except Exception as e:
        resp['msg'] = f"An error occurred: {str(e)}"
        print("Unexpected error:", e)

    return HttpResponse(json.dumps(resp), content_type="application/json")

@login_required
def salesList(request):
    # Get filter parameter
    payment_method = request.GET.get('payment_method', '')
    sales = Sales.objects.all().order_by('-date_added')

    if payment_method in ['cash', 'card']:
        sales = sales.filter(payment_method=payment_method)

    sale_data = []
    for sale in sales:
        data = {}
        for field in sale._meta.get_fields(include_parents=False):
            if field.related_model is None:
                data[field.name] = getattr(sale, field.name)

        data['items'] = salesItems.objects.filter(sale_id=sale).all()
        data['item_count'] = len(data['items'])

        if 'tax_amount' in data:
            data['tax_amount'] = format(float(data['tax_amount']), '.2f')

        if 'payment_method' not in data:
            data['payment_method'] = 'cash'

        sale_data.append(data)

    context = {
        'page_title': 'Sales Transactions',
        'sale_data': sale_data,
        'current_filter': payment_method,  # Pass filter to template
    }
    return render(request, 'posApp/sales.html', context)


@login_required
def receipt(request):
    id = request.GET.get('id')
    sales = Sales.objects.filter(id=id).first()

    if not sales:
        return HttpResponse("Receipt not found")
    # print(f"Receipt - Payment Method: {sales.payment_method}")
    # print(f"Receipt - Customer Phone: {sales.customer_phone}")
    transaction = {}
    for field in Sales._meta.get_fields():
        if field.related_model is None:
            transaction[field.name] = getattr(sales, field.name)

    if 'tax_amount' in transaction:
        transaction['tax_amount'] = format(float(transaction['tax_amount']))

    ItemList = salesItems.objects.filter(sale_id=sales).all()
    # cashier_name = request.user.get_full_name() or request.user.username
    cashier_name = request.user.full_name or request.user.username
    context = {
        "transaction": transaction,
        "salesItems": ItemList,
        "cashier_name": cashier_name,}

    return render(request, 'posApp/receipt.html', context)

@login_required
def delete_sale(request):
    resp = {'status':'failed', 'msg':''}
    id = request.POST.get('id')
    try:
        delete = Sales.objects.filter(id = id).delete()
        resp['status'] = 'success'
        messages.success(request, 'Sale Record has been deleted.')
    except:
        resp['msg'] = "An error occured"
        print("Unexpected error:", sys.exc_info()[0])
    return HttpResponse(json.dumps(resp), content_type='application/json')

# ================================================
# DAILY SALES REPORT EMAIL FEATURE
# ================================================

def send_daily_sales_report():
    """
    Send daily sales report via email at midnight
    """
    try:
        # Get today's date (yesterday's sales for midnight report)
        today = timezone.now().date()
        yesterday = today - timedelta(days=1)

        print(f"Sending daily report for {yesterday}...")

        # Get sales for yesterday
        sales = Sales.objects.filter(
            date_added__date=yesterday
        ).order_by('date_added')

        if not sales.exists():
            print(f"No sales found for {yesterday}")
            # Send empty report notification
            subject = f'Daily Sales Report - {yesterday}'
            body = f"No sales transactions recorded for {yesterday}."

            email = EmailMessage(
                subject=subject,
                body=body,
                from_email=settings.EMAIL_HOST_USER,
                to=['trufflechic.qa@gmail.com'],  # CHANGE TO YOUR EMAIL
            )
            email.send()
            return

        # Prepare data for Excel
        sales_data = []
        for sale in sales:
            sale_items = salesItems.objects.filter(sale_id=sale)

            if sale_items.exists():
                for item in sale_items:
                    sales_data.append({
                        'Sale ID': sale.code,
                        'Date': sale.date_added.strftime('%Y-%m-%d %H:%M'),
                        'Product': item.product_id.name,
                        'Quantity': float(item.qty),
                        'Unit Price': float(item.price),
                        'Total': float(item.total),
                        'Payment Method': sale.payment_method.upper(),
                        'Customer Phone': sale.customer_phone or 'N/A',
                        'Grand Total': float(sale.grand_total),
                    })
            else:
                # In case no items but sale exists
                sales_data.append({
                    'Sale ID': sale.code,
                    'Date': sale.date_added.strftime('%Y-%m-%d %H:%M'),
                    'Product': 'N/A',
                    'Quantity': 0,
                    'Unit Price': 0,
                    'Total': 0,
                    'Payment Method': sale.payment_method.upper(),
                    'Customer Phone': sale.customer_phone or 'N/A',
                    'Grand Total': float(sale.grand_total),
                })

        # Create DataFrame
        df = pd.DataFrame(sales_data)

        # Calculate summary
        total_sales = len(sales)
        total_revenue = sum([sale.grand_total for sale in sales])
        avg_sale_value = total_revenue / total_sales if total_sales > 0 else 0

        cash_count = sales.filter(payment_method='cash').count()
        card_count = sales.filter(payment_method='card').count()

        # Create Excel file in memory (no disk usage)
        excel_buffer = BytesIO()

        with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
            # Detailed transactions sheet
            df.to_excel(writer, sheet_name='Transactions', index=False)

            # Summary sheet
            summary_data = [
                ['Report Date', str(yesterday)],
                ['Total Transactions', total_sales],
                ['Total Revenue', f"${total_revenue:.2f}"],
                ['Average Sale Value', f"${avg_sale_value:.2f}"],
                ['Cash Transactions', cash_count],
                ['Card Transactions', card_count],
                ['Report Generated', datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
            ]
            summary_df = pd.DataFrame(summary_data, columns=['Metric', 'Value'])
            summary_df.to_excel(writer, sheet_name='Summary', index=False)

        # Email content
        subject = f'📊 Daily Sales Report - {yesterday}'
        body = f"""
        <html>
        <body>
            <h3>Daily Sales Report - {yesterday}</h3>
            <p>Dear POS Owner,</p>
            
            <h4>📈 Summary:</h4>
            <ul>
                <li><strong>Total Transactions:</strong> {total_sales}</li>
                <li><strong>Total Revenue:</strong> ${total_revenue:.2f}</li>
                <li><strong>Average Sale Value:</strong> ${avg_sale_value:.2f}</li>
                <li><strong>Cash Transactions:</strong> {cash_count}</li>
                <li><strong>Card Transactions:</strong> {card_count}</li>
            </ul>
            
            <p>Please find the detailed Excel report attached.</p>
            
            <hr>
            <p><small>This is an automated report from your POS System.</small></p>
            </body>
            </html>
        """

        # Send email
        email = EmailMessage(
            subject=subject,
            body=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=['trufflechic.qa@gmail.com'],  # CHANGE THIS TO YOUR EMAIL
        )
        email.content_subtype = "html"  # Send as HTML email

        # Attach Excel file from memory
        excel_buffer.seek(0)
        email.attach(
            f'daily_sales_report_{yesterday}.xlsx',
            excel_buffer.read(),
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )

        email.send()
        print(f"✅ Daily sales report for {yesterday} sent successfully!")

    except Exception as e:
        print(f"❌ Error sending daily sales report: {str(e)}")

def send_report_manual(request):
    """
    Manual trigger for sending daily report (add to urls.py)
    """
    try:
        send_daily_sales_report()
        messages.success(request, "Daily sales report sent successfully!")
    except Exception as e:
        messages.error(request, f"Error sending report: {str(e)}")

    return redirect('home-page')

def test_email(request):
    """
    Test email functionality (for debugging)
    """
    from django.core.mail import send_mail
    try:
        send_mail(
            'POS System Test Email',
            'This is a test email from your POS system.',
            settings.EMAIL_HOST_USER,
            ['trufflechic.qa@gmail.com'],  # CHANGE THIS
            fail_silently=False,
        )
        return HttpResponse("Test email sent!")
    except Exception as e:
        return HttpResponse(f"Error: {str(e)}")

# ================================================
# AUTO-RUN SCHEDULER (Add this to manage.py or wsgi.py)
# ================================================

def start_scheduler():
    """
    Start the scheduler when Django starts
    Add this to your manage.py or wsgi.py file
    """
    import threading
    import schedule
    import time
    from datetime import datetime

    def scheduler_thread():
        print("⏰ Daily report scheduler started...")

        # Schedule daily at midnight
        schedule.every().day.at("00:00").do(send_daily_sales_report)

        # For testing: schedule every 5 minutes
        # schedule.every(5).minutes.do(send_daily_sales_report)

        # For testing: schedule at 2 PM daily
        # schedule.every().day.at("14:00").do(send_daily_sales_report)

        print("✅ Next report scheduled for: 12:00 AM")

        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute

    # Start scheduler in background thread
    thread = threading.Thread(target=scheduler_thread, daemon=True)
    thread.start()
    return thread