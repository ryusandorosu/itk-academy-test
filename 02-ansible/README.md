# 02. ansible

виртуальную машину поднимаю локально через virtualbox с vagrant

## установка

в vagrantfile устанавливается только python так как он нужен для ansible, остальное будет устанавливаться им. а также задаётся конфигурация виртуальной машины

скачиваю образ виртуальной машины
```
vagrant box add bento/ubuntu-24.04 --provider virtualbox --architecture amd64 --box-version 202510.26.0
```

затем из директории 02-ansible поднимаю машину
```
vagrant up --provider=virtualbox
```

проверяю что соединение с машиной устанавливается
```bash
ping -c 3 192.168.56.10
nc -vz -w 3 192.168.56.10 22
```
ssh подключение через vagrant также устанавливается корректно, перехожу к следующему этапу

## ansible

так как у меня ansible уже был установлен и использовался с wsl, перекидываю рабочую копию ключа с `.vagrant` в wsl: `/home/ryusandorosu/.ssh/itk-vagrant`  

сначала создал `hosts.yml` и проверил что ansible подключается к машине
```bash
ansible -i ansible/inventory/hosts.yml app_servers -m ansible.builtin.ping
```

для того чтобы конфиг ansible подхватывался из wsl передаю ему переменную
```bash
export ANSIBLE_CONFIG="$PWD/ansible.cfg"
```

установка докера и деплой веб-приложения с балансировщиком
```bash
ansible-playbook ansible/playbooks/deploy-app.yml
```

### docker

проверка
```bash
docker --version
docker compose version
systemctl status docker
```

### веб-приложение

проверка контейнеров
```bash
vagrant ssh
sudo docker compose -f /opt/itk-test/compose.yml ps
sudo docker network inspect test-network
```

проверка работы веб-приложения в контейнерах
```bash
for ip in 172.30.0.11 172.30.0.12 172.30.0.13; do
    echo "=== $ip ==="
    curl -s "http://${ip}:8080/health"
    echo
done

curl -s http://172.30.0.11:8080/
```
ответ содержит переменные заданные в app/defaults

проверка остальных эндпоинтов
```bash
for ip in 172.30.0.11 172.30.0.12 172.30.0.13; do
    echo "=== $ip ==="
    for endpoint in health health/live health/ready metrics; do
        printf "%-15s " "/$endpoint"
        curl -s -o /dev/null -w "%{http_code}\n" "http://${ip}:8080/${endpoint}"
    done
done
```

### nginx

nginx по умолчанию использует round robin для балансировки и я оставил его, так как все экземпляры приложения идентичны и не хранят состояние пользовательских сессий - их тут нет, поэтому нет надобности учитывать индивидуальную нагрузку на каждый бэкенд или обеспечивать привязку клиента к определённому экземпляру.
приложение примитивное, нагрузки на него нет и поэтому применение прочих алгоритмов на мой взгляд избыточно, даже случайного распределения.

проверка
```bash
sudo docker compose -f /opt/itk-test/nginx/compose.yml ps
curl -i http://localhost:8080/health
curl -s http://localhost:8080/
```

проверка с основной системы тоже работает
```bash
curl http://192.168.56.10:8080/
```

проверка что используется циклический алгоритм распределения нагрузки
```bash
for i in {1..9}; do
    curl -s http://localhost:8080/ \
        | grep -oP '(?<=<dt>Hostname</dt><dd>)[^<]+'
done
```
