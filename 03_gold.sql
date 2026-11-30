-- ============================================
-- Phase 4: Gold Layer - Star Schema
-- Project: AirbnbDW
-- Description: Dimensional model (Star Schema)
-- ============================================

USE AirbnbDW;
GO

-- ============================================
-- 1. dim_location
-- ============================================
IF OBJECT_ID('gold.dim_location', 'U') IS NOT NULL
    DROP TABLE gold.dim_location;
GO

CREATE TABLE gold.dim_location (
    location_id   INT IDENTITY(1,1) PRIMARY KEY,
    city          NVARCHAR(200),
    region        NVARCHAR(200),
    country       NVARCHAR(100)
);
GO

WITH unique_locations AS (
    SELECT 
        city, region, country,
        ROW_NUMBER() OVER (PARTITION BY city, country ORDER BY region) AS rn
    FROM silver.airbnb_clean
    WHERE city IS NOT NULL 
      AND city <> ''
      AND LEN(TRIM(city)) >= 3
      AND city NOT LIKE '%[0-9]%'
      AND city <> '.'
      AND city NOT LIKE '%/%'
      AND city NOT LIKE '%Moo%'
      AND city NOT LIKE '%[0-9][0-9]%'
)
INSERT INTO gold.dim_location (city, region, country)
SELECT city, region, country
FROM unique_locations
WHERE rn = 1;
GO

-- ============================================
-- 2. dim_host
-- ============================================
IF OBJECT_ID('gold.dim_host', 'U') IS NOT NULL
    DROP TABLE gold.dim_host;
GO

CREATE TABLE gold.dim_host (
    host_id        INT IDENTITY(1,1) PRIMARY KEY,
    host_name      NVARCHAR(250),
    source_host_id BIGINT
);
GO

INSERT INTO gold.dim_host (host_name, source_host_id)
SELECT DISTINCT 
    LTRIM(RTRIM(
        REPLACE(REPLACE(REPLACE(host_name, '"', ''), '&quot;', ''), '&amp;', '&')
    )),
    host_id
FROM silver.airbnb_clean
WHERE host_id IS NOT NULL
  AND host_name IS NOT NULL
  AND LEN(TRIM(host_name)) >= 2
  AND TRIM(host_name) NOT LIKE '(Email Hidden%'
  AND TRIM(host_name) NOT LIKE '%[0-9]%'
  AND TRIM(host_name) NOT LIKE '-%'
  AND TRIM(host_name) NOT LIKE '~%'
  AND TRIM(host_name) NOT LIKE ')%'
  AND TRIM(host_name) NOT LIKE '(%'
  AND TRIM(host_name) NOT LIKE '.%'
  AND TRIM(host_name) <> '';
GO

-- ============================================
-- 3. dim_property
-- ============================================
IF OBJECT_ID('gold.dim_property', 'U') IS NOT NULL
    DROP TABLE gold.dim_property;
GO

CREATE TABLE gold.dim_property (
    property_id   INT IDENTITY(1,1) PRIMARY KEY,
    bedrooms      INT,
    beds          INT,
    bathrooms     INT,
    toilets       INT,
    guests        INT,
    studios       INT
);
GO

INSERT INTO gold.dim_property (bedrooms, beds, bathrooms, toilets, guests, studios)
SELECT DISTINCT 
    bedrooms, beds, bathrooms, toilets, guests, studios
FROM silver.airbnb_clean
WHERE bedrooms IS NOT NULL
   OR beds IS NOT NULL
   OR bathrooms IS NOT NULL
   OR guests IS NOT NULL;
GO

-- ============================================
-- 4. dim_amenities
-- ============================================
IF OBJECT_ID('gold.dim_amenities', 'U') IS NOT NULL
    DROP TABLE gold.dim_amenities;
GO

CREATE TABLE gold.dim_amenities (
    amenity_id    INT IDENTITY(1,1) PRIMARY KEY,
    amenity_name  NVARCHAR(500)
);
GO

