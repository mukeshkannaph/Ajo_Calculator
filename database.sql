-- AJO LOGISTICS - MySQL Database Schema
-- Database: ajo_transports

CREATE DATABASE IF NOT EXISTS `ajo_transports`
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `ajo_transports`;

-- 1. Vehicles Table
CREATE TABLE IF NOT EXISTS `vehicles` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `vehicle_number` VARCHAR(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `vehicle_label` VARCHAR(100) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '',
  `is_active` TINYINT(1) NOT NULL DEFAULT '1',
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_vehicle_number` (`vehicle_number`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Trip Expenses Table (with stored generated columns for calculations)
CREATE TABLE IF NOT EXISTS `trip_expenses` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `trip_date` DATE NOT NULL,
  `vehicle_number` VARCHAR(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `pickup_location` VARCHAR(150) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '',
  `drop_location` VARCHAR(150) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '',
  `description` VARCHAR(255) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '',
  `trip_amount` DECIMAL(12,2) NOT NULL DEFAULT '0.00',
  `diesel_expense` DECIMAL(12,2) NOT NULL DEFAULT '0.00',
  `toll_expense` DECIMAL(12,2) NOT NULL DEFAULT '0.00',
  `driver_salary` DECIMAL(12,2) NOT NULL DEFAULT '0.00',
  `other_expenses` DECIMAL(12,2) NOT NULL DEFAULT '0.00',
  `total_expenses` DECIMAL(12,2) GENERATED ALWAYS AS ((((`diesel_expense` + `toll_expense`) + `driver_salary`) + `other_expenses`)) STORED,
  `pending_amount` DECIMAL(12,2) NOT NULL DEFAULT '0.00',
  `received_amount` DECIMAL(12,2) GENERATED ALWAYS AS ((`trip_amount` - `pending_amount`)) STORED,
  `profit_loss` DECIMAL(12,2) GENERATED ALWAYS AS (((`trip_amount` - `pending_amount`) - (((`diesel_expense` + `toll_expense`) + `driver_salary`) + `other_expenses`))) STORED,
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_trip_date` (`trip_date`),
  KEY `idx_vehicle_number` (`vehicle_number`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Drivers Table
CREATE TABLE IF NOT EXISTS `drivers` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `name` VARCHAR(120) COLLATE utf8mb4_unicode_ci NOT NULL,
  `phone` VARCHAR(30) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '',
  `place` VARCHAR(150) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '',
  `joining_date` DATE NULL DEFAULT NULL,
  `relieving_date` DATE NULL DEFAULT NULL,
  `vehicle_number` VARCHAR(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `notes` VARCHAR(255) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '',
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_driver_vehicle` (`vehicle_number`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Driver Daily Expenses / Advances Table
CREATE TABLE IF NOT EXISTS `driver_expenses` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `driver_id` INT NOT NULL,
  `expense_date` DATE NOT NULL,
  `amount` DECIMAL(12,2) NOT NULL DEFAULT '0.00',
  `description` VARCHAR(255) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '',
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_driver_expense_driver` (`driver_id`),
  KEY `idx_driver_expense_date` (`expense_date`),
  CONSTRAINT `fk_driver_expenses_driver`
    FOREIGN KEY (`driver_id`) REFERENCES `drivers` (`id`)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. App Settings / Owner Auth Table
CREATE TABLE IF NOT EXISTS `app_settings` (
  `setting_key` VARCHAR(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `setting_value` VARCHAR(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`setting_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Seed default vehicles & owner password safely
INSERT IGNORE INTO `vehicles` (`vehicle_number`, `vehicle_label`, `is_active`) VALUES
  ('TN 66 AK 6635', 'Vehicle 1 • Heavy Cargo', 1),
  ('TN 66 AL 1485', 'Vehicle 2 • Freight Carrier', 1),
  ('TN 38 DK 0813', 'Vehicle 3 • Express Transport', 1);

INSERT IGNORE INTO `app_settings` (`setting_key`, `setting_value`) VALUES
  ('owner_mobile', '8098414317'),
  ('owner_email', 'elorytham@gmail.com'),
  ('owner_password', 'Ajo@123');
