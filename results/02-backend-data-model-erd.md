# Этап 2 — Логическая ERD V1

**Проект:** Aspectehitus OÜ  
**Версия:** 0.1 — draft  
**Статус:** концептуальная модель; не физическая схема БД и не SQL.  
**Основание:** `results/02-backend-database-api-spec.md`, Master Spec §§8–12, 27–30.

## 1. Правила чтения

- Диаграмма показывает логические сущности и предполагаемые связи, а не утверждённые типы столбцов, индексы или каскадные правила.
- Имена сущностей/связей — PROPOSED, если не указано иное.
- `||` означает одну обязательную связь, `o|` — ноль или одну, `o{` — ноль или много, `|{` — одну или много.
- Для связей многие-ко-многим используются явные сущности-связки.
- В V1 нет таблиц клиентских аккаунтов, CRM, рабочих объектов, бригад, GPS, договоров, счетов или платежей.

## 2. ERD

```mermaid
erDiagram
    USER ||--o{ USER_ROLE : assigned
    ROLE ||--o{ USER_ROLE : grants
    ROLE ||--o{ ROLE_PERMISSION : contains
    PERMISSION ||--o{ ROLE_PERMISSION : included
    USER ||--o{ SESSION : owns
    USER o|--o{ AUDIT_EVENT : performs

    PAGE ||--o{ PAGE_VERSION : versions
    PAGE_VERSION ||--o{ CONTENT_BLOCK : contains
    LOCALE ||--o{ TRANSLATION : language
    USER o|--o{ PAGE_VERSION : authors
    USER o|--o{ TRANSLATION : reviews

    SERVICE ||--o{ PORTFOLIO_PROJECT : classifies
    CATEGORY o|--o{ MATERIAL : groups
    MATERIAL ||--o{ MATERIAL_ATTRIBUTE : has
    MATERIAL ||--o{ MATERIAL_DOCUMENT : documents
    EQUIPMENT_ITEM }o--o{ MEDIA_ASSET : illustrated_by

    PORTFOLIO_PROJECT ||--o{ MEDIA_ASSET : contains
    MEDIA_ASSET ||--o{ MEDIA_DERIVATIVE : derives
    MEDIA_ASSET ||--o{ MEDIA_PERMISSION : permissions
    PORTFOLIO_PROJECT ||--o{ PUBLICATION_APPROVAL : approval_history
    MEDIA_ASSET o|--o{ PUBLICATION_APPROVAL : approval_history
    USER o|--o{ MEDIA_ASSET : uploads
    USER o|--o{ PUBLICATION_APPROVAL : decides
    USER o|--o{ MEDIA_PERMISSION : verifies

    INQUIRY o|--o{ INQUIRY_ATTACHMENT : binds_after_submission
    INQUIRY ||--o{ INQUIRY_MATERIAL : selects
    MATERIAL ||--o{ INQUIRY_MATERIAL : referenced_by
    INQUIRY ||--o{ NOTIFICATION_OUTBOX : queues
    NOTIFICATION_OUTBOX ||--o{ NOTIFICATION_ATTEMPT : delivery_attempts
    USER o|--o{ BACKUP_OPERATION : initiates

    USER {
      id identifier
      login_identifier string
      password_hash string
      account_state enum
      created_at datetime
      updated_at datetime
    }
    ROLE {
      id identifier
      code string
      name string
    }
    PERMISSION {
      id identifier
      code string
      description string
    }
    USER_ROLE {
      user_id identifier
      role_id identifier
      assigned_by identifier
      assigned_at datetime
    }
    ROLE_PERMISSION {
      role_id identifier
      permission_id identifier
    }
    SESSION {
      id identifier
      user_id identifier
      token_hash string
      created_at datetime
      expires_at datetime
      revoked_at datetime
    }
    AUDIT_EVENT {
      id identifier
      actor_user_id identifier
      action string
      target_type string
      target_id identifier
      occurred_at datetime
      outcome string
    }
    PAGE {
      id identifier
      slug string
      page_type string
      state enum
      published_version_id identifier
    }
    PAGE_VERSION {
      id identifier
      page_id identifier
      version_number integer
      state enum
      author_user_id identifier
      created_at datetime
    }
    CONTENT_BLOCK {
      id identifier
      page_version_id identifier
      block_type string
      sort_order integer
      content_data json
    }
    LOCALE {
      code string
      is_active boolean
      is_default boolean
    }
    TRANSLATION {
      id identifier
      locale_code string
      target_type string
      target_id identifier
      field_key string
      review_state enum
    }
    SERVICE {
      id identifier
      code string
      state enum
    }
    CATEGORY {
      id identifier
      code string
      name string
    }
    MATERIAL {
      id identifier
      category_id identifier
      manufacturer string
      model string
      state enum
    }
    MATERIAL_ATTRIBUTE {
      id identifier
      material_id identifier
      attribute_key string
      value string
      unit string
    }
    MATERIAL_DOCUMENT {
      id identifier
      material_id identifier
      media_asset_id identifier
      document_type string
      locale_code string
    }
    EQUIPMENT_ITEM {
      id identifier
      equipment_type string
      public_state enum
    }
    PORTFOLIO_PROJECT {
      id identifier
      service_id identifier
      city string
      work_type string
      state enum
    }
    MEDIA_ASSET {
      id identifier
      portfolio_project_id identifier
      uploader_user_id identifier
      storage_key string
      media_type string
      visibility_state enum
    }
    MEDIA_DERIVATIVE {
      id identifier
      source_media_asset_id identifier
      derivative_type string
      storage_key string
    }
    MEDIA_PERMISSION {
      id identifier
      media_asset_id identifier
      permission_type string
      evidence_reference string
      review_state enum
      verified_by_user_id identifier
    }
    PUBLICATION_APPROVAL {
      id identifier
      portfolio_project_id identifier
      media_asset_id identifier
      decision string
      decided_by_user_id identifier
      decided_at datetime
    }
    INQUIRY {
      id identifier
      name string
      phone string
      email string
      service_id identifier
      city_or_address string
      preferred_contact_method string
      status string
      created_at datetime
    }
    INQUIRY_ATTACHMENT {
      id opaque_identifier
      inquiry_id nullable_identifier
      private_file_reference private_ref
      scan_state enum
      detected_media_type string
      byte_size integer
      checksum string
      created_at datetime
      expires_at nullable_datetime
      bound_at nullable_datetime
    }
    INQUIRY_MATERIAL {
      id identifier
      inquiry_id identifier
      material_id identifier
      quantity_or_area string
    }


**Lifecycle note:** an anonymous inquiry upload exists in private quarantine before the inquiry is submitted, so `inquiry_id` is nullable during that short-lived state. On successful inquiry submission, the server validates and atomically binds each eligible single-use attachment ID to that inquiry; expired, already-bound, invalid or unavailable attachments are rejected. This temporary intake entity is not a `MediaAsset` and cannot enter the internal portfolio archive or public media pipeline automatically. Exact expiry and technical limits remain OPEN.

    NOTIFICATION_ATTEMPT {
      id identifier
      inquiry_id identifier
      channel string
      delivery_state string
      attempted_at datetime
    }
    NOTIFICATION_OUTBOX {
      id identifier
      inquiry_id identifier
      event_type string
      deduplication_key string
      delivery_state enum
      created_at datetime
      available_at datetime
      delivered_at nullable_datetime
    }
    BACKUP_OPERATION {
      id identifier
      operation_type enum
      actor_user_id nullable_identifier
      service_identity nullable_string
      source_environment string
      target_environment string
      operation_state enum
      schema_version string
      application_version string
      manifest_reference private_ref
      started_at datetime
      completed_at nullable_datetime
      integrity_result enum
      correlation_id string
    }
```

