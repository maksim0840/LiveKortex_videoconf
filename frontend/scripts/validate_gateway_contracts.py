import functools
import inspect
import json
import operator
from pathlib import Path
import sys

from pydantic import BaseModel, TypeAdapter

root = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(root / 'api_gateway/src'), str(root / 'common/generated'), str(root / 'common/src')]

from app.main import app
from app.schemas import auth_schemas, conference_schemas, guest_schemas, totp_schemas, user_schemas

models = {
    name: model
    for module in (auth_schemas, conference_schemas, guest_schemas, totp_schemas, user_schemas)
    for name, model in inspect.getmembers(module, inspect.isclass)
    if issubclass(model, BaseModel)
}
schema = app.openapi()


def adapter(value):
    if '$ref' in value:
        return models[value['$ref'].rsplit('/', 1)[-1]]
    if 'anyOf' in value:
        return functools.reduce(operator.or_, (adapter(item) for item in value['anyOf']))
    raise ValueError('Unsupported contract schema')


records = json.load(sys.stdin)
for record in records:
    operation = schema['paths'][record['path']][record['method'].lower()]
    if record['path'].startswith('/api/v1/conference/'):
        authorization = record.get('headers', {}).get('Authorization', '')
        if not authorization.startswith('Bearer ') or not authorization[7:]:
            raise ValueError('Missing Bearer authorization')
    body_schema = operation['requestBody']['content']['application/json']['schema']
    TypeAdapter(adapter(body_schema)).validate_python(record['body'])
    response = operation['responses'][str(record['status'])]
    if 'content' in response:
        TypeAdapter(adapter(response['content']['application/json']['schema'])).validate_python(record['response'])
    elif record['response'] is not None:
        raise ValueError('Unexpected response body')
print(json.dumps({'validated': len(records), 'paths': sorted({record['path'] for record in records})}))
