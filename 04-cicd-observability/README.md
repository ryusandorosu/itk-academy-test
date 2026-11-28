# 04.1 cicd

сгенерировал токен в настройках аккаунта docker hub  
добавил секреты DOCKERHUB_USERNAME и DOCKERHUB_TOKEN в настройках репозитория в качестве repository secrets  

для статической проверки yaml и github actions устанавливаю actionlint
```bash
brew install actionlint
```

проверка
```bash
git add .github/workflows/ci.yml
actionlint .github/workflows/ci.yml
git diff --cached --check
git diff --cached
```
после коммита и пуша в actions репозитория появился воркфлоу: https://github.com/ryusandorosu/itk-academy-test/actions/runs/46112236627  
в докерхабе также обновился тэг latest и появился тэг с sha-суммой: https://hub.docker.com/repository/docker/ryusandorosu/itk-test-webapp/general  

# 04.2 observability

## установка

добавляю helm-репозиторий
```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
helm search repo prometheus-community/kube-prometheus-stack
```

устанавливаю стек для мониторинга
```bash
helm install prometheus prometheus-community/kube-prometheus-stack \
  --version 94.2.0 \
  --namespace monitoring \
  --create-namespace \
  --values 04-cicd-observability/monitoring/values.yaml \
  --wait \
  --timeout 10m
```

проверка
```bash
kubectl get pods -n monitoring
kubectl get svc -n monitoring
kubectl get crd | grep -E 'servicemonitors|prometheusrules'
```

## настройка прометея

применяю манифест
```bash
kubectl apply -f 04-cicd-observability/monitoring/prometheus/servicemonitor.yaml
```

проверка
```bash
kubectl get servicemonitor -n itk-test
kubectl get svc itk-test-webapp -n itk-test --show-labels
```

открываю другой терминал для проверки чтобы прокинуть порт к прометею
```bash
kubectl port-forward -n monitoring svc/prometheus-kube-prometheus-prometheus 9090:9090
```

открываю ещё один терминал и проверяю таргеты
```bash
curl -s http://localhost:9090/api/v1/targets \
  | jq -r '.data.activeTargets[]
    | select(.labels.namespace == "itk-test")
    | [.labels.job, .labels.namespace, .labels.service, .health, .lastError, .scrapeUrl]
    | @tsv'
```

проверяю список метрик
```bash
curl -s 'http://localhost:9090/api/v1/label/__name__/values' \
  | jq -r '.data[] | select(
      startswith("http_requests") or
      startswith("http_request_duration")
    )'
```

## правила оповещения

TargetDown: хотя бы одна реплика не опрашивается в течение 1 минуты.  
DeploymentReplicasMismatch: число готовых реплик отличается от желаемого в течение 2 минут.  
HighHttp5xxRate: более 5% ответов 5xx при наличии не менее 10 запросов за 5 минут в течение 2 минут.  

исключены health endpoints из расчёта пользовательских ошибок. для 5xx нужно минимум 10 запросов за 5 минут, чтобы единичная ошибка не вызывала ложное срабатывание.  

примененяю правила
```bash
kubectl apply --dry-run=client -f 04-cicd-observability/monitoring/prometheus/prometheusrule.yaml
```

проверка
```bash
kubectl get prometheusrule -n monitoring

curl -s http://localhost:9090/api/v1/rules \
  | jq -r '.data.groups[].rules[]
    | select(
        .name == "ItkTestWebappTargetDown" or
        .name == "ItkTestWebappReplicasMismatch" or
        .name == "ItkTestWebappHighHttp5xxRate"
      )
    | [.name, .type, .health, .state]
    | @tsv'
```

## настройка графаны

```bash
kubectl kustomize 04-cicd-observability/monitoring/grafana
kubectl apply -k 04-cicd-observability/monitoring/grafana
```

проверка
```bash
kubectl get configmap itk-test-webapp-dashboard -n monitoring --show-labels
```

открываю другой терминал для проверки чтобы прокинуть порт к графане
```bash
kubectl port-forward -n monitoring svc/prometheus-grafana 3000:80
```

получаю пароль
```bash
kubectl get secret -n monitoring prometheus-grafana \
  -o jsonpath='{.data.admin-password}' | base64 -d; echo
```

открываю http://localhost:3000 в браузере  
![](Screenshot_3.png)
