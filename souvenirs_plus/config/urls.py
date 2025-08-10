from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from inventory import views

urlpatterns = [
    path('admin/', admin.site.urls),

    # auth
    path('login/',  auth_views.LoginView.as_view(template_name='inventory/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    # dashboard
    path('', views.dashboard, name='dashboard'),

    # products + filters
    path('products/', views.product_list, name='product_list'),
    path('products/available/',    views.product_list, {'filter': 'available'}, name='products_available'),
    path('products/low/',          views.product_list, {'filter': 'low'},       name='products_low'),
    path('products/out-of-stock/', views.product_list, {'filter': 'out'},       name='products_out'),

    # product CRUD + sell
    path('products/add/',               views.product_create,  name='product_create'),
    path('products/<int:pk>/edit/',     views.product_edit,    name='product_edit'),
    path('products/<int:pk>/delete/',   views.product_delete,  name='product_delete'),
    path('products/<int:pk>/sell/',     views.sell_inline,     name='sell_inline'),

    # purchases (receive stock)
    path('purchase/new/', views.purchase_create, name='purchase_create'),

    # master data
    path('suppliers/',  views.supplier_list_create, name='supplier_list_create'),
    path('categories/', views.category_list_create, name='category_list_create'),
]
