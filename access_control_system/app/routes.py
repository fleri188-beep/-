from __future__ import annotations

from datetime import datetime
from functools import wraps

from flask import Blueprint, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.forms import (
    AccessRightForm,
    EmployeeForm,
    EventLogFilterForm,
    LoginForm,
    QRCheckForm,
    RoomForm,
)
from app.models import AccessRight, Employee, EventLog, Room, User, db
from app.services.access_service import (
    employee_has_access,
    get_employee_access_room_ids,
    set_employee_access,
)
from app.services.log_service import create_event_log, filter_events, get_recent_events
from app.services.photo_service import delete_employee_photo, replace_employee_photo, save_employee_photo
from app.services.qr_service import (
    create_employee_qr,
    decode_qr_from_upload,
    delete_qr_code,
    get_qr_path,
    regenerate_employee_qr as regenerate_employee_qr_assets,
)


bp = Blueprint("main", __name__)


def admin_required(view_func):
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("main.login"))

        if not current_user.is_admin():
            flash("Доступ разрешен только администратору.", "danger")
            return redirect(url_for("main.index"))

        return view_func(*args, **kwargs)

    return wrapped_view


def parse_query_date(value: str | None):
    if not value:
        return None

    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def fill_access_form_choices(form: AccessRightForm) -> None:
    employees = Employee.query.order_by(Employee.full_name.asc()).all()
    rooms = Room.query.order_by(Room.name.asc()).all()

    form.employee_id.choices = [(employee.id, employee.full_name) for employee in employees]
    form.room_ids.choices = [(room.id, f"{room.name} ({room.room_code})") for room in rooms]


def fill_qr_check_form_choices(form: QRCheckForm) -> None:
    rooms = Room.query.order_by(Room.name.asc()).all()
    form.room_id.choices = [(room.id, f"{room.name} ({room.room_code})") for room in rooms]


def fill_log_filter_form_choices(form: EventLogFilterForm) -> None:
    employees = Employee.query.order_by(Employee.full_name.asc()).all()
    rooms = Room.query.order_by(Room.name.asc()).all()

    form.employee_id.choices = [(0, "Все")] + [(employee.id, employee.full_name) for employee in employees]
    form.room_id.choices = [(0, "Все")] + [(room.id, f"{room.name} ({room.room_code})") for room in rooms]


@bp.route("/")
@login_required
def index():
    employees_count = Employee.query.count()
    rooms_count = Room.query.count()
    access_rights_count = AccessRight.query.count()
    event_logs_count = EventLog.query.count()

    return render_template(
        "index.html",
        employees_count=employees_count,
        rooms_count=rooms_count,
        access_rights_count=access_rights_count,
        event_logs_count=event_logs_count,
        recent_events=get_recent_events(),
    )


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    form = LoginForm()

    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data.strip()).first()

        if user and user.check_password(form.password.data):
            login_user(user)
            flash("Вход выполнен успешно.", "success")
            return redirect(url_for("main.index"))

        flash("Неверный логин или пароль.", "danger")

    return render_template("login.html", form=form)


@bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Вы вышли из системы.", "info")
    return redirect(url_for("main.login"))


@bp.route("/employees")
@login_required
@admin_required
def employees():
    employees_list = Employee.query.order_by(Employee.full_name.asc()).all()
    return render_template("employees.html", employees=employees_list)