INSERT INTO gold.dim_amenities (amenity_name)
SELECT DISTINCT 
    CASE 
        WHEN amenity LIKE '%TV%' OR amenity LIKE '%HDTV%' THEN 'TV'
        WHEN amenity LIKE '%Netflix%' OR amenity LIKE '%Hulu%' 
          OR amenity LIKE '%Disney+%' OR amenity LIKE '%HBO Max%'
          OR amenity LIKE '%Amazon Prime%' OR amenity LIKE '%Roku%'
          OR amenity LIKE '%Chromecast%' OR amenity LIKE '%cable/satellite%'
          OR amenity LIKE '%Streaming%' OR amenity LIKE '%DVD%'
          OR amenity LIKE '%Games console%' THEN 'Streaming services'
        WHEN amenity LIKE '%Wifi%' OR amenity LIKE '%wifi%' THEN 'Wifi'
        WHEN amenity LIKE '%Pool%' OR amenity LIKE '%pool%' 
          OR amenity LIKE '%infinity%' OR amenity LIKE '%olympic%'
          OR amenity LIKE '%saltwater%' THEN 'Pool'
        WHEN amenity LIKE '%Kitchen%' OR amenity LIKE '%kitchen%' THEN 'Kitchen'
        WHEN amenity LIKE '%Parking%' OR amenity LIKE '%parking%' 
          OR amenity LIKE '%carport%' OR amenity LIKE '%garage%'
          OR amenity LIKE '%car park%' THEN 'Parking'
        WHEN amenity LIKE '%Air conditioning%' OR amenity = 'AC' 
          OR amenity LIKE '%AC %' OR amenity LIKE '%AC unit%' THEN 'Air conditioning'
        WHEN amenity LIKE '%Heating%' OR amenity = 'heated' 
          OR amenity LIKE '%heated%' THEN 'Heating'
        WHEN amenity LIKE '%Washer%' OR amenity LIKE '%Washing machine%' THEN 'Washing machine'
        WHEN amenity LIKE '%Dryer%' THEN 'Dryer'
        WHEN amenity LIKE '%Refrigerator%' OR amenity LIKE '%refrigerator%' THEN 'Refrigerator'
        WHEN amenity LIKE '%Microwave%' THEN 'Microwave'
        WHEN amenity LIKE '%Fireplace%' OR amenity LIKE '%Fire pit%' 
          OR amenity LIKE '%wood-burning%' THEN 'Fireplace'
        WHEN amenity LIKE '%Beach%' OR amenity LIKE '%beach%' THEN 'Beach access'
        WHEN amenity LIKE '%Waterfront%' OR amenity LIKE '%Lake access%' THEN 'Waterfront'
        WHEN amenity LIKE '%View%' OR amenity LIKE '%view%' THEN 'View'
        WHEN amenity LIKE '%Gym%' OR amenity LIKE '%gym%' THEN 'Gym'
        WHEN amenity LIKE '%Elevator%' OR amenity LIKE '%Lift%' THEN 'Elevator'
        WHEN amenity LIKE '%Balcony%' OR amenity LIKE '%Patio%' THEN 'Balcony/Patio'
        WHEN amenity LIKE '%Backyard%' OR amenity LIKE '%backyard%' THEN 'Backyard'
        WHEN amenity LIKE '%Garden%' OR amenity LIKE '%garden%' THEN 'Garden'
        WHEN amenity LIKE '%Baby%' OR amenity LIKE '%Cot%' 
          OR amenity LIKE '%crib%' OR amenity LIKE '%years old%'
          OR amenity LIKE '%Children%' THEN 'Children facilities'
        WHEN amenity LIKE '%High chair%' OR amenity LIKE '%Booster%' THEN 'High chair'
        WHEN amenity LIKE '%Sound system%' OR amenity LIKE '%sound system%'
          OR amenity LIKE '%speaker%' OR amenity LIKE '%audio%'
          OR amenity LIKE '%Record player%' OR amenity LIKE '%Piano%' THEN 'Sound system'
        WHEN amenity LIKE '%Workspace%' OR amenity LIKE '%Desk%' THEN 'Workspace'
        WHEN amenity LIKE '%Smoke alarm%' THEN 'Smoke alarm'
        WHEN amenity LIKE '%Carbon monoxide%' THEN 'Carbon monoxide alarm'
        WHEN amenity LIKE '%First aid%' THEN 'First aid kit'
        WHEN amenity LIKE '%Fire extinguisher%' THEN 'Fire extinguisher'
        WHEN amenity LIKE '%Security camera%' THEN 'Security cameras'
        WHEN amenity LIKE '%Lockbox%' OR amenity LIKE '%Self check-in%' THEN 'Self check-in'
        WHEN amenity LIKE '%Luggage drop%' THEN 'Luggage drop-off'
        WHEN amenity LIKE '%Long-term%' THEN 'Long-term stays'
        WHEN amenity LIKE '%Pets%' OR amenity LIKE '%pet%' THEN 'Pets allowed'
        WHEN amenity LIKE '%Breakfast%' THEN 'Breakfast'
        WHEN amenity LIKE '%Sauna%' THEN 'Sauna'
        WHEN amenity LIKE '%Hot tub%' THEN 'Hot tub'
        WHEN amenity LIKE '%BBQ%' OR amenity LIKE '%Barbecue%' THEN 'BBQ grill'
        WHEN amenity LIKE '%EV charger%' THEN 'EV charger'
        WHEN amenity LIKE '%Hair dryer%' THEN 'Hair dryer'
        WHEN amenity LIKE '%Iron%' THEN 'Iron'
        WHEN amenity LIKE '%Shampoo%' OR amenity LIKE '%Body soap%' THEN 'Toiletries'
        WHEN amenity LIKE '%Hot water%' THEN 'Hot water'
        WHEN amenity LIKE '%Bed linens%' OR amenity LIKE '%Extra pillows%' THEN 'Bedding'
        WHEN amenity LIKE '%Room-darkening%' OR amenity LIKE '%blackout%' THEN 'Blackout blinds'
        WHEN amenity LIKE '%Ski-in%' OR amenity LIKE '%Ski-out%' THEN 'Ski access'
        WHEN amenity LIKE '%Ethernet%' THEN 'Ethernet'
        WHEN amenity LIKE '%Smoking allowed%' THEN 'Smoking allowed'
        WHEN amenity LIKE '%sun loungers%' THEN 'Sun loungers'
        WHEN amenity LIKE '%Bath%' THEN 'Bath'
        WHEN amenity LIKE '%open %' THEN 'Open hours'
        ELSE amenity
    END
