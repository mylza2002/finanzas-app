from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class AccesoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(username="ana", password="Clave-de-prueba-123")

    def test_salud_responde_sin_autenticacion(self):
        response = self.client.get(reverse("salud"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"estado": "ok"})

    def test_inicio_exige_autenticacion_y_login_se_muestra_en_espanol(self):
        response = self.client.get(reverse("inicio"))

        self.assertRedirects(response, f"{reverse('login')}?next={reverse('inicio')}")
        login = self.client.get(reverse("login"))
        self.assertContains(login, "Iniciar sesión")
        self.assertContains(login, "Finanzas")
        self.assertContains(login, "data-theme-toggle")

    def test_login_y_logout(self):
        response = self.client.post(
            reverse("login"),
            {"username": "ana", "password": "Clave-de-prueba-123"},
        )

        self.assertRedirects(response, reverse("inicio"))
        self.assertContains(self.client.get(reverse("inicio")), "Empieza registrando tus ingresos y tus costos")

        response = self.client.post(reverse("logout"))

        self.assertRedirects(response, reverse("login"))
        self.assertRedirects(self.client.get(reverse("inicio")), f"{reverse('login')}?next={reverse('inicio')}")
