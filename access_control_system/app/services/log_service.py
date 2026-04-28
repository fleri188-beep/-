from __future__ import annotations

from datetime import date, datetime, time

from app.models import EventLog, db


def create_event_log(
    result: str,
    room_id: int | None = None,
    employee_id: int | None = None,
    qr_token: str | None = None,
    details: str | None = None,
    event_type: str = "access_attempt",
) -> EventLog:
    """
    Создает и сохраняет запись в журнале событий.
    """
    event = EventLog(
        employee_id=employee_id,
        room_id=room_id,
        result=result,
        qr_token=qr_token,
        details=details,
        event_type=event_type,
    )
    db.session.add(event)
    db.session.commit()
    return event


def get_all_events() -> list[EventLog]:
    """
    Возвращает все события из журнала в порядке от новых к старым.
    """
    return EventLog.query.order_by(EventLog.event_time.desc()).all()


def get_recent_events(limit: int = 10) -> list[EventLog]:
    """
    Возвращает последние события журнала.
    """
    return (
        EventLog.query
        .order_by(EventLog.event_time.desc())
        .limit(limit)
        .all()
    )


def get_events_by_employee(employee_id: int) -> list[EventLog]:
    """
    Возвращает все события по конкретному сотруднику.
    """
    return (
        EventLog.query
        .filter_by(employee_id=employee_id)
        .order_by(EventLog.event_time.desc())
        .all()
    )


def get_events_by_room(room_id: int) -> list[EventLog]:
    """
    Возвращает все события по конкретному помещению.
    """
    return (
        EventLog.query
        .filter_by(room_id=room_id)
        .order_by(EventLog.event_time.desc())
        .all()
    )


def get_events_by_result(result: str) -> list[EventLog]:
    """
    Возвращает все события с указанным результатом.
    """
    return (
        EventLog.query
        .filter_by(result=result)
        .order_by(EventLog.event_time.desc())
        .all()
    )


def filter_events(
    employee_id: int | None = None,
    room_id: int | None = None,
    result: str | None = None,
    event_type: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> list[EventLog]:
    """
    Универсальная фильтрация журнала событий.
    """
    query = EventLog.query

    if employee_id:
        query = query.filter(EventLog.employee_id == employee_id)

    if room_id:
        query = query.filter(EventLog.room_id == room_id)

    if result:
        query = query.filter(EventLog.result == result)

    if event_type:
        query = query.filter(EventLog.event_type == event_type)

    if date_from:
        query = query.filter(EventLog.event_time >= datetime.combine(date_from, time.min))

    if date_to:
        query = query.filter(EventLog.event_time <= datetime.combine(date_to, time.max))

    return query.order_by(EventLog.event_time.desc()).all()


def count_all_events() -> int:
    """
    Возвращает общее количество событий в журнале.
    """
    return EventLog.query.count()


def count_events_by_result(result: str) -> int:
    """
    Возвращает количество событий с указанным результатом.
    """
    return EventLog.query.filter_by(result=result).count()


def delete_event(event_id: int) -> bool:
    """
    Удаляет запись журнала по идентификатору.
    Возвращает True, если запись найдена и удалена.
    """
    event = EventLog.query.get(event_id)
    if not event:
        return False

    db.session.delete(event)
    db.session.commit()
    return True


def clear_event_log() -> int:
    """
    Полностью очищает журнал событий.
    Возвращает количество удаленных записей.
    """
    events = EventLog.query.all()
    deleted_count = len(events)

    for event in events:
        db.session.delete(event)

    db.session.commit()
    return deleted_count
