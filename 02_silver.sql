-- ============================================
-- Phase 3: Silver Layer
-- Project: AirbnbDW
-- Description: Clean, type-cast, and parse bronze data
-- ============================================

USE AirbnbDW;
GO

-- ============================================
-- 1. Create silver.airbnb_clean
-- ============================================
IF OBJECT_ID('silver.airbnb_clean', 'U') IS NOT NULL
    DROP TABLE silver.airbnb_clean;
GO

CREATE TABLE silver.airbnb_clean (
    listing_id      BIGINT PRIMARY KEY,
    name            NVARCHAR(MAX),
    rating          DECIMAL(3,2),
    reviews         INT,
    host_id         BIGINT,
    host_name       NVARCHAR(250),
    city            NVARCHAR(200),
    region          NVARCHAR(200),
    country         NVARCHAR(100),
    price           DECIMAL(10,2),
    bathrooms       INT,
    beds            INT,
    guests          INT,
    toilets         INT,
    bedrooms        INT,
    studios         INT,
    checkin         NVARCHAR(100),
    checkout        NVARCHAR(100),
    _silver_load_timestamp DATETIME DEFAULT GETDATE()
);
GO

-- ============================================
-- 2. Load cleaned data from bronze
-- ============================================
INSERT INTO silver.airbnb_clean (
    listing_id, name, rating, reviews, host_id, host_name,
    city, region, country, price, bathrooms, beds, guests,
    toilets, bedrooms, studios, checkin, checkout
)
SELECT 
    TRY_CONVERT(BIGINT, id),
    name,
    CASE 
        WHEN rating = 'New' OR rating IS NULL THEN NULL
        ELSE TRY_CONVERT(DECIMAL(3,2), rating)
    END,
    TRY_CONVERT(INT, reviews),
    TRY_CONVERT(BIGINT, REPLACE(host_id, '.0', '')),
    host_name,
    TRIM(CASE WHEN CHARINDEX(',', address) > 0 
              THEN LEFT(address, CHARINDEX(',', address) - 1)
              ELSE address END),
    TRIM(CASE WHEN (LEN(address) - LEN(REPLACE(address, ',', ''))) >= 2
              THEN SUBSTRING(address, CHARINDEX(',', address) + 1,
                   CHARINDEX(',', address, CHARINDEX(',', address) + 1) - CHARINDEX(',', address) - 1)
              ELSE NULL END),
    TRIM(CASE WHEN CHARINDEX(',', address) > 0
              THEN PARSENAME(REPLACE(address, ',', '.'), 1)
              ELSE address END),
    TRY_CONVERT(DECIMAL(10,2), price),
    TRY_CONVERT(INT, bathrooms),
    TRY_CONVERT(INT, beds),
    TRY_CONVERT(INT, guests),
    TRY_CONVERT(INT, toiles),
    TRY_CONVERT(INT, bedrooms),
    TRY_CONVERT(INT, studios),
    checkin,
    checkout
FROM bronze.airbnb_raw
WHERE TRY_CONVERT(BIGINT, id) IS NOT NULL;
GO

-- ============================================
-- 3. Create silver.airbnb_amenities
-- ============================================
IF OBJECT_ID('silver.airbnb_amenities', 'U') IS NOT NULL
    DROP TABLE silver.airbnb_amenities;
GO

CREATE TABLE silver.airbnb_amenities (
    listing_id  BIGINT,
    amenity     NVARCHAR(500),
    _load_timestamp DATETIME DEFAULT GETDATE()
);
GO

INSERT INTO silver.airbnb_amenities (listing_id, amenity)
SELECT 
    TRY_CONVERT(BIGINT, b.id),
    TRIM(value)
FROM bronze.airbnb_raw b
CROSS APPLY STRING_SPLIT(b.amenities, ',')
WHERE TRY_CONVERT(BIGINT, b.id) IS NOT NULL
  AND TRIM(value) <> ''
  AND TRIM(value) NOT LIKE 'Unavailable:%';
GO

-- ============================================
-- 4. Verify
-- ============================================
SELECT COUNT(*) AS CleanRows FROM silver.airbnb_clean;
SELECT COUNT(*) AS AmenityRows FROM silver.airbnb_amenities;
GO