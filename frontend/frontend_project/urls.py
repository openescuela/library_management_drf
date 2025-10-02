from django.contrib import admin
from django.urls import path
from frontend_app import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home_view, name='home'),  # Home page
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('books/', views.books_view, name='books'),
    path('books/add/', views.add_book_view, name='add_book'),
    path('authors/', views.authors_view, name='authors'),
    path('authors/add/', views.add_author_view, name='add_author'),
    path('loans/', views.loans_view, name='loans'),
    path('loans/add/', views.add_loan_view, name='add_loan'),
    path('loans/<int:loan_id>/return/', views.return_loan_view, name='return_loan'),
]