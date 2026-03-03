from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
    declared_attr,
)


class BaseModel(DeclarativeBase):
    __abstract__ = True

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )


class User(BaseModel):
    __tablename__ = "users"

    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    username: Mapped[str | None] = mapped_column(String(100))
    first_name: Mapped[str | None] = mapped_column(String(100))
    last_name: Mapped[str | None] = mapped_column(String(100))
    phone: Mapped[str | None] = mapped_column(String(20))
    is_admin: Mapped[bool] = mapped_column(
        Boolean, server_default="false", default=False
    )

    call_requests: Mapped[list["CallRequest"]] = relationship(
        "CallRequest", back_populates="user", foreign_keys="CallRequest.user_id"
    )
    order_status_requests: Mapped[list["OrderStatusRequest"]] = relationship(
        "OrderStatusRequest",
        back_populates="user",
        foreign_keys="OrderStatusRequest.user_id",
    )
    booking_requests: Mapped[list["BookingRequest"]] = relationship(
        "BookingRequest", back_populates="user", foreign_keys="BookingRequest.user_id"
    )

    locked_call_requests: Mapped[list["CallRequest"]] = relationship(
        "CallRequest",
        back_populates="locked_by_admin",
        foreign_keys="CallRequest.locked_by_admin_id",
    )
    responded_call_requests: Mapped[list["CallRequest"]] = relationship(
        "CallRequest",
        back_populates="responded_by_admin",
        foreign_keys="CallRequest.responded_by_admin_id",
    )
    locked_order_status_requests: Mapped[list["OrderStatusRequest"]] = relationship(
        "OrderStatusRequest",
        back_populates="locked_by_admin",
        foreign_keys="OrderStatusRequest.locked_by_admin_id",
    )
    responded_order_status_requests: Mapped[list["OrderStatusRequest"]] = relationship(
        "OrderStatusRequest",
        back_populates="responded_by_admin",
        foreign_keys="OrderStatusRequest.responded_by_admin_id",
    )
    locked_booking_requests: Mapped[list["BookingRequest"]] = relationship(
        "BookingRequest",
        back_populates="locked_by_admin",
        foreign_keys="BookingRequest.locked_by_admin_id",
    )
    responded_booking_requests: Mapped[list["BookingRequest"]] = relationship(
        "BookingRequest",
        back_populates="responded_by_admin",
        foreign_keys="BookingRequest.responded_by_admin_id",
    )


class ServiceStation(BaseModel):
    __tablename__ = "service_stations"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    address: Mapped[str] = mapped_column(String(500), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20))
    email: Mapped[str | None] = mapped_column(String(100))
    working_hours: Mapped[str | None] = mapped_column(Text)
    notification_chat_id: Mapped[str | None] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(
        Boolean, server_default="true", default=True
    )

    call_requests: Mapped[list["CallRequest"]] = relationship(
        "CallRequest", back_populates="station"
    )
    order_status_requests: Mapped[list["OrderStatusRequest"]] = relationship(
        "OrderStatusRequest", back_populates="station"
    )
    booking_requests: Mapped[list["BookingRequest"]] = relationship(
        "BookingRequest", back_populates="station"
    )


class BaseRequest(BaseModel):
    __abstract__ = True

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    station_id: Mapped[int] = mapped_column(
        ForeignKey("service_stations.id"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(2), default="PD")
    locked_by_admin_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    responded_by_admin_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )

    @declared_attr
    def user(cls) -> Mapped["User"]:
        return relationship(
            "User", foreign_keys=[cls.user_id], back_populates=f"{cls.__tablename__}"
        )

    @declared_attr
    def station(cls) -> Mapped["ServiceStation"]:
        return relationship("ServiceStation", back_populates=f"{cls.__tablename__}")

    @declared_attr
    def locked_by_admin(cls) -> Mapped["User | None"]:
        return relationship(
            "User",
            foreign_keys=[cls.locked_by_admin_id],
            back_populates=f"locked_{cls.__tablename__}",
        )

    @declared_attr
    def responded_by_admin(cls) -> Mapped["User | None"]:
        return relationship(
            "User",
            foreign_keys=[cls.responded_by_admin_id],
            back_populates=f"responded_{cls.__tablename__}",
        )


class CallRequest(BaseRequest):
    __tablename__ = "call_requests"

    phone_number: Mapped[str] = mapped_column(String(20), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)


class OrderStatusRequest(BaseRequest):
    __tablename__ = "order_status_requests"

    order_number: Mapped[str | None] = mapped_column(String(20))
    message: Mapped[str | None] = mapped_column(Text)


class BookingRequest(BaseRequest):
    __tablename__ = "booking_requests"

    car_brand: Mapped[str | None] = mapped_column(String(100))
    car_model: Mapped[str | None] = mapped_column(String(100))
    vin: Mapped[str | None] = mapped_column(String(17))
    description: Mapped[str | None] = mapped_column(Text)


class CarBrand(BaseModel):
    __tablename__ = "car_brands"

    brand_name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, server_default="true", default=True
    )
