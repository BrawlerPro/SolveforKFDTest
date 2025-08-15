from __future__ import annotations
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Dict, List, Optional, Set


# ---------------- Данные о книгах -----------------
@dataclass
class Book:
    title: str
    author: str
    isbn: str
    genre: str
    available: bool = True

@dataclass
class BorrowingRecord:
    user_id: str
    isbn: str
    borrowed_on: date
    due_on: date
    returned_on: Optional[date] = None

    @property
    def is_overdue(self) -> bool:
        return self.returned_on is None and date.today() > self.due_on

# ------------- Пользователи -----------------
class User:
    def __init__(self, name: str, user_id: str, email: str):
        self.name = name
        self.user_id = user_id
        self.email = email
        self.borrowed: List[str] = []  # хранит ISBN взятых книг

    # Переопределяются в наследниках
    def max_books(self) -> int: raise NotImplementedError
    def borrow_days(self) -> int: raise NotImplementedError

    def can_borrow(self) -> bool:
        return len(self.borrowed) < self.max_books()

class Student(User):
    def max_books(self) -> int: return 3
    def borrow_days(self) -> int: return 14

class Faculty(User):
    def max_books(self) -> int: return 10
    def borrow_days(self) -> int: return 30

class Guest(User):
    def max_books(self) -> int: return 1
    def borrow_days(self) -> int: return 7

# ------------------- Бмблеотека --------------------
class Library:
    def __init__(self):
        self.books: Dict[str, Book] = {}        # ISBN -> Book (O(1))
        self.users: Dict[str, User] = {}        # user_id -> User (O(1))
        self.history: List[BorrowingRecord] = []  # упорядоченные события
        self.genres: Set[str] = set()           # уникальные жанры

    # --- Книги ---
    def add_book(self, title: str, author: str, isbn: str, genre: str) -> None:
        if isbn in self.books:
            raise ValueError("Книга с таким ISBN уже существует")
        self.books[isbn] = Book(title, author, isbn, genre)
        self.genres.add(genre)

    def remove_book(self, isbn: str) -> bool:
        book = self.books.get(isbn)
        if not book:
            return False
        # запрещаем удалять, если книга на руках
        if not book.available:
            return False
        del self.books[isbn]
        # жанр оставляем в set  - не критично
        return True

    def find_book(self, isbn: str) -> Optional[Book]:
        return self.books.get(isbn)

    def search_books(self, query: str) -> List[Book]:
        q = query.strip().lower()
        if not q:
            return []
        def match(b: Book) -> bool:
            return q in b.title.lower() or q in b.author.lower() or q in b.isbn.lower()
        return [b for b in self.books.values() if match(b)]

    # --- Пользователи ---
    def register_user(self, name: str, user_id: str, email: str, user_type: str) -> None:
        if user_id in self.users:
            raise ValueError("Пользователь с таким ID уже существует")
        t = user_type.strip().lower()
        if t == "student": u = Student(name, user_id, email)
        elif t == "faculty": u = Faculty(name, user_id, email)
        elif t == "guest": u = Guest(name, user_id, email)
        else:
            raise ValueError("Неизвестный тип пользователя: используйте Student/Faculty/Guest")
        self.users[user_id] = u

    def find_user(self, user_id: str) -> Optional[User]:
        return self.users.get(user_id)

    # --- Операции ---
    def borrow_book(self, user_id: str, isbn: str) -> bool:
        user = self.users.get(user_id)
        book = self.books.get(isbn)
        if not user or not book:
            return False
        if not book.available:
            return False
        if not user.can_borrow():
            return False
        book.available = False
        user.borrowed.append(isbn)
        today = date.today()
        rec = BorrowingRecord(user_id, isbn, today, today + timedelta(days=user.borrow_days()))
        self.history.append(rec)
        return True

    def return_book(self, user_id: str, isbn: str) -> bool:
        user = self.users.get(user_id)
        book = self.books.get(isbn)
        if not user or not book:
            return False
        if isbn not in user.borrowed:
            return False
        # найдём активную запись и закроем её
        for rec in reversed(self.history):  # быстрее найти последнюю выдачу
            if rec.user_id == user_id and rec.isbn == isbn and rec.returned_on is None:
                rec.returned_on = date.today()
                break
        else:
            return False
        user.borrowed.remove(isbn)
        book.available = True
        return True

    def get_overdue(self) -> List[BorrowingRecord]:
        return [r for r in self.history if r.is_overdue]

