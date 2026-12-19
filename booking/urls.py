"""URL routes for the MAISON AURA website and API."""

from django.urls import path

from booking import views

urlpatterns = [
    path("", views.index, name="index"),
    path("api/slots/", views.api_slots, name="api_slots"),
    path("api/book/", views.api_book, name="api_book"),
    path("api/booking-status/", views.api_booking_status, name="api_booking_status"),
    path("api/booking-cancel/", views.api_booking_cancel, name="api_booking_cancel"),
    path("api/review/", views.api_review, name="api_review"),
    path("api/lang/", views.api_set_lang, name="api_set_lang"),
]
