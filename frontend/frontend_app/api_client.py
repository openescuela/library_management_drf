import requests
from django.conf import settings

API_URL = settings.API_URL

def api_post_book(data, token):
    """
    Sends POST request to API to add a book.
    `data` is a dictionary with book fields.
    `token` is the JWT access token.
    """
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    # Convert author_id to "author" field for API
    payload = {
        "title": data['title'],
        "author": data['author_id'],
        "publication_date": str(data['publication_date']),
        "ISBN": data['ISBN'],
        "available_copies": data['available_copies'],
        "total_copies": data['total_copies'],
    }
    response = requests.post(f"{API_URL}/books/", json=payload, headers=headers)
    return response


def api_login(username, password):
    url = f"{API_URL}/auth/token/"
    payload = {"username": username, "password": password}
    response = requests.post(url, json=payload)

    if response.status_code == 200:
        token_data = response.json()
        access_token = token_data["access"]

        # ✅ fetch user info from /me/ using the access token
        headers = {"Authorization": f"Bearer {access_token}"}
        user_resp = requests.get(f"{API_URL}/auth/me/", headers=headers)

        if user_resp.status_code == 200:
            user_data = user_resp.json()
            return token_data, user_data

    return None, None


def refresh_access_token(refresh_token):
    url = f"{API_URL}/auth/token/refresh/"
    headers = {"Content-Type": "application/json"}
    payload = {"refresh": refresh_token}
    try:
        response = requests.post(url, json=payload, headers=headers)
        if response.status_code == 200:
            return response.json()  # {"access": "..."}
        else:
            print("❌ Refresh failed:", response.status_code, response.text)
    except Exception as e:
        print("❌ Exception refreshing token:", e)
    return None

def api_refresh_token(refresh_token):
    """Refresh JWT token."""
    try:
        resp = requests.post(f"{API_URL}/auth/token/refresh/", json={"refresh": refresh_token}, timeout=5)
        resp.raise_for_status()
        return True, resp.json()
    except Exception as e:
        return False, str(e)

def api_get_books(access_token, refresh_token=None, request=None):
    url = f"{API_URL}/books/"
    headers = {"Authorization": f"Bearer {access_token}"}
    response = requests.get(url, headers=headers)

    # If token expired, try refresh
    if response.status_code == 401 and refresh_token and request:
        new_token_data = refresh_access_token(refresh_token)
        if new_token_data and "access" in new_token_data:
            # save new access token in session
            request.session['access_token'] = new_token_data["access"]
            headers = {"Authorization": f"Bearer {new_token_data['access']}"}
            response = requests.get(url, headers=headers)

    if response.status_code == 200:
        return response.json()
    else:
        print("❌ Error fetching books:", response.status_code, response.text)
        return []



def api_post_book(access_token, book_data):
    """
    Send a POST request to /api/books/ to create a new book.
    :param access_token: JWT access token string
    :param book_data: dict with keys: title, ISBN, publication_date, total_copies, available_copies, author
    :return: True if success, False otherwise
    """
    url = f"{API_URL}/books/"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }

    try:
        response = requests.post(url, json=book_data, headers=headers)
        if response.status_code in [200, 201]:
            print("✅ Book added successfully:", response.json())
            return True
        else:
            print("❌ Failed to add book:", response.status_code, response.text)
            return False
    except Exception as e:
        print("❌ Exception posting book:", e)
        return False



def api_get_authors(access_token):
    """Fetch authors from API using access token."""
    headers = {"Authorization": f"Bearer {access_token}"}
    try:
        resp = requests.get(f"{API_URL}/authors/", headers=headers, timeout=5)
        resp.raise_for_status()  # raise for 4xx/5xx
        return True, resp.json()
    except requests.exceptions.HTTPError as e:
        return False, f"HTTP error: {resp.status_code}"
    except requests.exceptions.RequestException as e:
        return False, f"Request failed: {e}"
    except ValueError as e:
        return False, f"Invalid JSON response: {e}"


def api_post_loan(access_token, user_id, book_id, refresh_token=None, request=None):
    url = f"{API_URL}/loans/"
    headers = {"Authorization": f"Bearer {access_token}"}
    payload = {"user_id": user_id, "book_id": book_id}

    resp = requests.post(url, headers=headers, json=payload)

    # Token expired? Try refresh
    if resp.status_code == 401 and refresh_token and request:
        new_token_data = refresh_access_token(refresh_token)
        if new_token_data and "access" in new_token_data:
            request.session['access_token'] = new_token_data["access"]
            headers = {"Authorization": f"Bearer {new_token_data['access']}"}
            resp = requests.post(url, headers=headers, json=payload)

    try:
        resp.raise_for_status()
        return True, resp.json()
    except requests.exceptions.HTTPError:
        return False, resp.json()



def api_get_users(access_token, refresh_token=None, request=None):
    """Fetch users from API using access token."""
    url = f"{API_URL}/users/"
    headers = {"Authorization": f"Bearer {access_token}"}
    response = requests.get(url, headers=headers)

    # Handle expired token
    if response.status_code == 401 and refresh_token and request:
        new_token_data = refresh_access_token(refresh_token)
        if new_token_data and "access" in new_token_data:
            request.session['access_token'] = new_token_data["access"]
            headers = {"Authorization": f"Bearer {new_token_data['access']}"}
            response = requests.get(url, headers=headers)

    if response.status_code == 200:
        return response.json()
    else:
        print("❌ Error fetching users:", response.status_code, response.text)
        return []

def api_get_loans(access_token, refresh_token=None, request=None):
    """Fetch loans from API using access token."""
    url = f"{API_URL}/loans/"
    headers = {"Authorization": f"Bearer {access_token}"}
    response = requests.get(url, headers=headers)

    # If token expired, try refresh
    if response.status_code == 401 and refresh_token and request:
        new_token_data = refresh_access_token(refresh_token)
        if new_token_data and "access" in new_token_data:
            request.session['access_token'] = new_token_data["access"]
            headers = {"Authorization": f"Bearer {new_token_data['access']}"}
            response = requests.get(url, headers=headers)

    if response.status_code == 200:
        return True, response.json().get("results", [])  # DRF paginated
    else:
        print("❌ Error fetching loans:", response.status_code, response.text)
        return False, []

def api_post_author(access_token, first_name, last_name, date_of_birth, nationality):
    url = f"{API_URL}/authors/"
    headers = {"Authorization": f"Bearer {access_token}"}

    # Convert date object to string
    if hasattr(date_of_birth, "isoformat"):
        date_of_birth = date_of_birth.isoformat()

    payload = {
        "first_name": first_name,
        "last_name": last_name,
        "date_of_birth": date_of_birth,
        "nationality": nationality
    }
    try:
        resp = requests.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        return True, resp.json()
    except requests.exceptions.HTTPError:
        return False, resp.json()
