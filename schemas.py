from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class Users(BaseModel):
    email: Optional[str]=None
    password_hash: Optional[str]=None
    calorie_goal: Optional[Union[int, float]]=None
    macro_split_json: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: Optional[str]=None
    password_hash: Optional[str]=None
    calorie_goal: Optional[Union[int, float]]=None
    macro_split_json: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class FoodItems(BaseModel):
    name: Optional[str]=None
    calories_per_100g: Optional[float]=None
    protein_g_per_100g: Optional[float]=None
    source_type: Optional[str]=None
    is_verified: Optional[Union[int, float]]=None


class ReadFoodItems(BaseModel):
    name: Optional[str]=None
    calories_per_100g: Optional[float]=None
    protein_g_per_100g: Optional[float]=None
    source_type: Optional[str]=None
    is_verified: Optional[Union[int, float]]=None
    class Config:
        from_attributes = True


class MealLogs(BaseModel):
    user_id: Optional[Union[int, float]]=None
    food_item_id: Optional[Union[int, float]]=None
    log_date: Optional[datetime.date]=None
    serving_quantity: Optional[float]=None
    meal_type: Optional[str]=None


class ReadMealLogs(BaseModel):
    user_id: Optional[Union[int, float]]=None
    food_item_id: Optional[Union[int, float]]=None
    log_date: Optional[datetime.date]=None
    serving_quantity: Optional[float]=None
    meal_type: Optional[str]=None
    class Config:
        from_attributes = True


class DietPlans(BaseModel):
    user_id: Optional[Union[int, float]]=None
    plan_name: Optional[str]=None
    start_date: Optional[datetime.date]=None
    daily_plan_json: Optional[str]=None
    is_active: Optional[Union[int, float]]=None


class ReadDietPlans(BaseModel):
    user_id: Optional[Union[int, float]]=None
    plan_name: Optional[str]=None
    start_date: Optional[datetime.date]=None
    daily_plan_json: Optional[str]=None
    is_active: Optional[Union[int, float]]=None
    class Config:
        from_attributes = True




class PostUsers(BaseModel):
    email: Optional[str]=None
    password_hash: Optional[str]=None
    calorie_goal: Optional[Union[int, float]]=None
    macro_split_json: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostMealLogs(BaseModel):
    user_id: Optional[Union[int, float]]=None
    food_item_id: Optional[Union[int, float]]=None
    log_date: Optional[Any]=None
    serving_quantity: Optional[Any]=None
    meal_type: Optional[str]=None

    class Config:
        from_attributes = True



class PostFoodItems(BaseModel):
    name: Optional[str]=None
    calories_per_100g: Optional[Any]=None
    protein_g_per_100g: Optional[Any]=None
    source_type: Optional[str]=None
    is_verified: Optional[Union[int, float]]=None

    class Config:
        from_attributes = True



class PutFoodItemsId(BaseModel):
    id: Union[int, float] = Field(...)
    name: Optional[str]=None
    calories_per_100g: Optional[Any]=None
    protein_g_per_100g: Optional[Any]=None
    source_type: Optional[str]=None
    is_verified: Optional[Union[int, float]]=None

    class Config:
        from_attributes = True



class PutMealLogsId(BaseModel):
    id: Union[int, float] = Field(...)
    user_id: Optional[Union[int, float]]=None
    food_item_id: Optional[Union[int, float]]=None
    log_date: Optional[Any]=None
    serving_quantity: Optional[Any]=None
    meal_type: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: Union[int, float] = Field(...)
    email: Optional[str]=None
    password_hash: Optional[str]=None
    calorie_goal: Optional[Union[int, float]]=None
    macro_split_json: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutDietPlansId(BaseModel):
    id: Union[int, float] = Field(...)
    user_id: Optional[Union[int, float]]=None
    plan_name: Optional[str]=None
    start_date: Optional[str]=None
    daily_plan_json: Optional[str]=None
    is_active: Optional[Union[int, float]]=None

    class Config:
        from_attributes = True



class PostDietPlans(BaseModel):
    user_id: Optional[Union[int, float]]=None
    plan_name: Optional[str]=None
    start_date: Optional[str]=None
    daily_plan_json: Optional[str]=None
    is_active: Optional[Union[int, float]]=None

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetDietPlansIdQueryParams(BaseModel):
    """Query parameter validation for get_diet_plans_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetFoodItemsIdQueryParams(BaseModel):
    """Query parameter validation for get_food_items_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetMealLogsIdQueryParams(BaseModel):
    """Query parameter validation for get_meal_logs_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteDietPlansIdQueryParams(BaseModel):
    """Query parameter validation for delete_diet_plans_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteMealLogsIdQueryParams(BaseModel):
    """Query parameter validation for delete_meal_logs_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteFoodItemsIdQueryParams(BaseModel):
    """Query parameter validation for delete_food_items_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
