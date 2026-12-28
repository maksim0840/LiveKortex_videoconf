from typing import TypeVar

from google.protobuf.json_format import MessageToDict
from google.protobuf.message import Message
from pydantic import BaseModel

from app.exceptions.service_exceptions import InvalidConferenceResponseError, InvalidUsersResponseError


ResponseModel = TypeVar("ResponseModel", bound=BaseModel)


# Автоматически преобразует gRPC-ответ в указанную Pydantic-модель в сервисах (при совместимых полях)
def parse_response(
    message: Message, schema: type[ResponseModel], *, # исходное grpc-сообщение, целевая pydantic схема
    error_type: type[Exception], error_message: str, # ошибка при несоответстввии, текст ошибки
) -> ResponseModel:
    try:
        data = MessageToDict(message, preserving_proto_field_name=True, always_print_fields_with_no_presence=True)
        return schema.model_validate(data)

    # Если ответ не соответствует схеме - исключние
    except (ValueError, TypeError, AttributeError, OverflowError):
        raise error_type(error_message) from None


def parse_users_response(message: Message, schema: type[ResponseModel]) -> ResponseModel:
    return parse_response(
        message, schema, error_type=InvalidUsersResponseError,
        error_message="Invalid Users service response",
    )


def parse_conference_response(message: Message, schema: type[ResponseModel]) -> ResponseModel:
    return parse_response(
        message, schema, error_type=InvalidConferenceResponseError,
        error_message="Invalid Conference service response",
    )
