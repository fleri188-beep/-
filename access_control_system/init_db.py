from app import create_app
from app.models import AccessRight, Employee, Room, User, db
from app.services.qr_service import create_employee_qr


def create_default_users() -> None:
    admin = User.query.filter_by(username="admin").first()
    if not admin:
        admin = User(username="admin", role="admin")
        db.session.add(admin)
    admin.role = "admin"
    admin.set_password("admin")

    guard = User.query.filter_by(username="guard").first()
    if not guard:
        guard = User(username="guard", role="guard")
        db.session.add(guard)
    guard.role = "guard"
    guard.set_password("guard")

    db.session.commit()


def create_default_rooms() -> dict[str, Room]:
    rooms_data = [
        {
            "name": "Главный вход",
            "room_code": "ENTRANCE-01",
            "description": "Центральная проходная предприятия.",
        },
        {
            "name": "Административный отдел",
            "room_code": "ADMIN-01",
            "description": "Кабинеты административного персонала.",
        },
        {
            "name": "Производственный цех №1",
            "room_code": "WORKSHOP-01",
            "description": "Основная производственная зона предприятия.",
        },
        {
            "name": "Серверная",
            "room_code": "SERVER-01",
            "description": "Помещение с серверным и сетевым оборудованием.",
        },
        {
            "name": "Склад комплектующих",
            "room_code": "STORE-01",
            "description": "Помещение хранения материалов и комплектующих.",
        },
    ]

    created_rooms: dict[str, Room] = {}

    for item in rooms_data:
        room = Room.query.filter_by(room_code=item["room_code"]).first()
        if not room:
            room = Room(
                name=item["name"],
                room_code=item["room_code"],
                description=item["description"],
            )
            db.session.add(room)
            db.session.flush()

        created_rooms[room.room_code] = room

    db.session.commit()
    return created_rooms


def create_employee_if_not_exists(
    full_name: str,
    position: str,
    department: str,
    employee_code: str,
) -> Employee:
    employee = Employee.query.filter_by(employee_code=employee_code).first()

    if employee:
        return employee

    qr_token, qr_filename = create_employee_qr()

    employee = Employee(
        full_name=full_name,
        position=position,
        department=department,
        employee_code=employee_code,
        qr_token=qr_token,
        qr_filename=qr_filename,
        photo_filename=None,
        is_active=True,
    )
    db.session.add(employee)
    db.session.commit()
    return employee


def create_default_employees() -> dict[str, Employee]:
    employees = {
        "EMP-001": create_employee_if_not_exists(
            full_name="Иванов Сергей Петрович",
            position="Начальник производства",
            department="Производственный отдел",
            employee_code="EMP-001",
        ),
        "EMP-002": create_employee_if_not_exists(
            full_name="Соколова Анна Викторовна",
            position="Системный администратор",
            department="ИТ-отдел",
            employee_code="EMP-002",
        ),
        "EMP-003": create_employee_if_not_exists(
            full_name="Петров Дмитрий Олегович",
            position="Кладовщик",
            department="Складской отдел",
            employee_code="EMP-003",
        ),
        "EMP-004": create_employee_if_not_exists(
            full_name="Кузнецов Алексей Игоревич",
            position="Оператор производственной линии",
            department="Производственный отдел",
            employee_code="EMP-004",
        ),
    }
    return employees


def grant_access_if_not_exists(employee_id: int, room_id: int) -> None:
    access = AccessRight.query.filter_by(employee_id=employee_id, room_id=room_id).first()
    if access:
        return

    db.session.add(AccessRight(employee_id=employee_id, room_id=room_id))
    db.session.commit()


def create_default_access_rights(
    employees: dict[str, Employee],
    rooms: dict[str, Room],
) -> None:
    grant_access_if_not_exists(employees["EMP-001"].id, rooms["ENTRANCE-01"].id)
    grant_access_if_not_exists(employees["EMP-001"].id, rooms["ADMIN-01"].id)
    grant_access_if_not_exists(employees["EMP-001"].id, rooms["WORKSHOP-01"].id)

    grant_access_if_not_exists(employees["EMP-002"].id, rooms["ENTRANCE-01"].id)
    grant_access_if_not_exists(employees["EMP-002"].id, rooms["SERVER-01"].id)
    grant_access_if_not_exists(employees["EMP-002"].id, rooms["ADMIN-01"].id)

    grant_access_if_not_exists(employees["EMP-003"].id, rooms["ENTRANCE-01"].id)
    grant_access_if_not_exists(employees["EMP-003"].id, rooms["STORE-01"].id)

    grant_access_if_not_exists(employees["EMP-004"].id, rooms["ENTRANCE-01"].id)
    grant_access_if_not_exists(employees["EMP-004"].id, rooms["WORKSHOP-01"].id)


def main() -> None:
    app = create_app()

    with app.app_context():
        db.create_all()

        create_default_users()
        rooms = create_default_rooms()
        employees = create_default_employees()
        create_default_access_rights(employees, rooms)

        print("База данных успешно инициализирована.")
        print("Тестовые пользователи:")
        print("  admin / admin")
        print("  guard / guard")


if __name__ == "__main__":
    main()
