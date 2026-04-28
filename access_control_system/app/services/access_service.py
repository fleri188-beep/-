from app.models import AccessRight, Employee, Room


def employee_has_access(employee_id: int, room_id: int) -> bool:
    """
    Проверяет, есть ли у сотрудника право доступа к помещению.
    """
    access_right = AccessRight.query.filter_by(
        employee_id=employee_id,
        room_id=room_id,
    ).first()
    return access_right is not None


def get_employee_access_room_ids(employee_id: int) -> list[int]:
    """
    Возвращает список идентификаторов помещений,
    к которым у сотрудника есть доступ.
    """
    access_rights = AccessRight.query.filter_by(employee_id=employee_id).all()
    return [access_right.room_id for access_right in access_rights]


def set_employee_access(employee_id: int, room_ids: list[int]) -> None:
    """
    Полностью обновляет список доступов сотрудника:
    удаляет старые права и назначает новые.
    """
    AccessRight.query.filter_by(employee_id=employee_id).delete()

    unique_room_ids = set(room_ids)
    for room_id in unique_room_ids:
        access_right = AccessRight(employee_id=employee_id, room_id=room_id)
        AccessRight.query.session.add(access_right)

    AccessRight.query.session.commit()


def revoke_employee_access(employee_id: int, room_id: int) -> bool:
    """
    Удаляет конкретное право доступа сотрудника к помещению.
    Возвращает True, если право существовало и было удалено.
    """
    access_right = AccessRight.query.filter_by(
        employee_id=employee_id,
        room_id=room_id,
    ).first()

    if not access_right:
        return False

    AccessRight.query.session.delete(access_right)
    AccessRight.query.session.commit()
    return True


def grant_employee_access(employee_id: int, room_id: int) -> bool:
    """
    Назначает сотруднику доступ к помещению.
    Возвращает True, если доступ был добавлен.
    Если доступ уже существует, возвращает False.
    """
    existing_access = AccessRight.query.filter_by(
        employee_id=employee_id,
        room_id=room_id,
    ).first()

    if existing_access:
        return False

    access_right = AccessRight(employee_id=employee_id, room_id=room_id)
    AccessRight.query.session.add(access_right)
    AccessRight.query.session.commit()
    return True


def get_accessible_rooms_for_employee(employee_id: int) -> list[Room]:
    """
    Возвращает список помещений, к которым у сотрудника есть доступ.
    """
    return (
        Room.query.join(AccessRight, AccessRight.room_id == Room.id)
        .filter(AccessRight.employee_id == employee_id)
        .order_by(Room.name.asc())
        .all()
    )


def get_employees_with_access_to_room(room_id: int) -> list[Employee]:
    """
    Возвращает список сотрудников, имеющих доступ к указанному помещению.
    """
    return (
        Employee.query.join(AccessRight, AccessRight.employee_id == Employee.id)
        .filter(AccessRight.room_id == room_id)
        .order_by(Employee.full_name.asc())
        .all()
    )