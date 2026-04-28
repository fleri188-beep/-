from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import (
    BooleanField,
    PasswordField,
    SelectField,
    SelectMultipleField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.fields.datetime import DateField
from wtforms.validators import DataRequired, Length, Optional


class LoginForm(FlaskForm):
    username = StringField(
        "Логин",
        validators=[
            DataRequired(message="Введите логин."),
            Length(max=100, message="Логин не должен превышать 100 символов."),
        ],
    )
    password = PasswordField(
        "Пароль",
        validators=[
            DataRequired(message="Введите пароль."),
            Length(max=128, message="Пароль не должен превышать 128 символов."),
        ],
    )
    submit = SubmitField("Войти")


class EmployeeForm(FlaskForm):
    full_name = StringField(
        "ФИО сотрудника",
        validators=[
            DataRequired(message="Введите ФИО сотрудника."),
            Length(max=255, message="ФИО не должно превышать 255 символов."),
        ],
    )
    position = StringField(
        "Должность",
        validators=[
            DataRequired(message="Введите должность."),
            Length(max=255, message="Должность не должна превышать 255 символов."),
        ],
    )
    department = StringField(
        "Подразделение",
        validators=[
            DataRequired(message="Введите подразделение."),
            Length(max=255, message="Название подразделения не должно превышать 255 символов."),
        ],
    )
    employee_code = StringField(
        "Табельный номер / код сотрудника",
        validators=[
            DataRequired(message="Введите код сотрудника."),
            Length(max=100, message="Код сотрудника не должен превышать 100 символов."),
        ],
    )
    photo = FileField(
        "Фотография сотрудника",
        validators=[
            Optional(),
            FileAllowed(
                ["jpg", "jpeg", "png", "webp"],
                "Разрешены только изображения форматов JPG, JPEG, PNG, WEBP.",
            ),
        ],
    )
    is_active = BooleanField("Сотрудник активен", default=True)
    submit = SubmitField("Сохранить")


class RoomForm(FlaskForm):
    name = StringField(
        "Название помещения",
        validators=[
            DataRequired(message="Введите название помещения."),
            Length(max=255, message="Название помещения не должно превышать 255 символов."),
        ],
    )
    room_code = StringField(
        "Код / номер помещения",
        validators=[
            DataRequired(message="Введите код помещения."),
            Length(max=100, message="Код помещения не должен превышать 100 символов."),
        ],
    )
    description = TextAreaField(
        "Описание",
        validators=[
            Optional(),
            Length(max=1000, message="Описание не должно превышать 1000 символов."),
        ],
    )
    submit = SubmitField("Сохранить")


class AccessRightForm(FlaskForm):
    employee_id = SelectField(
        "Сотрудник",
        coerce=int,
        validators=[DataRequired(message="Выберите сотрудника.")],
    )
    room_ids = SelectMultipleField(
        "Доступные помещения",
        coerce=int,
        validators=[DataRequired(message="Выберите хотя бы одно помещение.")],
    )
    submit = SubmitField("Назначить доступ")


class QRCheckForm(FlaskForm):
    qr_token = StringField(
        "QR-код / токен",
        validators=[
            Optional(),
            Length(max=255, message="Значение QR-кода не должно превышать 255 символов."),
        ],
    )
    qr_image = FileField(
        "Изображение QR-кода",
        validators=[
            Optional(),
            FileAllowed(
                ["jpg", "jpeg", "png", "webp"],
                "Разрешены изображения QR-кода форматов JPG, JPEG, PNG, WEBP.",
            ),
        ],
    )
    room_id = SelectField(
        "Помещение",
        coerce=int,
        validators=[DataRequired(message="Выберите помещение.")],
    )
    submit = SubmitField("Проверить доступ")

    def validate(self, extra_validators=None):
        is_valid = super().validate(extra_validators=extra_validators)
        if not is_valid:
            return False

        token = (self.qr_token.data or "").strip()
        has_image = bool(self.qr_image.data and getattr(self.qr_image.data, "filename", ""))

        if token or has_image:
            return True

        error_message = "Введите QR-токен вручную или загрузите изображение с QR-кодом."
        self.qr_token.errors.append(error_message)
        self.qr_image.errors.append(error_message)
        return False


class EventLogFilterForm(FlaskForm):
    employee_id = SelectField(
        "Сотрудник",
        coerce=int,
        validators=[Optional()],
        default=0,
    )
    room_id = SelectField(
        "Помещение",
        coerce=int,
        validators=[Optional()],
        default=0,
    )
    result = SelectField(
        "Результат",
        choices=[
            ("", "Все"),
            ("allowed", "Разрешено"),
            ("denied", "Запрещено"),
            ("error", "Ошибка"),
        ],
        validators=[Optional()],
    )
    date_from = DateField(
        "Дата с",
        validators=[Optional()],
        format="%Y-%m-%d",
    )
    date_to = DateField(
        "Дата по",
        validators=[Optional()],
        format="%Y-%m-%d",
    )
    submit = SubmitField("Применить фильтр")

    def validate(self, extra_validators=None):
        is_valid = super().validate(extra_validators=extra_validators)
        if not is_valid:
            return False

        if self.date_from.data and self.date_to.data and self.date_from.data > self.date_to.data:
            self.date_to.errors.append("Конечная дата не может быть раньше начальной.")
            return False

        return True
