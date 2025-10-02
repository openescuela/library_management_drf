import requests
from django.shortcuts import render, redirect
from django.conf import settings
from django.contrib import messages
from .forms import BookForm, AuthorForm
from .api_client import api_post_book
from .api_client import api_login
from .api_client import api_get_books, api_post_book, api_post_author
from .api_client import api_get_authors, api_refresh_token, api_post_loan, api_get_users, api_get_loans
from django.views.decorators.http import require_POST
from datetime import datetime


API_URL = settings.API_URL

# Helper to include token
def get_headers(request):
    token = request.session.get('access_token')
    return {'Authorization': f'Bearer {token}'} if token else {}

def home_view(request):
    return render(request, 'home.html')


# Registration
def register_view(request):
    if request.method == 'POST':
        data = {
            'username': request.POST['username'],
            'email': request.POST['email'],
            'password': request.POST['password']
        }
        res = requests.post(f'{API_URL}/auth/register/', json=data)
        if res.status_code == 201:
            messages.success(request, 'User registered successfully')
            return redirect('login')
        messages.error(request, res.json())
    return render(request, 'register.html')

# Login
def login_view(request):
    if request.method == "POST":
        username = request.POST["username"]
        password = request.POST["password"]

        token_data, user_data = api_login(username, password)
        if token_data:
            request.session["access_token"] = token_data["access"]
            request.session["refresh_token"] = token_data["refresh"]
            print("Access:", request.session.get('access_token'))
            print("Refresh:", request.session.get('refresh_token'))
            request.session["is_admin"] = user_data.get("is_staff", False)  # ✅ admin flag
            return redirect("home")
        else:
            messages.error(request, "Invalid credentials")
    return render(request, "login.html")


# Logout
def logout_view(request):
    request.session.flush()
    return redirect('login')

# Books CRUD

def books_view(request):
    access_token = request.session.get('access_token')
    refresh_token = request.session.get('refresh_token')

    if not access_token:
        messages.error(request, "You must log in first")
        return redirect('login')

    books_data = api_get_books(access_token, refresh_token, request)
    print("📚 Books from API:", books_data)

    # Extract results for template
    books = books_data.get('results', []) if isinstance(books_data, dict) else []

    is_admin = request.session.get('is_admin', False)

    return render(request, 'books.html', {
        "books": books,
        "is_admin": is_admin
    })

def add_book_view(request):
    # Only admin users can access
    if not request.session.get('is_admin', False):
        messages.error(request, "You are not allowed to add books")
        return redirect('books')

    access_token = request.session.get('access_token')
    refresh_token = request.session.get('refresh_token')

    # Fetch authors for the form
    authors_data = {'results': []}  # fallback empty
    if access_token:
        success, data = api_get_authors(access_token)
        if not success and "HTTP error: 401" in str(data) and refresh_token:
            # try refresh token
            refreshed, new_tokens = api_refresh_token(refresh_token)
            if refreshed:
                access_token = new_tokens['access']
                request.session['access_token'] = access_token
                success, data = api_get_authors(access_token)
        if success:
            authors_data = data  # must be a dict with 'results'

    if request.method == "POST":
        form = BookForm(request.POST, authors_data=authors_data)
        if form.is_valid():
            data = {
                "title": form.cleaned_data['title'],
                "ISBN": form.cleaned_data['ISBN'],
                "publication_date": str(form.cleaned_data['publication_date']),
                "total_copies": form.cleaned_data['total_copies'],
                "available_copies": form.cleaned_data['total_copies'],
                "author_id": form.cleaned_data['author'],
            }
            success = api_post_book(access_token, data)
            if success:
                messages.success(request, "Book added successfully")
                return redirect('books')
            else:
                messages.error(request, "Failed to add book. Please check the console for details.")
    else:
        form = BookForm(authors_data=authors_data)

    return render(request, 'add_book.html', {"form": form})


# Authors CRUD
def authors_view(request):
    authors = []
    access_token = request.session.get('access_token')
    refresh_token = request.session.get('refresh_token')
    is_admin = request.session.get('is_admin', False)  # ✅ Admin flag

    if not access_token:
        messages.error(request, "Please log in to view authors.")
        return render(request, 'authors.html', {'authors': [], 'is_admin': is_admin})

    success, data = api_get_authors(access_token)

    # Token expired → try refresh
    if not success and "HTTP error: 401" in str(data) and refresh_token:
        refreshed, new_tokens = api_refresh_token(refresh_token)
        if refreshed:
            access_token = new_tokens['access']
            request.session['access_token'] = access_token
            success, data = api_get_authors(access_token)
        else:
            messages.error(request, f"Session expired: {new_tokens}")
    
    if success:
        # Handle DRF paginated response
        authors = data.get('results', []) if isinstance(data, dict) else data
    else:
        messages.error(request, f"❌ Error fetching authors: {data}")

    return render(request, 'authors.html', {'authors': authors, 'is_admin': is_admin})


