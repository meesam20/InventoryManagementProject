from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Sum, F, Q
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.timezone import now

from .models import Product, Category, Supplier, Purchase, Sale
from .forms import ProductForm, CategoryForm, SupplierForm, PurchaseForm, SaleForm


@login_required
def dashboard(request):
    # KPIs
    total_products = Product.objects.count()
    out_of_stock = Product.objects.filter(quantity=0).count()
    low_stock = Product.objects.filter(quantity__lte=5).count()

    # Top sellers last 30 days
    since = now() - timedelta(days=30)
    top_sellers = (
        Sale.objects
        .filter(created_at__gte=since)
        .values('product__name')
        .annotate(qty=Sum('quantity'))
        .order_by('-qty')[:10]
    )

    # Simple overall top products (by total qty)
    monthly = (
        Sale.objects
        .values('product__name')
        .annotate(total_qty=Sum('quantity'))
        .order_by('-total_qty')[:5]
    )

    context = {
        'total_products': total_products,
        'out_of_stock': out_of_stock,
        'low_stock': low_stock,
        'top_sellers': list(top_sellers),
        'monthly': list(monthly),
    }
    return render(request, 'inventory/dashboard.html', context)


@login_required
def product_list(request, filter=None):
    """
    Products list with:
      - optional filter via URL name (available/low/out)
      - search via ?q= (matches product name, category name, supplier name)
    """
    q = (request.GET.get('q') or '').strip()
    qs = Product.objects.select_related('category', 'supplier')

    # filter from url route or querystring
    flt = filter or request.GET.get('filter')
    if flt == 'available':
        qs = qs.filter(quantity__gt=0)
    elif flt == 'low':
        qs = qs.filter(quantity__gt=0, quantity__lte=5)
    elif flt == 'out':
        qs = qs.filter(quantity=0)

    # search
    if q:
        qs = qs.filter(
            Q(name__icontains=q) |
            Q(category__name__icontains=q) |
            Q(supplier__name__icontains=q)
        )

    qs = qs.order_by('name')

    return render(
        request,
        'inventory/product_list.html',
        {
            'products': qs,
            'filter_by': flt or 'all',
            'q': q,
        }
    )


@login_required
def product_create(request):
    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Product added.")
            return redirect('product_list')
    else:
        form = ProductForm()
    return render(request, 'inventory/product_form.html', {'form': form, 'title': 'Add Product'})


@login_required
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, "Product updated.")
            return redirect('product_list')
    else:
        form = ProductForm(instance=product)
    return render(request, 'inventory/product_form.html', {'form': form, 'title': 'Edit Product'})


@login_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        product.delete()
        messages.success(request, "Product deleted.")
        return redirect('product_list')
    return render(request, 'inventory/confirm_delete.html', {'object': product, 'type': 'Product'})


@login_required
@transaction.atomic
def sell_inline(request, pk):
    """Sell from list (decrease quantity)"""
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        try:
            qty = int(request.POST.get('quantity', 0))
        except ValueError:
            qty = 0
        price = request.POST.get('unit_price') or product.unit_price
        if qty <= 0:
            messages.error(request, "Enter a positive quantity.")
        elif qty > product.quantity:
            messages.error(request, f"Only {product.quantity} in stock.")
        else:
            # create sale + decrease stock atomically
            Sale.objects.create(product=product, quantity=qty, unit_price=price, sold_by=request.user)
            Product.objects.filter(pk=product.pk).update(quantity=F('quantity') - qty)
            messages.success(request, f"Sold {qty} × {product.name}.")
    return redirect('product_list')


@login_required
@transaction.atomic
def purchase_create(request):
    """Add stock from supplier"""
    if request.method == 'POST':
        form = PurchaseForm(request.POST)
        if form.is_valid():
            purchase = form.save(commit=False)
            purchase.purchased_by = request.user
            purchase.save()
            # increase stock
            Product.objects.filter(pk=purchase.product.pk).update(quantity=F('quantity') + purchase.quantity)
            messages.success(request, f"Stocked {purchase.quantity} × {purchase.product.name}.")
            return redirect('product_list')
    else:
        form = PurchaseForm()
    return render(request, 'inventory/purchase_form.html', {'form': form})


@login_required
def supplier_list_create(request):
    if request.method == 'POST':
        form = SupplierForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Supplier added.")
            return redirect('supplier_list_create')
    else:
        form = SupplierForm()
    suppliers = Supplier.objects.order_by('name')
    return render(request, 'inventory/supplier_list.html', {'form': form, 'suppliers': suppliers})


@login_required
def category_list_create(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Category added.")
            return redirect('category_list_create')
    else:
        form = CategoryForm()
    categories = Category.objects.order_by('name')
    return render(request, 'inventory/category_list.html', {'form': form, 'categories': categories})
