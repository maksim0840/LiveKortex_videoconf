## Генерация gRPC-контрактов

Инструменты генерации отделены от runtime-зависимостей микросервисов.
Из корня проекта:

```bash
python3 -m venv common/.venv
common/.venv/bin/python -m pip install -r common/requirements-dev.txt
common/.venv/bin/python -m grpc_tools.protoc \
  -I common/proto \
  --python_out=common/generated \
  --grpc_python_out=common/generated \
  common/proto/lk/users/v1/*.proto
```

Сгенерированные файлы находятся в `common/generated/lk/users/v1/`.
Users и API Gateway используют эти файлы через `PYTHONPATH`, без установки
`grpcio-tools` в свои рабочие окружения. При обновлении генератора согласуйте
минимальные версии `grpcio` и `protobuf` в обоих микросервисах.
