# TODO — Elden Ring collection page

**Rule: every thought, every gap, every "later" goes here in the same minute it appears.** A note that
lives only in the chat is a note the next session pays for again. Nothing is too small to list.

## Отметки на локальной карте пропали — 28.11.2026

Его слова: «разберись теперь почему отмеченные заметки пропали даже на локальной карте».

**Что нашли.** Отметки живут только в хранилище браузера и привязаны к адресу страницы. На машине не
осталось ни одной отметки под адресом местной страницы — ни в Chrome, ни в Edge, ни в одном из остальных
браузеров, ни в одной копии. Уцелела ровно одна, на опубликованном адресе: Summonwater Village.
Восстанавливать нечего — данных физически нет. Виновник не доказан: Chrome сам вычищает мелкие сайты,
когда на диске мало места (25.11 на C: оставалось 2,5 ГБ), сходятся и ручная чистка данных сайтов, и
очистка при нехватке места; обе версии, не факт.

**Что сделано, чтобы это не повторилось.** В `build.py` появился `DEFAULT_ROOM = "412"`: страница
с диска, с localhost и с Pages входит в одну комнату без всякой строки запроса — хранилище браузера стало
кэшем, а комната записью. Уцелевшая отметка залита в комнату. Проверено: чистый профиль открывает
опубликованную страницу, видит «комната 412» и подтягивает отметку с сервера; тест двух машин проходит;
`verify_pins.py` — 39 знаков, 106 меток, 119 сверок.

**Цена решения:** любой, кто откроет опубликованную ссылку, попадает в ту же комнату — для публичной
страницы это плата за то, что отметки больше не привязаны к браузеру.

## Выгрузить страницу на GitHub, чтобы Кал тоже отмечал найденное — сделано 27.11.2026

Его слова: «Проверить можно ли выгрузить это на гитхаб так чтобы Кал тоже мог отмечать найденное и была
синхронизация между тем что мы отмечаем».

**Что сделано:** страница опубликована — `https://bababips.github.io/er-plan/`, репозиторий
`bababips/er-plan` (личный аккаунт; рабочий `mindlines` не тронут, подпись задана локально в репозитории).
Оба открывают одну ссылку с кодом комнаты `?room=412`, и отметка, и **снятие** доезжают до второй машины
за 8–10 секунд, без перезагрузки. Механика — папка `sync/`, подробности — `README.md`, раздел
«One room for two».

**Что осталось как есть, нарочно:** комнату закрывает только её код, другой защиты нет — для двоих это
нормально, но код не должен быть секретом. Ссылка без `?room=` больше не выключает обмен: комната 412
стоит по умолчанию (см. ниже). Отметки, поставленные до первой встречи с комнатой, уезжают наверх
один раз, при первом удачном чтении.

## Скин для Торрента в билд — сделано 22.11.2026

Добавлены два: **Spectral Steed Regalia: Carian Silver** (башня Ранни, сундук в нижнем зале у благодати)
и **Spectral Steed Regalia: Funereal Night** (мемориал с мечом юго-восточнее лачуги отшельника на Альтусе).
Категория `Steed`, у обоих метка от MapGenie, иконка с их страницы на вики, русский маршрут в карточке.

**Осталось:** третий скин того же набора — **Tree Sentinel** (сундук в боковой комнате за троном
Стормвейла, после Годрика) в билд не добавлен, он его не называл. Сказать слово — добавлю за десять минут,
всё для этого уже готово.

## Билд-карта elden-map связана с er_items.json — 22.11.2026, 23:40

- **Список билда живёт в двух местах.** Публичная карта под билд
  `https://elden-map.eldenringer.workers.dev/build` (проект `D:\Tools\elden-map`) фильтрует
  данные Fextralife по именам из `er_items.json` (57 вещей; алиасы для комплектов брони и
  Great Epee). Копия списка — `BUILD_ITEMS`/`BUILD_ALIASES` в `worker.js` воркера и та же
  логика в `serve.py`. Правишь здесь — правь и там, потом `wrangler deploy`; иначе карта
  молча останется на старом списке. 21 вещь на их карте меток не имеет (почти вся броня,
  Carian Retaliation, Magic Glintblade, Glintstone Icecrag, Carian Regal Scepter,
  Two-Headed Turtle Talisman) — это пробел их карты, не список билда.

