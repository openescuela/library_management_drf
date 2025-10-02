from django.contrib import admin
from .models import Book, Author, Profile, Loan

@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    list_display = ("first_name","last_name","nationality")

@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("title","author","ISBN","available_copies","total_copies")

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user","phone","address")

@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = ("user","book","status","borrow_date","return_date")
