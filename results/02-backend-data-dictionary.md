# Этап 2 — Словарь данных V1

**Проект:** Aspectehitus OÜ  
**Версия:** 0.1 — draft, технология-независимый  
**Статус:** логический словарь; не физическая схема БД.  
**Основание:** спецификация этапа 2, концептуальная ERD, Master Spec §§8–12, 27–30.

## 1. Как читать словарь

- **DIRECT** — поле/правило прямо следует из Master Spec или ранее зафиксированного требования.
- **PROPOSED** — техническое предложение для последующего проектирования.
- **OPEN** — точное содержание, тип, обязательность или правило хранения ещё не определены.
- Имена полей приведены в логическом виде. Типы — смысловые, не SQL-типы.
- Обязательность на уровне бизнес-правила не означает, что уже утверждён физический NOT NULL.
- Все технические детали, не подтверждённые требованиями, остаются PROPOSED или OPEN.

## 2. Identity & Access

### 2.1 User — административная учётная запись

| Поле | Смысл | Обязательность | Статус / замечание |
|---|---|---:|---|
| id | внутренний идентификатор | да | PROPOSED |
| login_identifier | идентификатор входа | да | DIRECT по смыслу авторизации; формат OPEN |
| password_hash | хэш пароля | условно | DIRECT при парольной схеме; алгоритм OPEN |
| account_state | состояние учётной записи | да | PROPOSED |
| created_at / updated_at | даты создания/изменения | да | PROPOSED |

Клиентские учётные записи и автоматическое создание пользователя из публичной заявки в V1 не входят.

### 2.2 Role и Permission

| Сущность / поле | Смысл | Обязательность | Статус |
|---|---|---:|---|
| Role.id | идентификатор роли | да | PROPOSED |
| Role.code | стабильный код роли | да | PROPOSED |
| Role.name | название | да | PROPOSED |
| Role.description | описание | нет | PROPOSED |
| Permission.id | идентификатор разрешения | да | PROPOSED |
| Permission.code | код ресурса/действия | да | PROPOSED |
| Permission.description | пояснение | нет | PROPOSED |

Набор ролей, конкретные полномочия и области действия OPEN.

### 2.3 UserRole и RolePermission

| Сущность / поле | Смысл | Обязательность | Статус |
|---|---|---:|---|
| UserRole.user_id | пользователь | да | PROPOSED |
| UserRole.role_id | назначенная роль | да | PROPOSED |
| UserRole.assigned_by | кто назначил | OPEN | PROPOSED |
| UserRole.assigned_at | дата назначения | да | PROPOSED |
| RolePermission.role_id | роль | да | PROPOSED |
| RolePermission.permission_id | разрешение | да | PROPOSED |

### 2.4 Session

| Поле | Смысл | Обязательность | Статус / замечание |
|---|---|---:|---|
| id | идентификатор сессии | да | PROPOSED |
| user_id | владелец сессии | да | DIRECT по связи с авторизацией |
| token_hash | безопасное представление токена | OPEN | PROPOSED; не хранить открытый токен |
| created_at | создание | да | PROPOSED |
| expires_at | истечение | OPEN | срок OPEN |
| revoked_at | отзыв | нет | DIRECT: отзыв активных сессий |

### 2.5 AuditEvent

| Поле | Смысл | Обязательность | Статус / замечание |
|---|---|---:|---|
| id | идентификатор события | да | PROPOSED |
| actor_user_id | субъект действия, если пользователь | нет | PROPOSED; возможны системные действия |
| action | действие | да | DIRECT журналирование; словарь кодов OPEN |
| target_type / target_id | затронутый объект | OPEN | PROPOSED |
| occurred_at | время | да | DIRECT по смыслу журнала |
| outcome | результат | OPEN | PROPOSED |
| correlation_id | корреляция запроса | нет | PROPOSED |
| metadata | безопасные дополнительные данные | нет | OPEN; исключить секреты и лишние персональные данные |

## 3. CMS и локализация

### 3.1 Page и PageVersion