## Два знака: «только убийством» и «есть путь» — 22.11.2026, 23:05

- Правило: черепок — иначе никак; вопрос — убить можно, но есть другой путь (квест, выбор стороны,
  другие копии). `sign` в `media/acq.json` выводится из наличия `alt`, руками не пишется.
- На метках 39 знаков: 18 черепков, 21 вопрос. Вопросы — 35 семян при нужных 30, семь камней памяти,
  обвязки рудокопов, Топс (отдаёт посох по квесту).
- Черепок перерисован в SVG: эмодзи в 22 px кашеобразный. Красный цвет убран — вопрос различает случаи
  лучше цвета. В карточке строка словами, без эмодзи.
- `verify_pins.py` проверяет соответствие знака и данных; сломано нарочно — падает с кодом 1.

**Что осталось:**

- **Разметка по текстам вики, не по игре.** Ошибка видна сразу, но проверки «в игре это правда» нет.
- **«Другой путь» для семян — это другие места, а не квест.** Если для него вопрос должен значить
  строго «есть квест», у 35 семян будет черепок, а вопрос останется только у Топса и Рогатого.
  Сказать одно слово — переделаю за минуту.
- **Не всякий «убить» размечен:** только там, где в тексте есть прямое указание.
- **Десять меток без кадра места**: Ordina Evergaol, East Windmill Pasture, Raya Lucarian Robe,
  Tetsu's Rise (дважды), семена в Caelid / на Вершине великанов / в Лимгрейве, оба скина Торрента.

## «Кто должен умереть» — 22.11.2026, 22:20

- `media/acq.json` (генерирует `acq.py`): у каждой точки написано, как предмет достаётся — лежит, падает
  с врага, падает с босса, с тела, покупается или **с мирного NPC, которого надо убить**. Точка важнее
  предмета: одно семя лежит у дерева, другое падает с Кеннета Хейта.
- Черепок на метке: 34 из 106. Два мирных случая (семя Кеннета, посох Топса) — насыщенным красным,
  остальные серые. В карточке строка словами, в обоих режимах.
- `verify_pins.py` падает, если в маршруте «падает с», а записи нет; если запись указывает на несуществующую
  метку; если у мирного NPC нет предупреждения. Сломано нарочно — падает.
- Заодно закрыт дефект кадров: фото для семени Кеннета было кадром **региона** (страница «Limgrave», фото
  пещеры). `show_shot()` больше не берёт кадры со страниц регионов (19 имён). Меток с кадром 100 → 96.

**Что осталось:**

- **Разметка сделана по тексту маршрута и вики, а не по игре.** Ошибка видна сразу (имя рядом), но
  проверки «в игре это правда» нет.
- **Не всякий «убить» размечен:** только там, где в тексте есть прямое указание. Предметы без меток
  (квестовые) размечены, если у них есть запись предмета; остальные — нет.
- **Десять меток без кадра места**: Ordina Evergaol, East Windmill Pasture, Raya Lucarian Robe, Tetsu's Rise
  (дважды), семена в Caelid / на Вершине великанов / в Лимгрейве, оба скина Торрента. Причина у каждого
  своя: страница региона, нет страницы, старый кадр отклонён.
- **Красный черепок — единственный цветной знак на карте.** Если он окажется незаметным в игре на карте
  или будет мешать — размер и место правятся в одном правиле `.mk .kd`.

## Скины Торрента и карточка точки — 22.11.2026, 21:30

