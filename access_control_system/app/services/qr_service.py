from __future__ import annotations

import os
import uuid

import cv2
import numpy as np
import qrcode
from flask import current_app
from werkzeug.datastructures import FileStorage


QR_FILE_EXTENSION = ".png"


def ensure_qr_directory() -> str:
    """
    Создает директорию для QR-кодов, если ее еще нет.
    Возвращает абсолютный путь к папке.
    """
    qr_dir = os.path.join(current_app.root_path, "static", "qr_codes")
    os.makedirs(qr_dir, exist_ok=True)
    return qr_dir


def generate_qr_token() -> str:
    """
    Генерирует уникальный токен для QR-кода сотрудника.
    """
    return uuid.uuid4().hex


def generate_qr_filename(qr_token: str) -> str:
    """
    Формирует имя файла QR-кода на основе токена.
    """
    return f"{qr_token}{QR_FILE_EXTENSION}"


def create_qr_image(qr_token: str):
    """
    Создает объект изображения QR-кода по переданному токену.
    """
    return qrcode.make(qr_token)


def save_qr_code(qr_token: str) -> str:
    """
    Генерирует и сохраняет QR-код в static/qr_codes.
    Возвращает имя сохраненного файла.
    """
    qr_dir = ensure_qr_directory()
    filename = generate_qr_filename(qr_token)
    file_path = os.path.join(qr_dir, filename)

    qr_image = create_qr_image(qr_token)
    qr_image.save(file_path)

    return filename


def create_employee_qr() -> tuple[str, str]:
    """
    Создает новый QR-код для сотрудника.
    Возвращает кортеж:
    (qr_token, qr_filename)
    """
    qr_token = generate_qr_token()
    qr_filename = save_qr_code(qr_token)
    return qr_token, qr_filename


def get_qr_path(filename: str | None) -> str | None:
    """
    Возвращает абсолютный путь к файлу QR-кода.
    """
    if not filename:
        return None

    qr_dir = ensure_qr_directory()
    return os.path.join(qr_dir, filename)


def qr_exists(filename: str | None) -> bool:
    """
    Проверяет, существует ли файл QR-кода.
    """
    file_path = get_qr_path(filename)
    if not file_path:
        return False
    return os.path.exists(file_path)


def delete_qr_code(filename: str | None) -> bool:
    """
    Удаляет файл QR-кода.
    Возвращает True, если файл существовал и был удален.
    """
    file_path = get_qr_path(filename)
    if not file_path or not os.path.exists(file_path):
        return False

    os.remove(file_path)
    return True


def regenerate_employee_qr(old_filename: str | None = None) -> tuple[str, str]:
    """
    Перегенерирует QR-код сотрудника.
    При наличии старого файла сначала удаляет его.
    Возвращает новый кортеж:
    (qr_token, qr_filename)
    """
    if old_filename:
        delete_qr_code(old_filename)

    return create_employee_qr()


def decode_qr_image(image_bytes: bytes) -> str | None:
    """
    Распознает QR-код из бинарного содержимого изображения.
    Возвращает расшифрованное значение или None, если QR-код не найден.
    """
    if not image_bytes:
        return None

    image_array = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

    if image is None:
        return None

    detector = cv2.QRCodeDetector()
    decoded_text, _, _ = detector.detectAndDecode(image)
    decoded_text = decoded_text.strip() if decoded_text else ""

    if decoded_text:
        return decoded_text

    is_detected, decoded_texts, _, _ = detector.detectAndDecodeMulti(image)
    if not is_detected:
        return None

    for text in decoded_texts or []:
        normalized = text.strip()
        if normalized:
            return normalized

    return None


def decode_qr_from_upload(file_storage: FileStorage | None) -> str | None:
    """
    Читает загруженное изображение и пытается извлечь из него QR-токен.
    """
    if file_storage is None or not file_storage.filename:
        return None

    image_bytes = file_storage.read()
    file_storage.stream.seek(0)
    return decode_qr_image(image_bytes)