| Сущность / поле | Смысл | Обязательность | Статус |
|---|---|---:|---|
| Page.id | идентификатор страницы | да | PROPOSED |
| Page.slug | адресный ключ страницы | да | DIRECT по CMS; уникальность/locale scope OPEN |
| Page.page_type | тип страницы | да | PROPOSED |
| Page.state | состояние страницы | да | DIRECT |
| Page.published_version_id | текущая опубликованная версия | нет | PROPOSED |
| PageVersion.id | идентификатор версии | да | PROPOSED |
| PageVersion.page_id | родительская страница | да | DIRECT |
| PageVersion.version_number | номер версии | да | PROPOSED |
| PageVersion.state | Draft / Pending Review / Approved / Published / Archived | да | DIRECT; переходы OPEN |
| PageVersion.author_user_id | автор | OPEN | PROPOSED |
| PageVersion.created_at | дата создания | да | PROPOSED |
| PageVersion.content_snapshot | снимок структуры/данных версии | да | PROPOSED; формат OPEN |

### 3.2 ContentBlock

| Поле | Смысл | Обязательность | Статус |
|---|---|---:|---|
| id | идентификатор блока | да | PROPOSED |
| page_version_id | версия страницы | да | DIRECT по структуре CMS |
| block_type | тип компонента | да | DIRECT; каталог типов OPEN |
| content_data | данные блока | да | OPEN; схема зависит от блока |
| sort_order | порядок | да | PROPOSED |
| visibility | условия/состояние видимости | OPEN | PROPOSED |
| responsive_settings | адаптивные параметры | OPEN | DIRECT по Master Spec §11.2; формат OPEN |

### 3.3 Locale и Translation

| Сущность / поле | Смысл | Обязательность | Статус |
|---|---|---:|---|
| Locale.code | код языка | да | DIRECT: RU, ET, EN |
| Locale.is_active | доступность языка | да | PROPOSED |
| Locale.is_default | язык по умолчанию | да | DIRECT: RU default |
| Translation.id | идентификатор перевода | да | PROPOSED |
| Translation.locale_code | язык перевода | да | DIRECT |
| Translation.target_type / target_id | переводимый объект | да | PROPOSED; способ связи OPEN |
| Translation.field_key | переводимое поле | да | PROPOSED |
| Translation.translated_value | текст перевода | да | DIRECT по назначению; формат OPEN |
| Translation.source_reference | исходный текст/версия | OPEN | PROPOSED |
| Translation.review_state | состояние проверки | да | DIRECT по workflow; точная связь OPEN |
| Translation.reviewed_by / reviewed_at | проверяющий и время | OPEN | PROPOSED |

Результат автоматического перевода создаётся как черновик. Персональные данные клиентов не передаются внешнему сервису перевода.

## 4. Каталог услуг, материалов и техники

### 4.1 Service и Category

| Сущность / поле | Смысл | Обязательность | Статус |
|---|---|---:|---|
| Service.id | идентификатор | да | PROPOSED |
| Service.code | код услуги | да | PROPOSED |
| Service.state | активность/публикация | да | PROPOSED |
| Service.localized_title / description | название и описание | да для публичной карточки | DIRECT; модель локализации OPEN |
| Service.priority_flag | признак приоритета | OPEN | DIRECT приоритеты компании; поле PROPOSED |
| Category.id | идентификатор | да | PROPOSED |
| Category.code | код категории | да | PROPOSED |
| Category.name | название | да | OPEN |
| Category.parent_id | родительская категория | OPEN | PROPOSED; иерархия не подтверждена |

### 4.2 Material

| Поле | Смысл | Обязательность | Статус / замечание |
|---|---|---:|---|
| id | идентификатор | да | PROPOSED |
| category_id | категория | OPEN | DIRECT категория; связь PROPOSED |
| manufacturer | производитель | OPEN | DIRECT как характеристика |
| collection | коллекция | нет | DIRECT как характеристика |
| model | модель | OPEN | DIRECT как характеристика |
| article_number | артикул | нет | DIRECT как характеристика |
| material_type | тип | OPEN | DIRECT как характеристика |
| state | состояние/архив | да | PROPOSED |
| description | описание | нет | DIRECT по каталогу |
| public_price | публичная цена | запрещено | DIRECT: цены материалов публично не показывать |

### 4.3 MaterialAttribute и MaterialDocument

