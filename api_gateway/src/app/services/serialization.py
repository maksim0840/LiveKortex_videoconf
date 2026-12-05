from typing import TypeVar

from google.protobuf.json_format import MessageToDict
from google.protobuf.message import Message
from pydantic import BaseModel

from app.exceptions.service_exceptions import InvalidUsersResponseError


ResponseModel = TypeVar("ResponseModel", bound=BaseModel)


def parse_response(message: Message, schema: type[ResponseModel]) -> ResponseModel:
    try:
        data = MessageToDict(
            message, preserving_proto_field_name=True, always_print_fields_with_no_presence=True,
        )
        return schema.model_validate(data)
    except (ValueError, TypeError, AttributeError, OverflowError):
        raise InvalidUsersResponseError("Invalid Users service response") from None
