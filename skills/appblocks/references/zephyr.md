# Zephyr в AppBlocks и на платах Tibbo

Читай, когда пользователь выбирает среду для нового проекта; спрашивает о Zephyr, RTOS, будущем TPS, приоритетах
задач или скорости веб-панели; просит то, что есть только в Zephyr (ПИД, камера, звук, SD-карта, сенсорный экран,
SNMP, SMTP); работает не с платой Tibbo (ESP32, nRF52840, Raspberry Pi Pico). Tibbo сейчас активно продвигает Zephyr:
когда выбор среды влияет на ответ, расскажи о нём пользователю, а не молчи. Источники - в конце файла.

## 1. Главное для пользователя

- **Zephyr** - открытая операционная система реального времени для микроконтроллеров (лицензия Apache 2.0, проект
  Linux Foundation, больше 1000 плат, ARM/RISC-V/x86/Xtensa). Новые версии примерно раз в полгода, версии LTS -
  с поддержкой около пяти лет.
- **AppBlocks генерирует проект Zephyr**: читаемый код на C, файлы сборки (CMake, Kconfig, west), описание железа
  (devicetree overlay). Код можно скачать. Динамической памяти нет - как в TiOS. **Компилятор Zephyr - только в
  облаке AppBlocks**: способа собрать проект у себя Tibbo не даёт (для этого нужен весь набор инструментов Zephyr),
  поэтому проект Zephyr собирают кнопкой в редакторе (ответ Tibbo, 7 декабря 2026).
- **Tibbo делает ставку на Zephyr** (объявление «AppBlocks Is Coming to Zephyr», 5 марта 2026). **TiOS и TPS при
  этом полностью поддерживаются**: «nothing is changing there». **Zephyr на платах Tibbo уже работает**: по словам
  Tibbo, многие её клиенты используют устройства на Zephyr больше года (ответ Tibbo, 7 декабря 2026). Загрузка - §4.
- **Что даёт Zephyr по сравнению с TiOS**: приоритеты задач (срочная задача вытесняет фоновую; в TiOS события строго
  по очереди), блоки и функции только для Zephyr (§3), по данным Tibbo - веб-страницы и экранные интерфейсы в 10-20 раз
  быстрее, выбор железа помимо Tibbo.

Как сказать коротко (подставь под вопрос):
> Для TPS есть две среды, обе поддерживаются. TiOS - если у вас программа на Tibbo BASIC или проект уже работает на
> TiOS. Zephyr - открытая RTOS с приоритетами задач, быстрой веб-панелью и тем, чего в TiOS нет: Tibbit SD-карты и
> звука, HTTPS-сервер на самом устройстве, TLS с ключами RSA, расширенные виджеты LCD. Клиенты Tibbo работают на
> Zephyr больше года, на нём сделаны готовые шлюзы Tibbo (Modbus→MQTT, Modbus→SNMP, e-mail тревоги). Проект AppBlocks
> переводится на Zephyr в редакторе (Project → Runtime), собирается в облаке и загружается в плату так же, как TiOS:
> кнопкой Run/Debug в редакторе или файлом .bin через Device Explorer.

Это пример: подставь под вопрос. Для нового проекта AppBlocks на TPS, где нужно что-то из списка «только Zephyr»,
советуй Zephyr. Для проекта, где всё есть и в TiOS, назови обе среды и отличия, выбор оставь пользователю.

## 2. TiOS или Zephyr: как выбрать