| Сущность / поле | Смысл | Обязательность | Статус |
|---|---|---:|---|
| MaterialAttribute.id | идентификатор | да | PROPOSED |
| MaterialAttribute.material_id | материал | да | PROPOSED |
| MaterialAttribute.attribute_key | код характеристики | да | PROPOSED |
| MaterialAttribute.value | значение | OPEN | DIRECT: только известные значения |
| MaterialAttribute.unit | единица измерения | OPEN | PROPOSED |
| MaterialAttribute.source_reference | источник значения | нет | PROPOSED |
| MaterialDocument.id | идентификатор | да | PROPOSED |
| MaterialDocument.material_id | материал | да | DIRECT по связи документации |
| MaterialDocument.file_reference | ссылка на файл | да | PROPOSED |
| MaterialDocument.document_type | тип документа | OPEN | DIRECT: техдокументация, DoP/CE и применимые EN |
| MaterialDocument.locale_code | язык | OPEN | PROPOSED |
| MaterialDocument.source_reference | источник документа | OPEN | PROPOSED |
| MaterialDocument.permission_state | состояние прав использования | OPEN | DIRECT по необходимости проверки прав |

Возможные группы характеристик по Master Spec §8.2: геометрия; внешний вид; технические свойства; применение; упаковка и логистика. Неизвестные значения остаются пустыми. Не создавать фиктивные значения.

### 4.4 EquipmentItem

| Поле | Смысл | Обязательность | Статус |
|---|---|---:|---|
| id | идентификатор | да | PROPOSED |
| equipment_type | тип техники | да | DIRECT |
| public_description | публичное описание | OPEN | DIRECT каталог; содержание подтверждается владельцем |
| publication_state | состояние публикации | да | PROPOSED |
| media_reference | фотография | нет | DIRECT каталог; связь OPEN |

Внутреннее назначение техники на рабочие объекты не включать в V1.

## 5. Портфолио, медиа и публикация

### 5.1 PortfolioProject

| Поле | Смысл | Обязательность | Статус |
|---|---|---:|---|
| id | идентификатор | да | PROPOSED |
| service_id | услуга | OPEN | PROPOSED |
| work_type | тип работ | да | DIRECT |
| city | город | OPEN | DIRECT, если известен |
| description | описание | OPEN | DIRECT |
| materials | использованные материалы | OPEN | DIRECT, если известны |
| area | площадь | нет | DIRECT: только если известна |
| state | состояние публикации | да | DIRECT |
| created_at / updated_at | даты | да | PROPOSED |

Точные адреса частных объектов не публиковать без разрешения клиента.

### 5.2 MediaAsset и MediaDerivative

| Сущность / поле | Смысл | Обязательность | Статус / замечание |
|---|---|---:|---|
| MediaAsset.id | идентификатор | да | PROPOSED |
| MediaAsset.storage_key | внутренний ключ хранения | да | PROPOSED |
| MediaAsset.media_type | тип файла | да | DIRECT по обработке файлов |
| MediaAsset.file_size | размер | да | DIRECT по проверке размера |
| MediaAsset.uploader_user_id | автор загрузки | OPEN | DIRECT: связь с автором, если доступна |
| MediaAsset.portfolio_project_id | проект | нет | DIRECT: привязка, если доступна |
| MediaAsset.created_at | дата загрузки | да | PROPOSED |
| MediaAsset.visibility_state | состояние видимости | да | OPEN; enum не утверждён |
| MediaDerivative.id | идентификатор | да | PROPOSED |
| MediaDerivative.source_media_asset_id | оригинал | да | DIRECT по происхождению |
| MediaDerivative.derivative_type | WebP / thumbnail / resize и др. | да | DIRECT по видам обработки |
| MediaDerivative.storage_key | ключ производного файла | да | PROPOSED |
| MediaDerivative.processing_parameters | параметры обработки | OPEN | PROPOSED |

Оригинал хранится отдельно от производных копий. Фото сотрудников автоматически не публикуются. Обработка не должна менять фактическое содержание фотографии.

### 5.3 MediaPermission и PublicationApproval

| Сущность / поле | Смысл | Обязательность | Статус |
|---|---|---:|---|
| MediaPermission.id | идентификатор | да | PROPOSED |
| MediaPermission.media_asset_id | файл | да | PROPOSED |
| MediaPermission.permission_type | право/область использования | да | DIRECT по необходимости проверки прав; классификатор OPEN |
| MediaPermission.evidence_reference | доказательство/документ | OPEN | PROPOSED |
| MediaPermission.review_state | состояние проверки | да | PROPOSED |
| MediaPermission.verified_by_user_id / verified_at | кто и когда проверил | OPEN | PROPOSED |
| MediaPermission.expires_at / revoked_at | срок/отзыв, если применимо | OPEN | OPEN |
| PublicationApproval.id | идентификатор решения | да | PROPOSED |
| PublicationApproval.portfolio_project_id | проект | OPEN | PROPOSED |
| PublicationApproval.media_asset_id | конкретный файл | OPEN | PROPOSED |
| PublicationApproval.decision | решение об утверждении | да | DIRECT по процессу; допустимые значения OPEN |
| PublicationApproval.decided_by_user_id | уполномоченный утверждающий | да | DIRECT по процессу |
| PublicationApproval.decided_at | дата решения | да | PROPOSED |
| PublicationApproval.rationale | основание/комментарий | OPEN | PROPOSED |

