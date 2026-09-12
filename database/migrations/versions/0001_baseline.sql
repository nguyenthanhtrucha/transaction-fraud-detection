-- ============================================================================
-- hệ thống giám sát giao dịch và phát hiện gian lận — baseline schema (redesign 2026-09).
--
-- Quy ước (chi tiết: database/README.md):
--   * Khoá chính: UUIDv7 (RFC 9562) do uuid_generate_v7() sinh — tăng dần theo thời
--     gian nên B-tree của các bảng ghi liên tục (transactions, audit_logs...) không
--     bị phân mảnh như UUIDv4. Ngoại lệ có chủ đích: bảng tham chiếu dùng khoá tự
--     nhiên (provinces, rules, system_config, login_attempts), bảng nối/1-1 dùng khoá
--     ghép hoặc khoá ngoại (customer_devices, rule_versions, transaction_jobs).
--   * Mã nghiệp vụ dễ đọc (CUS-, TXN-, ALT-, CASE-, STR-, EVD-, WL-) do trigger
--     fn_assign_business_code() sinh từ sequence riêng; phần số không bao giờ tái sử
--     dụng, phần ngày/năm lấy theo giờ Việt Nam từ chính mốc thời gian của bản ghi.
--   * Tiền: NUMERIC(18,2); VND không có phần lẻ. Thời điểm: TIMESTAMPTZ.
--   * Enum nghiệp vụ: CHECK (col IN (...)) để thay đổi được bằng migration nhỏ.
--   * *_at do hệ thống ghi (created_at, received_at, scored_at...) có DEFAULT now();
--     mốc nghiệp vụ đến từ nguồn (occurred_at, opened_at, onboarded_at, effective_from)
--     được truyền vào tường minh.
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- ----------------------------------------------------------------------------
-- Hàm dùng chung
-- ----------------------------------------------------------------------------

-- UUIDv7: 48 bit mili-giây Unix + phiên bản 7 + 74 bit ngẫu nhiên (PostgreSQL 18 có
-- sẵn uuidv7(); hàm này giữ tương thích với PostgreSQL 14–17 trong Docker).
CREATE FUNCTION uuid_generate_v7() RETURNS uuid
LANGUAGE sql VOLATILE PARALLEL SAFE AS $$
    SELECT encode(
        set_bit(set_bit(
            overlay(uuid_send(gen_random_uuid())
                    PLACING substring(int8send((extract(epoch FROM clock_timestamp()) * 1000)::bigint) FROM 3)
                    FROM 1 FOR 6),
            52, 1), 53, 1),
        'hex')::uuid
$$;

-- Luhn mod 10 cho số tài khoản 12 chữ số (chữ số cuối là số kiểm tra).
CREATE FUNCTION fn_luhn_valid(digits text) RETURNS boolean
LANGUAGE plpgsql IMMUTABLE STRICT PARALLEL SAFE AS $$
DECLARE
    total int := 0;
    d int;
    i int;
    n int := length(digits);
BEGIN
    IF digits !~ '^[0-9]+$' THEN
        RETURN false;
    END IF;
    FOR i IN 1..n LOOP
        d := substr(digits, n - i + 1, 1)::int;
        IF i % 2 = 0 THEN
            d := d * 2;
            IF d > 9 THEN d := d - 9; END IF;
        END IF;
        total := total + d;
    END LOOP;
    RETURN total % 10 = 0;
END;
$$;

-- updated_at do hệ thống cập nhật; công cụ nạp dữ liệu vẫn có thể ghi giá trị tường minh.
CREATE FUNCTION fn_touch_updated_at() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.updated_at IS NOT DISTINCT FROM OLD.updated_at THEN
        NEW.updated_at := now();
    END IF;
    RETURN NEW;
END;
$$;

CREATE FUNCTION fn_block_update_delete() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Bảng % là append-only: không được UPDATE hoặc DELETE', TG_TABLE_NAME;
END;
$$;

-- Sinh mã nghiệp vụ khi cột mã còn NULL.
-- Tham số: cột mã, tiền tố, sequence, cột thời điểm ('' nếu không dùng ngày),
--          định dạng ngày ('' | 'YYMMDD' | 'YYYY'), độ rộng phần số.
CREATE FUNCTION fn_assign_business_code() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    code_column text := TG_ARGV[0];
    prefix      text := TG_ARGV[1];
    seq         regclass := TG_ARGV[2]::regclass;
    ts_column   text := NULLIF(TG_ARGV[3], '');
    date_format text := NULLIF(TG_ARGV[4], '');
    width       int  := TG_ARGV[5]::int;
    row_data    jsonb := to_jsonb(NEW);
    stamp       timestamptz;
    serial      text;
    code        text;
BEGIN
    IF row_data ->> code_column IS NOT NULL THEN
        RETURN NEW;
    END IF;
    code := prefix || '-';
    IF date_format IS NOT NULL THEN
        stamp := COALESCE((row_data ->> ts_column)::timestamptz, now());
        code := code || to_char(stamp AT TIME ZONE 'Asia/Ho_Chi_Minh', date_format) || '-';
    END IF;
    serial := nextval(seq)::text;
    IF length(serial) < width THEN
        serial := lpad(serial, width, '0');
    END IF;
    NEW := jsonb_populate_record(NEW, jsonb_build_object(code_column, code || serial));
    RETURN NEW;
END;
$$;

-- ----------------------------------------------------------------------------
-- 1. provinces — đơn vị hành chính cấp tỉnh (Quyết định 19/2025/QĐ-TTg, từ 01/07/2025)
-- ----------------------------------------------------------------------------
CREATE TABLE provinces (
    province_code CHAR(2)     PRIMARY KEY CHECK (province_code ~ '^[0-9]{2}$'),
    name          VARCHAR(64) NOT NULL UNIQUE,
    unit_type     VARCHAR(16) NOT NULL CHECK (unit_type IN ('CITY', 'PROVINCE'))
);

INSERT INTO provinces (province_code, name, unit_type) VALUES
    ('01', 'Hà Nội', 'CITY'),
    ('04', 'Cao Bằng', 'PROVINCE'),
    ('08', 'Tuyên Quang', 'PROVINCE'),
    ('11', 'Điện Biên', 'PROVINCE'),
    ('12', 'Lai Châu', 'PROVINCE'),
    ('14', 'Sơn La', 'PROVINCE'),
    ('15', 'Lào Cai', 'PROVINCE'),
    ('19', 'Thái Nguyên', 'PROVINCE'),
    ('20', 'Lạng Sơn', 'PROVINCE'),
    ('22', 'Quảng Ninh', 'PROVINCE'),
    ('24', 'Bắc Ninh', 'PROVINCE'),
    ('25', 'Phú Thọ', 'PROVINCE'),
    ('31', 'Hải Phòng', 'CITY'),
    ('33', 'Hưng Yên', 'PROVINCE'),
    ('37', 'Ninh Bình', 'PROVINCE'),
    ('38', 'Thanh Hóa', 'PROVINCE'),
    ('40', 'Nghệ An', 'PROVINCE'),
    ('42', 'Hà Tĩnh', 'PROVINCE'),
    ('44', 'Quảng Trị', 'PROVINCE'),
    ('46', 'Huế', 'CITY'),
    ('48', 'Đà Nẵng', 'CITY'),
    ('51', 'Quảng Ngãi', 'PROVINCE'),
    ('52', 'Gia Lai', 'PROVINCE'),
    ('56', 'Khánh Hòa', 'PROVINCE'),
    ('66', 'Đắk Lắk', 'PROVINCE'),
    ('68', 'Lâm Đồng', 'PROVINCE'),
    ('75', 'Đồng Nai', 'PROVINCE'),
    ('79', 'Hồ Chí Minh', 'CITY'),
    ('80', 'Tây Ninh', 'PROVINCE'),
    ('82', 'Đồng Tháp', 'PROVINCE'),
    ('86', 'Vĩnh Long', 'PROVINCE'),
    ('91', 'An Giang', 'PROVINCE'),
    ('92', 'Cần Thơ', 'CITY'),
    ('96', 'Cà Mau', 'PROVINCE');

