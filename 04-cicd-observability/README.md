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