Проверка прав и утверждение публикации — разные проверки. Публичный API должен проверять актуальное разрешение и действующее утверждение; точная логика отзыва и повторного утверждения OPEN.

## 6. Заявки и уведомления

### 6.1 Inquiry

| Поле | Смысл | Обязательность | Статус |
|---|---|---:|---|
| id | уникальный ID заявки | да | DIRECT |
| name | имя заявителя | да | DIRECT |
| phone | телефон | да | DIRECT |
| service_id / service reference | выбранная услуга | да | DIRECT |
| city_or_address | город или адрес объекта | да | DIRECT |
| preferred_contact_method | предпочтительный канал обратной связи: phone, email или telegram | да | DIRECT по обязательности; enum PROPOSED |
| email | email | нет | DIRECT |
| area | площадь | нет | DIRECT |
| description | описание задачи | нет | DIRECT |
| callback_time | желаемое время обратного звонка | нет | DIRECT |
| consent.accepted | явное подтверждение ознакомления с политикой конфиденциальности | да | DIRECT по Master Spec §9.2; API binding PROPOSED |
| consent.notice_version | версия показанного уведомления | да | PROPOSED для доказуемости; формат/хранение OPEN |
| consent.accepted_at | время подтверждения, назначается сервером | да | PROPOSED; retention OPEN |
| status | статус обработки; API enum: received, in_progress, awaiting_client, closed, archived | да | DIRECT по наличию админ-процесса; enum PROPOSED и требует утверждения |
| created_at | время создания | да | DIRECT: назначается сервером |

Не добавлять клиентский пароль, учётную запись или публичный профиль к заявке. Не публиковать адрес из заявки.
Если `preferred_contact_method=email`, поле email становится условно обязательным и не может быть null. При выборе phone или telegram email остаётся необязательным. Это правило валидации не означает, что компания обязана поддерживать email как единственный канал уведомления.

### 6.2 InquiryAttachment

| Поле | Смысл | Обязательность | Статус |
|---|---|---:|---|
| id | непрозрачный идентификатор вложения | да | PROPOSED |
| inquiry_id | связанная заявка; до отправки заявки может быть пустым | до связывания — нет | PROPOSED |
| private_file_reference | ссылка на непубличный файл, не URL для клиента | да | DIRECT по приватности; поле PROPOSED |
| scan_state | состояние технической проверки | да | PROPOSED |
| detected_media_type / byte_size | фактически определённый тип и размер | да | PROPOSED |
| checksum | контрольная сумма принятого файла | да | PROPOSED |
| created_at | время приёма | да | PROPOSED |
| expires_at | срок действия несвязанного upload ID | OPEN | PROPOSED |
| consumed_at | время одноразового связывания с заявкой | OPEN | PROPOSED |

Публичная форма сначала получает непрозрачный attachment ID через отдельный endpoint, который сохраняет файл в частном карантине. При создании заявки сервер связывает каждый ID с одной заявкой и отклоняет неизвестные, истёкшие, уже использованные или не прошедшие обязательные проверки ID. Точный TTL и правила очистки — OPEN. Вложение не является автоматически публичным медиа, не получает публичный URL и не может появиться в портфолио.

### 6.3 InquiryMaterial

| Поле | Смысл | Обязательность | Статус |
|---|---|---:|---|
| id | идентификатор | да | PROPOSED |
| inquiry_id | заявка | да | DIRECT |
| material_id | выбранный материал | да | DIRECT |
| quantity_or_area | количество/площадь | нет | OPEN |
| comment | комментарий | нет | OPEN |

### 6.4 NotificationAttempt

| Поле | Смысл | Обязательность | Статус |
|---|---|---:|---|
| id | идентификатор попытки | да | PROPOSED |
| outbox_id | событие outbox, для которого выполняется попытка | да | PROPOSED |
| channel | канал уведомления | да | PROPOSED; V1 email |
| delivery_state | состояние доставки | да | PROPOSED |
| attempted_at | время попытки | да | PROPOSED |
| provider_result_code | безопасный код результата | нет | OPEN |

