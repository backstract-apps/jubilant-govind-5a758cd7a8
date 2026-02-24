from sqlalchemy.ext.declarative import as_declarative, declared_attr
from sqlalchemy.orm import class_mapper
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Column, Integer, String, Boolean, DateTime, Time, Float, Text, ForeignKey, JSON, Numeric, Date, \
    TIMESTAMP, UUID, LargeBinary, text, Interval
from sqlalchemy.types import Enum
from sqlalchemy.ext.declarative import declarative_base


@as_declarative()
class Base:
    id: int
    __name__: str

    # Auto-generate table name if not provided
    @declared_attr
    def __tablename__(cls):
        return cls.__name__.lower()

    # Generic to_dict() method
    def to_dict(self):
        """
        Converts the SQLAlchemy model instance to a dictionary, ensuring UUID fields are converted to strings.
        """
        result = {}
        for column in class_mapper(self.__class__).columns:
            value = getattr(self, column.key)
                # Handle UUID fields
            if isinstance(value, uuid.UUID):
                value = str(value)
            # Handle datetime fields
            elif isinstance(value, datetime):
                value = value.isoformat()  # Convert to ISO 8601 string
            # Handle Decimal fields
            elif isinstance(value, Decimal):
                value = float(value)

            result[column.key] = value
        return result




class Users(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String, nullable=True)
    password_hash = Column(String, nullable=True)
    calorie_goal = Column(Integer, nullable=True)
    macro_split_json = Column(String, nullable=True)
    created_at_dt = Column(DateTime, nullable=True, server_default=text("now()"))


class FoodItems(Base):
    __tablename__ = "food_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=True)
    calories_per_100g = Column(Float, nullable=True)
    protein_g_per_100g = Column(Float, nullable=True)
    source_type = Column(String, nullable=True)
    is_verified = Column(Integer, nullable=True)


class MealLogs(Base):
    __tablename__ = "meal_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=True)
    food_item_id = Column(Integer, nullable=True)
    log_date = Column(Date, nullable=True)
    serving_quantity = Column(Float, nullable=True)
    meal_type = Column(String, nullable=True)


class DietPlans(Base):
    __tablename__ = "diet_plans"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=True)
    plan_name = Column(String, nullable=True)
    start_date = Column(Date, nullable=True)
    daily_plan_json = Column(String, nullable=True)
    is_active = Column(Integer, nullable=True)


