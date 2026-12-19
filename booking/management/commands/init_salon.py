"""Management command to initialize admin user and MAISON AURA brand database."""

import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from booking.models import GalleryItem, Master, Review, SalonProfile, Service


class Command(BaseCommand):
    help = "Создаёт администратора из .env и заполняет брендовые данные салона в базе."

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "--refresh-brand",
            action="store_true",
            help="Обновить существующие демо-записи до фирменного контента MAISON AURA.",
        )

    def handle(self, *args, **options) -> None:
        self._ensure_admin_user()
        self._ensure_brand_data(refresh=bool(options.get("refresh_brand")))
        self.stdout.write(self.style.SUCCESS("Брендовая база данных MAISON AURA готова."))

    def _ensure_admin_user(self) -> None:
        user_model = get_user_model()
        username = os.environ.get("ADMIN_USERNAME", "admin").strip() or "admin"
        password = os.environ.get("ADMIN_PASSWORD", "").strip()
        if not password:
            self.stdout.write(
                self.style.WARNING("ADMIN_PASSWORD в .env не задан — суперпользователь не создан.")
            )
            return

        user, created = user_model.objects.get_or_create(
            username=username,
            defaults={"is_staff": True, "is_superuser": True},
        )
        user.is_staff = True
        user.is_superuser = True
        user.set_password(password)
        user.save()
        action = "создан" if created else "обновлён"
        self.stdout.write(self.style.SUCCESS(f"Администратор '{username}' {action} (пароль из .env)."))

    def _ensure_brand_data(self, refresh: bool = False) -> None:
        bot_username = os.environ.get("TELEGRAM_BOT_USERNAME", "").strip().lstrip("@")
        if not SalonProfile.objects.exists():
            SalonProfile.objects.create(bot_username=bot_username)
            self.stdout.write("Создан профиль бренда MAISON AURA.")
        elif refresh:
            profile = SalonProfile.objects.first()
            defaults = SalonProfile()
            profile.name = defaults.name
            profile.subtitle_ru = defaults.subtitle_ru
            profile.subtitle_uz = defaults.subtitle_uz
            profile.tagline_ru = defaults.tagline_ru
            profile.tagline_uz = defaults.tagline_uz
            profile.story_ru = defaults.story_ru
            profile.story_uz = defaults.story_uz
            profile.work_hours_ru = defaults.work_hours_ru
            profile.work_hours_uz = defaults.work_hours_uz
            profile.telegram_url = defaults.telegram_url
            profile.instagram_url = defaults.instagram_url
            if bot_username and not profile.bot_username:
                profile.bot_username = bot_username
            profile.save()
            self.stdout.write("Профиль бренда обновлён до MAISON AURA.")

        brand_services = [
            dict(
                name_ru="Авторская мужская стрижка",
                name_uz="Mualliflik erkaklar turmagi",
                description_ru="Диагностика формы, мытьё головы с массажем, точный срез и укладка премиум-стайлингом",
                description_uz="Shakl tahlili, bosh massaji bilan yuvish, aniq kesim va premium stayling",
                badge_ru="Signature",
                badge_uz="Signature",
                category="men",
                price=150000,
                duration_minutes=45,
                is_featured=True,
                sort_order=1,
            ),
            dict(
                name_ru="Королевское бритьё и борода",
                name_uz="Qirollik soqol parvarishi",
                description_ru="Геометрия бороды, распаривание горячим полотенцем, бритьё и арома-уход маслами",
                description_uz="Soqol geometriyasi, issiq sochiq rituali, qirqish va efir moylari parvarishi",
                badge_ru="Ритуал",
                badge_uz="Ritual",
                category="men",
                price=110000,
                duration_minutes=30,
                is_featured=False,
                sort_order=2,
            ),
            dict(
                name_ru="Женская стрижка & стайлинг",
                name_uz="Ayollar turmagi va ukladka",
                description_ru="Индивидуальный подбор силуэта, уход-реконструкция и салонная укладка Dyson",
                description_uz="Yuz tuzilishiga mos siluet, tiklovchi parvarish va Dyson ukladkasi",
                badge_ru="Top Choice",
                badge_uz="Top Choice",
                category="women",
                price=220000,
                duration_minutes=60,
                is_featured=True,
                sort_order=3,
            ),
            dict(
                name_ru="Сложное окрашивание Airtouch / Balayage",
                name_uz="Murakkab bo'yash Airtouch / Balayage",
                description_ru="Чистые плавные переходы цвета с многоступенчатой защитой структуры волос",
                description_uz="Soch tuzilishini himoyalagan holda mayin va toza rang o'tishlari",
                badge_ru="Atelier",
                badge_uz="Atelier",
                category="color",
                price=450000,
                duration_minutes=120,
                is_featured=True,
                sort_order=4,
            ),
            dict(
                name_ru="Шёлковый SPA-ритуал для волос",
                name_uz="Sochlar uchun ipak SPA-rituali",
                description_ru="Глубокое увлажнение, восстановление блеска и невесомая вечерняя укладка",
                description_uz="Chuqur namlantirish, tabiiy yaltiroqlik va yengil oqshom ukladkasi",
                badge_ru="",
                badge_uz="",
                category="care",
                price=190000,
                duration_minutes=45,
                is_featured=False,
                sort_order=5,
            ),
            dict(
                name_ru="Комплекс Gentleman (Стрижка + Борода)",
                name_uz="Gentleman kompleksi (Turmak + Soqol)",
                description_ru="Полный груминг-ритуал: стрижка, оформление бороды, тонизирующая маска и эспрессо",
                description_uz="To'liq gruming rituali: turmak, soqol shakllantirish, niqob va espresso",
                badge_ru="Выгода",
                badge_uz="Kompleks",
                category="men",
                price=230000,
                duration_minutes=75,
                is_featured=True,
                sort_order=6,
            ),
        ]

        if not Service.objects.exists():
            Service.objects.bulk_create([Service(**item) for item in brand_services])
            self.stdout.write("Добавлены фирменные услуги MAISON AURA.")
        elif refresh:
            existing = list(Service.objects.order_by("sort_order", "id"))
            for idx, svc in enumerate(existing):
                if idx < len(brand_services):
                    for field, val in brand_services[idx].items():
                        setattr(svc, field, val)
                    svc.save()
            for extra in brand_services[len(existing) :]:
                Service.objects.create(**extra)
            self.stdout.write("Услуги обновлены под стандарты бренда.")

        brand_masters = [
            dict(
                name_ru="Азиз Каримов",
                name_uz="Aziz Karimov",
                specialty_ru="Art-барбер • Архитектура стрижек и борода",
                specialty_uz="Art-barber • Turmak arxitekturasi va soqol",
                bio_ru="7 лет опыта. Стажировки в Стамбуле и Милане. Чистый фейд, классика и идеальные контуры.",
                bio_uz="7 yillik tajriba. Istanbul va Milanda malaka oshirgan. Aniq feyd, klassika va mukammal chiziqlar.",
                experience_years=7,
                rating="5.0",
                instagram_handle="@aziz.aura",
                sort_order=1,
            ),
            dict(
                name_ru="Мадина Рахимова",
                name_uz="Madina Rahimova",
                specialty_ru="Арт-директор • Колористика и женский зал",
                specialty_uz="Art-direktor • Koloristika va ayollar zali",
                bio_ru="9 лет опыта. Специалист по Airtouch, сложному блонду и деликатному восстановлению волос.",
                bio_uz="9 yillik tajriba. Airtouch, murakkab blond va sochni asrab tiklash bo'yicha mutaxassis.",
                experience_years=9,
                rating="5.0",
                instagram_handle="@madina.aura",
                sort_order=2,
            ),
            dict(
                name_ru="Тимур Алиев",
                name_uz="Timur Aliyev",
                specialty_ru="Старший стилист • Текстурные стрижки и уход",
                specialty_uz="Katta stilist • Teksturali turmaklar va parvarish",
                bio_ru="6 лет опыта. Современные подвижные формы, требующие минимум времени на укладку дома.",
                bio_uz="6 yillik tajriba. Uyda oson parvarishlanadigan zamonaviy va tabiiy shakllar ustasi.",
                experience_years=6,
                rating="4.9",
                instagram_handle="@timur.aura",
                sort_order=3,
            ),
        ]

        if not Master.objects.exists():
            Master.objects.bulk_create([Master(**item) for item in brand_masters])
            self.stdout.write("Добавлены мастера бренда.")
        elif refresh:
            existing_m = list(Master.objects.order_by("sort_order", "id"))
            for idx, mst in enumerate(existing_m):
                if idx < len(brand_masters):
                    for field, val in brand_masters[idx].items():
                        setattr(mst, field, val)
                    mst.save()
            self.stdout.write("Профили мастеров обновлены.")

        lookbook = [
            dict(
                title_ru="Architectural Skin Fade",
                title_uz="Architectural Skin Fade",
                category_ru="Мужской зал",
                category_uz="Erkaklar zali",
                description_ru="Чистый градиент и текстурная укладка матовой глиной",
                description_uz="Toza o'tish va mat gina bilan teksturali ukladka",
                static_image="brand/look-fade.jpg",
                sort_order=1,
            ),
            dict(
                title_ru="Silk Champagne Balayage",
                title_uz="Silk Champagne Balayage",
                category_ru="Колористика",
                category_uz="Koloristika",
                description_ru="Тёплый многогранный блонд с сохранением качества полотна",
                description_uz="Soch sifatini asragan holda iliq va yorqin blond",
                static_image="brand/look-balayage.jpg",
                sort_order=2,
            ),
            dict(
                title_ru="Gentleman Hot Towel Ritual",
                title_uz="Gentleman Hot Towel Ritual",
                category_ru="Барбер-ритуал",
                category_uz="Barber-ritual",
                description_ru="Точные линии бороды, пар и натуральные масла",
                description_uz="Aniq soqol chiziqlari, issiq bug' va tabiiy moylar",
                static_image="brand/look-beard.jpg",
                sort_order=3,
            ),
            dict(
                title_ru="Botanical Gloss Therapy",
                title_uz="Botanical Gloss Therapy",
                category_ru="Уход и форма",
                category_uz="Parvarish va shakl",
                description_ru="Зеркальный блеск и каскадная архитектура длины",
                description_uz="Oynadek yaltiroqlik va kaskad shakl arxitekturasi",
                static_image="brand/look-care.jpg",
                sort_order=4,
            ),
        ]

        if not GalleryItem.objects.exists():
            GalleryItem.objects.bulk_create([GalleryItem(**item) for item in lookbook])
            self.stdout.write("Создан фирменный лукбук.")
        elif refresh:
            existing_g = list(GalleryItem.objects.order_by("sort_order", "id"))
            for idx, item in enumerate(existing_g):
                if idx < len(lookbook):
                    for field, val in lookbook[idx].items():
                        setattr(item, field, val)
                    item.save()
            self.stdout.write("Лукбук обновлён фирменными работами.")

        brand_reviews = [
            dict(
                author_name="Рустам Х.",
                service_label="Gentleman комплекс • Азиз Каримов",
                text_ru="Редкое место, где сервис продуман до мелочей: тишина, хороший кофе, идеальный фейд без спешки. Напоминание в Telegram очень выручает.",
                text_uz="Mayda detallarigacha o'ylangan servis: sokin muhit, mazali qahva va shoshmasdan qilingan mukammal turmak. Telegram eslatmasi juda qulay.",
                rating=5,
                source_label="Telegram",
                is_published=True,
            ),
            dict(
                author_name="Нигора С.",
                service_label="Airtouch • Мадина Рахимова",
                text_ru="Делала сложное окрашивание у Мадины — оттенок получился невероятно дорогим и живым, волосы мягкие даже без утюжка.",
                text_uz="Madinada murakkab bo'yash qildirdim — rangi juda nafis va tabiiy chiqdi, sochlarim yumshoq va yaltiroq bo'lib qoldi.",
                rating=5,
                source_label="Instagram",
                is_published=True,
            ),
            dict(
                author_name="Джахонгир М.",
                service_label="Авторская стрижка • Тимур Алиев",
                text_ru="Записался за пару кликов на сайте, получил код брони сразу на экран. Форма стрижки держится отлично даже через 3 недели.",
                text_uz="Sayt orqali bir necha soniyada yozildim, bron kodi darhol chiqdi. Turmak shakli 3 haftadan keyin ham zo'r turibdi.",
                rating=5,
                source_label="Сайт",
                is_published=True,
            ),
        ]

        if not Review.objects.exists():
            Review.objects.bulk_create([Review(**item) for item in brand_reviews])
            self.stdout.write("Добавлены проверенные отзывы гостей.")