# --------------- Консольное меню -------------------
class ConsoleApp:
    def __init__(self, lib: Library):
        self.lib = lib

    def run(self):
        while True:
            print("\n=== БИБЛИОТЕКА ===")
            print("1. Управление книгами")
            print("2. Управление пользователями")
            print("3. Выдать книгу")
            print("4. Принять книгу (возврат)")
            print("5. Поиск книг")
            print("6. Просроченные возвраты")
            print("7. Показать все книги")
            print("8. Показать всех пользователей")
            print("9. Заполнить тестовыми данными")
            print("0. Выход")
            choice = input("Ваш выбор: ").strip()
            try:
                if choice == "1": self.menu_books()
                elif choice == "2": self.menu_users()
                elif choice == "3": self.ui_borrow()
                elif choice == "4": self.ui_return()
                elif choice == "5": self.ui_search()
                elif choice == "6": self.ui_overdue()
                elif choice == "7": self.ui_list_books()
                elif choice == "8": self.ui_list_users()
                elif choice == "9": self.seed()
                elif choice == "0":
                    print("До встречи!")
                    return
                else:
                    print("Неверный пункт меню.")
            except ValueError as e:
                print(f"Ошибка: {e}")

    # --- Книги ---
    def menu_books(self):
        print("\n- Управление книгами -")
        print("1) Добавить книгу")
        print("2) Удалить книгу")
        print("3) Назад")
        c = input("Ваш выбор: ").strip()
        if c == "1":
            title = input("Название: ")
            author = input("Автор: ")
            isbn = input("ISBN: ")
            genre = input("Жанр: ")
            self.lib.add_book(title, author, isbn, genre)
            print("Книга добавлена.")
        elif c == "2":
            isbn = input("ISBN для удаления: ")
            ok = self.lib.remove_book(isbn)
            print("Удалено." if ok else "Не удалось удалить (возможно, нет книги или она на руках).")
        else:
            return

    # --- Пользователи ---
    def menu_users(self):
        print("\n - Управление пользователями  -")
        print("1) Зарегистрировать пользователя")
        print("2) Найти пользователя")
        print("3) Назад")
        c = input("Ваш выбор: ").strip()
        if c == "1":
            name = input("Имя: ")
            uid = input("ID: ")
            email = input("Email: ")
            utype = input("Тип (Student/Faculty/Guest): ")
            self.lib.register_user(name, uid, email, utype)
            print("Пользователь зарегистрирован.")
        elif c == "2":
            uid = input("Введите ID: ")
            u = self.lib.find_user(uid)
            if u:
                print(f"Найден: {u.name} ({u.__class__.__name__}), взято книг: {len(u.borrowed)}")
            else:
                print("Пользователь не найден.")
        else:
            return

    # --- Выдача/возврат ---
    def ui_borrow(self):
        uid = input("ID пользователя: ")
        isbn = input("ISBN книги: ")
        ok = self.lib.borrow_book(uid, isbn)
        if ok:
            u = self.lib.find_user(uid)
            b = self.lib.find_book(isbn)
            due = self._last_due(uid, isbn)
            print(f"Выдано: '{b.title}' пользователю {u.name}. Вернуть до {due}.")
        else:
            print("Не удалось выдать (проверьте доступность книги, лимит пользователя и корректность ID/ISBN).")

    def ui_return(self):
        uid = input("ID пользователя: ")
        isbn = input("ISBN книги: ")
        ok = self.lib.return_book(uid, isbn)
        print("Книга принята. Спасибо!" if ok else "Не удалось оформить возврат.")

    # --- Поиск/Списки ---
    def ui_search(self):
        q = input("Поиск по названию/автору/ISBN: ")
        res = self.lib.search_books(q)
        if not res:
            print("Ничего не найдено.")
            return
        for b in res:
            status = "в наличии" if b.available else "на руках"
            print(f"- {b.title}  - {b.author} [ISBN {b.isbn}] ({b.genre}, {status})")

    def ui_overdue(self):
        over = self.lib.get_overdue()
        if not over:
            print("Просроченных нет. Отлично!")
            return
        print("Просроченные возвраты:")
        for r in over:
            u = self.lib.find_user(r.user_id)
            b = self.lib.find_book(r.isbn)
            days = (date.today() - r.due_on).days
            print(f"- {u.name} держит '{b.title}' (ISBN {b.isbn}), просрочено на {days} дн., срок был {r.due_on}")

    def ui_list_books(self):
        if not self.lib.books:
            print("Книг пока нет.")
            return
        for b in self.lib.books.values():
            status = "в наличии" if b.available else "на руках"
            print(f"- {b.title}  - {b.author} [ISBN {b.isbn}] ({b.genre}, {status})")

    def ui_list_users(self):
        if not self.lib.users:
            print("Пользователей пока нет.")
            return
        for u in self.lib.users.values():
            print(f"- {u.name} ({u.__class__.__name__})  - ID {u.user_id}, взято: {len(u.borrowed)}")

    # --- Сервис ---
    def _last_due(self, uid: str, isbn: str) -> Optional[date]:
        for r in reversed(self.lib.history):
            if r.user_id == uid and r.isbn == isbn and r.returned_on is None:
                return r.due_on
        return None

    def seed(self):
        # Книги
        try:
            self.lib.add_book("Чистый код", "Р. Мартин", "9780132350884", "IT")
            self.lib.add_book("Гарри Поттер и философский камень", "Дж. Роулинг", "9780747532699",
                              "Фэнтези")
            self.lib.add_book("Преступление и наказание", "Ф. Достоевский", "9780140449136",
                              "Классика")
        except ValueError:
            pass
        # Пользователи
        try:
            self.lib.register_user("Иван Петров", "u1", "ivan@example.com", "Student")
            self.lib.register_user("Анна Смирнова", "u2", "anna@example.com", "Faculty")
            self.lib.register_user("Гость", "u3", "guest@example.com", "Guest")
        except ValueError:
            pass
        print("Добавлены тестовые книги и пользователи.")

if __name__ == "__main__":
    app = ConsoleApp(Library())
    app.run()