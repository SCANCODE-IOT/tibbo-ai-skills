# SNMP: агент в AppBlocks (Zephyr), шлюз Tibbo и проверка с компьютера

Читай, когда пользователь хочет отдавать данные устройства в систему мониторинга по SNMP (Zabbix, PRTG, свой NMS),
открыл шлюз Modbus ↔ SNMP Tibbo или спрашивает про OID, community и SNMPv3. Источники: руководство шлюза
`tibbotech/snmp_modbus_gateway` (product_guide.md, правка 11 декабря 2026; в шапке руководства версия 1.0.2, в файле
проекта 1.0.3), страница
tibbo.com/modbus-snmp-gateways.html и реестр редактора (снимок 6 декабря 2026, features.md и blocks.md).

## 1. Какой путь выбрать

| Задача | Путь |
|---|---|
| Регистры Modbus RTU в мониторинг по SNMP, без программирования | Готовый шлюз Tibbo (tibbo-products.md): копия проекта `examples/tibbo_snmp_gateway.json` |
| Свои данные устройства (датчики, входы) по SNMP | Свой проект AppBlocks на **Zephyr** с функцией SNMP Agent (§2) |
| Программа на Tibbo BASIC (TiOS) | Библиотека `snmp` (tibbo-firmware references/libraries.md): отвечает только как SNMPv1 с community `public`, v2c и v3 нет |

SNMP-агент в AppBlocks есть **только в Zephyr** (на странице сравнения appblocks.io/compare/tios-vs-zephyr SNMP agent -
в списке «Zephyr adds»). В проекте на TiOS функции SNMP Agent и блоков SNMP нет; в реестре есть только переключатель
библиотеки `snmp` (features.md), блоков к ней нет.

## 2. Функция SNMP Agent в AppBlocks (`snmp_agent`)

Поля (features.md): `PORT` (161), `READ_COMMUNITY` (`public`), `WRITE_COMMUNITY` (`private`), `SYSDESCR`,
`SYSOBJECTID` (по умолчанию `1.3.6.1.4.1.20738`, номер Tibbo), `SYSCONTACT`, `SYSNAME`, `SYSLOCATION`, `V3_ENABLED`,
`OBJECTS` (объекты `snmp_object`), `USERS` (пользователи `snmp_user`), `OBJECT_CAPACITY` (по умолчанию 16, до 256 -
столько объектов агент держит), `LOG_LEVEL`. Нужна сеть (`net`).

- Объект `snmp_object`: `NAME`, `OID`, `DATA_TYPE` (Integer, Octet String, Object ID, IP Address, Counter32, Gauge32,
  TimeTicks, Opaque, Counter64), `ACCESS` (read-only или read-write), `VALUE`.
- Пользователь SNMPv3 `snmp_user`: `NAME`, `SECURITY_LEVEL`, `AUTH_PROTOCOL` (MD5 или SHA), `AUTH_PASSWORD`,
  `PRIV_PROTOCOL` (DES или AES), `PRIV_PASSWORD`. В реестре редактора у `SECURITY_LEVEL` один вариант - Auth & Priv
  (authPriv); шлюз Tibbo по странице tibbo.com умеет noAuthNoPriv, authNoPriv и authPriv. Для DES в шлюзе есть свой
  сервис, который включает шифр в сборке Zephyr (format.md, свои блоки).
- Блоки (blocks.md, все только Zephyr): **Set SNMP Object Value** (`node_snmp_set_value`), **Get SNMP Object Value**
  (`node_snmp_get_value`), событие **On SNMP Object Set** (`node_snmp_object_set`, приходит, когда менеджер сделал
  SET), **Send SNMP Trap** (`node_snmp_send_trap`: адрес, порт 162, community, TRAP_OID, объект).
- Заводские `public` / `private` и пароли v3 из примера одинаковы у всех устройств. Перед установкой - свои значения,
  лучше через настройки веб-консоли (linked_setting), чтобы менять без перепрошивки.

## 3. Как устроены OID в шлюзе Tibbo

- Значение лежит по **скалярному OID** `<sysObjectID>.1.<OID_COLUMN>.0`. Пример из руководства: sysObjectID
  продлён до `1.3.6.1.4.1.20738.45.46`, значение с колонкой 401 - `1.3.6.1.4.1.20738.45.46.1.401.0`.