- **Карточка с метки у повторяющихся предметов была карточкой предмета.** Причина: блок точки собирался в
  карточку предмета и только при одной точке (`len(singles) <= 1`). У 35 семечек блока не было вовсе —
  поэтому все они показывали общую подсказку, общий набор из четырёх подземных фото и «6 / 30 found».
  Теперь `openCard` строит блок из данных метки, а всё предметное в режиме `pincard` скрыто.
  Проверено на шести семечках: шесть разных фото, шесть разных маршрутов.
- **Квесты — отдельная вкладка** (Order / By stage / Quests). В общем списке они ели полтора экрана.
- **Два скина Торрента** (Spectral Steed Regalia) добавлены: Carian Silver и Funereal Night, категория
  `Steed`, с метками от MapGenie: башня Ранни и мемориал с мечом юго-восточнее лачуги отшельника.
  Название скина в MapGenie («Funereal Knight») не совпадает с игрой — алиас в `mgpins.py`.
  Меток 106, `verify_pins.py` 119 сверок, код 0; иконок 59, лишних 0.

**Что осталось по этому заходу:**

- **У двух меток скинов нет кадра места** — `media/shots/places/` для них пуст, карточка показывает только
  текст. Нужен кадр сундука в башне Ранни и мемориала в Альтусе (вики-страницы «Ranni's Rise» и
  «Hermit Merchant's Shack» — кандидаты).
- **Скины не проверены в игре.** Данные DLC на месте (`sd/sd_dlc02.bdt`), но что сундук в башне Ранни
  действительно отдаёт скин — это по PC Gamer и MapGenie, а не по его прохождению.
- **У 35 семечек маршрут — одна фраза.** Он короче, чем нужно гайду: нет благодати, от которой идти.
  Это тот же долг «28 маршрутов начинаются с „что это“», только по семечкам.

## Квесты — сделано 22.11.2026, 20:10

Его претензия: квестовые предметы стояли обычными метками, будто до них можно дойти и забрать; квесты не
описаны, секции обязательных квестов нет, пометки «локнуто квестом» нет.

- `quests.json` — семь цепочек (Sellen, Ranni, Fia, Rogier, Thops, Thiollier, Leda & Hornsent), каждый шаг
  сверен с wiki.gg (страница NPC, раздел Questline progression) 22.11.2026. Один источник правды для
  `build.py` и `verify_pins.py`.
- Секция `Quests` сразу после Essentials, с честной строкой «на карте только то, что можно прийти и взять».
  Десять предметов переехали из категорий под свои квесты.
- Метки 112 → 104, причина отсутствия `quest`, проверяется `verify_pins.py`.
- Поиск на карте находит квестовый предмет и открывает его карточку в списке.
- `where_ru` у этих десяти переписан на физическое место — цепочка больше не описывается дважды.

**Что осталось:**

- **Шаги квестов — по вики, не по игре.** В игре их никто не проходил по этой странице: нужна проверка
  на живом прохождении, особенно у Leda & Hornsent (условие появления знаков) и Thiollier (порядок
  нектара и вторжения).
- **Порядок прохождения не выстроен между квестами.** Сейчас каждый квест сам по себе; связки
  (Ranni → Fia через статую Карии, Rogier → Ranni, Thops → Academy key) видны в тексте, но не в списке
  «что делать первым». Гайдодел так не работает — это следующий шаг.
- **Проверки на квесты нет.** `verify_pins.py` знает, что у квестового предмета нет метки, но не проверяет,
  что у каждого предмета из `quests.json` есть карточка и что квест не ссылается на несуществующий предмет.
  Это надо добавить.

## Фото мест — доведено до 107 из 112 (22.11.2026, 17:40)

Влад: кадр **места**, а не предмета в руках. Закрыто так: `places_wiki.py` берёт кадр со страницы
самого места (ближайшие к названию файлы, кадры с благодатью в приоритете, карты подземелий и экраны
загрузки отбрасываются), происхождение пишется в `WIKI_SOURCES.json`, вердикт — в `CLASSES.json`,
`build.py` показывает только доказанное. **107 меток из 112 с кадром места, 109 файлов годны,
4 отброшены.**

- **Главная поломка была в вопросе, а не в модели.** Первый классификатор доверял только зрению с общим
  промптом вкусового профиля: он отвечает «что в кадре главное», поэтому настоящий вид места с
  персонажем в кадре получал `character_fullbody`. Итог — 9 из 77 и 0 из 99. Правильный порядок:
  **сначала происхождение** (файл со страницы этого места и назван в честь него), зрение — только там,
  где происхождения нет.
- **Пять меток без кадра, у каждой причина:** Ordina Evergaol и Tetsu's Rise — на вики нет страницы с
  картинкой; East Windmill Pasture и один кадр Raya Lucaria — старые снимки MapGenie, зрение их не
  приняло. Дальше либо страница появится, либо снимок от Влада.
- **Девять меток Raya Lucaria делят один кадр** (Grand Library). Честно, но скучно: нужен кадр на
  каждую точку.
- **36 файлов без вердикта зрения** больше не блокируют показ — их закрывает происхождение.

## Сделано в этот заход (22.11.2026, после самопроверки)

- **Ложные метки убраны**: Круглый стол и Мохгвин больше не получают точку на листе (раньше три предмета
  стояли одной точкой в море у Лимгрейва). Меток 112, причина отсутствия пишется в страницу машинно
  (`NOPIN`) и проверяется `verify_pins.py`; проверка ломалась нарочно и падала.
- **Иконки** берутся со страницы предмета (`icons.py`), происхождение — `media/icons/SOURCES.json`,
  проверка — `verify_icons.py`. Плитки больше не берут base64 из данных, поэтому страница похудела
  с 1.31 МБ до 458 КБ.
- **Постеры клипов** пересобраны из середины ролика (`posters.py`): у «Hoarfrost Stomp» стоял кадр с огнём.
- **Клип Thops's Barrier** удалён: панель подбора на треть кадра.
- **Карточка**: сначала предмет, потом место; строка свойств не обрезается; подсказка не дублирует маршрут;
  подземные места у многоместных предметов — одна строка, не список.

## Маршрут должен говорить «откуда идти», а не «что это за место» (22.11.2026)

Его замечание: текст «Падает с аватара Эрдтри в малых катакомах Эрдтри» стоял под строкой
`PIN · Minor Erdtree Catacombs` — то есть называл место второй раз. Строку `PIN · место` с карточки
сняли целиком (и слово, и имя места — на карте видно, где ты), так что двойного называния больше нет.

- **Сама правка маршрутов не доведена.** Из 116 строк 28 всё ещё начинаются с «что это»: «Выпадает с
  ночного всадника», «Лежит в сундуке у стены». Формат, который нужен: **от какой благодати → куда идти
  → примета на месте**. Остальные 88 уже в нём.

## Решить: клип на карточке с метки — закрыто 22.11.2026

Клип, эффект, тип и карта с карточки метки убраны (`.card.pincard` скрывает `.vstrip`, `.shot-wrap`,
`.meta`, `.desc`, `.pincrop`). Остаётся: иконка и имя, кадр места, маршрут, отметка.

## Routes in Russian — done for all 111 points

On 2026-11-21 every point of every build item got its own Russian line (`media/routes_ru.json`). Keep the
order in step with `mg_pins.json` and `off_map.json`; a shifted index silently gives a point the wrong text.

## Underground still has no sheet

Six points are off-map (five seeds, Fia's Robe) — no dot, a chip and a route instead. The DLC sheet is done
(`dlc.py`, exact Mercator georeferencing). Underground needs the same treatment: MapGenie keeps underground
coordinates in a separate band (y −2100…−6300) and ships no image for it, and the wiki has no underground map
file. **The DLC method transfers directly once an underground image exists**: any Mapbox-tiled sheet can be
georeferenced the same way, without landmarks.

## Early-stage sorceries (verified, not yet in the build)

Cheap and reachable before Liurnia: **Carian Slicer** (1500 runes, Sellen or Miriel) — melee-range blade,
covers the moment something closes distance; **Glintstone Arc** (1500, same sellers) — hits a line of
enemies; **Glintstone Stars** (3000, Sellen) — homing, good against fast targets. Rock Sling is already in.
Add only if Vlad wants them; each needs a pin, a crop and a card.

## Build notes that need no further research

- **No spell in the build needs a scroll.** Magic Glintblade (Miriel, 3000), Glintstone Icecrag (Seluvis,
  7500), Carian Retaliation (Seluvis, 9000), Terra Magica (Academy Crystal Cave chest), Thops's Barrier
  (Thops's body), Carian Piercer (Carian Manor scarab), Loretta's Greatbow (Loretta), Eternal Darkness
  (Sage's Cave), Rock Sling (Street of Sages Ruins chest). Asked and answered 2026-11-21.
- **Faith splash is not worth it for this build.** Flame, Grant Me Strength is physical/fire only; Golden
  Vow is the only buff worth 19 levels of Faith, and it has a zero-cost alternative as an Ash of War,
  which is why `c970001` is in the list. Nothing was added to the build.

## Мелочи, найденные при самопроверке

- **В `er_items.json` остались вшитые base64-иконки** (57 штук, ~800 КБ). Страница их больше не
  использует — плитки и метки берут файлы из `media/icons/`. Это запасной путь, но держать дубль в данных
  опасно: он и был причиной того, что плитки показывали старый арт. Убрать, когда убедимся, что файлы на
  месте в любой сборке.

## Ассеты, у которых источник не доказан

- **У Thops's Barrier нет клипа** (22.11.2026): единственный найденный ролик показывает панель подбора
  «Ash of War: Thops's Barrier» на треть кадра в каждом моменте. Клип и постер удалены — лучше пусто,
  чем меню. Нужен ролик без панели; искать по «Thops's Barrier PvP», а не по гайду с подбором.
- **Постеры клипов пересобраны** из середины ролика (`posters.py`): первый кадр у «Hoarfrost Stomp» был
  с огнём — кадр из того же видео, но не про умение.
- **Проверка клипов — только глазами.** Заголовок ролика в `media/fetch*.log` доказывает тему, но не то,
  что в кадре именно умение. Автоматически это не проверяется; текущий обход — 4 кадра из каждого клипа.

## Cards say why the pin is where it is

- **Кадр места в карточке — сделано 22.11.2026** (`shots_places.py`, скачано 74 кадра; показывается
  только тот, что зрение признало местом — см. раздел «Фото мест» наверху). Остаток виден
  в разделе «Media coverage»: 30 предметов, у локаций которых MapGenie фото не публикует.
- **`hint_ru` — на половину закрыт маршрутами.** У каждого места теперь есть русская строка «как зайти»
  (`.pinhow`), а `hint_ru` был ответом на тот же вопрос для предмета целиком. Писать его осталось тем,
  у кого нет ни одного пункта: это те же 30 предметов, что и в «Media coverage» — один список, не два.
- **`hint_ru` is filled for a handful of items only** (essentials, Rock Sling, Terra Magica, Dark Moon
  Greatsword, Eternal Darkness, Loretta's Greatbow). The rest need the same one-paragraph answer:
  which dungeon, where its entrance is, what is under the ground and what the pin itself sits on.
- **Dungeon wording is the point.** "Смотровая башня болота, вход снизу" is useful; a list of every place
  a seed can be found is noise — that paragraph was written once and had to be deleted.

Open work, newest first. Each line says what is missing and why it is not done yet.

## Media coverage

- **Кадры мест — сделано 22.11.2026** (`shots_places.py`): скачано 74 кадра, показывается только
  прошедший зрение. Пять кадров отброшены глазами
  (меню, карта, чёрный экран) — причины лежат в `SKIP` того же скрипта.
- **30 предметов без кадра места**: у их локаций MapGenie не публикует фото вовсе. В основном это
  заклинания (Magic Glintblade, Carian Retaliation, Thops's Barrier, Loretta's Greatbow, Carian Grandeur,
  Hoarfrost Stomp, Terra Magica, Glintstone Icecrag, Repeating Thrust) и несколько талисманов/слёз
  (Godfrey Icon, Graven-Mass, Dragoncrest Greatshield, Greenburst Crystal Tear). Следующий шаг — галереи
  на вики по каждому заклинанию, а не поиск картинок.
- **Spells have no media at all** (Carian Retaliation, Magic Glintblade, Glintstone Icecrag, Terra Magica,
  Carian Piercer, Eternal Darkness, Thops's Barrier, Rock Sling, Loretta's Greatbow, Carian Grandeur …).
  Search-by-name only returns icons and map screenshots; YouTube slicing was retired. Next attempt must
  be **guide pages and wiki galleries with per-spell screenshots**, not image search.
- **9 items still have no usable image**: Misericorde, Repeating Thrust, Hoarfrost Stomp, Carian Grandeur,
  Glintstone Icecrag, Academy Glintstone Staff, Magic-Shrouding Cracked Tear, Gravekeeper Cloak,
  Braided Cord Robe, Lazuli Robe, Raya Lucarian Robe, Ruler's Robe.
- Clip inventory is 9 clips for 4 items; everything else is a static in-game shot or an empty row.

## Map

- **Пять предметов без метки — и это правильно** (22.11.2026): Fia's Robe (под землёй) и четыре
  «вне карты» — Carian Regal Scepter, Rellana's Armor, Spellblade's Pointed Hat (Круглый стол),
  Lord of Blood's Robe (Мохгвин). Раньше три из них стояли одной точкой в море у Лимгрейва; теперь у них
  чип, строка в карточке и никакого «On the map». Меток на листах: 112.
- **DLC-слой — сделан 21.11.2026**, этот раздел оставлен как история: три записи «слой не сделан»
  устарели в тот день, когда появился `dlc.py`. Что осталось полезным: лист Земель теней 4879×5940
  (`media/maps/realm-of-shadow.webp`), точки считаются Меркатором от тайлов Mapbox — никакой подгонки.
- **Наложение пузырьков проверяется только глазами.** В `verify_pins.py` нет правила про геометрию
  пузырьков: координаты он сверяет, а веер — нет. Мерить надо по-настоящему видимые (opacity>0.9,
  прямоугольник в окне), иначе получаются сотни ложных «наложений» на невидимых элементах.
- **Совпадающие точки**: если два предмета действительно лежат в одном месте, на дальнем плане их
  пузырьки стоят друг на друге. Веер помогает, но не решает; честного правила («кто кого перекрывает»)
  пока нет.
- **Кропы перепроверять после каждой смены точек** — контрольный лист `media/pins/*.jpg`. Три кропа
  лежат на неисследованной части арта (координата верна, рисунок пуст).

## Content

- `where_ru` rewrite: essence first, then detail, plus a visual descriptor — done for essentials only.
- ~~`er_items.json` carries unused `yt` fields~~ — убрано 22.11.2026 (42 записи), генератор их не читал.

## Optional faith splash (discussion, nothing added to the build)

Vlad remembers planning a small Faith dip for buffs, partly to help Женя in co-op. Open questions,
no answer yet:

- **Which buffs actually apply to a glintstone mage.** Flame, Grant Me Strength is physical/fire only, so
  it does nothing for his damage; Golden Vow is generic. Verify the current percentages in game before
  quoting them.
- **Cost.** Prisoner starts at 6 Faith; the incantation Golden Vow is 25, so the dip is ~19 levels if taken
  in one go. Seamless Co-op has no level brackets, so the only cost is the levels themselves.
- **Zero-point alternatives** worth checking in practice: Golden Vow as an Ash of War on a light weapon,
  and perfumes (Uplifting Aromatic buffs nearby allies, no Faith).
- **What actually helps Женя**: Terra Magica is already in the build and buffs whoever stands in it.
