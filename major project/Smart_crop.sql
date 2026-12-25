-- ========================================================
-- Smart Crop Advisory System - Database Schema (MySQL)
-- Safe, Non-Destructive, Idempotent Initialization
-- ========================================================

-- Ensure the database exists without dropping existing databases
CREATE DATABASE IF NOT EXISTS smart_crop;
USE smart_crop;

-- --------------------------------------------------------
-- Table: users (Stores Farmer & User accounts)
-- SAFE: Uses IF NOT EXISTS; will not drop or overwrite existing tables.
-- --------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    username VARCHAR(50) UNIQUE,
    email VARCHAR(120) UNIQUE,
    phone VARCHAR(20),
    password VARCHAR(255) NOT NULL,
    state VARCHAR(100) DEFAULT NULL,
    district VARCHAR(100) DEFAULT NULL,
    location VARCHAR(150) DEFAULT NULL,
    land_area VARCHAR(50) DEFAULT NULL,
    soil_type VARCHAR(50) DEFAULT NULL,
    main_crop VARCHAR(50) DEFAULT NULL,
    role VARCHAR(20) DEFAULT 'farmer',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Safe non-destructive column additions if table was created previously without state/district
SET @dbname = DATABASE();
SET @tablename = "users";
SET @columnname = "state";
SET @preparedStatement = (SELECT IF(
  (
    SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
    WHERE
      (table_name = @tablename)
      AND (table_schema = @dbname)
      AND (column_name = @columnname)
  ) > 0,
  "SELECT 1",
  "ALTER TABLE users ADD COLUMN state VARCHAR(100) DEFAULT NULL;"
));
PREPARE alterIfNotExists FROM @preparedStatement;
EXECUTE alterIfNotExists;
DEALLOCATE PREPARE alterIfNotExists;

SET @columnname = "district";
SET @preparedStatement = (SELECT IF(
  (
    SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
    WHERE
      (table_name = @tablename)
      AND (table_schema = @dbname)
      AND (column_name = @columnname)
  ) > 0,
  "SELECT 1",
  "ALTER TABLE users ADD COLUMN district VARCHAR(100) DEFAULT NULL;"
));
PREPARE alterIfNotExists FROM @preparedStatement;
EXECUTE alterIfNotExists;
DEALLOCATE PREPARE alterIfNotExists;

-- --------------------------------------------------------
-- Table: crop_recommendations (Stores ML recommendation logs)
-- SAFE: Uses IF NOT EXISTS; preserves all historical logs.
-- --------------------------------------------------------
CREATE TABLE IF NOT EXISTS crop_recommendations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    nitrogen FLOAT NOT NULL,
    phosphorus FLOAT NOT NULL,
    potassium FLOAT NOT NULL,
    temperature FLOAT NOT NULL,
    humidity FLOAT NOT NULL,
    ph FLOAT NOT NULL,
    rainfall FLOAT NOT NULL,
    recommended_crop VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_crop_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- --------------------------------------------------------
-- Table: disease_history (Stores leaf disease diagnosis logs)
-- SAFE: Uses IF NOT EXISTS; preserves all historical diagnoses.
-- --------------------------------------------------------
CREATE TABLE IF NOT EXISTS disease_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    image_path VARCHAR(255) NOT NULL,
    disease_name VARCHAR(150) NOT NULL,
    remedy TEXT NOT NULL,
    confidence FLOAT DEFAULT 0.0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_disease_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- --------------------------------------------------------
-- Table: market_price_cache (Stores AGMARKNET APMC prices)
-- SAFE: Uses IF NOT EXISTS; caches official mandi rates.
-- --------------------------------------------------------
CREATE TABLE IF NOT EXISTS market_price_cache (
    id INT AUTO_INCREMENT PRIMARY KEY,
    state VARCHAR(100) NOT NULL,
    district VARCHAR(100) NOT NULL,
    market VARCHAR(150) NOT NULL,
    commodity VARCHAR(100) NOT NULL,
    variety VARCHAR(100) DEFAULT 'Standard',
    min_price DECIMAL(10, 2) NOT NULL,
    max_price DECIMAL(10, 2) NOT NULL,
    modal_price DECIMAL(10, 2) NOT NULL,
    price_date DATE NOT NULL,
    source VARCHAR(100) DEFAULT 'AGMARKNET',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_comm (commodity),
    INDEX idx_dist (district),
    INDEX idx_state (state)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ========================================================
-- NOTE:
-- 1. No destructive statements (NO DROP, NO TRUNCATE, NO DELETE).
-- 2. No hardcoded admin passwords or default credentials inserted.
-- 3. Existing records, accounts, and tables are fully preserved.
-- 4. Safe to run multiple times without data loss or duplicate errors.
-- ========================================================
