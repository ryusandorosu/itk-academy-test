# 01. веб-приложение

для реализации выбрал python с fastapi.

## функции

- `GET /` — html страница с именем хоста, ip-адресом хоста, имени автора из переменной окружения.
- `GET /health` — комбинированный хелсчек.
- `GET /health/live` — liveness probe для кубера.
- `GET /health/ready` — readiness probe для кубера.
- `GET /metrics` — метрики для прометея.

приложение слушает tcp порт `8080`.

## переменные

| переменная | описание |
|---:|---|
| `AUTHOR` | имя автора на странице. если не задано то по умолчанию `Not specified`. |
| `APP_HOSTNAME` | имя хоста на странице. |
| `APP_HOST_IP` | адрес хоста. |

## локальный запуск

```bash
cd 01-application

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

export AUTHOR="Bulat S"
export APP_HOSTNAME="$(hostname)"
export APP_HOST_IP="$(hostname -I | awk '{print $1}')"

uvicorn app.main:app --host 0.0.0.0 --port 8080
```

проверка эндпоинтов:

```bash
curl -i http://localhost:8080/health
curl -i http://localhost:8080/health/live
curl -i http://localhost:8080/health/ready
curl -i http://localhost:8080/metrics
```

## запуск тестов с другого терминала

```bash
source .venv/bin/activate
pytest -v
```

## сборка и запуск через докер

сборка образа:

```bash
docker build -t ryusandorosu/itk-test-webapp:latest .
```

запуск контейнера:

```bash
docker run --rm -d \
  --name itk-test-webapp \
  -p 8080:8080 \
  -e AUTHOR="Bulat S" \
  -e APP_HOSTNAME="$(hostname)" \
  -e APP_HOST_IP="$(hostname -I | awk '{print $1}')" \
  ryusandorosu/itk-test-webapp:latest
```

проверка:

```bash
curl http://localhost:8080/
curl -f http://localhost:8080/health/live
docker logs itk-test-webapp
docker stop itk-test-webapp
```

## публикация образа

логинюсь в docker hub

```bash
docker login
```

образ уже собран, поэтому сразу пушу образ:

```bash
docker push ryusandorosu/itk-test-webapp:latest
```

готово:
https://hub.docker.com/repository/docker/ryusandorosu/itk-test-webapp/general
