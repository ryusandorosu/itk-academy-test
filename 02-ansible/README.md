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
```
ansible -i ansible/inventory/hosts.yml app_servers -m ansible.builtin.ping
```

для того чтобы конфиг ansible подхватывался из wsl передаю ему переменную
```
export ANSIBLE_CONFIG="$PWD/ansible.cfg"
```

### docker

установка
```
ansible-playbook ansible/playbooks/install-docker.yml
```

проверка
```
docker --version
docker compose version
systemctl status docker
```

### веб-приложение

деплой
```
ansible-playbook ansible/playbooks/deploy-app.yml
```

проверка контейнеров
```
vagrant ssh
cd /opt/itk-test
sudo docker compose ps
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
```
for ip in 172.30.0.11 172.30.0.12 172.30.0.13; do
    echo "=== $ip ==="
    for endpoint in health health/live health/ready metrics; do
        printf "%-15s " "/$endpoint"
        curl -s -o /dev/null -w "%{http_code}\n" "http://${ip}:8080/${endpoint}"
    done
done
```
