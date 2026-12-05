"""Консольный интерфейс (CLI) интернет-магазина Dota Shop."""

from auth import AuthService, UserRepository
from cart import CartService
from catalog import (
    CatalogRepository,
    HeroFilter,
    MaxPriceFilter,
    MinPriceFilter,
    RarityFilter,
)
from models import Item, Order, OrderStatus, User, UserRole
from notifications import Notifier
from orders import OrderRepository
from payment import PaymentProcessor
from promo import PromoService


class ShopCLI:
    """Управляет меню покупателя и панелью администратора в терминале."""

    def __init__(
        self,
        catalog: CatalogRepository,
        auth_service: AuthService,
        user_repository: UserRepository,
        cart_service: CartService,
        payment_processor: PaymentProcessor,
        promo_service: PromoService,
        order_repository: OrderRepository,
        notifier: Notifier,
    ) -> None:
        """Инициализирует CLI необходимыми сервисами и репозиториями."""
        self._catalog = catalog
        self._auth_service = auth_service
        self._users = user_repository
        self._cart_service = cart_service
        self._payment_processor = payment_processor
        self._promo_service = promo_service
        self._orders = order_repository
        self._notifier = notifier
        self._current_user: User | None = None

    def run(self) -> None:
        """Запускает главный цикл консольного приложения."""
        print("Добро пожаловать в Dota Shop!")
        is_running = True
        while is_running:
            if self._current_user is None:
                is_running = self._handle_auth_menu()
            elif self._current_user.role == UserRole.ADMIN:
                is_running = self._handle_admin_menu(self._current_user)
            else:
                is_running = self._handle_buyer_menu(self._current_user)
        print("До встречи!")

    def _handle_auth_menu(self) -> bool:
        """Отображает меню авторизации и обрабатывает выбор."""
        print("\n=== Dota Shop: Авторизация ===")
        print("1. Войти")
        print("2. Зарегистрироваться")
        print("0. Выход")
        choice = input("\nВыбор: ").strip()

        if choice == "1":
            self._do_login()
        elif choice == "2":
            self._do_register()
        elif choice == "0":
            return False
        else:
            print("Неверный выбор.")
        return True

    def _do_login(self) -> None:
        """Запрашивает логин и пароль для входа в аккаунт."""
        username = input("Логин: ").strip()
        password = input("Пароль: ").strip()
        result = self._auth_service.login(username, password)
        print(result.message)
        if result.success and result.user is not None:
            self._current_user = result.user

    def _do_register(self) -> None:
        """Запрашивает данные для регистрации нового покупателя."""
        username = input("Придумайте логин: ").strip()
        password = input("Придумайте пароль: ").strip()
        result = self._auth_service.register(username, password)
        print(result.message)
        if result.success and result.user is not None:
            self._current_user = result.user

    def _handle_buyer_menu(self, user: User) -> bool:
        """Отображает меню покупателя и обрабатывает выбранное действие."""
        count = user.cart.total_count()
        print(
            f"\n=== Dota Shop | {user.username} | "
            f"Баланс: {user.balance} | В корзине: {count} шт. ==="
        )
        print("1. Показать каталог")
        print("2. Фильтры и сортировка")
        print("3. Добавить в корзину")
        print("4. Показать корзину")
        print("5. Удалить из корзины")
        print("6. Изменить количество")
        print("7. Применить промокод")
        print("8. Управление балансом")
        print("9. Оплатить корзину")
        print("10. Мои заказы и инвентарь")
        print("11. Выйти из аккаунта")
        print("0. Выход из программы")
        choice = input("\nВыбор: ").strip()

        if choice == "1":
            self._print_items(self._catalog.get_all())
        elif choice == "2":
            self._show_filters_and_sort()
        elif choice == "3":
            self._do_add_to_cart(user)
        elif choice == "4":
            self._show_cart(user)
        elif choice == "5":
            self._do_remove_from_cart(user)
        elif choice == "6":
            self._do_change_quantity(user)
        elif choice == "7":
            self._do_apply_promo(user)
        elif choice == "8":
            self._handle_balance_menu(user)
        elif choice == "9":
            self._do_payment(user)
        elif choice == "10":
            self._show_user_orders(user)
        elif choice == "11":
            self._current_user = None
            print("Вы вышли из аккаунта.")
        elif choice == "0":
            return False
        else:
            print("Неверный выбор.")
        return True

    def _handle_admin_menu(self, user: User) -> bool:
        """Отображает панель администратора и обрабатывает выбор."""
        print(f"\n=== Dota Shop | Панель администратора ({user.username}) ===")
        print("1. Создать промокод")
        print("2. Показать все промокоды")
        print("3. Отключить промокод")
        print("4. Все заказы покупателей")
        print("5. Изменить статус заказа")
        print("6. Журнал уведомлений (Telegram-лог)")
        print("7. Выйти из аккаунта")
        print("0. Выход из программы")
        choice = input("\nВыбор: ").strip()

        if choice == "1":
            self._admin_create_promo(user)
        elif choice == "2":
            self._admin_show_promos()
        elif choice == "3":
            self._admin_deactivate_promo(user)
        elif choice == "4":
            self._admin_show_all_orders()
        elif choice == "5":
            self._admin_change_order_status(user)
        elif choice == "6":
            self._admin_show_logs()
        elif choice == "7":
            self._current_user = None
            print("Вы вышли из аккаунта администратора.")
        elif choice == "0":
            return False
        else:
            print("Неверный выбор.")
        return True

    def _print_items(self, items: list[Item]) -> None:
        """Выводит переданный список товаров в консоль."""
        if not items:
            print("Ничего не найдено.")
            return
        print("\nКаталог:")
        for item in items:
            print(
                f"[{item.id}] {item.name} | {item.hero} | {item.rarity} | {item.price}"
            )

    def _show_filters_and_sort(self) -> None:
        """Отображает меню фильтров и сортировки каталога."""
        print("\nФильтры и сортировка:")
        print("1. Фильтр по герою")
        print("2. Фильтр по редкости")
        print("3. Фильтр по минимальной цене")
        print("4. Фильтр по максимальной цене")
        print("5. Сортировка по цене (сначала дешёвые)")
        print("6. Сортировка по цене (сначала дорогие)")
        choice = input("Выбор: ").strip()

        if choice == "1":
            hero = input("Герой: ").strip()
            self._print_items(self._catalog.filter(HeroFilter(hero)))
        elif choice == "2":
            rarity = input("Редкость: ").strip()
            self._print_items(self._catalog.filter(RarityFilter(rarity)))
        elif choice == "3":
            self._apply_price_filter(is_max=False)
        elif choice == "4":
            self._apply_price_filter(is_max=True)
        elif choice == "5":
            self._print_items(self._catalog.sort_by_price(descending=False))
        elif choice == "6":
            self._print_items(self._catalog.sort_by_price(descending=True))
        else:
            print("Неверный выбор.")

    def _apply_price_filter(self, is_max: bool) -> None:
        """Считывает цену и применяет фильтр минимума или максимума."""
        prompt = "Максимальная цена: " if is_max else "Минимальная цена: "
        try:
            price = float(input(prompt).strip())
        except ValueError:
            print("Некорректная цена.")
            return
        item_filter = MaxPriceFilter(price) if is_max else MinPriceFilter(price)
        self._print_items(self._catalog.filter(item_filter))

    def _do_add_to_cart(self, user: User) -> None:
        """Добавляет выбранный товар в корзину и сохраняет её в БД."""
        try:
            item_id = int(input("ID товара: ").strip())
        except ValueError:
            print("Некорректный ID.")
            return

        if self._cart_service.add_item(user.cart, item_id):
            self._users.save(user)
            item = self._catalog.find_by_id(item_id)
            if item is not None:
                print(f"{item.name} добавлен в корзину.")
        else:
            print("Товар не найден.")

    def _show_cart(self, user: User) -> None:
        """Отображает содержимое корзины и итоговую сумму со скидкой."""
        items = self._cart_service.get_items(user.cart)
        if not items:
            print("Корзина пуста.")
            return
        print("\nКорзина:")
        for item, quantity in items:
            line_total = round(item.price * quantity, 2)
            print(f"- [{item.id}] {item.name} x{quantity} = {line_total}")

        subtotal = self._cart_service.calculate_subtotal(user.cart)
        discount_percent = 0.0
        if user.cart.promo_code is not None:
            promo = self._promo_service.get_active_promo(user.cart.promo_code)
            if promo is not None:
                discount_percent = promo.discount_percent
                print(f"Промокод: {promo.code} (-{promo.discount_percent}%)")
        total = self._cart_service.calculate_total(user.cart, discount_percent)
        if discount_percent > 0:
            print(f"Сумма без скидки: {subtotal}")
        print(f"Итого к оплате: {total}")

    def _do_remove_from_cart(self, user: User) -> None:
        """Удаляет товар из корзины по ID и обновляет БД."""
        try:
            item_id = int(input("ID товара: ").strip())
        except ValueError:
            print("Некорректный ID.")
            return

        if self._cart_service.remove_item(user.cart, item_id):
            self._users.save(user)
            print("Товар удалён.")
        else:
            print("Товара нет в корзине.")

    def _do_change_quantity(self, user: User) -> None:
        """Изменяет количество выбранного товара в корзине и обновляет БД."""
        try:
            item_id = int(input("ID товара: ").strip())
            quantity = int(input("Новое количество: ").strip())
        except ValueError:
            print("Некорректный ввод.")
            return

        if self._cart_service.change_quantity(user.cart, item_id, quantity):
            self._users.save(user)
            print("Количество обновлено.")
        else:
            print("Товара нет в корзине.")

    def _do_apply_promo(self, user: User) -> None:
        """Проверяет и привязывает активный промокод к корзине в БД."""
        code = input("Введите промокод: ").strip()
        promo = self._promo_service.get_active_promo(code)
        if promo is None:
            print("Промокод не найден или отключён.")
            return
        user.cart.promo_code = promo.code
        self._users.save(user)
        print(f"Промокод {promo.code} применён! Скидка: {promo.discount_percent}%.")

    def _handle_balance_menu(self, user: User) -> None:
        """Показывает подменю пополнения и обнуления баланса с записью в БД."""
        print(f"\nТекущий баланс: {user.balance}")
        print("1. Пополнить баланс")
        print("2. Обнулить баланс")
        choice = input("Выбор: ").strip()

        if choice == "1":
            try:
                amount = float(input("Сумма пополнения: ").strip())
            except ValueError:
                print("Некорректная сумма.")
                return
            if user.deposit(amount):
                self._users.save(user)
                print(f"Баланс пополнен. Текущий баланс: {user.balance}")
            else:
                print("Сумма должна быть положительной.")
        elif choice == "2":
            user.reset_balance()
            self._users.save(user)
            print("Баланс обнулён. Текущий баланс: 0.0")
        else:
            print("Неверный выбор.")

    def _do_payment(self, user: User) -> None:
        """Запускает оплату корзины и печатает результат."""
        result = self._payment_processor.process_payment(user)
        print(f"\n{result.message}")
        if result.success and result.order is not None:
            print(f"Номер заказа: #{result.order.id}")
            print(f"Трек-номер: {result.order.track_number}")
            print(f"Списано: {result.total}")
            print(f"Остаток: {result.remaining_balance}")

    def _show_user_orders(self, user: User) -> None:
        """Выводит инвентарь купленных предметов и историю заказов."""
        print("\nВаш инвентарь:")
        if not user.inventory:
            print("Инвентарь пока пуст.")
        else:
            for item in user.inventory:
                print(f"- {item.name} ({item.hero}, {item.rarity})")

        orders = self._orders.get_by_username(user.username)
        if not orders:
            print("\nВы ещё не совершали покупок.")
            return
        print("\nВаши заказы:")
        for order in orders:
            self._print_order(order)

    def _print_order(self, order: Order) -> None:
        """Печатает подробную информацию об одном заказе."""
        date_str = order.created_at.strftime("%d.%m.%Y %H:%M")
        print(f"\nЗаказ #{order.id} | Покупатель: {order.username} | Дата: {date_str}")
        print(f"Статус: {order.status.value} | Трек-номер: {order.track_number}")
        for item in order.items:
            print(f"  - {item.item_name} x{item.quantity} = {item.subtotal()}")
        if order.promo_code is not None:
            print(f"  Промокод: {order.promo_code} (-{order.discount_percent}%)")
        print(f"  Итого: {order.total}")

    def _admin_create_promo(self, admin: User) -> None:
        """Создаёт новый промокод по вводу администратора."""
        code = input("Текст промокода: ").strip()
        try:
            discount = float(input("Процент скидки (1-90): ").strip())
        except ValueError:
            print("Некорректный процент скидки.")
            return
        success, message = self._promo_service.create_promo(code, discount)
        print(message)
        if success:
            self._notifier.notify(
                f"Администратор создал промокод {code.upper()} (-{discount}%).",
                event_type="promo_created",
                user_id=admin.id,
            )

    def _admin_show_promos(self) -> None:
        """Выводит таблицу всех промокодов и их статусов."""
        promos = self._promo_service.get_all()
        if not promos:
            print("\nПромокодов пока нет.")
            return
        print("\nПромокоды:")
        for promo in promos:
            status = "активен" if promo.is_active else "отключён"
            print(f"- {promo.code} | -{promo.discount_percent}% | {status}")

    def _admin_deactivate_promo(self, admin: User) -> None:
        """Отключает выбранный промокод."""
        code = input("Код промокода для отключения: ").strip()
        if self._promo_service.deactivate_promo(code):
            print(f"Промокод {code.upper()} отключён.")
            self._notifier.notify(
                f"Администратор отключил промокод {code.upper()}.",
                event_type="promo_deactivated",
                user_id=admin.id,
            )
        else:
            print("Активный промокод с таким кодом не найден.")

    def _admin_show_all_orders(self) -> None:
        """Выводит все заказы всех покупателей."""
        orders = self._orders.get_all()
        if not orders:
            print("\nЗаказов пока нет.")
            return
        print("\nВсе заказы магазина:")
        for order in orders:
            self._print_order(order)

    def _admin_change_order_status(self, admin: User) -> None:
        """Обновляет статус выбранного заказа и сохраняет уведомление."""
        try:
            order_id = int(input("ID заказа: ").strip())
        except ValueError:
            print("Некорректный ID заказа.")
            return

        print("Новый статус:")
        print("1. Оплачен")
        print("2. Собран")
        print("3. Передан в инвентарь")
        status_map = {
            "1": OrderStatus.PAID,
            "2": OrderStatus.PACKED,
            "3": OrderStatus.DELIVERED,
        }
        choice = input("Выбор: ").strip()
        new_status = status_map.get(choice)
        if new_status is None:
            print("Неверный выбор статуса.")
            return

        updated = self._orders.update_status(order_id, new_status)
        if updated is None:
            print("Заказ с таким ID не найден.")
            return

        print(f"Статус заказа #{updated.id} изменён на «{updated.status.value}».")
        self._notifier.notify(
            f"Заказ #{updated.id} ({updated.track_number}) получил статус "
            f"«{updated.status.value}». "
            f"Уведомление отправлено {updated.username}.",
            event_type="order_status_changed",
            user_id=admin.id,
        )

    def _admin_show_logs(self) -> None:
        """Выводит ленту уведомлений из PostgreSQL."""
        logs = self._notifier.get_logs()
        if not logs:
            print("\nЖурнал уведомлений пуст.")
            return
        print("\nЖурнал уведомлений (Telegram-лог):")
        for entry in logs:
            print(entry)
