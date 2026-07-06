kubectl exec -it postgres-db-c5d6d64db-gqdnf -- psql -U postgres
# 1. Собираем свежий образ (обязательно с тем же тегом v4, чтобы не менять конфиги)
docker build -t krisha-parser:v4 .

# 2. Сохраняем образ в файл-архив
docker save krisha-parser:v4 > krisha-parser-v4.tar

# 3. Импортируем архив в хранилище k3s (требуются права root)
sudo k3s ctr images import krisha-parser-v4.tar

# 4. Удаляем старый под, чтобы Kubernetes тут же запустил новый с обновленным кодом
# Сначала найдем имя пода:
kubectl get pods

# Теперь удалим его (подставь имя своего пода из команды выше):
kubectl delete pod <имя_твоего_пода>
