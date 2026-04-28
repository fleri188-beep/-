from __future__ import annotations

import os
import uuid

from flask import current_app
from werkzeug.datastructures import FileStorage


ALLOWED_PHOTO_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def ensure_photos_directory() -> str:
    """
    Создает директорию для фотографий сотрудников, если ее еще нет.
    Возвращает абсолютный путь к папке.
    """
    photos_dir = os.path.join(current_app.root_path, "static", "photos")
    os.makedirs(photos_dir, exist_ok=True)
    return photos_dir


def get_photo_extension(filename: str) -> str:
    """
    Возвращает расширение файла в нижнем регистре.
    """
    return os.path.splitext(filename)[1].lower()


def is_allowed_photo(filename: str) -> bool:
    """
    Проверяет, допустимо ли расширение файла фотографии.
    """
    if not filename:
        return False
    return get_photo_extension(filename) in ALLOWED_PHOTO_EXTENSIONS


def generate_photo_filename(original_filename: str) -> str:
    """
    Генерирует уникальное имя файла для фотографии сотрудника.
    """
    extension = get_photo_extension(original_filename)
    return f"{uuid.uuid4().hex}{extension}"


def save_employee_photo(photo_file: FileStorage | None) -> str | None:
    """
    Сохраняет фотографию сотрудника в static/photos
    и возвращает имя сохраненного файла.
    """
    if photo_file is None or not photo_file.filename:
        return None

    if not is_allowed_photo(photo_file.filename):
        raise ValueError("Недопустимый формат файла фотографии.")

    photos_dir = ensure_photos_directory()
    filename = generate_photo_filename(photo_file.filename)
    file_path = os.path.join(photos_dir, filename)

    photo_file.save(file_path)
    return filename


def delete_employee_photo(filename: str | None) -> bool:
    """
    Удаляет фотографию сотрудника по имени файла.
    Возвращает True, если файл существовал и был удален.
    """
    if not filename:
        return False

    photos_dir = ensure_photos_directory()
    file_path = os.path.join(photos_dir, filename)

    if not os.path.exists(file_path):
        return False

    os.remove(file_path)
    return True


def replace_employee_photo(
    old_filename: str | None,
    new_photo_file: FileStorage | None,
) -> str | None:
    """
    Заменяет старую фотографию новой.
    Если новая фотография не передана, возвращает старое имя файла.
    """
    if new_photo_file is None or not new_photo_file.filename:
        return old_filename

    new_filename = save_employee_photo(new_photo_file)

    if old_filename and old_filename != new_filename:
        delete_employee_photo(old_filename)

    return new_filename


def get_photo_path(filename: str | None) -> str | None:
    """
    Возвращает абсолютный путь к файлу фотографии.
    """
    if not filename:
        return None

    photos_dir = ensure_photos_directory()
    return os.path.join(photos_dir, filename)


def photo_exists(filename: str | None) -> bool:
    """
    Проверяет, существует ли файл фотографии.
    """
    file_path = get_photo_path(filename)
    if not file_path:
        return False
    return os.path.exists(file_path)