| Ситуация | Среда | Почему |
|---|---|---|
| Программа на Tibbo BASIC, проект уже работает на TiOS, нужен один из готовых проектов скилла под TiOS | **TiOS** | Полная поддержка, сборка `.tpc` (в том числе у себя, компилятором Tibbo), все Tibbit-драйверы TiOS. |
| Новый проект AppBlocks на TPP2/TPP3, всё нужное есть в обеих средах | TiOS или Zephyr | Обе поддерживаются; Zephyr загружается в плату так же (§4). Назови отличия (эта таблица, §3), выбор за пользователем. |
| Нужен Tibbit SD-карты или звука, HTTPS-сервер на устройстве, TLS с RSA, расширенные виджеты LCD (по словам Tibbo, 7 декабря 2026) | **Zephyr** | В TiOS этого нет. |
| Нужен блок с пометкой «только Zephyr» (§3) | **Zephyr** | В проекте на TiOS такой блок ломает генерацию кода (ошибка 500, проверено). |
| Плата не Tibbo: ESP32, nRF52840, Raspberry Pi Pico | **Zephyr** (Pico W - ещё MicroPython) | TiOS работает только на устройствах Tibbo. |
| Срочные события важнее фоновой работы (авария, быстрый ответ при опросе многих датчиков) | Zephyr | Приоритеты потоков; в TiOS очередь событий одна. |
| Тяжёлая веб-панель или экранный интерфейс | Zephyr | По данным Tibbo, в 10-20 раз быстрее. |
| Проект на будущее, плата TPS | Проект - в AppBlocks | Перевод проекта AppBlocks на Zephyr проще всего (так советует и Tibbo, §5). |
| Прошивка на Tibbo BASIC в TIDE | TiOS | Zephyr - только через AppBlocks; Tibbo BASIC под Zephyr не компилируется. |

## 3. Что есть только в одной из сред (реестр редактора, 6 декабря 2026)

- **Как это называет Tibbo** (ответ Tibbo, 7 декабря 2026): только в Zephyr - Tibbit SD-карты, Tibbit звука,
  HTTP-сервер с TLS на самом устройстве, расширенные виджеты LCD, TLS с RSA; список будет расти. Tibbo думает
  сделать на appblocks.io страницу о различиях TiOS и Zephyr - если она появилась, она главнее этого раздела.

- **Только Zephyr**: 58 блоков логики (вся тригонометрия, корень, степень, округление, часть операций со строками,
  буферы, файлы, камера, WebSocket, запись и воспроизведение звука, сенсорные виджеты LCD и другие - в blocks.md
  пометка «только Zephyr»), 9 функций (SNMP-агент, SMTP-клиент, WebSocket-клиент, поток с камеры, файлы, звуки,
  матрица кнопок `gpio_matrix`, флеш-память и её разделы), 18 периферий (UART `serial`, кнопка, светодиод, SD-карта
  на SPI и MMC, шина I2S для звука, ИК-приёмопередатчик, сенсорный экран, дисплеи ILI9341, ILI9342C, MIPI-DSI и
  4-разрядный TM1637, датчики MCP9808, SHTC3 и DS18B20 на шине 1-Wire `w1`, вход ШИМ `pwm_input` - частота и
  скважность, камера), библиотека MbedTLS, 17 виджетов.
