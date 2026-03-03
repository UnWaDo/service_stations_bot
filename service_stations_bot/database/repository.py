from typing import Generic, Type, TypeVar
from sqlalchemy import select, update, delete, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .models import (
    BaseModel,
    BaseRequest,
    User,
    ServiceStation,
    CallRequest,
    OrderStatusRequest,
    BookingRequest,
    CarBrand,
)

T = TypeVar("T", bound=BaseModel)
R = TypeVar("R", bound=BaseRequest)


class BaseRepository(Generic[T]):
    model: Type[T]

    @classmethod
    async def get_by_id(cls, session: AsyncSession, id: int) -> T | None:
        stmt = select(cls.model).where(cls.model.id == id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    @classmethod
    async def get_all(cls, session: AsyncSession, *args, **kwargs) -> list[T]:
        stmt = select(cls.model)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @classmethod
    async def create(cls, session: AsyncSession, **kwargs) -> T:
        instance = cls.model(**kwargs)
        session.add(instance)
        await session.commit()
        await session.refresh(instance)
        return instance

    @classmethod
    async def update(cls, session: AsyncSession, id: int, **kwargs) -> T | None:
        instance = await cls.get_by_id(session, id)
        if instance:
            for key, value in kwargs.items():
                if hasattr(instance, key):
                    setattr(instance, key, value)
            await session.commit()
            await session.refresh(instance)
        return instance

    @classmethod
    async def delete(cls, session: AsyncSession, id: int) -> bool:
        instance = await cls.get_by_id(session, id)
        if instance:
            await session.delete(instance)
            await session.commit()
            return True
        return False

    @classmethod
    async def count(cls, session: AsyncSession, *args, **kwargs) -> int:
        stmt = select(func.count()).select_from(cls.model)
        result = await session.execute(stmt)
        return result.scalar()


class BaseRequestRepository(BaseRepository[R]):
    @classmethod
    async def create(cls, session: AsyncSession, **kwargs) -> R:
        if "status" not in kwargs:
            kwargs["status"] = "PD"
        return await super().create(session, **kwargs)

    @classmethod
    async def get_by_id(cls, session: AsyncSession, id: int) -> R | None:
        stmt = (
            select(cls.model)
            .where(cls.model.id == id)
            .options(
                selectinload(cls.model.user),
                selectinload(cls.model.station),
            )
        )
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    @classmethod
    async def update_status(
        cls,
        session: AsyncSession,
        id: int,
        status: str,
        admin_id: int | None = None,
    ) -> R | None:
        request = await cls.get_by_id(session, id)
        if not request:
            return None

        request.status = status
        if status == "LC":
            request.locked_by_admin_id = admin_id
        elif status == "PD":
            request.locked_by_admin_id = None

        await session.commit()
        await session.refresh(request)
        return request

    @classmethod
    async def get_pending(cls, session: AsyncSession, limit: int = 10) -> list[R]:
        stmt = (
            select(cls.model)
            .where(cls.model.status == "PD")
            .order_by(cls.model.created_at)
            .limit(limit)
        )
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @classmethod
    async def count_processed(cls, session: AsyncSession) -> int:
        stmt = (
            select(func.count()).select_from(cls.model).where(cls.model.status == "OK")
        )
        result = await session.execute(stmt)
        return result.scalar()

    @classmethod
    async def mark_as_processed(
        cls, session: AsyncSession, id: int, processed_by: int
    ) -> bool:
        request = await cls.get_by_id(session, id)
        if not request or request.status == "OK":
            return False

        request.status = "OK"
        request.responded_by_admin_id = processed_by
        await session.commit()
        return True


class UserRepository(BaseRepository[User]):
    model = User

    @classmethod
    async def get_or_create(
        cls, session: AsyncSession, telegram_id: int, **kwargs
    ) -> User:
        stmt = select(User).where(User.telegram_id == telegram_id)
        result = await session.execute(stmt)
        user = result.scalar_one_or_none()

        if user is None:
            user = User(telegram_id=telegram_id, **kwargs)
            session.add(user)
            await session.commit()
            await session.refresh(user)

        return user

    @classmethod
    async def get_by_telegram_id(
        cls, session: AsyncSession, telegram_id: int
    ) -> User | None:
        stmt = select(User).where(User.telegram_id == telegram_id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    @classmethod
    async def update_user(
        cls, session: AsyncSession, telegram_id: int, **kwargs
    ) -> User | None:
        user = await cls.get_by_telegram_id(session, telegram_id)
        if user:
            for key, value in kwargs.items():
                if hasattr(user, key):
                    setattr(user, key, value)
            await session.commit()
            await session.refresh(user)
        return user


class ServiceStationRepository(BaseRepository[ServiceStation]):
    model = ServiceStation

    @classmethod
    async def get_all(
        cls, session: AsyncSession, active_only: bool = True, **kwargs
    ) -> list[ServiceStation]:
        stmt = select(ServiceStation)
        if active_only:
            stmt = stmt.where(ServiceStation.is_active.is_(True))
        stmt = stmt.order_by(ServiceStation.name)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @classmethod
    async def get_paginated(
        cls,
        session: AsyncSession,
        page: int = 1,
        per_page: int = 10,
        active_only: bool = True,
    ) -> list[ServiceStation]:
        offset = (page - 1) * per_page
        stmt = select(ServiceStation)
        if active_only:
            stmt = stmt.where(ServiceStation.is_active.is_(True))
        stmt = stmt.order_by(ServiceStation.name).offset(offset).limit(per_page)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @classmethod
    async def count(
        cls, session: AsyncSession, active_only: bool = True, **kwargs
    ) -> int:
        stmt = select(func.count()).select_from(ServiceStation)
        if active_only:
            stmt = stmt.where(ServiceStation.is_active.is_(True))
        result = await session.execute(stmt)
        return result.scalar()

    @classmethod
    async def update_working_hours(
        cls, session: AsyncSession, id: int, working_hours: str
    ) -> ServiceStation | None:
        station = await cls.get_by_id(session, id)
        if station:
            station.working_hours = working_hours
            await session.commit()
            await session.refresh(station)
        return station


class CarBrandRepository(BaseRepository[CarBrand]):
    model = CarBrand

    @classmethod
    async def get_all(
        cls, session: AsyncSession, active_only: bool = True, **kwargs
    ) -> list[CarBrand]:
        stmt = select(CarBrand)
        if active_only:
            stmt = stmt.where(CarBrand.is_active.is_(True))
        stmt = stmt.order_by(CarBrand.brand_name)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @classmethod
    async def search_by_name(
        cls, session: AsyncSession, query: str, limit: int = 10
    ) -> list[CarBrand]:
        stmt = (
            select(CarBrand)
            .where(
                CarBrand.brand_name.ilike(f"%{query}%"), CarBrand.is_active.is_(True)
            )
            .order_by(CarBrand.brand_name)
            .limit(limit)
        )
        result = await session.execute(stmt)
        return list(result.scalars().all())


class CallRequestRepository(BaseRequestRepository[CallRequest]):
    model = CallRequest

    @classmethod
    async def get_by_id(cls, session: AsyncSession, id: int) -> CallRequest | None:
        stmt = (
            select(CallRequest)
            .where(CallRequest.id == id)
            .options(
                selectinload(CallRequest.user),
                selectinload(CallRequest.station),
                selectinload(CallRequest.locked_by_admin),
                selectinload(CallRequest.responded_by_admin),
            )
        )
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    @classmethod
    async def get_pending_for_station(
        cls, session: AsyncSession, station_id: int
    ) -> list[CallRequest]:
        stmt = (
            select(CallRequest)
            .where(CallRequest.station_id == station_id, CallRequest.status == "PD")
            .order_by(CallRequest.created_at)
        )
        result = await session.execute(stmt)
        return list(result.scalars().all())


class OrderStatusRequestRepository(BaseRequestRepository[OrderStatusRequest]):
    model = OrderStatusRequest

    @classmethod
    async def get_by_id(
        cls, session: AsyncSession, id: int
    ) -> OrderStatusRequest | None:
        stmt = (
            select(OrderStatusRequest)
            .where(OrderStatusRequest.id == id)
            .options(
                selectinload(OrderStatusRequest.user),
                selectinload(OrderStatusRequest.station),
                selectinload(OrderStatusRequest.locked_by_admin),
                selectinload(OrderStatusRequest.responded_by_admin),
            )
        )
        result = await session.execute(stmt)
        return result.scalar_one_or_none()


class BookingRequestRepository(BaseRequestRepository[BookingRequest]):
    model = BookingRequest