Ошибка email-доставки не должна удалять сохранённую заявку. Секреты поставщика не сохраняются в этой сущности.

### 6.5 NotificationOutbox

Транзакционная очередь событий уведомлений. Запись создаётся атомарно с заявкой; внешний email отправляется отдельным worker-процессом.

| Поле | Смысл | Обязательность | Статус |
|---|---|---:|---|
| id | серверный ID события | да | PROPOSED |
| inquiry_id | заявка-источник | да | PROPOSED |
| event_type | тип события, например inquiry.created | да | PROPOSED |
| deduplication_key | ключ предотвращения повторного создания события | да | PROPOSED |
| delivery_state | pending, processing, delivered, retryable_failure, permanent_failure; enum требует утверждения | да | PROPOSED |
| created_at | время постановки в очередь | да | PROPOSED |
| available_at | не ранее какого времени разрешена следующая попытка | да | PROPOSED |
| delivered_at | время успешного принятия провайдером | нет | PROPOSED |

Уникальность события и стратегия конкурентного захвата, повторов и dead-letter остаются OPEN и зависят от выбранной БД/очереди. Не обещать exactly-once доставку. Запись outbox хранит минимум данных и не содержит секретов провайдера.

### 6.6 BackupOperation

Журнал операций резервного копирования и восстановления. Сущность отражает историю выполнения, но сама по себе не хранит резервные данные, ключи шифрования или публично доступные ссылки.

| Поле | Смысл | Обязательность | Статус |
|---|---|---:|---|
| id | ID операции | да | PROPOSED |
| operation_type | scheduled, pre_update, owner_requested, restore_test; точный enum OPEN | да | PROPOSED |
| actor_user_id | пользователь-инициатор, если операция запущена человеком | нет | PROPOSED |
| service_identity | безопасный идентификатор системного инициатора, если применимо | нет | PROPOSED |
| source_environment / target_environment | среды-источник и цель | да | PROPOSED |
| operation_state | queued, running, succeeded, failed; точный enum OPEN | да | PROPOSED |
| schema_version / application_version | версии схемы и приложения | да | PROPOSED |
| manifest_reference | приватная ссылка на манифест без выдачи клиенту | да | PROPOSED |
| started_at / completed_at | время начала и завершения | да / нет | PROPOSED |
| integrity_result | результат проверки целостности/восстановления | да | PROPOSED |
| correlation_id | идентификатор трассировки | нет | PROPOSED |

Не хранить содержимое backup, пароли, токены, ключи, credentials или избыточные персональные данные в записи журнала. Политика доступа, retention и физическое хранение манифеста остаются OPEN; права backup.* — предлагаемые и не означают наличие API или реализации.

## 7. Общие правила качества и безопасности

1. Сервер генерирует ID и timestamp заявки.
2. Email необязателен; телефон обязателен.
3. Публичные цены материалов отсутствуют.
4. Публичные запросы возвращают только опубликованные и разрешённые данные.
5. Частные адреса, персональные контакты и внутренние документы не попадают в публичные ответы.
6. Непроверенные файлы и неутверждённые фото не публикуются.
7. Пароли хранятся только в виде безопасного хэша при парольной схеме; открытые токены не сохраняются в журнале.
8. В audit log не включаются пароли, токены, ключи и избыточные персональные данные.
9. Архивирование материала не должно разрушать исторические заявки.
10. Для хранения/удаления персональных данных требуется отдельная утверждённая retention policy.
11. Не передавать персональные данные клиентов неутверждённым внешним сервисам, включая сервисы перевода.
12. Резервные копии шифруются и проверяются восстановлением.

## 8. OPEN — решения перед физической схемой

- СУБД, ORM, физические типы, длины строк, точность чисел, timezone policy.
- PK/FK стратегия, уникальность, индексы, каскады и soft-delete.
- Формат локализуемых полей и уникальность slug между языками.
- Точная модель контентных блоков и версий.
- Окончательная матрица ролей, разрешений и областей действия.
- Политика паролей, MFA, время жизни и ротация сессий.
- Таксономия прав на фото/документы, доказательства согласия, отзыв и срок действия.
- Статусы проекта/файла/заявки и разрешённые переходы.
- Связь материала с несколькими категориями и проекта с несколькими услугами.
- Типы/лимиты файлов, scanner и storage provider.
- Точный текст согласия формы и сроки хранения заявок/вложений.
- Поля и срок хранения аудита.
- Email provider и политика повторных попыток.
- Backup RPO/RTO, срок хранения и управление ключами.