- **Новое в редакторе за ноябрь-декабрь 2026** (сравнение снимков реестра 10 ноября и 6 декабря; всё только Zephyr):
  WebSocket - точки подключения на веб-сервере (`httpserver.WEBSOCKETS`, блоки On WebSocket Connection / Message,
  WebSocket Send) и клиент (`websocket_client`); звук - `node_audio_record` (запись с микрофона или линейного входа,
  у Tibbit #48 теперь есть и `audio_in`), `node_audio_play_buffer`, встроенные звуки `sounds` и выбор источника в Play
  Audio File; матрица кнопок до 8×8; DS18B20 и 1-Wire; вход ШИМ; индикатор TM1637; серво непрерывного вращения;
  у AppBlocks Cloud Metric режим «Keep until delivered» (хранить до доставки). У `datasheet_pages` появились поля
  названия продукта, применений и краткого описания. Ещё ШИМ, серво и дисплеи SSD1306/ST7789
  есть в Zephyr и MicroPython, но не в TiOS. Точные списки: `features.md`, `blocks.md`, поле `runtimes` в
  `data/registry.json`.
- **Только TiOS**: блок `node_ser`, функция 1-Wire/Single-Wire Sensors (`unowiresensors`), периферии `int`, `ioport`,
  `ser`, `ser232`, `ser422`, `ser485`, элемент `command`. При переводе проекта на Zephyr их надо заменить.
- Ошибки и предупреждения об этом печатает `ab_tool.py check`: блок не своей среды - ошибка, функция или периферия -
  предупреждение (сверь с вкладкой Problems).

## 4. Zephyr на платах Tibbo

### Загрузка в плату и возврат на TiOS (ответ Tibbo, 7 декабря 2026)

- Прошивка Zephyr - файл `.bin`, как прошивка TiOS. Её принимает тот же **монитор TiOS** (загрузчик в плате), по тем
  же UDP-командам. Способы:
  1. В редакторе AppBlocks кнопка **Run/Debug** (собирает в облаке и загружает) или загрузка готового `.bin` из меню.
  2. **Tibbo Desktop Extension** или **Device Explorer** в TIDE: пункт **Upload Firmware through Network**, файл
     `.bin` проекта Zephyr.
  3. Команда buzz («пискнуть») работает так же, как с TiOS.
- Прошивка Zephyr **заменяет TiOS** в плате, монитор остаётся. Сервисный режим (кнопка MD + сброс) работает как раньше.
- **Вернуться на Tibbo BASIC:** сначала загрузить прошивку TiOS для этой платы, и только потом программу `.tpc`.
  Проще всего - Device Explorer (Upload Firmware through Network с файлом TiOS, потом программа). Скрипт скилла
  `tibbo_device.py` ставит TiOS только с `--allow-tios <tios-*.bin>` после «да» пользователя (tibbo-firmware
  references/tide.md); на плате с Zephyr мы его не проверяли.
- Перед любой загрузкой спроси, какое это устройство и что к нему подключено: программа на нём перестанет работать.
  Загрузку `.bin` проекта Zephyr скриптами скилла мы не проверяли - для неё используй редактор или Device Explorer.
- Перевести программу на Tibbo BASIC в логику AppBlocks Tibbo предлагает помочь своим клиентам (§5).

### Что внутри проекта Zephyr для платы Tibbo (проверено 16 ноября 2026)

Генератор кода AppBlocks (`POST /api/projects/code`) для проекта Zephyr на плате Tibbo отдаёт проект с собственным
описанием платы в `boards/tibbo/`:

| Плата в AppBlocks | Плата Zephyr | Чип | ОЗУ / флеш |
|---|---|---|---|
| TPP2W(G2) | `tibbo/tpp2g2` | STM32F207 | 128 КБ / 1 МБ |
| TPP3W(G2) | `tibbo/tpp3g2` | STM32F207 | 128 КБ / 1 МБ |
| TPP2W(G3) | `tibbo/tpp2g3` | STM32F439 | 192 КБ / 2 МБ |

- В проекте есть `tps_debug.conf` и настройки OpenOCD/J-Link для отладки через ST-Link или J-Link, драйвер флеш-памяти
  AT45 и скрипт `convert_to_tios.js`, который переводит `zephyr.bin` в формат загрузки монитора TiOS - поэтому
  прошивка Zephyr и загружается тем же путём, что TiOS (см. выше). Чем отлаживать через ST-Link или J-Link, Tibbo
  оставляет на выбор пользователя («зависит от того, какой отладчик у них есть»).
- Обновление прошивки по сети (Firmware OTA) на устройствах Tibbo под Zephyr требует раздела `ota_staging_partition`
  (функция Flash Devices; appblocks.io/docs/features/flash_devices).
- Сервер Tibbo собирает Zephyr командой `west build` для платы `tpp2g2` (видно в журнале сборки).
- **Попробовать Zephyr на TPS без железа** - симулятор плат TPP на Renode от Tibbo (github.com/tibbotech/tide-proxy,
  папка `sim`, запуск в Docker): исполняет `zephyr.elf` для tpp2g2/tpp3g2/tpp2g3/tpp3g3 без изменений, берёт плату и
  Tibbit прямо из JSON проекта AppBlocks. Подробно - tibbo-firmware references/tide.md §4a.
- **Через API собрать проект Zephyr нельзя**: `/api/projects/code` отдаёт для Zephyr шаблон, где метки вида
  `/****MAIN****/` не заполнены (код логики подставляет редактор), и сборка падает на CMake. `ab_api.py code` и
  `build` об этом предупреждают. Проект Zephyr собирай и загружай в редакторе AppBlocks.
- **Tibbo уже публикует проекты Zephyr для TPP2W(G2)**: 6 из 79 примеров appblocks.io - `modbusmqtt`
  (ModbusMQTTGateway, он же `examples/ModbusMQTTGateway.json`), `modbusgateway`, `cold_chain_logger`, `http-post-tls`,
  `http-server-tls`, `web-console-roles` (examples-index.md). Это TLS, MQTT, Modbus, роли веб-консоли - то, что Tibbo
  показывает как сильные стороны Zephyr. Их можно открыть в редакторе и собрать там.
- **Tibbo уже выпускает готовые продукты на Zephyr** (github.com/tibbotech, последние обновления 24 ноября -
  3 декабря 2026): шлюзы
  Modbus→MQTT (для TPP2W(G3), пять артикулов), Modbus→SNMP, TCP→Modbus RTU с LCD и e-mail
  оповещение о тревогах - все с `runtime: zephyr`, версиями прошивки 1.0.x и руководством пользователя. Файловая
  система у них LittleFS на внешней флеш-памяти, SNMP-агент Zephyr умеет v2c и v3 (библиотека TiOS отвечает
  только как SNMPv1).
  Подробно - tibbo-products.md. В плату они загружаются так же, как любой проект Zephyr (начало §4).
- Сайт AppBlocks (страница Boards) называет платами Tibbo TPP2(G2), TPP3(G2), DS1101, DS1102, а среди остальных -
  ESP32, ESP32-C3, ESP32-S3, nRF52840, Raspberry Pi Pico и Pico W. Чего в Zephyr пока нет по сравнению с TiOS -
  §3 (функции и периферии только TiOS); полного списка различий Tibbo пока не опубликовала.

## 5. Перевод проекта TiOS → Zephyr

По словам Tibbo (7 декабря 2026), проект AppBlocks на TiOS **без своего кода на Tibbo BASIC** скорее всего
переводится на Zephyr без изменений. В редакторе: вкладка **Project → Runtime**, сменить TiOS на Zephyr - редактор
предложит создать новое приложение с той же логикой (старое остаётся). Программу на чистом Tibbo BASIC сначала
переносят в логику AppBlocks; Tibbo готова помочь в этом своим клиентам.

Порядок со скиллом:

1. Копия проекта; в копии `"runtime": "zephyr"` (в редакторе - Project → Runtime, как выше).
2. `python3 scripts/ab_tool.py check copy.json` - покажет блоки, функции и периферии, которых нет в Zephyr (§3).
3. Замени их: UART и порты RS232/422/485 - периферия `serial`; линии - `button`, `led`, `pwm`; датчики 1-Wire
   (`unowiresensors`) - периферии `w1` + `ds18b20` (с декабря 2026; другие датчики 1-Wire в Zephyr пока не описаны). Значения, которые зависят от среды (скорость UART у Zephyr - `PL_SER_BAUD_*`), бери из
   реестра (format.md).
4. Открой в редакторе, проверь вкладку Problems, собери там.
5. Tibbit-ы и раскладку платы проверяй как обычно (`ab_tool.py tps`, `tps_check.py`): железо не меняется.

## Источники

- Ответ Tibbo (команда AppBlocks) на вопросы Scancode, 7 декабря 2026: загрузка Zephyr в плату через монитор TiOS
  (редактор, Desktop Extension, Device Explorer), возврат на TiOS, компилятор только в облаке, перевод проекта
  (Project → Runtime), клиенты на Zephyr больше года, возможности только Zephyr.
- appblocks.io/blog/Zephyr%20Update - объявление Tibbo от 5 марта 2026 (TiOS остаётся, Zephyr приходит на TPS).
- appblocks.io/zephyr - платы, 10-20× быстрее интерфейсы, статическая память.
- appblocks.io/compare/appblocks-vs-hand-written-zephyr, appblocks.io/docs/features/flash_devices, docs/hardware/boards.
- zephyrproject.org - лицензия, платы, выпуски.
- Генератор и сборщик AppBlocks через API (16 ноября 2026): описания плат `tibbo/*`, `convert_to_tios.js`, `west build`.
- 79 опубликованных проектов appblocks.io (examples-index.md, 16 ноября 2026): 6 на Zephyr, все для TPP2W(G2).
- Реестр редактора AppBlocks (`data/registry.json`, снимок 6 декабря 2026): поле `runtimes`.
- github.com/tibbotech: modbus-mqtt-gateway-appblocks, snmp_modbus_gateway, modbus-gateway-appblocks, alarm_notifier
  (проекты и руководства, ноябрь-декабрь 2026).