def add_author_view(request):
    access_token = request.session.get("access_token")
    refresh_token = request.session.get("refresh_token")
    is_admin = request.session.get("is_admin", False)

    if not access_token or not is_admin:
        messages.error(request, "You must be an admin to add an author.")
        return redirect("authors")

    if request.method == "POST":
        form = AuthorForm(request.POST)
        if form.is_valid():
            first_name = form.cleaned_data['first_name']
            last_name = form.cleaned_data['last_name']
            date_of_birth = form.cleaned_data['date_of_birth']
            nationality = form.cleaned_data['nationality']

            success, resp = api_post_author(access_token, first_name, last_name, date_of_birth, nationality)

            if success:
                messages.success(request, f"Author {first_name} {last_name} added successfully!")
                return redirect("authors")
            else:
                messages.error(request, f"❌ Failed to add author: {resp}")
    else:
        form = AuthorForm()

    return render(request, "add_author.html", {"form": form})

# Loans CRUD

def loans_view(request):
    access_token = request.session.get("access_token")
    refresh_token = request.session.get("refresh_token")

    if not access_token:
        messages.error(request, "You must be logged in to view loans.")
        return redirect("login")

    success, loans = api_get_loans(access_token, refresh_token, request)

    if not success:
        messages.error(request, "❌ Failed to fetch loans from API.")
        loans = []

    # Parse date strings into datetime objects
    for loan in loans:
        for field in ["borrow_date", "return_date"]:
            date_str = loan.get(field)
            if date_str:
                try:
                    loan[field] = datetime.fromisoformat(date_str)
                except ValueError:
                    loan[field] = None
            else:
                loan[field] = None

    return render(request, "loans.html", {"loans": loans})





def add_loan_view(request):
    access_token = request.session.get("access_token")
    refresh_token = request.session.get("refresh_token")

    # ✅ If no token, redirect to login
    if not access_token:
        messages.error(request, "You must be logged in to add a loan.")
        return redirect("login")
    
    is_admin = request.session.get("is_admin", False)

    # ✅ Fetch books
    books_data = api_get_books(access_token, refresh_token, request)
    books = books_data.get("results", []) if isinstance(books_data, dict) else []

    # ✅ Fetch users only if admin
    users = []
    if is_admin:
        users = api_get_users(access_token, refresh_token, request)
        if isinstance(users, dict) and "results" in users:
            users = users["results"]

    if request.method == "POST":
        book_id = request.POST.get("book")
        user_id = request.POST.get("user") if is_admin else request.session.get("user_id")

        if not book_id or not user_id:
            messages.error(request, "User and book must be selected")
        else:
            success, resp = api_post_loan(access_token, user_id, book_id, refresh_token, request)
            if success:
                messages.success(request, "Loan added successfully ✅")
                return redirect("loans")
            else:
                messages.error(request, f"❌ Failed to add loan: {resp}")

    return render(request, "add_loan.html", {
        "books": books,
        "users": users,
        "is_admin": is_admin
    })


@require_POST
def return_loan_view(request, loan_id):
    access_token = request.session.get("access_token")
    refresh_token = request.session.get("refresh_token")

    if not access_token:
        messages.error(request, "You must be logged in to return a book.")
        return redirect("login")

    # Call API to mark loan as returned
    url = f"{API_URL}/loans/{loan_id}/return_book/"
    headers = {"Authorization": f"Bearer {access_token}"}
    response = requests.post(url, headers=headers)

    # If token expired, refresh
    if response.status_code == 401 and refresh_token:
        from .api_client import refresh_access_token
        new_token_data = refresh_access_token(refresh_token)
        if new_token_data and "access" in new_token_data:
            request.session['access_token'] = new_token_data['access']
            headers = {"Authorization": f"Bearer {new_token_data['access']}"}
            response = requests.post(url, headers=headers)

    if response.status_code == 200:
        messages.success(request, "Book returned successfully.")
    else:
        try:
            error = response.json()
        except:
            error = response.text
        messages.error(request, f"❌ Failed to return book: {error}")

    return redirect("loans")