-- ----------------------------------------------------------------------------
-- 2. users — người dùng nội bộ (Analyst / Compliance Officer / Admin)
--    Xoá mềm bằng is_active; không xoá cứng vì audit_logs tham chiếu.
-- ----------------------------------------------------------------------------
CREATE TABLE users (
    user_id       UUID         PRIMARY KEY DEFAULT uuid_generate_v7(),
    username      VARCHAR(64)  NOT NULL UNIQUE CHECK (username ~ '^[a-z0-9_.-]{3,64}$'),
    email         VARCHAR(255) NOT NULL CHECK (email ~ '^[^[:space:]@]+@[^[:space:]@]+\.[^[:space:]@]+$'),
    password_hash VARCHAR(255) NOT NULL,
    full_name     VARCHAR(255) NOT NULL,
    role          VARCHAR(32)  NOT NULL CHECK (role IN ('ANALYST', 'COMPLIANCE_OFFICER', 'ADMIN')),
    team          VARCHAR(128),
    avatar_url    TEXT,
    is_active     BOOLEAN      NOT NULL DEFAULT TRUE,
    last_login_at TIMESTAMPTZ,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX ux_users_email ON users (lower(email));

CREATE TABLE refresh_sessions (
    session_id UUID        PRIMARY KEY DEFAULT uuid_generate_v7(),
    user_id    UUID        NOT NULL REFERENCES users(user_id),
    jti_hash   CHAR(64)    NOT NULL UNIQUE,
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_refresh_sessions_user ON refresh_sessions (user_id);

-- Bộ đếm sai mật khẩu theo tên đăng nhập đã nhập (kể cả tên không tồn tại).
CREATE TABLE login_attempts (
    username_key    VARCHAR(255) PRIMARY KEY,
    failures        INTEGER      NOT NULL DEFAULT 0 CHECK (failures >= 0),
    locked_until    TIMESTAMPTZ,
    last_failure_at TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- ----------------------------------------------------------------------------
-- 3. customers — khách hàng (chủ tài khoản). Dữ liệu master từ core banking.
--    onboarded_at = ngày bắt đầu quan hệ khách hàng (nghiệp vụ);
--    created_at   = lúc bản ghi được tạo trong hệ thống giám sát giao dịch và phát hiện gian lận (hệ thống).
-- ----------------------------------------------------------------------------
CREATE SEQUENCE customer_code_seq;
CREATE TABLE customers (
    customer_id   UUID         PRIMARY KEY DEFAULT uuid_generate_v7(),
    customer_code VARCHAR(16)  NOT NULL UNIQUE CHECK (customer_code ~ '^CUS-[0-9]{8,}$'),
    customer_type VARCHAR(16)  NOT NULL CHECK (customer_type IN ('INDIVIDUAL', 'BUSINESS')),
    full_name     VARCHAR(255) NOT NULL,
    date_of_birth DATE,
    occupation    VARCHAR(100),
    phone_number  VARCHAR(11)  CHECK (phone_number ~ '^0[1-9][0-9]{8,9}$'),
    email         VARCHAR(255),
    province_code CHAR(2)      REFERENCES provinces(province_code),
    country_code  CHAR(2)      NOT NULL DEFAULT 'VN' CHECK (country_code ~ '^[A-Z]{2}$'),
    risk_level    VARCHAR(16)  NOT NULL DEFAULT 'MEDIUM' CHECK (risk_level IN ('LOW', 'MEDIUM', 'HIGH')),
    kyc_verified  BOOLEAN      NOT NULL DEFAULT FALSE,
    is_active     BOOLEAN      NOT NULL DEFAULT TRUE,
    onboarded_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ  NOT NULL DEFAULT now(),
    CONSTRAINT chk_customer_dob CHECK (customer_type = 'INDIVIDUAL' OR date_of_birth IS NULL)
);
-- Số điện thoại cá nhân là định danh duy nhất (ví điện tử dùng chính số này).
CREATE UNIQUE INDEX ux_customers_phone_individual ON customers (phone_number)
    WHERE customer_type = 'INDIVIDUAL' AND phone_number IS NOT NULL;
CREATE INDEX idx_customers_name_trgm ON customers USING gin (full_name gin_trgm_ops);
CREATE INDEX idx_customers_province ON customers (province_code);

-- ----------------------------------------------------------------------------
-- 4. accounts — tài khoản thanh toán / ví điện tử / tài khoản thẻ tín dụng.
--    hệ thống giám sát giao dịch và phát hiện gian lận không phải sổ cái nên không lưu số dư.
--    BANK, CARD: 12 chữ số = sản phẩm(2) + chi nhánh(3) + số thứ tự(6) + Luhn(1).
--    EWALLET  : số điện thoại di động đăng ký ví (10 chữ số).
-- ----------------------------------------------------------------------------
CREATE TABLE accounts (
    account_id     UUID        PRIMARY KEY DEFAULT uuid_generate_v7(),
    account_number VARCHAR(20) NOT NULL UNIQUE,
    customer_id    UUID        NOT NULL REFERENCES customers(customer_id),
    account_type   VARCHAR(16) NOT NULL CHECK (account_type IN ('BANK', 'EWALLET', 'CARD')),
    currency       CHAR(3)     NOT NULL DEFAULT 'VND' CHECK (currency ~ '^[A-Z]{3}$'),
    status         VARCHAR(16) NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'DORMANT', 'FROZEN', 'CLOSED')),
    opened_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    closed_at      TIMESTAMPTZ,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_account_number_format CHECK (
        (account_type IN ('BANK', 'CARD') AND account_number ~ '^[0-9]{12}$' AND fn_luhn_valid(account_number))
        OR (account_type = 'EWALLET' AND account_number ~ '^0[35789][0-9]{8}$')
    ),
    CONSTRAINT chk_account_closed CHECK ((status = 'CLOSED') = (closed_at IS NOT NULL)),
    CONSTRAINT chk_account_dates CHECK (closed_at IS NULL OR closed_at >= opened_at)
);
CREATE INDEX idx_accounts_customer ON accounts (customer_id);

-- ----------------------------------------------------------------------------
-- 5. devices + customer_devices — thiết bị truy cập (app/web) và việc khách hàng
--    dùng thiết bị đó. Một thiết bị có thể gắn nhiều khách hàng (dấu hiệu FRD-05).
--    first_seen_at/last_seen_at là mốc quan sát nghiệp vụ, không phải created_at.
-- ----------------------------------------------------------------------------
CREATE TABLE devices (
    device_id          UUID        PRIMARY KEY DEFAULT uuid_generate_v7(),
    device_fingerprint CHAR(64)    NOT NULL UNIQUE CHECK (device_fingerprint ~ '^[0-9a-f]{64}$'),
    device_type        VARCHAR(16) NOT NULL CHECK (device_type IN ('MOBILE', 'WEB')),
    os_name            VARCHAR(64),
    first_seen_at      TIMESTAMPTZ NOT NULL,
    last_seen_at       TIMESTAMPTZ NOT NULL,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_device_seen CHECK (last_seen_at >= first_seen_at)
);

CREATE TABLE customer_devices (
    customer_id   UUID        NOT NULL REFERENCES customers(customer_id),
    device_id     UUID        NOT NULL REFERENCES devices(device_id),
    first_seen_at TIMESTAMPTZ NOT NULL,
    last_seen_at  TIMESTAMPTZ NOT NULL,
    is_trusted    BOOLEAN     NOT NULL DEFAULT FALSE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (customer_id, device_id),
    CONSTRAINT chk_customer_device_seen CHECK (last_seen_at >= first_seen_at)
);
CREATE INDEX idx_customer_devices_device ON customer_devices (device_id);

-- ----------------------------------------------------------------------------
-- 6. watchlist — danh sách theo dõi. entity_value là khoá nghiệp vụ đọc được:
--    ACCOUNT=số tài khoản, CUSTOMER=mã khách hàng, DEVICE=fingerprint, IP, COUNTRY=ISO 3166-1.
--    effective_from là mốc hiệu lực nghiệp vụ (vd. ngày FATF công bố), khác created_at.
-- ----------------------------------------------------------------------------
CREATE SEQUENCE watchlist_code_seq;
CREATE TABLE watchlist (
    watchlist_id   UUID         PRIMARY KEY DEFAULT uuid_generate_v7(),
    watchlist_code VARCHAR(16)  NOT NULL UNIQUE CHECK (watchlist_code ~ '^WL-[0-9]{6,}$'),
    entity_type    VARCHAR(16)  NOT NULL CHECK (entity_type IN ('ACCOUNT', 'CUSTOMER', 'DEVICE', 'IP', 'COUNTRY')),
    entity_value   VARCHAR(255) NOT NULL,
    source         VARCHAR(32)  NOT NULL DEFAULT 'INTERNAL'
                                CHECK (source IN ('FATF', 'SBV', 'LAW_ENFORCEMENT', 'INTERNAL')),
    reason         TEXT         NOT NULL,
    added_by       UUID         REFERENCES users(user_id),
    is_active      BOOLEAN      NOT NULL DEFAULT TRUE,
    effective_from TIMESTAMPTZ  NOT NULL DEFAULT now(),
    expires_at     TIMESTAMPTZ,
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ  NOT NULL DEFAULT now(),
    CONSTRAINT chk_watchlist_window CHECK (expires_at IS NULL OR expires_at > effective_from),
    CONSTRAINT chk_watchlist_country CHECK (entity_type <> 'COUNTRY' OR entity_value ~ '^[A-Z]{2}$')
);
-- Mỗi thực thể chỉ có một mục đang hiệu lực; cũng là chỉ mục tra cứu của rule engine.
CREATE UNIQUE INDEX ux_watchlist_active_entity ON watchlist (entity_type, entity_value) WHERE is_active;

-- ----------------------------------------------------------------------------
-- 7. rules + rule_versions — danh mục quy tắc (cấu hình hiện hành) và lịch sử
--    phiên bản bất biến. Kết quả khớp tham chiếu đúng (rule_code, version).
-- ----------------------------------------------------------------------------
CREATE TABLE rules (
    rule_code           VARCHAR(16)  PRIMARY KEY CHECK (rule_code ~ '^(TM|FRD|AUTH-SIG)-[0-9]{2}$'),
    rule_name           VARCHAR(255) NOT NULL,
    rule_group          VARCHAR(32)  NOT NULL CHECK (rule_group IN ('TM', 'FRD', 'AUTH_SIGNAL')),
    description         TEXT,
    weight              NUMERIC(4,3) NOT NULL CHECK (weight >= 0 AND weight <= 1),
    parameters          JSONB        NOT NULL DEFAULT '{}',
    is_active           BOOLEAN      NOT NULL DEFAULT TRUE,
    is_standalone_alert BOOLEAN      NOT NULL DEFAULT TRUE,
    version             INTEGER      NOT NULL DEFAULT 1 CHECK (version > 0),
    updated_by          UUID         REFERENCES users(user_id),
    created_at          TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ  NOT NULL DEFAULT now(),
    CONSTRAINT chk_auth_signal_not_standalone CHECK (
        rule_group <> 'AUTH_SIGNAL' OR (weight = 0 AND NOT is_standalone_alert)
    )
);

CREATE TABLE rule_versions (
    rule_code        VARCHAR(16)  NOT NULL REFERENCES rules(rule_code),
    version          INTEGER      NOT NULL CHECK (version > 0),
    weight           NUMERIC(4,3) NOT NULL,
    parameters       JSONB        NOT NULL,
    is_active        BOOLEAN      NOT NULL,
    change_reason    TEXT         NOT NULL,
    source_reference TEXT,
    changed_by       UUID         REFERENCES users(user_id),
    effective_from   TIMESTAMPTZ  NOT NULL DEFAULT now(),
    PRIMARY KEY (rule_code, version)
);

-- ----------------------------------------------------------------------------
-- 8. transactions — bản ghi giao dịch nhận từ hệ thống nguồn.
--    Phần dữ liệu nguồn là bất biến (trigger); chỉ trạng thái xử lý và kết quả chấm
--    điểm được cập nhật (1-1 với giao dịch, để cùng bảng cho truy vấn danh sách nhanh).
-- ----------------------------------------------------------------------------
CREATE SEQUENCE transaction_ref_seq;
CREATE TABLE transactions (
    transaction_id           UUID          PRIMARY KEY DEFAULT uuid_generate_v7(),
    transaction_ref          VARCHAR(24)   NOT NULL UNIQUE CHECK (transaction_ref ~ '^TXN-[0-9]{6}-[0-9]{9,}$'),
    idempotency_key          VARCHAR(128)  NOT NULL UNIQUE,
    transaction_type         VARCHAR(24)   NOT NULL CHECK (transaction_type IN (
                                 'TRANSFER', 'QR_PAYMENT', 'BILL_PAYMENT', 'CARD_PAYMENT',
                                 'WALLET_TOPUP', 'WALLET_WITHDRAW', 'CASH_DEPOSIT', 'CASH_WITHDRAWAL')),
    channel                  VARCHAR(24)   NOT NULL CHECK (channel IN (
                                 'MOBILE_BANKING', 'INTERNET_BANKING', 'EWALLET_APP',
                                 'ATM', 'COUNTER', 'POS', 'ECOMMERCE')),
    amount                   NUMERIC(18,2) NOT NULL CHECK (amount > 0),
    currency                 CHAR(3)       NOT NULL DEFAULT 'VND' CHECK (currency ~ '^[A-Z]{3}$'),
    description              VARCHAR(255),
    source_account_id        UUID          REFERENCES accounts(account_id),
    destination_account_id   UUID          REFERENCES accounts(account_id),
    device_id                UUID          REFERENCES devices(device_id),
    ip_address               INET,
    ip_country_code          CHAR(2)       CHECK (ip_country_code ~ '^[A-Z]{2}$'),
    occurred_at              TIMESTAMPTZ   NOT NULL,
    received_at              TIMESTAMPTZ   NOT NULL DEFAULT now(),
    status                   VARCHAR(16)   NOT NULL DEFAULT 'PENDING'
                                           CHECK (status IN ('PENDING', 'PROCESSING', 'APPROVED', 'FLAGGED')),
    risk_score               NUMERIC(5,2)  CHECK (risk_score >= 0 AND risk_score <= 100),
    risk_level               VARCHAR(16)   CHECK (risk_level IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    customer_risk_multiplier NUMERIC(4,3),
    scoring_config           JSONB,
    regulatory_flags         TEXT[]        NOT NULL DEFAULT '{}'
                                           CHECK (regulatory_flags <@ ARRAY['LVTR_CASH', 'EFT_DOMESTIC']::text[]),
    scored_at                TIMESTAMPTZ,
    CONSTRAINT chk_tx_vnd_whole CHECK (currency <> 'VND' OR amount = trunc(amount)),
    CONSTRAINT chk_tx_src_dst_diff CHECK (source_account_id IS DISTINCT FROM destination_account_id),
    -- Bên giao dịch theo loại: nộp tiền mặt chỉ có tài khoản nhận, rút tiền mặt chỉ có
    -- tài khoản nguồn, các loại còn lại có đủ hai bên (mô hình mọi bên là khách hàng nội bộ).
    CONSTRAINT chk_tx_parties CHECK (
        (transaction_type = 'CASH_DEPOSIT' AND source_account_id IS NULL AND destination_account_id IS NOT NULL)
        OR (transaction_type = 'CASH_WITHDRAWAL' AND source_account_id IS NOT NULL AND destination_account_id IS NULL)
        OR (transaction_type NOT IN ('CASH_DEPOSIT', 'CASH_WITHDRAWAL')
            AND source_account_id IS NOT NULL AND destination_account_id IS NOT NULL)
    ),
    CONSTRAINT chk_tx_cash_channel CHECK (
        transaction_type NOT IN ('CASH_DEPOSIT', 'CASH_WITHDRAWAL') OR channel IN ('ATM', 'COUNTER')
    ),
    CONSTRAINT chk_tx_card_channel CHECK ((transaction_type = 'CARD_PAYMENT') = (channel IN ('POS', 'ECOMMERCE'))),
    -- Thiết bị khách hàng chỉ có ý nghĩa ở kênh số của chính tổ chức.
    CONSTRAINT chk_tx_device_channel CHECK (
        device_id IS NULL OR channel IN ('MOBILE_BANKING', 'INTERNET_BANKING', 'EWALLET_APP')
    ),
    CONSTRAINT chk_tx_country_needs_ip CHECK (ip_country_code IS NULL OR ip_address IS NOT NULL),
    CONSTRAINT chk_tx_score_level_pair CHECK ((risk_score IS NULL) = (risk_level IS NULL)),
    CONSTRAINT chk_tx_scored CHECK (
        (status IN ('APPROVED', 'FLAGGED')) = (scored_at IS NOT NULL AND risk_score IS NOT NULL)
    ),
    -- Cho phép lệch đồng hồ nguồn tối đa 5 phút.
    CONSTRAINT chk_tx_received_after_occurred CHECK (received_at >= occurred_at - interval '5 minutes')
);

-- Truy vấn của rule engine: lịch sử một tài khoản/thiết bị trong cửa sổ thời gian.
CREATE INDEX idx_tx_source_time ON transactions (source_account_id, occurred_at DESC)
    WHERE source_account_id IS NOT NULL;
CREATE INDEX idx_tx_dest_time ON transactions (destination_account_id, occurred_at DESC)
    WHERE destination_account_id IS NOT NULL;
CREATE INDEX idx_tx_device_time ON transactions (device_id, occurred_at DESC)
    WHERE device_id IS NOT NULL;
-- Truy vấn của console: danh sách mới nhất, lọc cửa sổ thời gian, thống kê theo ngày.
CREATE INDEX idx_tx_occurred ON transactions (occurred_at DESC, transaction_id);
CREATE INDEX idx_tx_flagged ON transactions (occurred_at DESC) WHERE status = 'FLAGGED';
CREATE INDEX idx_tx_backlog ON transactions (received_at) WHERE status IN ('PENDING', 'PROCESSING');
CREATE INDEX idx_tx_regulatory ON transactions (occurred_at DESC) WHERE regulatory_flags <> '{}';

CREATE FUNCTION fn_protect_transaction_source() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'Giao dịch là bản ghi nguồn, không được xoá';
    END IF;
    IF (NEW.transaction_id, NEW.transaction_ref, NEW.idempotency_key, NEW.transaction_type, NEW.channel,
        NEW.amount, NEW.currency, NEW.description, NEW.source_account_id, NEW.destination_account_id,
        NEW.device_id, NEW.ip_address, NEW.ip_country_code, NEW.occurred_at, NEW.received_at)
       IS DISTINCT FROM
       (OLD.transaction_id, OLD.transaction_ref, OLD.idempotency_key, OLD.transaction_type, OLD.channel,
        OLD.amount, OLD.currency, OLD.description, OLD.source_account_id, OLD.destination_account_id,
        OLD.device_id, OLD.ip_address, OLD.ip_country_code, OLD.occurred_at, OLD.received_at) THEN
        RAISE EXCEPTION 'Dữ liệu nguồn của giao dịch là bất biến; chỉ được cập nhật trạng thái và kết quả chấm điểm';
    END IF;
    RETURN NEW;
END;
$$;

-- ----------------------------------------------------------------------------
-- 9. transaction_jobs — outbox bền vững cho hàng đợi Redis (1-1 với giao dịch)
-- ----------------------------------------------------------------------------
CREATE TABLE transaction_jobs (
    transaction_id UUID        PRIMARY KEY REFERENCES transactions(transaction_id),
    status         VARCHAR(16) NOT NULL DEFAULT 'READY'
                               CHECK (status IN ('READY', 'QUEUED', 'RUNNING', 'DONE', 'DEAD')),
    attempts       INTEGER     NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    generation     INTEGER     NOT NULL DEFAULT 0 CHECK (generation >= 0),
    available_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_error     TEXT,
    dlq_published  BOOLEAN     NOT NULL DEFAULT FALSE
);
CREATE INDEX ix_transaction_jobs_dispatch ON transaction_jobs (status, available_at)
    WHERE status <> 'DONE';

-- ----------------------------------------------------------------------------
-- 10. transaction_rule_matches — rule nào khớp với giao dịch, phiên bản, đóng góp.
--     Lưu cho mọi giao dịch có rule khớp (kể cả dưới ngưỡng cảnh báo) để đo hiệu quả
--     rule; cảnh báo đọc bằng chứng qua transaction_id. Bất biến sau khi ghi.
-- ----------------------------------------------------------------------------
CREATE TABLE transaction_rule_matches (
    match_id        UUID         PRIMARY KEY DEFAULT uuid_generate_v7(),
    transaction_id  UUID         NOT NULL REFERENCES transactions(transaction_id),
    rule_code       VARCHAR(16)  NOT NULL,
    rule_version    INTEGER      NOT NULL,
    contribution    NUMERIC(4,3) NOT NULL CHECK (contribution >= 0 AND contribution <= 1),
    matched_signals JSONB        NOT NULL DEFAULT '{}',
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT now(),
    CONSTRAINT fk_trm_rule_version FOREIGN KEY (rule_code, rule_version)
        REFERENCES rule_versions(rule_code, version),
    CONSTRAINT ux_trm_transaction_rule UNIQUE (transaction_id, rule_code),
    -- AUTH-SIG-01 là tín hiệu hỗ trợ, không bao giờ là rule khớp độc lập.
    CONSTRAINT chk_trm_no_auth_signal CHECK (rule_code <> 'AUTH-SIG-01')
);
CREATE INDEX idx_trm_rule_time ON transaction_rule_matches (rule_code, created_at DESC);

-- ----------------------------------------------------------------------------
-- 11. cases — hồ sơ điều tra về một khách hàng; gom một hoặc nhiều cảnh báo.
-- ----------------------------------------------------------------------------
CREATE SEQUENCE case_code_seq;
CREATE TABLE cases (
    case_id     UUID        PRIMARY KEY DEFAULT uuid_generate_v7(),
    case_code   VARCHAR(20) NOT NULL UNIQUE CHECK (case_code ~ '^CASE-[0-9]{4}-[0-9]{6,}$'),
    customer_id UUID        NOT NULL REFERENCES customers(customer_id),
    opened_by   UUID        NOT NULL REFERENCES users(user_id),
    status      VARCHAR(24) NOT NULL DEFAULT 'OPEN'
                            CHECK (status IN ('OPEN', 'INVESTIGATING', 'PENDING_APPROVAL', 'CLOSED')),
    conclusion  VARCHAR(24) CHECK (conclusion IN ('CONFIRMED_FRAUD', 'CONFIRMED_AML', 'FALSE_POSITIVE', 'INCONCLUSIVE')),
    approved_by UUID        REFERENCES users(user_id),
    opened_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    closed_at   TIMESTAMPTZ,
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_case_conclusion_stage CHECK (status IN ('PENDING_APPROVAL', 'CLOSED') OR conclusion IS NULL),
    CONSTRAINT chk_case_closed CHECK (
        (status = 'CLOSED') = (closed_at IS NOT NULL)
        AND (status <> 'CLOSED' OR (conclusion IS NOT NULL AND approved_by IS NOT NULL))
    ),
    -- Maker-checker: người mở hồ sơ không được tự phê duyệt.
    CONSTRAINT chk_case_maker_checker CHECK (approved_by IS NULL OR approved_by <> opened_by)
);
CREATE INDEX idx_cases_status_opened ON cases (status, opened_at DESC);
CREATE INDEX idx_cases_customer ON cases (customer_id);
CREATE INDEX idx_cases_owner ON cases (opened_by, status);

-- ----------------------------------------------------------------------------
-- 12. alerts — cảnh báo sinh khi điểm rủi ro đạt ngưỡng (1-1 với giao dịch).
-- ----------------------------------------------------------------------------
CREATE SEQUENCE alert_code_seq;
CREATE TABLE alerts (
    alert_id       UUID        PRIMARY KEY DEFAULT uuid_generate_v7(),
    alert_code     VARCHAR(24) NOT NULL UNIQUE CHECK (alert_code ~ '^ALT-[0-9]{6}-[0-9]{6,}$'),
    transaction_id UUID        NOT NULL UNIQUE REFERENCES transactions(transaction_id),
    case_id        UUID        REFERENCES cases(case_id),
    severity       VARCHAR(16) NOT NULL CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    status         VARCHAR(16) NOT NULL DEFAULT 'OPEN'
                               CHECK (status IN ('OPEN', 'IN_REVIEW', 'ESCALATED', 'DISMISSED', 'CLOSED')),
    assigned_to    UUID        REFERENCES users(user_id),
    dismiss_reason TEXT,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    resolved_at    TIMESTAMPTZ,
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_alert_dismiss_reason CHECK (status <> 'DISMISSED' OR NULLIF(btrim(dismiss_reason), '') IS NOT NULL),
    CONSTRAINT chk_alert_assignment CHECK ((status = 'OPEN') = (assigned_to IS NULL)),
    CONSTRAINT chk_alert_case CHECK ((status IN ('ESCALATED', 'CLOSED')) = (case_id IS NOT NULL)),
    CONSTRAINT chk_alert_resolved CHECK ((status IN ('DISMISSED', 'CLOSED')) = (resolved_at IS NOT NULL))
);
CREATE INDEX idx_alerts_status_severity ON alerts (status, severity, created_at);
CREATE INDEX idx_alerts_created ON alerts (created_at DESC);
CREATE INDEX idx_alerts_assignee ON alerts (assigned_to, status) WHERE assigned_to IS NOT NULL;
CREATE INDEX idx_alerts_case ON alerts (case_id) WHERE case_id IS NOT NULL;

-- ----------------------------------------------------------------------------
-- 13. case_activities — nhật ký điều tra (append-only)
-- ----------------------------------------------------------------------------
CREATE TABLE case_activities (
    activity_id   UUID        PRIMARY KEY DEFAULT uuid_generate_v7(),
    case_id       UUID        NOT NULL REFERENCES cases(case_id),
    actor_id      UUID        NOT NULL REFERENCES users(user_id),
    activity_type VARCHAR(24) NOT NULL CHECK (activity_type IN (
                      'NOTE', 'EVIDENCE_ATTACHED', 'STATUS_CHANGE', 'ESCALATION', 'CONCLUSION_UPDATE')),
    content       TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_case_activities_case_time ON case_activities (case_id, created_at);

-- ----------------------------------------------------------------------------
-- 14. evidence — tệp bằng chứng của hồ sơ (append-only, có SHA-256)
-- ----------------------------------------------------------------------------
CREATE SEQUENCE evidence_code_seq;
CREATE TABLE evidence (
    evidence_id     UUID         PRIMARY KEY DEFAULT uuid_generate_v7(),
    evidence_code   VARCHAR(20)  NOT NULL UNIQUE CHECK (evidence_code ~ '^EVD-[0-9]{4}-[0-9]{6,}$'),
    case_id         UUID         NOT NULL REFERENCES cases(case_id),
    uploaded_by     UUID         NOT NULL REFERENCES users(user_id),
    file_name       VARCHAR(255) NOT NULL,
    storage_path    TEXT         NOT NULL UNIQUE,
    sha256          CHAR(64)     NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),
    file_size_bytes BIGINT       NOT NULL CHECK (file_size_bytes > 0),
    uploaded_at     TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX idx_evidence_case ON evidence (case_id, uploaded_at);

-- ----------------------------------------------------------------------------
-- 15. str_sar_reports — báo cáo giao dịch đáng ngờ (bất biến sau APPROVED)
-- ----------------------------------------------------------------------------
CREATE SEQUENCE report_code_seq;
CREATE TABLE str_sar_reports (
    report_id    UUID        PRIMARY KEY DEFAULT uuid_generate_v7(),
    report_code  VARCHAR(20) NOT NULL UNIQUE CHECK (report_code ~ '^STR-[0-9]{4}-[0-9]{6,}$'),
    case_id      UUID        NOT NULL REFERENCES cases(case_id),
    narrative    TEXT        NOT NULL,
    snapshot     JSONB,
    status       VARCHAR(16) NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT', 'SUBMITTED', 'APPROVED')),
    is_locked    BOOLEAN     NOT NULL DEFAULT FALSE,
    version      INTEGER     NOT NULL DEFAULT 1 CHECK (version > 0),
    prepared_by  UUID        NOT NULL REFERENCES users(user_id),
    approved_by  UUID        REFERENCES users(user_id),
    submitted_at TIMESTAMPTZ,
    approved_at  TIMESTAMPTZ,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_str_approved CHECK (
        (status = 'APPROVED' AND is_locked AND approved_by IS NOT NULL AND approved_by <> prepared_by
         AND approved_at IS NOT NULL AND submitted_at IS NOT NULL AND snapshot IS NOT NULL)
        OR (status <> 'APPROVED' AND NOT is_locked AND approved_by IS NULL AND approved_at IS NULL)
    ),
    CONSTRAINT chk_str_submitted CHECK (status <> 'SUBMITTED' OR (submitted_at IS NOT NULL AND snapshot IS NOT NULL))
);
CREATE INDEX idx_str_reports_case ON str_sar_reports (case_id);
CREATE INDEX idx_str_reports_status ON str_sar_reports (status, created_at DESC);

CREATE FUNCTION fn_str_report_guard() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF OLD.is_locked OR OLD.status = 'APPROVED' THEN
        RAISE EXCEPTION 'Báo cáo STR/SAR đã phê duyệt là bất biến, kể cả xoá';
    END IF;
    IF TG_OP = 'DELETE' THEN
        IF OLD.status <> 'DRAFT' THEN
            RAISE EXCEPTION 'Báo cáo đã trình không được xoá';
        END IF;
        RETURN OLD;
    END IF;
    IF NEW.case_id <> OLD.case_id OR NEW.prepared_by <> OLD.prepared_by OR NEW.report_code <> OLD.report_code THEN
        RAISE EXCEPTION 'Định danh báo cáo STR/SAR là bất biến';
    END IF;
    IF NOT ((OLD.status = 'DRAFT' AND NEW.status IN ('DRAFT', 'SUBMITTED'))
         OR (OLD.status = 'SUBMITTED' AND NEW.status IN ('DRAFT', 'APPROVED'))) THEN
        RAISE EXCEPTION 'Chuyển trạng thái báo cáo STR/SAR không hợp lệ';
    END IF;
    IF OLD.status = 'SUBMITTED' AND (NEW.narrative IS DISTINCT FROM OLD.narrative
       OR (NEW.status = 'APPROVED' AND NEW.snapshot IS DISTINCT FROM OLD.snapshot)) THEN
        RAISE EXCEPTION 'Nội dung báo cáo đã trình không được thay đổi trong lúc phê duyệt';
    END IF;
    RETURN NEW;
END;
$$;

-- ----------------------------------------------------------------------------
-- 16. audit_logs — nhật ký kiểm toán thao tác của người dùng nội bộ (append-only)
--     target_code lưu mã nghiệp vụ (ALT-..., CASE-...) để đọc được mà không cần join.
-- ----------------------------------------------------------------------------
CREATE TABLE audit_logs (
    audit_id     UUID        PRIMARY KEY DEFAULT uuid_generate_v7(),
    user_id      UUID        REFERENCES users(user_id),
    action       VARCHAR(64) NOT NULL,
    target_table VARCHAR(64) NOT NULL,
    target_id    VARCHAR(64),
    target_code  VARCHAR(32),
    before_value JSONB,
    after_value  JSONB,
    reason       TEXT,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_audit_logs_target ON audit_logs (target_table, target_id, created_at DESC);
CREATE INDEX idx_audit_logs_user ON audit_logs (user_id, created_at DESC);
CREATE INDEX idx_audit_logs_created ON audit_logs (created_at DESC);
CREATE INDEX idx_audit_logs_target_code ON audit_logs (target_code) WHERE target_code IS NOT NULL;

-- ----------------------------------------------------------------------------
-- 17. auth_events — sự kiện xác thực của khách hàng do kênh số gửi sang
--     (OTP sai, đăng nhập từ thiết bị/IP chưa tin cậy). Tách khỏi audit_logs vì đây
--     là dữ liệu nguồn, không phải thao tác của người dùng nội bộ.
-- ----------------------------------------------------------------------------
CREATE TABLE auth_events (
    auth_event_id   UUID        PRIMARY KEY DEFAULT uuid_generate_v7(),
    source_event_id UUID        NOT NULL UNIQUE,
    account_id      UUID        NOT NULL REFERENCES accounts(account_id),
    event_type      VARCHAR(32) NOT NULL CHECK (event_type IN ('OTP_FAILED', 'LOGIN_UNTRUSTED')),
    occurred_at     TIMESTAMPTZ NOT NULL,
    received_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_auth_events_account_time ON auth_events (account_id, occurred_at DESC);

-- ----------------------------------------------------------------------------
-- 18. system_config — cấu hình chấm điểm do Admin chỉnh (có version, có audit)
-- ----------------------------------------------------------------------------
CREATE TABLE system_config (
    key        VARCHAR(64) PRIMARY KEY,
    value      JSONB       NOT NULL,
    version    INTEGER     NOT NULL DEFAULT 1 CHECK (version > 0),
    updated_by UUID        REFERENCES users(user_id),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ----------------------------------------------------------------------------
-- Triggers
-- ----------------------------------------------------------------------------
CREATE TRIGGER trg_users_touch BEFORE UPDATE ON users FOR EACH ROW EXECUTE FUNCTION fn_touch_updated_at();
CREATE TRIGGER trg_customers_touch BEFORE UPDATE ON customers FOR EACH ROW EXECUTE FUNCTION fn_touch_updated_at();
CREATE TRIGGER trg_accounts_touch BEFORE UPDATE ON accounts FOR EACH ROW EXECUTE FUNCTION fn_touch_updated_at();
CREATE TRIGGER trg_watchlist_touch BEFORE UPDATE ON watchlist FOR EACH ROW EXECUTE FUNCTION fn_touch_updated_at();
CREATE TRIGGER trg_rules_touch BEFORE UPDATE ON rules FOR EACH ROW EXECUTE FUNCTION fn_touch_updated_at();
CREATE TRIGGER trg_alerts_touch BEFORE UPDATE ON alerts FOR EACH ROW EXECUTE FUNCTION fn_touch_updated_at();
CREATE TRIGGER trg_cases_touch BEFORE UPDATE ON cases FOR EACH ROW EXECUTE FUNCTION fn_touch_updated_at();
CREATE TRIGGER trg_str_sar_touch BEFORE UPDATE ON str_sar_reports FOR EACH ROW EXECUTE FUNCTION fn_touch_updated_at();
CREATE TRIGGER trg_system_config_touch BEFORE UPDATE ON system_config FOR EACH ROW EXECUTE FUNCTION fn_touch_updated_at();

CREATE TRIGGER trg_customers_code BEFORE INSERT ON customers FOR EACH ROW
    EXECUTE FUNCTION fn_assign_business_code('customer_code', 'CUS', 'customer_code_seq', '', '', '8');
CREATE TRIGGER trg_watchlist_code BEFORE INSERT ON watchlist FOR EACH ROW
    EXECUTE FUNCTION fn_assign_business_code('watchlist_code', 'WL', 'watchlist_code_seq', '', '', '6');
CREATE TRIGGER trg_transactions_ref BEFORE INSERT ON transactions FOR EACH ROW
    EXECUTE FUNCTION fn_assign_business_code('transaction_ref', 'TXN', 'transaction_ref_seq', 'received_at', 'YYMMDD', '9');
CREATE TRIGGER trg_alerts_code BEFORE INSERT ON alerts FOR EACH ROW
    EXECUTE FUNCTION fn_assign_business_code('alert_code', 'ALT', 'alert_code_seq', 'created_at', 'YYMMDD', '6');
CREATE TRIGGER trg_cases_code BEFORE INSERT ON cases FOR EACH ROW
    EXECUTE FUNCTION fn_assign_business_code('case_code', 'CASE', 'case_code_seq', 'opened_at', 'YYYY', '6');
CREATE TRIGGER trg_evidence_code BEFORE INSERT ON evidence FOR EACH ROW
    EXECUTE FUNCTION fn_assign_business_code('evidence_code', 'EVD', 'evidence_code_seq', 'uploaded_at', 'YYYY', '6');
CREATE TRIGGER trg_str_sar_code BEFORE INSERT ON str_sar_reports FOR EACH ROW
    EXECUTE FUNCTION fn_assign_business_code('report_code', 'STR', 'report_code_seq', 'created_at', 'YYYY', '6');

CREATE TRIGGER trg_transactions_protect BEFORE UPDATE OR DELETE ON transactions FOR EACH ROW
    EXECUTE FUNCTION fn_protect_transaction_source();
CREATE TRIGGER trg_str_sar_guard BEFORE UPDATE OR DELETE ON str_sar_reports FOR EACH ROW
    EXECUTE FUNCTION fn_str_report_guard();

CREATE TRIGGER trg_rule_versions_append_only BEFORE UPDATE OR DELETE ON rule_versions
    FOR EACH ROW EXECUTE FUNCTION fn_block_update_delete();
CREATE TRIGGER trg_trm_append_only BEFORE UPDATE OR DELETE ON transaction_rule_matches
    FOR EACH ROW EXECUTE FUNCTION fn_block_update_delete();
CREATE TRIGGER trg_case_activities_append_only BEFORE UPDATE OR DELETE ON case_activities
    FOR EACH ROW EXECUTE FUNCTION fn_block_update_delete();
CREATE TRIGGER trg_evidence_append_only BEFORE UPDATE OR DELETE ON evidence
    FOR EACH ROW EXECUTE FUNCTION fn_block_update_delete();
CREATE TRIGGER trg_audit_logs_append_only BEFORE UPDATE OR DELETE ON audit_logs
    FOR EACH ROW EXECUTE FUNCTION fn_block_update_delete();
CREATE TRIGGER trg_auth_events_append_only BEFORE UPDATE OR DELETE ON auth_events
    FOR EACH ROW EXECUTE FUNCTION fn_block_update_delete();

-- ============================================================================
-- Dữ liệu tham chiếu bắt buộc (hệ thống không chạy được nếu thiếu)
-- ============================================================================

-- Danh mục quy tắc. Ngưỡng pháp lý (TM-01) có nguồn trích dẫn trong source_reference;
-- mọi tham số khác là cấu hình phát hiện của hệ thống giám sát giao dịch và phát hiện gian lận, Admin hiệu chỉnh qua trang Quy tắc.
INSERT INTO rules (rule_code, rule_name, rule_group, description, weight, parameters, is_active, is_standalone_alert) VALUES
('TM-01', 'Structuring — Chia nhỏ giao dịch quanh ngưỡng báo cáo', 'TM',
 'Tiền mặt: đếm số ngày trong W_days mà tổng mọi giao dịch tiền mặt (nộp và rút cộng chung theo khách hàng) nằm trong dải [R_near_ratio × T_cash_amount, T_cash_amount); khớp khi có ít nhất N_days ngày như vậy và ngày hiện tại cũng nằm trong dải. Chuyển tiền điện tử: đếm số lệnh chuyển đi trong W_hours có giá trị trong dải [R_near_ratio × T_eft_amount, T_eft_amount); khớp khi có ít nhất N_count lệnh.',
 0.700, '{"T_cash_amount": 400000000, "T_eft_amount": 500000000, "R_near_ratio": 0.9, "W_days": 7, "N_days": 3, "W_hours": 24, "N_count": 3}', TRUE, TRUE),
('TM-02', 'Pass-through — Chuyển ra gần hết ngay sau khi nhận vào', 'TM',
 'Chỉ xét dịch chuyển tiền (chuyển khoản, nộp/rút tiền mặt), không xét thanh toán hàng hoá/dịch vụ. Tổng tiền nhận vào trong W_hours ≥ T_min_amount và tỉ lệ tiền chuyển ra (sau lần nhận đầu tiên) trên tiền nhận vào nằm trong [R_ratio, R_max_ratio]. Tiền ra gấp nhiều lần tiền vừa nhận là tiền sẵn có của tài khoản, không phải chuyển tiếp.',
 0.650, '{"W_hours": 6, "R_ratio": 0.9, "R_max_ratio": 1.5, "T_min_amount": 20000000}', TRUE, TRUE),
('TM-03', 'Funnel Account — Gom tiền từ nhiều nguồn rồi chuyển đi', 'TM',
 'Chỉ xét dịch chuyển tiền. Số người chuyển tiền khác nhau vào tài khoản trong W_hours ≥ N_senders, tổng tiền nhận ≥ T_min_amount và tỉ lệ tiền thoát ra nằm trong [R_ratio, R_max_ratio].',
 0.650, '{"W_hours": 48, "N_senders": 5, "R_ratio": 0.8, "R_max_ratio": 1.5, "T_min_amount": 20000000}', TRUE, TRUE),
('TM-04', 'Circular Flow — Chu trình chuyển tiền khép kín', 'TM',
 'Dò đồ thị chuyển khoản trong W_hours, độ sâu tối đa N_max_depth, tìm chu trình quay về tài khoản nguồn có chứa giao dịch hiện tại (≥ T_min_amount); các chặng giữ giá trị tương đương: khoản nhỏ nhất / khoản lớn nhất ≥ R_value_ratio.',
 0.750, '{"W_hours": 72, "N_max_depth": 4, "N_max_edges": 500, "R_value_ratio": 0.7, "T_min_amount": 20000000}', TRUE, TRUE),
('TM-05', 'Deviation from Baseline — Lệch hành vi so với lịch sử', 'TM',
 'Số tiền lệch ≥ B_std_dev độ lệch chuẩn so với baseline W_baseline_days ngày (tối thiểu N_min_history giao dịch) và có ≥ K_min_signals tín hiệu bổ sung.',
 0.550, '{"B_std_dev": 3.0, "K_min_signals": 2, "W_baseline_days": 30, "N_min_history": 10, "N_device_new_minutes": 60, "unusual_hours": [0, 1, 2, 3, 4, 5], "timezone": "Asia/Ho_Chi_Minh"}', TRUE, TRUE),
('TM-06', 'Watchlist & Jurisdiction Risk — Đối tác hoặc vùng tài phán trong danh sách theo dõi', 'TM',
 'Tài khoản/khách hàng nhận hoặc quốc gia của IP nằm trong watchlist đang hiệu lực, kèm ≥ K_min_signals tín hiệu truy cập bất thường.',
 0.600, '{"K_min_signals": 1, "N_device_new_minutes": 60}', TRUE, TRUE),
('TM-07', 'New Account High Volume — Tài khoản mới mở có khối lượng giao dịch lớn', 'TM',
 'Tài khoản mở chưa quá N_account_age_days ngày có ≥ N_count giao dịch và tổng giá trị ≥ T_volume_amount trong W_hours.',
 0.600, '{"N_account_age_days": 30, "W_hours": 72, "N_count": 10, "T_volume_amount": 100000000}', TRUE, TRUE),
('FRD-01', 'High Velocity — Tần suất giao dịch bất thường', 'FRD',
 'Số giao dịch theo tài khoản hoặc thiết bị trong W_minutes phút (tính cả giao dịch hiện tại) ≥ N_count.',
 0.700, '{"W_minutes": 10, "N_count": 6}', TRUE, TRUE),
('FRD-02', 'New Device — Thiết bị lạ kèm tín hiệu khác', 'FRD',
 'Thiết bị lần đầu gắn với khách hàng trong N_device_new_minutes phút, kèm ≥ K_min_signals tín hiệu (IP mới, xác thực bất thường). Thiết bị mới đơn lẻ không khớp.',
 0.500, '{"K_min_signals": 2, "N_device_new_minutes": 60}', TRUE, TRUE),
('FRD-03', 'New IP / Geography — IP hoặc quốc gia lạ', 'FRD',
 'IP chưa từng dùng với tài khoản, kèm ≥ K_min_signals tín hiệu (IP/quốc gia trong watchlist, thiết bị mới).',
 0.550, '{"K_min_signals": 1, "N_device_new_minutes": 60}', TRUE, TRUE),
('FRD-04', 'Account Takeover — Nhiều dấu hiệu chiếm đoạt tài khoản', 'FRD',
 'Trong W_hours có ≥ K_min_signals dấu hiệu: thiết bị mới, IP mới, xác thực bất thường, số tiền ≥ R_amount_multiplier lần trung bình lịch sử.',
 0.800, '{"W_hours": 2, "K_min_signals": 3, "W_baseline_days": 30, "N_min_history": 10, "N_device_new_minutes": 60, "R_amount_multiplier": 3}', TRUE, TRUE),
('FRD-05', 'Shared Device — Một thiết bị giao dịch cho nhiều khách hàng', 'FRD',
 'Số khách hàng khác nhau đã giao dịch từ cùng thiết bị trong W_days ngày (tính cả giao dịch hiện tại) ≥ N_customers.',
 0.500, '{"W_days": 30, "N_customers": 2}', TRUE, TRUE),
('AUTH-SIG-01', 'Authentication Signal — Tín hiệu xác thực bổ trợ', 'AUTH_SIGNAL',
 'OTP sai ≥ N_otp_failures lần hoặc đăng nhập không tin cậy ≥ N_untrusted_logins lần trong W_hours. Chỉ dùng làm tín hiệu cho FRD-02/FRD-04, không tự sinh cảnh báo.',
 0.000, '{"W_hours": 2, "N_otp_failures": 2, "N_untrusted_logins": 1, "S_otp": 0.5, "S_untrusted": 0.5, "S_threshold": 0.5}', TRUE, FALSE);

INSERT INTO rule_versions (rule_code, version, weight, parameters, is_active, change_reason, source_reference, effective_from)
SELECT r.rule_code, 1, r.weight, r.parameters, r.is_active,
       'Danh mục quy tắc gốc của hệ thống giám sát giao dịch và phát hiện gian lận',
       CASE r.rule_code
           WHEN 'TM-01' THEN 'T_cash_amount = 400.000.000 VND: Điều 25 Luật Phòng, chống rửa tiền 2022 và Quyết định 11/2023/QĐ-TTg (hiệu lực 01/12/2023), cộng dồn tiền mặt trong ngày. T_eft_amount = 500.000.000 VND: Thông tư 27/2025/TT-NHNN (hiệu lực 01/11/2025), báo cáo chuyển tiền điện tử trong nước. R_near_ratio, W_days, N_days, W_hours, N_count: cấu hình phát hiện của hệ thống giám sát giao dịch và phát hiện gian lận.'
           WHEN 'TM-02' THEN 'Dấu hiệu "nhận tiền từ nhiều nguồn rồi chuyển/rút ngay" — Thông tư 25/2025/TT-NHNN. Toàn bộ tham số, gồm T_min_amount = 20.000.000 VND, là cấu hình phát hiện demo của hệ thống giám sát giao dịch và phát hiện gian lận cần hiệu chỉnh trên dữ liệu thật; không phải ngưỡng pháp lý.'
           WHEN 'TM-03' THEN 'Dấu hiệu "nhận tiền từ nhiều nguồn rồi chuyển/rút ngay" — Thông tư 25/2025/TT-NHNN. Toàn bộ tham số, gồm T_min_amount = 20.000.000 VND, là cấu hình phát hiện demo của hệ thống giám sát giao dịch và phát hiện gian lận cần hiệu chỉnh trên dữ liệu thật; không phải ngưỡng pháp lý.'
           WHEN 'TM-04' THEN 'Toàn bộ tham số, gồm T_min_amount = 20.000.000 VND, là cấu hình phát hiện demo của hệ thống giám sát giao dịch và phát hiện gian lận cần hiệu chỉnh trên dữ liệu thật; không phải ngưỡng pháp lý.'
           WHEN 'TM-05' THEN 'Dấu hiệu "giao dịch bất thường về giá trị, tần suất so với lịch sử" — Thông tư 25/2025/TT-NHNN. Tham số: cấu hình phát hiện của hệ thống giám sát giao dịch và phát hiện gian lận.'
           WHEN 'TM-06' THEN 'Mục watchlist quốc gia theo danh sách FATF "call for action" (13/02/2026, giữ nguyên 19/06/2026); tài khoản cảnh báo từ NHNN/công an — Thông tư 25/2025/TT-NHNN. Tham số: cấu hình phát hiện của hệ thống giám sát giao dịch và phát hiện gian lận.'
           WHEN 'TM-07' THEN 'Dấu hiệu "giao dịch bất thường về giá trị, tần suất" ở tài khoản mới — Thông tư 25/2025/TT-NHNN. Tham số: cấu hình phát hiện của hệ thống giám sát giao dịch và phát hiện gian lận.'
           WHEN 'FRD-02' THEN 'Giao dịch đầu tiên trên thiết bị mới phải xác thực sinh trắc học — Quyết định 2345/QĐ-NHNN (hiệu lực 01/07/2024). Tham số: cấu hình phát hiện của hệ thống giám sát giao dịch và phát hiện gian lận.'
           WHEN 'FRD-04' THEN 'Quyết định 2345/QĐ-NHNN (xác thực giao dịch trực tuyến). Tham số: cấu hình phát hiện của hệ thống giám sát giao dịch và phát hiện gian lận.'
           WHEN 'FRD-05' THEN 'N_customers = 2 theo dấu hiệu "một thiết bị giao dịch cho nhiều hơn một tài khoản" — Thông tư 25/2025/TT-NHNN. W_days: cấu hình phát hiện của hệ thống giám sát giao dịch và phát hiện gian lận.'
           ELSE 'Cấu hình phát hiện của hệ thống giám sát giao dịch và phát hiện gian lận.'
       END,
       TIMESTAMPTZ '2026-01-01 00:00:00+07'
FROM rules r;

-- Cấu hình chấm điểm mặc định (cấu hình hệ thống giám sát giao dịch và phát hiện gian lận, không phải ngưỡng pháp lý).
INSERT INTO system_config (key, value) VALUES
    ('alert_threshold', '25'::jsonb),
    ('risk_levels', '{"medium": 25, "high": 50, "critical": 80}'::jsonb),
    ('group_weights', '{"TM": 1.0, "FRD": 0.8, "WL": 1.4}'::jsonb);
