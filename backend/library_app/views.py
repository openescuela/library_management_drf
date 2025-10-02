from rest_framework import viewsets, status, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django.contrib.auth.models import User
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from .models import Author, Book, Loan
from .serializers import (
    AuthorSerializer,
    BookSerializer,
    LoanSerializer,
    UserSerializer,
    ProfileSerializer,
)
from .permissions import IsAdminOrReadOnly, IsOwnerOrAdmin
from rest_framework.decorators import api_view, permission_classes


# ------------------------
# Author CRUD
# ------------------------
class AuthorViewSet(viewsets.ModelViewSet):
    queryset = Author.objects.all()
    serializer_class = AuthorSerializer
    permission_classes = [IsAdminOrReadOnly]  # Read for all, write for admins only
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ["first_name", "last_name", "nationality"]
    filterset_fields = ["nationality"]


# ------------------------
# Book CRUD
# ------------------------
class BookViewSet(viewsets.ModelViewSet):
    queryset = Book.objects.select_related("author").all()
    serializer_class = BookSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ["title", "ISBN", "author__first_name", "author__last_name"]
    filterset_fields = ["author"]

    def get_permissions(self):
        if self.action in ["create", "update", "partial_update", "destroy"]:
            return [IsAuthenticated(), IsAdminUser()]
        return [IsAuthenticated()]


# ------------------------
# User CRUD
# ------------------------
class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all().prefetch_related("profile")
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["username", "email", "first_name", "last_name"]

    def get_permissions(self):
        # Allow open registration (create user)
        if self.action == "create":
            return []  # No authentication required
        return super().get_permissions()


# ------------------------
# Loan CRUD
# ------------------------
class LoanViewSet(viewsets.ModelViewSet):
    queryset = Loan.objects.select_related("user", "book").all()
    serializer_class = LoanSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ["book__title", "book__ISBN", "user__username"]
    filterset_fields = ["status", "user", "book"]

    def perform_create(self, serializer):
        """Ensure normal users can only borrow books for themselves"""
        user = self.request.user
        user_to_set = serializer.validated_data.get("user", user)
        if not self.request.user.is_staff:
            user_to_set = user
        serializer.save(user=user_to_set)

    def get_queryset(self):
        """Admins see all loans, users see only their own"""
        qs = super().get_queryset()
        if self.request.user.is_staff:
            return qs
        return qs.filter(user=self.request.user)

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated, IsOwnerOrAdmin])
    def return_book(self, request, pk=None):
        """Mark a loan as returned and update available copies"""
        loan = self.get_object()
        if loan.status == "returned":
            return Response({"detail": "Already returned."}, status=status.HTTP_400_BAD_REQUEST)

        loan.status = "returned"
        loan.return_date = timezone.now()
        loan.save()

        book = loan.book
        book.available_copies = min(book.total_copies, book.available_copies + 1)
        book.save()

        serializer = self.get_serializer(loan)
        return Response(serializer.data, status=status.HTTP_200_OK)


# ------------------------
# Registration endpoint
# ------------------------
class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = []  # Anyone can register


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me_view(request):
    """
    Return the logged-in user details
    """
    serializer = UserSerializer(request.user)
    return Response(serializer.data)