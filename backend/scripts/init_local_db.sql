CREATE DATABASE IF NOT EXISTS ozon_manager
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'ozon_app'@'%' IDENTIFIED BY 'change-database-password';
GRANT ALL PRIVILEGES ON ozon_manager.* TO 'ozon_app'@'%';
FLUSH PRIVILEGES;

USE ozon_manager;

CREATE TABLE IF NOT EXISTS leads (
  id INT NOT NULL AUTO_INCREMENT,
  site VARCHAR(16) NOT NULL DEFAULT 'hry',
  name VARCHAR(80) NOT NULL,
  company VARCHAR(160) NOT NULL,
  phone VARCHAR(40) NOT NULL,
  email VARCHAR(200) NULL,
  market VARCHAR(80) NOT NULL,
  message TEXT NULL,
  source VARCHAR(120) NOT NULL DEFAULT 'website',
  status VARCHAR(32) NOT NULL DEFAULT 'new',
  landing_page VARCHAR(200) NULL,
  landing_url VARCHAR(1024) NULL,
  keyword VARCHAR(200) NULL,
  bd_vid VARCHAR(200) NULL,
  utm_source VARCHAR(200) NULL,
  utm_campaign VARCHAR(200) NULL,
  utm_term VARCHAR(200) NULL,
  referrer VARCHAR(500) NULL,
  assigned_to VARCHAR(80) NULL,
  notes TEXT NULL,
  next_follow_up_at DATETIME NULL,
  contacted_at DATETIME NULL,
  consent_version VARCHAR(40) NULL,
  consented_at DATETIME NULL,
  privacy_policy_url VARCHAR(500) NULL,
  anonymized_at DATETIME NULL,
  ip_hash VARCHAR(64) NULL,
  legacy_source VARCHAR(16) NULL,
  legacy_id INT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_leads_site_created (site, created_at),
  KEY idx_leads_status (status),
  KEY idx_leads_keyword (keyword)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS baidu_conversions (
  id INT NOT NULL AUTO_INCREMENT,
  lead_id INT NOT NULL,
  event_type VARCHAR(32) NOT NULL,
  new_type INT NULL,
  logid_url VARCHAR(1024) NOT NULL,
  status VARCHAR(24) NOT NULL DEFAULT 'pending',
  attempt_count INT NOT NULL DEFAULT 0,
  http_status INT NULL,
  response_body TEXT NULL,
  error_message TEXT NULL,
  sent_at DATETIME NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_conversion_lead_event (lead_id, event_type),
  KEY ix_baidu_conversions_lead_id (lead_id),
  CONSTRAINT fk_baidu_conversion_lead
    FOREIGN KEY (lead_id) REFERENCES leads (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