## 3. Важные ограничения модели

1. **Пользователи:** V1 предусматривает административные учётные записи. Публичная заявка не создаёт клиентский аккаунт.
2. **Права:** фактическая матрица ролей, разрешений и областей действия остаётся OPEN. ERD не утверждает конкретные роли или полномочия.
3. **Контент:** опубликованная версия страницы отделена от черновых версий. Перевод — отдельная локализованная запись; точная стратегия хранения переводов OPEN.
4. **Материалы:** публичные цены не моделируются. Неизвестные характеристики не заполняются догадками.
5. **Медиа:** оригинал отделён от производных файлов. Сам факт наличия файла не означает разрешение на публикацию.
6. **Разрешения и утверждение:** проверка прав и решение об утверждении — разные записи. Публичная выдача должна проверять актуальное разрешение и актуальное утверждение.
7. **Заявки:** телефон обязателен, email необязателен. Адрес/город заявки не должен автоматически становиться публичным адресом проекта.
8. **Вложения:** до проверки файл хранится в непубличной зоне. Связь вложения с заявкой не делает его публичным медиа.
9. **Аудит:** не сохранять пароли, токены, секреты и лишние персональные данные в журнале.
10. **История:** удаление/архивирование справочника или материала не должно разрушать историю заявки.

## 4. Связи, требующие уточнения до физической схемы

- Может ли один материал иметь несколько категорий и иерархию категорий.
- Должна ли услуга связываться с материалами напрямую или только через контент/портфолио.
- Связь оборудования с медиа и локализованным описанием.
- Может ли одно медиа относиться к нескольким проектам.
- Нужна ли отдельная сущность согласия клиента и какой доказательный формат приемлем.
- Нужны ли несколько независимых утверждений на один проект/файл и отзыв ранее выданного разрешения.
- Как хранить локализуемые поля: отдельные Translation rows или специализированные таблицы.
- Как связать вложения заявки с MediaAsset, не смешивая внутренние и публичные контексты.
- Точная модель состояний и переходов публикации.

Эти вопросы остаются OPEN; диаграмма не должна трактоваться как их утверждение.

## 5. Не является

Этот документ не задаёт SQL, физические типы, индексы, уникальность, внешние ключи, каскадное удаление, транзакционные границы, ORM-модели или миграции. Их подготовка возможна после выбора СУБД и согласования открытых связей.
