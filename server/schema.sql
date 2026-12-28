CREATE DATABASE IF NOT EXISTS cyber_vision_guard_v2;
USE cyber_vision_guard_v2;

CREATE TABLE IF NOT EXISTS eventi (
    id INT AUTO_INCREMENT PRIMARY KEY,
    timestamp_inizio DOUBLE NOT NULL,
    timestamp_fine DOUBLE NOT NULL,
    durata DOUBLE NOT NULL,
    tipo VARCHAR(50) NOT NULL,
    hash_corrente CHAR(64) NOT NULL UNIQUE,
    hash_precedente CHAR(64) NOT NULL,
    screenshot_path VARCHAR(255)
);