- Конечный `.0` обязателен при запросе одного значения. `OID_COLUMN` у каждой точки свой (уникальный). Файл MIB не
  нужен: полный OID проще всего взять из вывода `snmpwalk`.
- Значения и настройки:
  - точки Modbus - строки таблицы `TABLE_DEVICES_INPUT` (до 30, колонка задаётся в строке);
  - настройки устройства - таблица `TABLE_SETTINGS` (только чтение в консоли, у каждой настройки своя колонка):
    например 65503 - DHCP (`NET_DHCP`), 65505 - IP-адрес, 65506 - маска, 65520 - перезагрузка (`SYS_REBOOT_DEVICE`);
  - **65534** - ответ на последнюю запись: `SUCCESS` или ошибка с подсказкой, держится 30 с, потом `IDLE`.
- Запись в Modbus (SET) идёт функциями FC5 (катушка) и FC6 (регистр 16 бит), до трёх повторов (tibbo.com). Новая
  настройка устройства применяется только после перезагрузки; запись в Modbus - сразу.
- Перезагрузка по SNMP: два SET `true` в колонку 65520 в течение 10 с. После первого колонка показывает `true (1/2)`.

## 4. Проверка с компьютера (net-snmp)

SNMPv2c (адрес, community и sysObjectID подставь свои):

```text
snmpwalk -v2c -c public 192.168.1.40 1.3.6.1.4.1.20738.45.46
snmpget  -v2c -c public 192.168.1.40 1.3.6.1.4.1.20738.45.46.1.401.0
snmpset  -v2c -c private -t 5 -r 0 192.168.1.40 1.3.6.1.4.1.20738.45.46.1.207.0 i 4546
snmpget  -v2c -c public 192.168.1.40 1.3.6.1.4.1.20738.45.46.1.65534.0
```

- `-t 5 -r 0`: ждать ответа 5 с и не повторять. Руководство Tibbo советует так делать, если `snmpset` отваливается по
  тайм-ауту, и предупреждает, что старые устройства Modbus отвечают медленно. Наше объяснение: запись идёт через Modbus
  и может не уложиться в стандартное ожидание, а повтор отправил бы её второй раз.
- После `snmpset` сразу (в пределах 30 с) прочитай колонку 65534.
- `snmpset` меняет регистр в полевом устройстве или настройку шлюза (адрес, перезагрузка): сам такие команды не
  запускай, только после «да» пользователя на конкретную запись.

SNMPv3, уровень authPriv (общий вид из руководства):

```text
snmpwalk -v3 -t <timeout> -r <retries> -l authPriv -u <username> -a <auth-protocol> \
  -A <authentication-password> -x <privacy-protocol> -X <privacy-password> <device-ip> <SysObjectID>
snmpget  ... <device-ip> <SysObjectID>.1.<OID_COLUMN>.0
snmpset  ... <device-ip> <SysObjectID>.1.<OID_COLUMN>.0 <type> <value>
```

На Windows вместо командной строки подойдёт любой SNMP-клиент с поддержкой v2c и v3.

## 5. Частые проблемы (по руководству шлюза)

| Признак | Что проверить |
|---|---|
| Менеджер не достаёт до шлюза | IP и маршрут, порт SNMP (161), community или учётные данные v3 |
| `No Such Object` / `No Such Instance` | Полный OID из `snmpwalk`, не забыт ли `.0` |
| Значение старое или 0 | Последний опрос в `TABLE_DEVICES_OUTPUT`, проводка RS-485, скорость, чётность и биты на вкладке Serial |
| SET не проходит | Write community не пустая и совпадает (v2c), учётные данные v3; ответ в колонке 65534 |
| SET отваливается по тайм-ауту | Увеличить `-t`, поставить `-r 0` |

## 6. Zabbix и другие менеджеры

- Шлюз Tibbo (Zephyr) отвечает по v2c и v3: обычные элементы SNMPv2 или SNMPv3 в Zabbix.
- Программа на TiOS с библиотекой `snmp` отвечает как SNMPv1 с community `public`: элемент SNMPv2 в Zabbix не примет
  ответ (тайм-аут), нужен элемент SNMPv1 (tibbo-firmware libraries.md).
- Больше 30 точек: несколько шлюзов, у каждого своя линия RS-485, в Zabbix - хост на шлюз с общим шаблоном
  (tibbo-products.md).
