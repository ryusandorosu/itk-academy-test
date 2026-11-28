# 03. kubernetes

для выполнения задания выбрал kind локально на wsl, так как там уже установлен докер

## установка

### kind

```bash
KIND_VERSION="$(curl -s https://api.github.com/repos/kubernetes-sigs/kind/releases/latest | grep '"tag_name":' | cut -d '"' -f 4)"
curl -Lo /tmp/kind "https://kind.sigs.k8s.io/dl/${KIND_VERSION}/kind-linux-amd64"
sudo install -o root -g root -m 0755 /tmp/kind /usr/local/bin/kind
rm /tmp/kind
```

### kubectl

```bash
KUBECTL_VERSION="$(curl -L -s https://dl.k8s.io/release/stable.txt)"

curl -LO "https://dl.k8s.io/release/${KUBECTL_VERSION}/bin/linux/amd64/kubectl"
curl -LO "https://dl.k8s.io/release/${KUBECTL_VERSION}/bin/linux/amd64/kubectl.sha256"

echo "$(cat kubectl.sha256)  kubectl" | sha256sum --check

sudo install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl

rm kubectl kubectl.sha256
```

### проверка

```bash
kind version
kubectl version --client
```

## кластер

### конфигурация kind

control-plane - единственная нода кластера.  
extraPortMappings - пробрасывает порты из контейнера-ноды на wsl.  
порт 80 будет использоваться для http ingress, 443 для https.  

проверка что порты на wsl не заняты
```bash
sudo ss -lntp | grep -E ':(80|443)\s' || true
```

### создание кластера

```bash
kind create cluster \
  --name itk-test \
  --config kind-config.yaml \
  --wait 5m
```

### проверка кластера

```bash
kind get clusters
kubectl cluster-info
kubectl get nodes -o wide
kubectl get pods -A
```

## ingress controller

### подготовка

сначала устанавливаю helm
```bash
sudo snap install helm --classic
helm version --short
```

теперь добавляю репозиторий traefik
```bash
helm repo add traefik https://traefik.github.io/charts
helm repo update
helm search repo traefik/traefik
```

проверка настроек портов и ingress provider
```bash
helm show values traefik/traefik
```
ports, providers, ingressClass

### конфигурация traefik
hostPort связывает порты pod traefik с портами kind ноды.  
extraPortMappings в `kind-config.yaml` уже связывает порты ноды с портами wsl.  
`isDefaultClass: true` делает traefik ingress-контроллером по умолчанию.  
`kubernetesIngress.enabled: true` включает обработку обычных ресурсов ingress.  

проверка конфигурации
```bash
helm template traefik traefik/traefik \
  --namespace traefik \
  --create-namespace \
  --values traefik-values.yaml \
  > /tmp/traefik-rendered.yaml

grep -n -A 8 'hostPort:' /tmp/traefik-rendered.yaml
grep -n -A 12 'kind: Service' /tmp/traefik-rendered.yaml
```

### установка traefik

```bash
helm install traefik traefik/traefik \
  --namespace traefik \
  --create-namespace \
  --values traefik-values.yaml \
  --wait \
  --timeout 5m
```

проверка
```bash
kubectl get pods -n traefik -o wide
kubectl get svc -n traefik
kubectl get ingressclass
```

### проверка доступности traefik

```bash
curl -i http://localhost/
```
ожидаемый результат 404

## развёртывание кластера

```bash
kubectl apply -f manifests/namespace.yaml
kubectl apply -f manifests/configmap.yaml
kubectl apply -f manifests/deployment.yaml
```

проверка
```bash
kubectl get namespace itk-test
kubectl get configmap app-config -n itk-test -o yaml
```

запуск
```bash
kubectl rollout status deployment/itk-test-webapp -n itk-test
```

проверка
```bash
kubectl get pods -n itk-test -o wide
kubectl get deployment itk-test-webapp -n itk-test
```

## балансировка

`port: 80` - порт kubernetes service.  
`targetPort: http` - порт контейнера 8080.  
selector связывает service с тремя pod deployment.  

применение
```bash
kubectl apply -f manifests/service.yaml
```

проверка
```bash
kubectl get svc itk-test-webapp -n itk-test
kubectl get endpoints itk-test-webapp -n itk-test
```

дополнительно проверю доступность приложения через service из временного пода:
```bash
kubectl run curl-test \
  -n itk-test \
  --image=curlimages/curl:latest \
  --restart=Never \
  --rm -it \
  --command -- curl -s http://itk-test-webapp/health
```

## ingress

`ingressClassName: traefik` передаёт обработку правила контроллеру.  
host - имя виртуального хоста.  
`path: /` - все http запросы направляются в service.  
backend указывает на сервис, а не напрямую на под. распределение между репликами остаётся задачей kubernetes service.  

применение
```bash
kubectl apply -f manifests/ingress.yaml
```

проверка
```bash
kubectl get ingress -n itk-test
kubectl describe ingress itk-test-webapp -n itk-test
```

проверка доступа через traefik
```bash
curl -i http://itk-test.localhost/
curl -i http://itk-test.localhost/health
```

проверка через внешний маршрут
```bash
for endpoint in /health/live /health/ready; do
  printf '%-15s ' "$endpoint"
  curl -s -o /dev/null -w '%{http_code}\n' \
    "http://itk-test.localhost${endpoint}"
done
```
