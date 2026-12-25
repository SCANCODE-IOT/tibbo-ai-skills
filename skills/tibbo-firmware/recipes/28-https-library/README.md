# 28 · HTTPS через библиотеку HTTP и DNS (Tibbo BASIC)

Собрано на TIDE 5.04.50 в Debug и Release для TPP3W(G2) и TPP2W(G2). В комплекте выбран TPP3W(G2). Для второй платы смените platform в рабочей копии app.tpr. Запуска на контроллере не было. Вывод sys.debugprint смотрите в Debug.

Сетевой обмен по умолчанию заблокирован. Пример предназначен только для выделенного Ethernet-стенда. Для будущего испытания в рабочей копии задайте в global.tbh адрес платы BOARD_IP и локальный DNS HTTP_DNS_SERVER в одной подсети /24. Замените lab-ca.der действующим лабораторным CA в бинарном DER. В комплекте синтетический сертификат для контроля упаковки, он не предназначен для доверия. Проверьте часы. Только после настройки измените LAB_ENABLED на 1 и пересоберите. Не подключайте к производственной сети.

Локальный DNS должен разрешать SERVER_NAME. Кнопка MD ставит в очередь один GET /status. Проверьте результат DNS, события сокета, код HTTP, завершение и число байтов. Штатные повторы DNS возможны. При общем тайм-ауте через 120 тиков клиент останавливается до перезапуска приложения. Вывод «Complete» не гарантирует 200 или корректное содержимое. Сравните с рецептами 26–27.

Перед сборкой укажите каталог libraries из вашей локальной выгрузки AppBlocks TiOS (src_lib_ver=2_01_05). Из корня навыка выполните команду ниже. Скрипт проверит SHA-256 шести файлов и создаст отдельный проект. Библиотеки в архив навыка не входят.

~~~text
python scripts/tibbo_http_example.py C:/export/libraries C:/work/https28
~~~

В этой версии библиотека сама управляет сокетами и запрашивает TLS-буфер. При переносе в общий проект проверьте конкуренцию сокетов и выделение памяти.

| Файл | SHA-256 |
|---|---|
| libraries/dns/dns.tbh | `3ab5edaf0a205cbac26e72ac90e686e8932f9c6a4751874a260658c36e2366e8` |
| libraries/dns/dns.tbs | `f9562935464fc29e8337c000cc91eada370a046d2a926ce7dcef4c467c2bf71c` |
| libraries/http/http.tbh | `df5649582d7196f1afd56fade0e904e1e0d85efb6c46b9520cc786baa27e9281` |
| libraries/http/http.tbs | `ef91a799ea2543222da1921c982b5e0ef5fddaa786e7d2386312cde79dc8794f` |
| libraries/sock/sock.tbh | `0409f2ce46ce733107a96fc1d0faf71e4aa052e75150c6b4f82d4e022924367d` |
| libraries/sock/sock.tbs | `19a76c7b380740dbfd1ec658510f2862dcf6231337271ff2c738ebd156e57171` |

Проверка из корня навыка

```text
python scripts/tibbo_lint.py C:/work/https28
python scripts/tibbo_build.py C:/work/https28 --local --jobs 1 --memory --debug --verify-resources
```
