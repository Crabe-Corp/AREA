-- MySQL 8 Schema for AREA Persistence POC (InnoDB + JSON)

CREATE TABLE IF NOT EXISTS users (
    id          VARCHAR(128) PRIMARY KEY,
    email       VARCHAR(255) NOT NULL UNIQUE,
    oidc_sub    VARCHAR(255) UNIQUE,
    created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS oauth_tokens (
    id                VARCHAR(128) PRIMARY KEY,
    user_id           VARCHAR(128) NOT NULL,
    provider          VARCHAR(64) NOT NULL,
    encrypted_token   TEXT NOT NULL,
    expires_at        TIMESTAMP NOT NULL,
    created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_user_provider (user_id, provider),
    CONSTRAINT fk_oauth_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS workflows (
    id              VARCHAR(128) PRIMARY KEY,
    user_id         VARCHAR(128) NOT NULL,
    name            VARCHAR(255) NOT NULL,
    enabled         BOOLEAN NOT NULL DEFAULT TRUE,
    definition      JSON NOT NULL,
    trigger_service VARCHAR(64) GENERATED ALWAYS AS (JSON_UNQUOTE(JSON_EXTRACT(definition, '$.trigger.service'))) VIRTUAL,
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_workflows_trigger_service (trigger_service),
    CONSTRAINT fk_workflow_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS execution_logs (
    id           BIGINT AUTO_INCREMENT PRIMARY KEY,
    workflow_id  VARCHAR(128) NOT NULL,
    status       VARCHAR(32) NOT NULL,
    steps_count  INT NOT NULL,
    details      JSON NOT NULL,
    executed_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_log_workflow FOREIGN KEY (workflow_id) REFERENCES workflows(id) ON DELETE CASCADE
) ENGINE=InnoDB;
