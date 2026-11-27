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