Ни одно OPEN-решение не утверждается этим документом и не должно самостоятельно превращаться в обязательное требование агентом.

## 8.1. Коды разрешений API — проектный словарь

Коды ниже синхронизированы с `x-required-permission` в `results/openapi-v1.yaml` и словарём разрешений в матрице доступа. Это **PROPOSED**, не утверждённая владельцем политика и не реализованные ACL.

| Код | Назначение | Статус |
|---|---|---|
| access.roles.read | Просмотр ролей и назначенных разрешений | PROPOSED |
| access.roles.manage | Изменение разрешений ролей | PROPOSED; критическая операция |
| audit.read | Просмотр аудита в разрешённой области | PROPOSED |
| backup.status.read | Просмотр статуса и журнала резервных копий | PROPOSED; scope OPEN |
| backup.create.manual | Ручной запуск резервной копии владельцем | PROPOSED; DIRECT owner action, implementation OPEN |
| backup.download | Защищённое скачивание резервной копии | PROPOSED; owner-only baseline, download controls OPEN |
| backup.restore.test | Запуск/просмотр тестового восстановления в изолированной среде | PROPOSED; exact role scope OPEN |
| catalog.equipment.read | Просмотр административного каталога техники | PROPOSED |
| catalog.equipment.manage | Изменение карточек техники | PROPOSED |
| catalog.material.read | Просмотр административного каталога материалов | PROPOSED |
| catalog.material.manage | Изменение карточек материалов | PROPOSED |
| catalog.service.read | Просмотр административного каталога услуг | PROPOSED |
| catalog.service.manage | Изменение карточек услуг | PROPOSED |
| cms.page.read | Просмотр страниц и версий | PROPOSED |
| cms.page.create | Создание страниц и черновиков | PROPOSED |
| cms.page.edit | Изменение разрешённых черновиков | PROPOSED |
| cms.page.submit_review | Отправка версии на проверку | PROPOSED |
| cms.page.approve | Утверждение версии | PROPOSED |
| cms.page.publish | Публикация/снятие с публикации | PROPOSED |
| cms.page.archive | Архивирование страницы | PROPOSED; дополнительное право workflow |
| cms.page.restore_version | Восстановление версии в новый черновик | PROPOSED; без автоматической публикации |
| inquiry.read | Просмотр заявок в разрешённой области | PROPOSED |
| inquiry.manage | Обработка заявок и изменение разрешённых полей | PROPOSED |
| localization.translation.read | Просмотр переводов | PROPOSED |
| localization.translation.edit | Создание и изменение переводов | PROPOSED |
| localization.translation.approve | Проверка и утверждение перевода | PROPOSED |
| localization.translation.publish | Публикация ранее утверждённого перевода | PROPOSED |
| media.archive.read | Просмотр внутреннего фотоархива в разрешённой области | PROPOSED |
| media.metadata.edit | Изменение метаданных и привязок медиа | PROPOSED |
| media.permission.review | Проверка прав на использование медиа | PROPOSED |
| media.public.read | Публичная выдача только утверждённых материалов | PROPOSED; серверный публичный доступ |
| media.publication.revoke | Отзыв утверждения публикации | PROPOSED; требуется политика отзыва |
| media.publication.approve | Утверждение публикации медиа | PROPOSED |
| media.upload | Загрузка медиа в непубличную зону | PROPOSED |
| role.assign | Назначение ролей пользователям | PROPOSED |
| system.critical_settings.manage | Изменение критических системных настроек | PROPOSED; только владелец/явно уполномоченный субъект |
| user.manage | Управление учётными записями | PROPOSED |
| user.sessions.revoke | Отзыв активных сессий пользователя | PROPOSED |

Право на операцию само по себе не отменяет проверку области действия, состояния объекта, согласия/прав на медиа и серверных инвариантов. Неизвестное или отсутствующее разрешение трактуется как запрет. Состав ролей и распределение этих кодов остаются OPEN до утверждения владельцем.

## 9. Статус реализации

Словарь описывает проектируемые данные. Он не подтверждает наличие таблиц, миграций, API, механизма публикации, хранения файлов или тестов. До реализации все сущности имеют статус **NOT IMPLEMENTED**.
