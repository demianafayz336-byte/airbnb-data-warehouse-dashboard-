-- ============================================
-- Phase 2: Bronze Layer
-- Project: AirbnbDW
-- Description: Raw data layer - exact copy of source
-- ============================================

USE AirbnbDW;
GO

-- 1. Drop and create bronze.airbnb_raw table
IF OBJECT_ID('bronze.airbnb_raw', 'U') IS NOT NULL
    DROP TABLE bronze.airbnb_raw;
GO

CREATE TABLE bronze.airbnb_raw (
    column1         NVARCHAR(50),
    id              NVARCHAR(50),
    name            NVARCHAR(MAX),
    rating          NVARCHAR(50),
    reviews         NVARCHAR(50),
    host_name       NVARCHAR(250),
    host_id         NVARCHAR(50),
    address         NVARCHAR(MAX),
    features        NVARCHAR(MAX),
    amenities       NVARCHAR(MAX),
    safety_rules    NVARCHAR(MAX),
    hourse_rules    NVARCHAR(MAX),
    img_links       NVARCHAR(MAX),
    price           NVARCHAR(50),
    country         NVARCHAR(100),
    bathrooms       NVARCHAR(50),
    beds            NVARCHAR(50),
    guests          NVARCHAR(50),
    toiles          NVARCHAR(50),
    bedrooms        NVARCHAR(50),
    studios         NVARCHAR(50),
    checkin         NVARCHAR(50),
    checkout        NVARCHAR(50),
    _source_table   NVARCHAR(200) DEFAULT 'MotoDB.dbo.Airbnb_Data',
    _load_timestamp DATETIME DEFAULT GETDATE()
);
GO

-- 2. Load data from MotoDB
INSERT INTO bronze.airbnb_raw (
    column1, id, name, rating, reviews, host_name, host_id,
    address, features, amenities, safety_rules, hourse_rules,
    img_links, price, country, bathrooms, beds, guests,
    toiles, bedrooms, studios, checkin, checkout
)
SELECT 
    CAST(column1 AS NVARCHAR(50)),
    CAST(id AS NVARCHAR(50)),
    name, rating, reviews, host_name, host_id,
    address, features, amenities, safety_rules, hourse_rules,
    img_links, price, country, bathrooms, beds, guests,
    toiles, bedrooms, studios, checkin, checkout
FROM MotoDB.dbo.Airbnb_Data;
GO

-- 3. Verify
SELECT COUNT(*) AS TotalRows FROM bronze.airbnb_raw;
GO