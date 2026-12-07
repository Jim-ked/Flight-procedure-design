from collections.abc import Iterable
from uuid import uuid4

from pydantic import BaseModel, ConfigDict


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Entity(Model):
    id: str


def new_id() -> str:
    return str(uuid4())


class MissingObject(LookupError):
    pass


def find_by_id[T: Entity](records: Iterable[T], object_id: str) -> T:
    for record in records:
        if record.id == object_id:
            return record
    raise MissingObject(f"对象不存在：{object_id}")