FROM silver.airbnb_amenities
WHERE amenity IS NOT NULL
  AND amenity <> ''
  AND LEN(TRIM(amenity)) >= 2
  AND amenity NOT LIKE 'Unavailable:%'
  AND amenity NOT LIKE '%–%';
GO

-- ============================================
-- 5. fact_listings
-- ============================================
IF OBJECT_ID('gold.fact_listings', 'U') IS NOT NULL
    DROP TABLE gold.fact_listings;
GO

CREATE TABLE gold.fact_listings (
    listing_id     BIGINT PRIMARY KEY,
    location_id    INT,
    host_id        INT,
    property_id    INT,
    name           NVARCHAR(MAX),
    price          DECIMAL(10,2),
    rating         DECIMAL(3,2),
    reviews        INT,
    _gold_load_timestamp DATETIME DEFAULT GETDATE()
);
GO

INSERT INTO gold.fact_listings (
    listing_id, location_id, host_id, property_id, 
    name, price, rating, reviews
)
SELECT 
    s.listing_id,
    loc.location_id,
    h.host_id,
    p.property_id,
    s.name,
    s.price,
    s.rating,
    s.reviews
FROM silver.airbnb_clean s
LEFT JOIN gold.dim_location loc 
    ON ISNULL(s.city, '') = ISNULL(loc.city, '')
    AND ISNULL(s.country, '') = ISNULL(loc.country, '')
LEFT JOIN gold.dim_host h 
    ON s.host_id = h.source_host_id
LEFT JOIN gold.dim_property p 
    ON ISNULL(s.bedrooms, -1) = ISNULL(p.bedrooms, -1)
    AND ISNULL(s.beds, -1) = ISNULL(p.beds, -1)
    AND ISNULL(s.bathrooms, -1) = ISNULL(p.bathrooms, -1)
    AND ISNULL(s.toilets, -1) = ISNULL(p.toilets, -1)
    AND ISNULL(s.guests, -1) = ISNULL(p.guests, -1)
    AND ISNULL(s.studios, -1) = ISNULL(p.studios, -1);
GO

-- ============================================
-- 6. bridge_listing_amenities
-- ============================================
IF OBJECT_ID('gold.bridge_listing_amenities', 'U') IS NOT NULL
    DROP TABLE gold.bridge_listing_amenities;
GO

CREATE TABLE gold.bridge_listing_amenities (
    listing_id   BIGINT,
    amenity_id   INT,
    PRIMARY KEY (listing_id, amenity_id)
);
GO

INSERT INTO gold.bridge_listing_amenities (listing_id, amenity_id)
SELECT DISTINCT
    sa.listing_id,
    da.amenity_id
FROM silver.airbnb_amenities sa
INNER JOIN gold.dim_amenities da 
    ON sa.amenity = da.amenity_name;
GO

-- ============================================
-- 7. Final verification
-- ============================================
SELECT 'dim_location' AS TableName, COUNT(*) AS TotalRows FROM gold.dim_location
UNION ALL
SELECT 'dim_host', COUNT(*) FROM gold.dim_host
UNION ALL
SELECT 'dim_property', COUNT(*) FROM gold.dim_property
UNION ALL
SELECT 'dim_amenities', COUNT(*) FROM gold.dim_amenities
UNION ALL
SELECT 'fact_listings', COUNT(*) FROM gold.fact_listings
UNION ALL
SELECT 'bridge_listing_amenities', COUNT(*) FROM gold.bridge_listing_amenities;
GO