# Метрики Prometheus

Приложение публикует метрики по `GET /metrics` в текстовом формате Prometheus.
В dev и при стандартном prod-запуске адрес — <http://localhost:18000/metrics>.
Эндпоинт не требует авторизации, не обращается к PostgreSQL или Redis
и скрыт из Swagger. Его доступность сама по себе не означает готовность БД:
для этого есть `/health`.

```bash
curl http://localhost:18000/metrics
```

## Метрики HTTP

| Метрика | Тип | Значение |
|---|---|---|
| `library_http_requests_total` | Counter | Число обработанных запросов, включая ошибки |
| `library_http_request_duration_seconds` | Histogram | Время обработки запроса в секундах |
| `library_http_requests_in_progress` | Gauge | Число запросов в обработке в данный момент |

Counter и Histogram имеют метки `method`, `route`, `status_code`:

```text
library_http_requests_total{method="GET",route="/api/v1/books/{book_id}",status_code="200"} 3.0
```

`route` содержит шаблон маршрута, поэтому разные ID не создают новые серии.
Для неизвестных путей используется `unmatched`; нестандартные HTTP-методы
объединяются под значением `OTHER`. Query-параметры, тела запросов, токены,
пользователи и конкретные ID в метрики не попадают.

Сбор `/metrics` и перенаправление `/metrics/` исключены из всех HTTP-метрик.
Остальные HTTP-запросы, включая `/health`, учитываются. Gauge не имеет меток.
Счётчик и длительность записываются при завершении обработки; gauge уменьшается
также при исключении и отмене запроса. Если обработка завершилась до отправки
HTTP-заголовков, для метрики используется код `500`; иначе — отправленный код.

Длительность измеряется монотонными часами от входа в middleware до окончания
ASGI-вызова, включая потоковую отправку ответа и фоновые задачи ответа.
Границы бакетов: 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5,
10 секунд и `+Inf`. Histogram экспортирует серии `_bucket`, `_sum`, `_count`.
Серии с метками появляются после первого соответствующего запроса.

## Метрики процесса и Python

| Метрика | Назначение |
|---|---|
| `process_cpu_seconds_total` | Накопленное процессорное время |
| `process_resident_memory_bytes` | Физическая память процесса (RSS) |
| `process_virtual_memory_bytes` | Виртуальная память процесса |
| `process_open_fds`, `process_max_fds` | Открытые файловые дескрипторы и их лимит |
| `process_start_time_seconds` | Время старта процесса в Unix seconds |
| `python_info` | Версия и реализация Python |
| `python_gc_collections_total` | Число запусков сборщика мусора по поколениям |
| `python_gc_objects_collected_total` | Число собранных объектов |
| `python_gc_objects_uncollectable_total` | Число объектов, которые не удалось собрать |

Используются стандартные коллекторы `prometheus-client`. Метрики `process_*`
доступны на Linux. Они описывают процесс API, а не весь сервер или контейнеры
PostgreSQL и Redis. [Описание коллекторов](https://prometheus.github.io/client_python/collector/).

## Подключение Prometheus

Готовый пример — [examples/prometheus.yml](../examples/prometheus.yml).
Он предназначен для Prometheus, запущенного на том же хосте, что и API:

```yaml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: library-api
    metrics_path: /metrics
    static_configs:
      - targets: ["127.0.0.1:18000"]
```

Для уже установленного Prometheus:

```bash
prometheus --config.file=examples/prometheus.yml
```

Если Prometheus работает в той же Docker-сети, что и prod API, используйте
`api:8000` вместо `127.0.0.1:18000`. Внутри контейнера `127.0.0.1` обозначает
сам контейнер. Сервер Prometheus в Compose проекта не добавлен; dev-файл
по-прежнему содержит только PostgreSQL и Redis.

Эндпоинт предназначен для внутреннего мониторинга. При размещении за публичным
reverse proxy ограничьте доступ к `/metrics` сетью мониторинга.

## Примеры PromQL

Запросы в секунду:

```promql
sum(rate(library_http_requests_total{job="library-api"}[5m]))
```

Доля ответов 5xx (от 0 до 1; умножьте на 100 для процентов):

```promql
(sum(rate(library_http_requests_total{job="library-api",status_code=~"5.."}[5m])) or vector(0))
/
clamp_min(sum(rate(library_http_requests_total{job="library-api"}[5m])), 1e-9)
```

95-й перцентиль длительности по маршруту:

```promql
histogram_quantile(0.95,
  sum by (le, route) (
    rate(library_http_request_duration_seconds_bucket{job="library-api"}[5m])
  )
)
```

Текущая нагрузка и память:

```promql
sum(library_http_requests_in_progress{job="library-api"})
```

```promql
process_resident_memory_bytes{job="library-api"} / 1024 / 1024
```

Для расчёта `rate` нужны как минимум два сбора. При отсутствии запросов
перцентиль может быть `NaN`. Доступность сбора показывает автоматически
создаваемая Prometheus серия `up{job="library-api"}`.

## Реализация и проверки

- `app/infra/metrics.py` — отдельный реестр на экземпляр приложения и коллекторы.
- `app/api/utils/metrics.py` — ASGI middleware для HTTP-метрик.
- `app/api/di/metrics.py` — подключение middleware и зависимость эндпоинта.
- `app/api/v1/controllers/metrics.py` — экспорт метрик, сбор вынесен из event loop.
- `tests/test_metrics.py` — статусы, формат, метки, ошибки, отмена запросов,
  gauge и независимость реестров.

Конфигурация рассчитана на один процесс Uvicorn, как в текущих командах запуска.
HTTP-метрики сбрасываются при перезапуске приложения. Для нескольких workers
потребуется отдельная настройка multiprocess-режима; существующий реестр
не объединяет их показатели.