@bp.route("/employees/create", methods=["GET", "POST"])
@login_required
@admin_required
def create_employee():
    form = EmployeeForm()

    if form.validate_on_submit():
        employee_code = form.employee_code.data.strip()
        existing_employee = Employee.query.filter_by(employee_code=employee_code).first()

        if existing_employee:
            flash("Сотрудник с таким кодом уже существует.", "danger")
            return render_template("employee_form.html", form=form, title="Добавление сотрудника")

        photo_filename = save_employee_photo(form.photo.data)
        qr_token, qr_filename = create_employee_qr()

        employee = Employee(
            full_name=form.full_name.data.strip(),
            position=form.position.data.strip(),
            department=form.department.data.strip(),
            employee_code=employee_code,
            photo_filename=photo_filename,
            qr_token=qr_token,
            qr_filename=qr_filename,
            is_active=form.is_active.data,
        )

        db.session.add(employee)
        db.session.commit()

        flash("Сотрудник успешно добавлен. Персональный QR-код сформирован автоматически.", "success")
        return redirect(url_for("main.employees"))

    return render_template("employee_form.html", form=form, title="Добавление сотрудника")


@bp.route("/employees/<int:employee_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_employee(employee_id: int):
    employee = Employee.query.get_or_404(employee_id)
    form = EmployeeForm(obj=employee)

    if form.validate_on_submit():
        employee_code = form.employee_code.data.strip()
        existing_employee = Employee.query.filter(
            Employee.employee_code == employee_code,
            Employee.id != employee.id,
        ).first()

        if existing_employee:
            flash("Сотрудник с таким кодом уже существует.", "danger")
            return render_template(
                "employee_form.html",
                form=form,
                title="Редактирование сотрудника",
                employee=employee,
            )

        employee.full_name = form.full_name.data.strip()
        employee.position = form.position.data.strip()
        employee.department = form.department.data.strip()
        employee.employee_code = employee_code
        employee.is_active = form.is_active.data
        employee.photo_filename = replace_employee_photo(employee.photo_filename, form.photo.data)

        db.session.commit()

        flash("Данные сотрудника обновлены.", "success")
        return redirect(url_for("main.employees"))

    return render_template(
        "employee_form.html",
        form=form,
        title="Редактирование сотрудника",
        employee=employee,
    )


@bp.route("/employees/<int:employee_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_employee(employee_id: int):
    employee = Employee.query.get_or_404(employee_id)

    delete_employee_photo(employee.photo_filename)
    delete_qr_code(employee.qr_filename)

    db.session.delete(employee)
    db.session.commit()

    flash("Сотрудник удален.", "warning")
    return redirect(url_for("main.employees"))


@bp.route("/employees/<int:employee_id>/regenerate-qr", methods=["POST"])
@login_required
@admin_required
def regenerate_employee_qr(employee_id: int):
    employee = Employee.query.get_or_404(employee_id)
    employee.qr_token, employee.qr_filename = regenerate_employee_qr_assets(employee.qr_filename)
    db.session.commit()

    flash("QR-код сотрудника успешно перевыпущен.", "success")
    return redirect(url_for("main.employees"))


@bp.route("/employees/<int:employee_id>/download-qr")
@login_required
@admin_required
def download_employee_qr(employee_id: int):
    employee = Employee.query.get_or_404(employee_id)
    qr_path = get_qr_path(employee.qr_filename)

    if not qr_path:
        flash("QR-код для сотрудника не найден.", "danger")
        return redirect(url_for("main.employees"))

    try:
        return send_file(
            qr_path,
            mimetype="image/png",
            as_attachment=True,
            download_name=f"{employee.employee_code}_qr.png",
        )
    except FileNotFoundError:
        flash("Файл QR-кода отсутствует на диске.", "danger")
        return redirect(url_for("main.employees"))


@bp.route("/rooms")
@login_required
@admin_required
def rooms():
    rooms_list = Room.query.order_by(Room.name.asc()).all()
    return render_template("rooms.html", rooms=rooms_list)


@bp.route("/rooms/create", methods=["GET", "POST"])
@login_required
@admin_required
def create_room():
    form = RoomForm()

    if form.validate_on_submit():
        room_code = form.room_code.data.strip()
        existing_room = Room.query.filter_by(room_code=room_code).first()

        if existing_room:
            flash("Помещение с таким кодом уже существует.", "danger")
            return render_template("room_form.html", form=form, title="Добавление помещения")

        room = Room(
            name=form.name.data.strip(),
            room_code=room_code,
            description=form.description.data.strip() if form.description.data else None,
        )

        db.session.add(room)
        db.session.commit()

        flash("Помещение успешно добавлено.", "success")
        return redirect(url_for("main.rooms"))

    return render_template("room_form.html", form=form, title="Добавление помещения")


@bp.route("/rooms/<int:room_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_room(room_id: int):
    room = Room.query.get_or_404(room_id)
    form = RoomForm(obj=room)

    if form.validate_on_submit():
        room_code = form.room_code.data.strip()
        existing_room = Room.query.filter(
            Room.room_code == room_code,
            Room.id != room.id,
        ).first()

        if existing_room:
            flash("Помещение с таким кодом уже существует.", "danger")
            return render_template("room_form.html", form=form, title="Редактирование помещения", room=room)

        room.name = form.name.data.strip()
        room.room_code = room_code
        room.description = form.description.data.strip() if form.description.data else None

        db.session.commit()

        flash("Данные помещения обновлены.", "success")
        return redirect(url_for("main.rooms"))

    return render_template(
        "room_form.html",
        form=form,
        title="Редактирование помещения",
        room=room,
    )


@bp.route("/rooms/<int:room_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_room(room_id: int):
    room = Room.query.get_or_404(room_id)

    db.session.delete(room)
    db.session.commit()

    flash("Помещение удалено.", "warning")
    return redirect(url_for("main.rooms"))


@bp.route("/access-rights", methods=["GET", "POST"])
@login_required
@admin_required
def access_rights():
    form = AccessRightForm()
    fill_access_form_choices(form)

    if not form.employee_id.choices:
        flash("Сначала необходимо добавить сотрудников.", "warning")
    if not form.room_ids.choices:
        flash("Сначала необходимо добавить помещения.", "warning")

    selected_employee = None
    current_access_ids: list[int] = []

    employee_id_from_request = request.args.get("employee_id", type=int)
    if employee_id_from_request:
        selected_employee = Employee.query.get(employee_id_from_request)
        if selected_employee:
            current_access_ids = get_employee_access_room_ids(selected_employee.id)
            form.employee_id.data = selected_employee.id
            if request.method == "GET":
                form.room_ids.data = current_access_ids

    if form.validate_on_submit():
        selected_employee = Employee.query.get_or_404(form.employee_id.data)
        set_employee_access(selected_employee.id, form.room_ids.data)

        flash("Права доступа успешно обновлены.", "success")
        return redirect(url_for("main.access_rights", employee_id=selected_employee.id))

    employees_with_access = Employee.query.order_by(Employee.full_name.asc()).all()

    return render_template(
        "access_rights.html",
        form=form,
        selected_employee=selected_employee,
        current_access_ids=current_access_ids,
        employees_with_access=employees_with_access,
    )


@bp.route("/qr-check", methods=["GET", "POST"])
@login_required
def qr_check():
    form = QRCheckForm()
    fill_qr_check_form_choices(form)

    employee = None
    room = None
    access_result = None
    qr_value = None
    qr_source_label = None

    if form.validate_on_submit():
        qr_token = None

        manual = (form.qr_token.data or "").strip()
        camera = (request.form.get("qr_token_camera") or "").strip()

        if manual:
            qr_token = manual
            qr_source_label = "ручной ввод"

        elif camera:
            qr_token = camera
            qr_source_label = "камера"

        elif form.qr_image.data and form.qr_image.data.filename:
            qr_token = decode_qr_from_upload(form.qr_image.data) or ""
            qr_source_label = "загруженное изображение"

        if not qr_token:
            access_result = "error"
            create_event_log(
                result="error",
                room_id=form.room_id.data,
                details="Не удалось получить QR-код.",
            )
            flash("Не удалось получить QR-код.", "danger")
            return render_template(
                "qr_check.html",
                form=form,
                employee=employee,
                room=room,
                access_result=access_result,
                qr_value=qr_value,
                qr_source_label=qr_source_label,
            )

        qr_value = qr_token
        room = Room.query.get(form.room_id.data)

        if not room:
            access_result = "error"
            create_event_log(
                result="error",
                room_id=form.room_id.data,
                qr_token=qr_value,
                details="Помещение не найдено.",
            )
            flash("Выбранное помещение не найдено.", "danger")
            return render_template(
                "qr_check.html",
                form=form,
                employee=employee,
                room=room,
                access_result=access_result,
                qr_value=qr_value,
                qr_source_label=qr_source_label,
            )

        employee = Employee.query.filter_by(qr_token=qr_value).first()

        if not employee:
            access_result = "denied"
            create_event_log(
                result="denied",
                room_id=room.id,
                qr_token=qr_value,
                details="Сотрудник с таким QR-кодом не найден.",
            )
            flash("Сотрудник не найден. Доступ запрещен.", "danger")
            return render_template(
                "qr_check.html",
                form=form,
                employee=employee,
                room=room,
                access_result=access_result,
                qr_value=qr_value,
                qr_source_label=qr_source_label,
            )

        if not employee.is_active:
            access_result = "denied"
            create_event_log(
                result="denied",
                room_id=room.id,
                employee_id=employee.id,
                qr_token=qr_value,
                details="Учетная запись сотрудника неактивна.",
            )
            flash("Учетная запись сотрудника неактивна. Доступ запрещен.", "danger")
            return render_template(
                "qr_check.html",
                form=form,
                employee=employee,
                room=room,
                access_result=access_result,
                qr_value=qr_value,
                qr_source_label=qr_source_label,
            )

        if employee_has_access(employee.id, room.id):
            access_result = "allowed"
            create_event_log(
                result="allowed",
                room_id=room.id,
                employee_id=employee.id,
                qr_token=qr_value,
                details="Доступ разрешен.",
            )
            flash("Доступ разрешен.", "success")
        else:
            access_result = "denied"
            create_event_log(
                result="denied",
                room_id=room.id,
                employee_id=employee.id,
                qr_token=qr_value,
                details="У сотрудника нет прав доступа к помещению.",
            )
            flash("Доступ запрещен.", "danger")

    return render_template(
        "qr_check.html",
        form=form,
        employee=employee,
        room=room,
        access_result=access_result,
        qr_value=qr_value,
        qr_source_label=qr_source_label,
    )


@bp.route("/event-log", methods=["GET", "POST"])
@login_required
def event_log():
    form = EventLogFilterForm()
    fill_log_filter_form_choices(form)

    if request.method == "POST":
        if form.validate_on_submit():
            return redirect(
                url_for(
                    "main.event_log",
                    employee_id=form.employee_id.data or 0,
                    room_id=form.room_id.data or 0,
                    result=form.result.data or "",
                    date_from=form.date_from.data.isoformat() if form.date_from.data else "",
                    date_to=form.date_to.data.isoformat() if form.date_to.data else "",
                )
            )

        employee_id = form.employee_id.data or 0
        room_id = form.room_id.data or 0
        result = form.result.data or ""
        date_from = form.date_from.data
        date_to = form.date_to.data
    else:
        employee_id = request.args.get("employee_id", type=int, default=0)
        room_id = request.args.get("room_id", type=int, default=0)
        result = request.args.get("result", default="", type=str)
        date_from = parse_query_date(request.args.get("date_from"))
        date_to = parse_query_date(request.args.get("date_to"))

        form.employee_id.data = employee_id
        form.room_id.data = room_id
        form.result.data = result
        form.date_from.data = date_from
        form.date_to.data = date_to

    events = filter_events(
        employee_id=employee_id or None,
        room_id=room_id or None,
        result=result or None,
        date_from=date_from,
        date_to=date_to,
    )

    return render_template("event_log.html", form=form, events=events)
